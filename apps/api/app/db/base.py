from sqlalchemy.orm import declarative_base


Base = declarative_base()


def import_models() -> None:
    from app.models import alert, device, measurement, pond, pond_assignment, recommendation, settings, user  # noqa: F401
