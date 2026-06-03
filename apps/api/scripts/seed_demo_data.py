from datetime import datetime
from pathlib import Path
import sys


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.alert import Alert
from app.models.device import Device
from app.models.measurement import Measurement
from app.models.pond import Pond
from app.models.recommendation import Recommendation
from app.models.settings import PondSettings
from app.repositories.users_repository import create_user, get_user_by_email
from app.services.demo_store import USERS, seed_demo_data
from app.services.demo_store import USER_DATA


def parse_datetime(value):
    if isinstance(value, datetime):
        return value
    if not value:
        return datetime.utcnow()
    return datetime.fromisoformat(str(value))


def seed_users(db) -> None:
    for user in USERS.values():
        if get_user_by_email(db, user["email"]):
            continue
        create_user(
            db,
            user_id=user["id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            password=user["password"],
        )


def seed_ponds(db, user_id: str, store) -> None:
    for pond in store["ponds"].values():
        exists = db.query(Pond).filter(Pond.user_id == user_id, Pond.pond_id == pond["pond_id"]).first()
        if exists:
            continue
        now = parse_datetime(pond.get("last_update"))
        db.add(
            Pond(
                pond_id=pond["pond_id"],
                user_id=user_id,
                name=pond["name"],
                location=pond.get("location"),
                status=pond.get("status", "normal"),
                last_update=now,
                created_at=now,
                updated_at=now,
            )
        )
    db.commit()


def seed_measurements(db, store) -> None:
    for pond_id, rows in store["measurements"].items():
        if db.query(Measurement).filter(Measurement.pond_id == pond_id).first():
            continue
        for item in rows:
            timestamp = parse_datetime(item.get("timestamp"))
            db.add(
                Measurement(
                    pond_id=pond_id,
                    timestamp=timestamp,
                    temperature=item["temperature"],
                    ph=item["ph"],
                    oxygen=item["oxygen"],
                    dissolved_oxygen=item["dissolved_oxygen"],
                    turbidity=item["turbidity"],
                    nitrite=item.get("nitrite", 0.0),
                    ammonia=item.get("ammonia", 0.0),
                    score=item.get("score", item.get("anomaly_score", 0.0)),
                    anomaly_score=item.get("anomaly_score", item.get("score", 0.0)),
                    threshold=item.get("threshold", 0.4),
                    is_anomaly=item.get("is_anomaly", False),
                    severity=item.get("severity", "normal"),
                    status=item.get("status", "normal"),
                    model_version=item.get("model_version", settings.model_version),
                    created_at=parse_datetime(item.get("created_at") or item.get("timestamp")),
                )
            )
    db.commit()


def seed_alerts(db, user_id: str, store) -> None:
    for item in store["alerts"]:
        alert_id = "{0}-{1}".format(user_id, item["id"])
        exists = db.query(Alert).filter(Alert.user_id == user_id, Alert.alert_id == alert_id).first()
        if exists:
            continue
        timestamp = parse_datetime(item.get("timestamp"))
        db.add(
            Alert(
                alert_id=alert_id,
                user_id=user_id,
                pond_id=item["pond_id"],
                title=item["title"],
                message=item["message"],
                severity=item.get("severity", "medium"),
                status=item.get("status", "active"),
                resolved=item.get("resolved", False),
                created_at=parse_datetime(item.get("created_at") or item.get("timestamp")),
                timestamp=timestamp,
            )
        )
        for recommendation in item.get("recommendations", []):
            db.add(
                Recommendation(
                    alert_id=alert_id,
                    text=recommendation,
                    priority=item.get("severity", "medium"),
                    created_at=timestamp,
                )
            )
    db.commit()


def seed_devices(db, user_id: str, store) -> None:
    for item in store["devices"]:
        exists = db.query(Device).filter(Device.user_id == user_id, Device.device_id == item["device_id"]).first()
        if exists:
            continue
        db.add(
            Device(
                device_id=item["device_id"],
                user_id=user_id,
                pond_id=item["pond_id"],
                name=item["name"],
                status=item.get("status", "online"),
                last_seen=parse_datetime(item.get("last_seen")),
                battery=item.get("battery", item.get("battery_percent", 100)),
                created_at=parse_datetime(item.get("last_seen")),
            )
        )
    db.commit()


def seed_settings(db, user_id: str, store) -> None:
    for pond_id, item in store["settings"].items():
        exists = db.query(PondSettings).filter(PondSettings.user_id == user_id, PondSettings.pond_id == pond_id).first()
        if exists:
            continue
        now = parse_datetime(item.get("updated_at"))
        db.add(
            PondSettings(
                user_id=user_id,
                pond_id=pond_id,
                ph_min=item.get("ph_min", 6.5),
                ph_max=item.get("ph_max", 8.5),
                temperature_min=item.get("temperature_min", 20.0),
                temperature_max=item.get("temperature_max", 32.0),
                oxygen_min=item.get("oxygen_min", 4.0),
                turbidity_max=item.get("turbidity_max", 50.0),
                ammonia_max=item.get("ammonia_max", 0.5),
                nitrite_max=item.get("nitrite_max", 0.5),
                created_at=now,
                updated_at=now,
            )
        )
    db.commit()


def main() -> None:
    if not settings.database_enabled or SessionLocal is None:
        print("Database mode is disabled. Set USE_DATABASE=true and DATABASE_URL before seeding.")
        return

    seed_demo_data()
    db = SessionLocal()
    try:
        seed_users(db)
        for user_id, store in USER_DATA.items():
            seed_ponds(db, user_id, store)
            seed_measurements(db, store)
            seed_alerts(db, user_id, store)
            seed_devices(db, user_id, store)
            seed_settings(db, user_id, store)
        print("Demo database seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
