from typing import Literal, Optional

from pydantic import BaseModel


class AlertResolve(BaseModel):
    outcome: Optional[Literal["attended", "false_alarm"]] = None
