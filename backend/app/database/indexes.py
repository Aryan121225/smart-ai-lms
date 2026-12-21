import logging

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, TEXT

from app.models.collections import Collections

logger = logging.getLogger(__name__)


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create all MongoDB indexes idempotently."""
    await db[Collections.USERS].create_index([("email", ASCENDING)], unique=True)

    await db[Collections.COURSES].create_index([("category", ASCENDING)])
    await db[Collections.COURSES].create_index([("instructor_id", ASCENDING)])
    await db[Collections.COURSES].create_index(
        [("title", TEXT), ("description", TEXT), ("tags", TEXT)],
        name="course_text_search",
    )

    await db[Collections.ENROLLMENTS].create_index(
        [("user_id", ASCENDING), ("course_id", ASCENDING)],
        unique=True,
    )

    await db[Collections.DOCUMENTS].create_index([("course_id", ASCENDING)])
    await db[Collections.DOCUMENTS].create_index([("uploaded_by", ASCENDING)])

    await db[Collections.DOCUMENT_CHUNKS].create_index([("document_id", ASCENDING)])
    await db[Collections.DOCUMENT_CHUNKS].create_index([("course_id", ASCENDING)])

    await db[Collections.CHAT_SESSIONS].create_index(
        [("user_id", ASCENDING), ("updated_at", DESCENDING)]
    )

    await db[Collections.QUIZZES].create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)]
    )
    await db[Collections.QUIZZES].create_index([("course_id", ASCENDING)])

    await db[Collections.QUIZ_ATTEMPTS].create_index(
        [("user_id", ASCENDING), ("submitted_at", DESCENDING)]
    )

    await db[Collections.LEARNING_EVENTS].create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)]
    )

    logger.info("MongoDB indexes ensured.")
