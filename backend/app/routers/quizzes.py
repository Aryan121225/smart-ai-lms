from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.models.collections import Collections
from app.models.serializers import parse_object_id, serialize_doc
from app.schemas.ai import QuizGenerateRequest, QuizSubmitRequest
from app.services import quiz_service
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/quizzes", tags=["AI Quizzes"])


@router.get("")
async def list_quizzes(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    quizzes = (
        await db[Collections.QUIZZES]
        .find({"user_id": current_user["_id"]})
        .sort("created_at", -1)
        .to_list(length=50)
    )
    items = []
    for q in quizzes:
        data = serialize_doc(q)
        data["question_count"] = len(q.get("questions", []))
        items.append(data)
    return {"quizzes": items}


@router.get("/attempts")
async def list_attempts(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    attempts = (
        await db[Collections.QUIZ_ATTEMPTS]
        .find({"user_id": current_user["_id"]})
        .sort("submitted_at", -1)
        .to_list(length=100)
    )
    return {"attempts": [serialize_doc(a) for a in attempts]}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_quiz(
    payload: QuizGenerateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    quiz = await quiz_service.create_ai_quiz(db=db, payload=payload, user_id=current_user["_id"])
    return {"quiz": quiz}


@router.get("/{quiz_id}")
async def get_quiz(
    quiz_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    oid = parse_object_id(quiz_id, "quiz_id")
    quiz = await db[Collections.QUIZZES].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")
    return {"quiz": serialize_doc(quiz)}


@router.post("/{quiz_id}/submit")
async def submit_quiz(
    quiz_id: str,
    payload: QuizSubmitRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    attempt = await quiz_service.submit_quiz_attempt(
        db=db,
        quiz_id=quiz_id,
        payload=payload,
        user_id=current_user["_id"],
    )
    return {"attempt": attempt}
