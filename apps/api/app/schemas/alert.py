from typing import List, Optional

from pydantic import BaseModel


class Alert(BaseModel):
    id: str
    pond_id: str
    title: str
    message: str
    severity: str
    status: str
    resolved: bool
    created_at: str
    timestamp: str
    recommendations: List[str]
    anomaly_score: Optional[float] = None
