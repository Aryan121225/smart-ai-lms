from datetime import datetime, timezone
from typing import Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.ai_engine.quiz_generator import generate_quiz_questions
from app.ai_engine.rag_pipeline import retrieve_relevant_chunks
from app.models.collections import Collections
from app.models.serializers import parse_object_id, serialize_doc
from app.schemas.ai import QuizGenerateRequest, QuizSubmitRequest
from app.services.auth_service import record_user_activity


async def create_ai_quiz(
    db: AsyncIOMotorDatabase,
    payload: QuizGenerateRequest,
    user_id: ObjectId,
) -> dict:
    course_oid: Optional[ObjectId] = None
    doc_oid: Optional[ObjectId] = None
    course_title: Optional[str] = None

    if payload.course_id:
        course_oid = parse_object_id(payload.course_id, "course_id")
        course = await db[Collections.COURSES].find_one({"_id": course_oid})
        if course:
            course_title = course.get("title")

    if payload.document_id:
        doc_oid = parse_object_id(payload.document_id, "document_id")

    topic = (payload.topic or "").strip()
    if not topic:
        if course_title:
            topic = course_title
        else:
            topic = "General AI & Computer Science"

    sources: List[Dict] = []
    source_mode = "topic"
    if doc_oid is not None or course_oid is not None:
        sources = await retrieve_relevant_chunks(
            db=db,
            query=topic,
            course_id=course_oid,
            document_id=doc_oid,
            top_k=6,
        )
        if sources:
            source_mode = "rag"

    generated = await generate_quiz_questions(
        topic=topic,
        difficulty=payload.difficulty,
        num_questions=payload.num_questions,
        sources=sources,
        course_title=course_title,
    )

    now = datetime.now(timezone.utc)
    quiz_doc = {
        "user_id": user_id,
        "course_id": course_oid,
        "document_id": doc_oid,
        "title": generated["title"],
        "topic": topic,
        "difficulty": payload.difficulty,
        "source_mode": source_mode,
        "used_openai": generated.get("used_openai", False),
        "questions": generated["questions"],
        "created_at": now,
    }
    res = await db[Collections.QUIZZES].insert_one(quiz_doc)
    created = await db[Collections.QUIZZES].find_one({"_id": res.inserted_id})
    return serialize_doc(created)


async def submit_quiz_attempt(
    db: AsyncIOMotorDatabase,
    quiz_id: str,
    payload: QuizSubmitRequest,
    user_id: ObjectId,
) -> dict:
    quiz_oid = parse_object_id(quiz_id, "quiz_id")
    quiz = await db[Collections.QUIZZES].find_one({"_id": quiz_oid})
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")

    answer_map = {item.question_id: item.selected_index for item in payload.answers}
    questions = quiz.get("questions", [])
    graded_answers: List[dict] = []
    review_items: List[dict] = []
    correct_count = 0

    for q in questions:
        qid = q["id"]
        selected = answer_map.get(qid, -1)
        correct_idx = int(q["correct_index"])
        is_correct = selected == correct_idx
        if is_correct:
            correct_count += 1
        graded_answers.append(
            {
                "question_id": qid,
                "selected_index": selected,
                "correct_index": correct_idx,
                "is_correct": is_correct,
                "topic_tag": q.get("topic_tag", quiz.get("topic", "General")),
            }
        )
        review_items.append(
            {
                **q,
                "selected_index": selected,
                "is_correct": is_correct,
            }
        )

    total = len(questions)
    score_percent = round((correct_count / total) * 100.0, 1) if total > 0 else 0.0
    xp_earned = 25 + (correct_count * 25) + (40 if score_percent >= 80 else 0)
    minutes_spent = max(5, round(payload.duration_seconds / 60)) if payload.duration_seconds else max(5, total * 2)

    now = datetime.now(timezone.utc)
    attempt_doc = {
        "quiz_id": quiz_oid,
        "user_id": user_id,
        "course_id": quiz.get("course_id"),
        "quiz_title": quiz.get("title", "Quiz"),
        "topic": quiz.get("topic", "General"),
        "difficulty": quiz.get("difficulty", "intermediate"),
        "answers": graded_answers,
        "score_count": correct_count,
        "total_questions": total,
        "score_percent": score_percent,
        "xp_earned": xp_earned,
        "duration_seconds": payload.duration_seconds,
        "submitted_at": now,
    }
    res = await db[Collections.QUIZ_ATTEMPTS].insert_one(attempt_doc)
    await record_user_activity(
        db=db,
        user_id=user_id,
        event_type="quiz_completed",
        minutes_spent=minutes_spent,
        xp_earned=xp_earned,
        course_id=quiz.get("course_id"),
        metadata={"quiz_title": quiz.get("title"), "score_percent": score_percent},
    )

    saved = serialize_doc(await db[Collections.QUIZ_ATTEMPTS].find_one({"_id": res.inserted_id}))
    saved["review"] = review_items
    return saved
