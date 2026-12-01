
from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserResponse


class TokenPayload(BaseModel):
    sub: str | None = None
    email: str | None = None
    exp: int | None = None
    iat: int | None = None
    type: str | None = None


class MessageResponse(BaseModel):
    message: str
    success: bool = True
