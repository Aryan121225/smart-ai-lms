from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.models.collections import Collections
from app.schemas.auth import TokenResponse, UserLogin, UserRegister, UserResponse, UserUpdate
from app.services.auth_service import (
    create_access_token,
    get_current_user,
    hash_password,
    sanitize_user,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncIOMotorDatabase = Depends(get_database)):
    email = payload.email.strip().lower()
    existing = await db[Collections.USERS].find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    user_doc = {
        "full_name": payload.full_name.strip(),
        "email": email,
        "hashed_password": hash_password(payload.password),
        "role": payload.role,
        "bio": "",
        "learning_goal": (payload.learning_goal or "").strip(),
        "xp": 0,
        "level": 1,
        "streak_days": 1,
        "last_active_date": now.date().isoformat(),
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    res = await db[Collections.USERS].insert_one(user_doc)
    created = await db[Collections.USERS].find_one({"_id": res.inserted_id})
    token = create_access_token(str(created["_id"]), created["role"])
    return TokenResponse(access_token=token, user=UserResponse(**sanitize_user(created)))


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncIOMotorDatabase = Depends(get_database)):
    email = payload.email.strip().lower()
    user = await db[Collections.USERS].find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )
    token = create_access_token(str(user["_id"]), user["role"])
    return TokenResponse(access_token=token, user=UserResponse(**sanitize_user(user)))


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(**sanitize_user(current_user))


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: UserUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return UserResponse(**sanitize_user(current_user))
    updates["updated_at"] = datetime.now(timezone.utc)
    await db[Collections.USERS].update_one({"_id": current_user["_id"]}, {"$set": updates})
    refreshed = await db[Collections.USERS].find_one({"_id": current_user["_id"]})
    return UserResponse(**sanitize_user(refreshed))
