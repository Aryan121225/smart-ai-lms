import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import close_mongo_connection, connect_to_mongo, mongo_manager
from app.database.seed import seed_sample_data
from app.routers import ai_tutor, analytics, auth, courses, documents, quizzes

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize MongoDB connection, indexes, and optional seed data on startup."""
    settings.resolved_upload_dir  # Ensure uploads directory exists
    try:
        db = await connect_to_mongo()
        await ensure_indexes(db)
        if settings.SEED_SAMPLE_DATA:
            await seed_sample_data(db)
    except Exception as exc:
        logger.error("Startup MongoDB initialization error: %s", exc)
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    description="Smart AI Learning Management System API powered by FastAPI, MongoDB, OpenAI, and PDF RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_PREFIX.rstrip("/")
app.include_router(auth.router, prefix=prefix)
app.include_router(courses.router, prefix=prefix)
app.include_router(documents.router, prefix=prefix)
app.include_router(ai_tutor.router, prefix=prefix)
app.include_router(quizzes.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)


@app.get(f"{prefix}/health", tags=["Health"])
async def health_check():
    db_connected = False
    db_mode = mongo_manager.mode
    if db_mode == "mongodb" and mongo_manager.client is not None:
        try:
            await mongo_manager.client.admin.command("ping")
            db_connected = True
        except Exception:
            db_connected = False
    elif db_mode == "memory" and mongo_manager.db is not None:
        db_connected = True
    return {
        "status": "ok" if db_connected else "degraded",
        "database": "mongodb" if db_mode == "mongodb" else "mongodb-memory-dev",
        "db_mode": db_mode,
        "db_connected": db_connected,
        "openai_configured": settings.openai_configured,
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "docs": "/docs",
        "health": f"{prefix}/health",
    }
