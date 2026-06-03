# app/models/pond.py

from sqlalchemy import Column, String, DateTime
from datetime import datetime

from app.db.base import Base


class Pond(Base):
    __tablename__ = "ponds"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    location = Column(String, nullable=True)
    status = Column(String, default="normal")
    last_update = Column(DateTime, default=datetime.utcnow)