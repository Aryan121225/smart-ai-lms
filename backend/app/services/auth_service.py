from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

import bcrypt
import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.database.mongodb import get_database
from app.models.collections import Collections
from app.models.serializers import parse_object_id, serialize_doc

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": user_id,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def sanitize_user(user_doc: dict) -> dict:
    data = serialize_doc(user_doc) or {}
    data.pop("hashed_password", None)
    return data


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> dict:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload.")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired.")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")

    oid = parse_object_id(user_id, "user_id")
    user = await db[Collections.USERS].find_one({"_id": oid})
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found or inactive.")
    return user


def require_roles(*allowed_roles: str) -> Callable:
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role: {', '.join(allowed_roles)}.",
            )
        return current_user

    return role_checker


async def record_user_activity(
    db: AsyncIOMotorDatabase,
    user_id: ObjectId,
    event_type: str,
    minutes_spent: int = 0,
    xp_earned: int = 0,
    course_id: Optional[ObjectId] = None,
    metadata: Optional[dict] = None,
) -> None:
    """Append a learning telemetry event and update XP, level, and streak days."""
    now = datetime.now(timezone.utc)
    today_str = now.date().isoformat()
    yesterday_str = (now.date() - timedelta(days=1)).isoformat()

    await db[Collections.LEARNING_EVENTS].insert_one(
        {
            "user_id": user_id,
            "course_id": course_id,
            "event_type": event_type,
            "minutes_spent": int(max(0, minutes_spent)),
            "xp_earned": int(max(0, xp_earned)),
            "metadata": metadata or {},
            "created_at": now,
        }
    )

    user = await db[Collections.USERS].find_one({"_id": user_id})
    if not user:
        return

    new_xp = int(user.get("xp", 0)) + int(max(0, xp_earned))
    new_level = max(1, (new_xp // 200) + 1)

    last_active = user.get("last_active_date")
    streak = int(user.get("streak_days", 0))
    if last_active == today_str:
        new_streak = max(1, streak)
    elif last_active == yesterday_str:
        new_streak = streak + 1
    else:
        new_streak = 1

    await db[Collections.USERS].update_one(
        {"_id": user_id},
        {
            "$set": {
                "xp": new_xp,
                "level": new_level,
                "streak_days": new_streak,
                "last_active_date": today_str,
                "updated_at": now,
            }
        },
    )
