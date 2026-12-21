from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.database.mongodb import get_database, mongo_manager
from app.services.analytics_service import get_analytics_overview
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/analytics", tags=["Learning Analytics"])


@router.get("/overview")
async def analytics_overview(
    days: int = Query(default=7, ge=7, le=30),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await get_analytics_overview(db=db, user=current_user, days=days)


@router.get("/status")
async def system_status(current_user: dict = Depends(get_current_user)):
    return {
        "app_name": settings.APP_NAME,
        "database": "mongodb" if mongo_manager.mode == "mongodb" else "mongodb-memory-dev",
        "db_mode": mongo_manager.mode,
        "openai_configured": settings.openai_configured,
        "chat_model": settings.OPENAI_CHAT_MODEL,
        "embedding_model": settings.OPENAI_EMBEDDING_MODEL,
    }
