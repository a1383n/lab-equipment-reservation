from dataclasses import asdict
from pathlib import Path
import sqlite3

from flask import Flask, g, request, render_template

from .repository import initialize
from .service import BookingError, BookingService


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=Path(app.instance_path) / "lab.sqlite",
        DEMO_USERS={"student-a-demo": "student-a", "student-b-demo": "student-b"},
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    database = Path(app.config["DATABASE"])
    database.parent.mkdir(parents=True, exist_ok=True)
    initialize(database)
    service = BookingService(database)

    @app.before_request
    def identify_student():
        if request.endpoint in (None, "index", "static"):
            return
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        g.student = app.config["DEMO_USERS"].get(token)
        if scheme.lower() != "bearer" or g.student is None:
            return {"error": "unauthorized"}, 401, {"WWW-Authenticate": "Bearer"}

    @app.errorhandler(BookingError)
    def booking_error(error):
        return {"error": error.code}, error.status

    @app.errorhandler(sqlite3.OperationalError)
    def database_error(error):
        if getattr(error, "sqlite_errorcode", 0) & 255 == sqlite3.SQLITE_BUSY:
            return {"error": "database_busy"}, 503, {"Retry-After": "1"}
        app.logger.error("Database operation failed", exc_info=error)
        return {"error": "database_error"}, 500

    @app.errorhandler(413)
    def body_too_large(_error):
        return {"error": "body_too_large"}, 413

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/equipment")
    def equipment():
        return {"equipment": [asdict(item) for item in service.list_equipment()]}

    @app.get("/reservations")
    def reservations():
        return {"reservations": [asdict(item) for item in service.list_reservations(g.student)]}

    @app.post("/reservations")
    def reserve():
        reservation = service.book(g.student, request.get_json(silent=True))
        return asdict(reservation), 201

    @app.post("/reservations/<int:reservation_id>/cancel")
    def cancel(reservation_id):
        return asdict(service.cancel(g.student, reservation_id))

    return app
