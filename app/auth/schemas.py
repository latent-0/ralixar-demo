from pydantic import BaseModel
from typing import Any

class Token(BaseModel):
    access_token: str
    token_type: str

class LoginRequest(BaseModel):
    email: str
    password: str

class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Any = {}
    errors: list = []
