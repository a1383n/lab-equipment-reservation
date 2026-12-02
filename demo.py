from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json

from werkzeug.serving import make_server

from src.app import create_app


def send(port, method, path, student, expected, payload=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    headers = {"Authorization": f"Bearer student-{student}-demo"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    try:
        connection.request(method, path, json.dumps(payload) if payload is not None else None, headers)
        response = connection.getresponse()
        body = json.loads(response.read())
    finally:
        connection.close()
    print(f"{student.upper()} | {method} {path} -> {response.status} {json.dumps(body)}")
    if response.status != expected:
        raise RuntimeError(f"Expected HTTP {expected}, received {response.status}")
    return body


def main():
    start = datetime.now(timezone.utc) + timedelta(days=1)
    payload = {
        "equipment_id": 1,
        "starts_at": start.isoformat(),
        "ends_at": (start + timedelta(hours=1)).isoformat(),
    }
    with TemporaryDirectory() as directory:
        app = create_app({"DATABASE": Path(directory) / "demo.sqlite"})
        with make_server("127.0.0.1", 0, app) as server:
            thread = Thread(target=server.serve_forever)
            thread.start()
            try:
                port = server.server_port
                send(port, "GET", "/equipment", "a", 200)
                booked = send(port, "POST", "/reservations", "a", 201, payload)
                send(port, "POST", "/reservations", "b", 409, payload)
                send(port, "GET", "/reservations", "b", 200)
                send(port, "POST", f"/reservations/{booked['id']}/cancel", "a", 200)
                send(port, "POST", "/reservations", "b", 201, payload)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
