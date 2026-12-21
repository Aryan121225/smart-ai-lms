from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field

UserRole = Literal["student", "instructor", "admin"]


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["student", "instructor"] = "student"
    learning_goal: Optional[str] = Field(default="", max_length=300)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    bio: Optional[str] = Field(default=None, max_length=400)
    learning_goal: Optional[str] = Field(default=None, max_length=300)


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: UserRole
    bio: str = ""
    learning_goal: str = ""
    xp: int = 0
    level: int = 1
    streak_days: int = 0
    last_active_date: Optional[str] = None
    is_active: bool = True
    created_at: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
