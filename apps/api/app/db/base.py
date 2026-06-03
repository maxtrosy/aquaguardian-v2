from sqlalchemy.orm import declarative_base


Base = declarative_base()


def import_models() -> None:
    from app.models import audit_log, alert, device, measurement, pond, pond_assignment, recommendation, settings, user, user_token  # noqa: F401
