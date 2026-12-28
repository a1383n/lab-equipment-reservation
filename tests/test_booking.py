from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from src.app import create_app


class BookingTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.app = create_app({"TESTING": True, "DATABASE": Path(directory.name) / "test.sqlite"})
        self.client = self.app.test_client()
        self.alice = {"Authorization": "Bearer student-a-demo"}
        self.bob = {"Authorization": "Bearer student-b-demo"}
        self.start = datetime.now(timezone.utc) + timedelta(days=1)

    def test_browser_entry(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("ثبت رزرو", page.get_data(as_text=True))
        with self.client.get("/static/app.js") as asset:
            self.assertEqual(asset.status_code, 200)
        self.assertEqual(self.client.get("/reservations").status_code, 401)

    def payload(self, start=None, equipment=1):
        start = start or self.start
        return {
            "equipment_id": equipment,
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(hours=1)).isoformat(),
        }

    def test_equipment_and_authentication(self):
        self.assertEqual(self.client.get("/equipment").status_code, 401)
        reply = self.client.get("/equipment", headers=self.alice)
        self.assertEqual([item["id"] for item in reply.json["equipment"]], [1, 2])

    def test_conflict_adjacency_and_independent_equipment(self):
        self.assertEqual(self.client.post("/reservations", headers=self.alice, json=self.payload()).status_code, 201)
        same_interval = self.payload(self.start.astimezone(timezone(timedelta(hours=3, minutes=30))))
        conflict = self.client.post("/reservations", headers=self.bob, json=same_interval)
        self.assertEqual((conflict.status_code, conflict.json["error"]), (409, "time_conflict"))
        adjacent = self.payload(self.start + timedelta(hours=1))
        self.assertEqual(self.client.post("/reservations", headers=self.bob, json=adjacent).status_code, 201)
        self.assertEqual(self.client.post("/reservations", headers=self.bob, json=self.payload(equipment=2)).status_code, 201)

    def test_cancel_is_private_idempotent_and_releases_slot(self):
        reserved = self.client.post("/reservations", headers=self.alice, json=self.payload()).json
        url = f"/reservations/{reserved['id']}/cancel"
        self.assertEqual(self.client.get("/reservations", headers=self.bob).json, {"reservations": []})
        self.assertEqual(self.client.post(url, headers=self.bob).status_code, 404)
        for _ in range(2):
            reply = self.client.post(url, headers=self.alice)
            self.assertEqual((reply.status_code, reply.json["status"]), (200, "cancelled"))
        self.assertEqual(self.client.get("/reservations", headers=self.alice).json["reservations"][0]["status"], "cancelled")
        self.assertEqual(self.client.post("/reservations", headers=self.bob, json=self.payload()).status_code, 201)

    def test_invalid_times_and_missing_equipment(self):
        bad_times = [
            self.payload(datetime.now(timezone.utc) - timedelta(days=1)),
            self.payload(self.start.replace(tzinfo=None)),
            {**self.payload(), "ends_at": self.start.isoformat()},
        ]
        for payload in bad_times:
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post("/reservations", headers=self.alice, json=payload).status_code, 400)
        self.assertEqual(self.client.post("/reservations", headers=self.alice, json=self.payload(equipment=99)).status_code, 404)

    def test_simultaneous_requests_cannot_double_book(self):
        barrier = Barrier(2, timeout=5)

        def post(headers):
            with self.app.test_client() as client:
                barrier.wait()
                return client.post("/reservations", headers=headers, json=self.payload()).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(post, (self.alice, self.bob))), [201, 409])

    def test_started_reservation_cannot_be_cancelled(self):
        from src.repository import ReservationRepository, connect

        start = (self.start - timedelta(days=2)).isoformat(timespec="microseconds")
        end = self.start.isoformat(timespec="microseconds")
        with connect(self.app.config["DATABASE"]) as connection:
            item = ReservationRepository(connection).insert(1, "student-a", start, end)
        reply = self.client.post(f"/reservations/{item.id}/cancel", headers=self.alice)
        self.assertEqual((reply.status_code, reply.json["error"]), (409, "reservation_already_started"))

    def test_cancelled_reservation_survives_app_restart(self):
        item = self.client.post("/reservations", headers=self.alice, json=self.payload()).json
        self.client.post(f"/reservations/{item['id']}/cancel", headers=self.alice)
        restarted = create_app({"TESTING": True, "DATABASE": self.app.config["DATABASE"]})
        items = restarted.test_client().get("/reservations", headers=self.alice).json["reservations"]
        self.assertEqual([(row["id"], row["status"]) for row in items], [(item["id"], "cancelled")])
