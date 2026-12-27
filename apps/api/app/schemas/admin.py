from typing import Literal, Optional

from pydantic import BaseModel

from app.schemas.common import Email, OptionalText, Role, Text


class AdminUserCreate(BaseModel):
    email: Email
    name: Text
    role: Role = "viewer"


class AdminUserUpdate(BaseModel):
    email: Optional[Email] = None
    name: OptionalText = None
    role: Optional[Role] = None
    invite_status: OptionalText = None


class PondAssignmentPayload(BaseModel):
    pond_id: Text
    # Con "viewer" la persona solo puede ver ese estanque, aunque su rol general permita mas.
    role: Literal["owner", "technician", "viewer"] = "technician"
