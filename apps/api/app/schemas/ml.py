from typing import List

from pydantic import BaseModel


class AnomalyAnalysis(BaseModel):
    score: float
    anomaly_score: float
    threshold: float
    is_anomaly: bool
    severity: str
    status: str
    messages: List[str]
    recommendations: List[str]
    model_version: str
