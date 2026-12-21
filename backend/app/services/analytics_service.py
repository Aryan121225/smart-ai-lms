from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.collections import Collections
from app.models.serializers import serialize_doc


async def get_analytics_overview(
    db: AsyncIOMotorDatabase,
    user: dict,
    days: int = 7,
) -> dict:
    user_id: ObjectId = user["_id"]
    days = 30 if days >= 30 else 7
    now = datetime.now(timezone.utc)
    window_start = (now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)

    # Enrollments & Courses
    enrollments = await db[Collections.ENROLLMENTS].find({"user_id": user_id}).to_list(length=100)
    course_ids = [en["course_id"] for en in enrollments]
    courses_list = (
        await db[Collections.COURSES].find({"_id": {"$in": course_ids}}).to_list(length=100)
        if course_ids
        else []
    )
    course_map = {str(c["_id"]): c for c in courses_list}

    course_progress: List[dict] = []
    for en in enrollments:
        cid = str(en["course_id"])
        course = course_map.get(cid)
        if not course:
            continue
        total_lessons = sum(len(m.get("lessons", [])) for m in course.get("modules", []))
        course_progress.append(
            {
                "course_id": cid,
                "title": course.get("title", "Course"),
                "category": course.get("category", "General"),
                "difficulty": course.get("difficulty", "beginner"),
                "progress_percent": round(float(en.get("progress_percent", 0.0)), 1),
                "completed_lessons": len(en.get("completed_lesson_ids", [])),
                "total_lessons": total_lessons,
                "study_minutes": int(en.get("study_minutes", 0)),
                "thumbnail_gradient": course.get("thumbnail_gradient", "from-indigo-500 to-violet-600"),
            }
        )
    course_progress.sort(key=lambda x: x["progress_percent"], reverse=True)

    avg_progress = (
        round(sum(c["progress_percent"] for c in course_progress) / len(course_progress), 1)
        if course_progress
        else 0.0
    )

    # Learning events for time-series chart
    events = (
        await db[Collections.LEARNING_EVENTS]
        .find({"user_id": user_id, "created_at": {"$gte": window_start}})
        .sort("created_at", 1)
        .to_list(length=1000)
    )
    daily_map: Dict[str, dict] = {}
    for i in range(days):
        day = (window_start + timedelta(days=i)).date()
        label = day.strftime("%b %d") if days == 30 else day.strftime("%a")
        daily_map[day.isoformat()] = {"date": day.isoformat(), "label": label, "minutes": 0, "xp": 0, "events": 0}

    for ev in events:
        ts = ev.get("created_at")
        if not ts:
            continue
        key = ts.date().isoformat()
        if key in daily_map:
            daily_map[key]["minutes"] += int(ev.get("minutes_spent", 0))
            daily_map[key]["xp"] += int(ev.get("xp_earned", 0))
            daily_map[key]["events"] += 1

    activity_series = list(daily_map.values())
    total_study_minutes_window = sum(item["minutes"] for item in activity_series)

    # Total study minutes across all time
    total_minutes_pipeline = [
        {"$match": {"user_id": user_id}},
        {"$group": {"_id": None, "total": {"$sum": "$minutes_spent"}}},
    ]
    total_min_res = await db[Collections.LEARNING_EVENTS].aggregate(total_minutes_pipeline).to_list(length=1)
    total_study_minutes = int(total_min_res[0]["total"]) if total_min_res else 0

    # Quiz attempts & topic mastery
    attempts = (
        await db[Collections.QUIZ_ATTEMPTS]
        .find({"user_id": user_id})
        .sort("submitted_at", -1)
        .to_list(length=200)
    )
    quizzes_completed = len(attempts)
    avg_quiz_score = (
        round(sum(float(a.get("score_percent", 0.0)) for a in attempts) / quizzes_completed, 1)
        if quizzes_completed
        else 0.0
    )

    topic_stats: Dict[str, dict] = defaultdict(lambda: {"correct": 0, "total": 0})
    for att in attempts:
        for ans in att.get("answers", []):
            tag = ans.get("topic_tag") or att.get("topic") or "General"
            topic_stats[tag]["total"] += 1
            if ans.get("is_correct"):
                topic_stats[tag]["correct"] += 1

    topic_mastery = [
        {
            "topic": topic,
            "correct": stats["correct"],
            "total": stats["total"],
            "mastery_percent": round((stats["correct"] / stats["total"]) * 100.0, 1) if stats["total"] else 0.0,
        }
        for topic, stats in topic_stats.items()
    ]
    topic_mastery.sort(key=lambda x: x["mastery_percent"])

    quiz_trend = [
        {
            "title": a.get("quiz_title", "Quiz")[:20],
            "score_percent": float(a.get("score_percent", 0.0)),
            "submitted_at": a["submitted_at"].strftime("%b %d") if a.get("submitted_at") else "",
        }
        for a in reversed(attempts[:10])
    ]

    recent_quizzes = [serialize_doc(a) for a in attempts[:5]]
    documents_count = await db[Collections.DOCUMENTS].count_documents({})
    chat_sessions_count = await db[Collections.CHAT_SESSIONS].count_documents({"user_id": user_id})

    recommendations = _build_recommendations(course_progress, topic_mastery, quizzes_completed, documents_count)

    return {
        "kpis": {
            "enrolled_courses": len(course_progress),
            "avg_progress_percent": avg_progress,
            "quizzes_completed": quizzes_completed,
            "avg_quiz_score_percent": avg_quiz_score,
            "total_study_minutes": total_study_minutes,
            "window_study_minutes": total_study_minutes_window,
            "streak_days": int(user.get("streak_days", 0)),
            "xp": int(user.get("xp", 0)),
            "level": int(user.get("level", 1)),
            "documents_indexed": documents_count,
            "ai_sessions": chat_sessions_count,
        },
        "activity_series": activity_series,
        "quiz_trend": quiz_trend,
        "topic_mastery": topic_mastery,
        "course_progress": course_progress,
        "recent_quizzes": recent_quizzes,
        "recommendations": recommendations,
    }


def _build_recommendations(
    course_progress: List[dict],
    topic_mastery: List[dict],
    quizzes_completed: int,
    documents_count: int,
) -> List[dict]:
    recs: List[dict] = []

    weak_topics = [t for t in topic_mastery if t["mastery_percent"] < 75]
    if weak_topics:
        weakest = weak_topics[0]
        recs.append(
            {
                "type": "quiz_focus",
                "title": f"Strengthen '{weakest['topic']}'",
                "reason": f"Your current mastery is {weakest['mastery_percent']}% ({weakest['correct']}/{weakest['total']} correct).",
                "action_label": "Ask AI Tutor",
                "action_path": "/ai-tutor",
                "priority": "high",
            }
        )

    incomplete = [c for c in course_progress if c["progress_percent"] < 100]
    if incomplete:
        top_course = incomplete[0]
        recs.append(
            {
                "type": "continue_course",
                "title": f"Continue {top_course['title']}",
                "reason": f"You are at {top_course['progress_percent']}% completion ({top_course['completed_lessons']}/{top_course['total_lessons']} lessons).",
                "action_label": "Resume Course",
                "action_path": "/courses",
                "priority": "medium",
            }
        )

    if quizzes_completed < 3:
        recs.append(
            {
                "type": "practice",
                "title": "Take an Adaptive AI Quiz",
                "reason": "Completing more short quizzes improves active recall and populates your mastery radar.",
                "action_label": "Generate Quiz",
                "action_path": "/ai-quiz",
                "priority": "medium",
            }
        )

    if documents_count == 0:
        recs.append(
            {
                "type": "rag_upload",
                "title": "Upload Course PDFs for RAG",
                "reason": "Index lecture notes or textbooks inside Courses to get page-cited AI Tutor answers.",
                "action_label": "Open Courses",
                "action_path": "/courses",
                "priority": "low",
            }
        )

    return recs[:4]
