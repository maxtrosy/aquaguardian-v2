from pydantic import BaseModel


class LoginPayload(BaseModel):
    email: str
    password: str


class User(BaseModel):
    id: str
    name: str
    email: str
    role: str
