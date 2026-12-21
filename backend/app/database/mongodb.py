import logging
from typing import Optional, Union

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings
from app.database.memory_db import MemoryDatabase

logger = logging.getLogger(__name__)

DatabaseHandle = Union[AsyncIOMotorDatabase, MemoryDatabase]


class MongoManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[DatabaseHandle] = None
    mode: str = "disconnected"  # "mongodb" | "memory" | "disconnected"


mongo_manager = MongoManager()


async def connect_to_mongo() -> DatabaseHandle:
    """Connect to real MongoDB via Motor; fall back to in-memory DB in dev when USE_MOCK_DB allows."""
    mode_setting = (settings.USE_MOCK_DB or "auto").strip().lower()

    if mode_setting == "true":
        mongo_manager.client = None
        mongo_manager.db = MemoryDatabase(settings.MONGODB_DB_NAME)
        mongo_manager.mode = "memory"
        logger.warning("USE_MOCK_DB=true: using in-memory MongoDB-compatible dev store.")
        return mongo_manager.db

    if mongo_manager.db is not None:
        return mongo_manager.db

    try:
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=2500,
            tz_aware=True,
        )
        await client.admin.command("ping")
        mongo_manager.client = client
        mongo_manager.db = client[settings.MONGODB_DB_NAME]
        mongo_manager.mode = "mongodb"
        logger.info("Connected to MongoDB database: %s", settings.MONGODB_DB_NAME)
        return mongo_manager.db
    except Exception as exc:
        if mode_setting == "auto":
            logger.warning(
                "MongoDB unreachable at %s (%s). Falling back to in-memory dev store (USE_MOCK_DB=auto).",
                settings.MONGODB_URL,
                exc,
            )
            mongo_manager.client = None
            mongo_manager.db = MemoryDatabase(settings.MONGODB_DB_NAME)
            mongo_manager.mode = "memory"
            return mongo_manager.db
        raise


async def close_mongo_connection() -> None:
    """Close the MongoDB connection pool cleanly."""
    if mongo_manager.client is not None:
        mongo_manager.client.close()
    mongo_manager.client = None
    mongo_manager.db = None
    mongo_manager.mode = "disconnected"
    logger.info("Database connection closed.")


def get_database() -> DatabaseHandle:
    """Return active database handle for FastAPI dependency injection."""
    if mongo_manager.db is None:
        raise RuntimeError("Database connection is not initialized.")
    return mongo_manager.db
