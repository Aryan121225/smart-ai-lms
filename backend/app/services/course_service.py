from datetime import datetime, timezone
from typing import List, Optional

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.collections import Collections
from app.models.serializers import parse_object_id, serialize_doc
from app.schemas.course import CourseCreate, CourseUpdate
from app.services.auth_service import record_user_activity


def _count_total_lessons(course_doc: dict) -> int:
    total = 0
    for mod in course_doc.get("modules", []):
        total += len(mod.get("lessons", []))
    return total


async def list_courses(
    db: AsyncIOMotorDatabase,
    user_id: ObjectId,
    search: Optional[str] = None,
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    enrolled_only: bool = False,
) -> List[dict]:
    query: dict = {"is_published": True}
    if category and category.lower() != "all":
        query["category"] = category
    if difficulty and difficulty.lower() != "all":
        query["difficulty"] = difficulty
    if search:
        pattern = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [
            {"title": pattern},
            {"description": pattern},
            {"tags": pattern},
            {"category": pattern},
        ]

    enrollments = await db[Collections.ENROLLMENTS].find({"user_id": user_id}).to_list(length=200)
    enrollment_map = {str(en["course_id"]): en for en in enrollments}

    doc_counts_pipeline = [
        {"$group": {"_id": "$course_id", "count": {"$sum": 1}}},
    ]
    doc_counts_raw = await db[Collections.DOCUMENTS].aggregate(doc_counts_pipeline).to_list(length=500)
    doc_count_map = {str(row["_id"]): row["count"] for row in doc_counts_raw if row.get("_id")}

    courses = await db[Collections.COURSES].find(query).sort("created_at", -1).to_list(length=200)
    results: List[dict] = []
    for course in courses:
        cid = str(course["_id"])
        en = enrollment_map.get(cid)
        if enrolled_only and not en:
            continue
        item = serialize_doc(course)
        item["total_lessons"] = _count_total_lessons(course)
        item["document_count"] = doc_count_map.get(cid, 0)
        item["is_enrolled"] = en is not None
        item["progress_percent"] = float(en.get("progress_percent", 0.0)) if en else 0.0
        item["completed_lesson_ids"] = en.get("completed_lesson_ids", []) if en else []
        results.append(item)
    return results


async def get_course_detail(
    db: AsyncIOMotorDatabase,
    course_id: str,
    user_id: ObjectId,
) -> dict:
    oid = parse_object_id(course_id, "course_id")
    course = await db[Collections.COURSES].find_one({"_id": oid})
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    en = await db[Collections.ENROLLMENTS].find_one({"user_id": user_id, "course_id": oid})
    docs = (
        await db[Collections.DOCUMENTS]
        .find({"course_id": oid})
        .sort("created_at", -1)
        .to_list(length=100)
    )

    item = serialize_doc(course)
    item["total_lessons"] = _count_total_lessons(course)
    item["document_count"] = len(docs)
    item["documents"] = [serialize_doc(d) for d in docs]
    item["is_enrolled"] = en is not None
    item["progress_percent"] = float(en.get("progress_percent", 0.0)) if en else 0.0
    item["completed_lesson_ids"] = en.get("completed_lesson_ids", []) if en else []
    item["study_minutes"] = int(en.get("study_minutes", 0)) if en else 0
    return item


async def create_course(
    db: AsyncIOMotorDatabase,
    payload: CourseCreate,
    instructor: dict,
) -> dict:
    now = datetime.now(timezone.utc)
    doc = {
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "category": payload.category.strip(),
        "difficulty": payload.difficulty,
        "instructor_id": instructor["_id"],
        "instructor_name": instructor.get("full_name", "Instructor"),
        "tags": [t.strip().lower() for t in payload.tags if t.strip()],
        "estimated_hours": payload.estimated_hours,
        "thumbnail_gradient": payload.thumbnail_gradient,
        "is_published": True,
        "enrollment_count": 0,
        "modules": [m.model_dump() for m in payload.modules],
        "created_at": now,
        "updated_at": now,
    }
    res = await db[Collections.COURSES].insert_one(doc)
    created = await db[Collections.COURSES].find_one({"_id": res.inserted_id})
    item = serialize_doc(created)
    item["total_lessons"] = _count_total_lessons(created)
    item["document_count"] = 0
    item["is_enrolled"] = False
    item["progress_percent"] = 0.0
    item["completed_lesson_ids"] = []
    return item


async def update_course(
    db: AsyncIOMotorDatabase,
    course_id: str,
    payload: CourseUpdate,
    user: dict,
) -> dict:
    oid = parse_object_id(course_id, "course_id")
    course = await db[Collections.COURSES].find_one({"_id": oid})
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")
    if user.get("role") != "admin" and course.get("instructor_id") != user["_id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to modify this course.")

    updates = payload.model_dump(exclude_unset=True)
    if "modules" in updates and updates["modules"] is not None:
        updates["modules"] = [m.model_dump() if hasattr(m, "model_dump") else m for m in updates["modules"]]
    updates["updated_at"] = datetime.now(timezone.utc)

    await db[Collections.COURSES].update_one({"_id": oid}, {"$set": updates})
    return await get_course_detail(db, course_id, user["_id"])


async def delete_course(db: AsyncIOMotorDatabase, course_id: str, user: dict) -> None:
    oid = parse_object_id(course_id, "course_id")
    course = await db[Collections.COURSES].find_one({"_id": oid})
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")
    if user.get("role") != "admin" and course.get("instructor_id") != user["_id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this course.")

    await db[Collections.COURSES].delete_one({"_id": oid})
    await db[Collections.ENROLLMENTS].delete_many({"course_id": oid})
    await db[Collections.DOCUMENT_CHUNKS].delete_many({"course_id": oid})
    await db[Collections.DOCUMENTS].delete_many({"course_id": oid})


async def enroll_in_course(db: AsyncIOMotorDatabase, course_id: str, user_id: ObjectId) -> dict:
    oid = parse_object_id(course_id, "course_id")
    course = await db[Collections.COURSES].find_one({"_id": oid})
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    existing = await db[Collections.ENROLLMENTS].find_one({"user_id": user_id, "course_id": oid})
    if existing:
        return serialize_doc(existing)

    now = datetime.now(timezone.utc)
    en_doc = {
        "user_id": user_id,
        "course_id": oid,
        "completed_lesson_ids": [],
        "progress_percent": 0.0,
        "study_minutes": 0,
        "enrolled_at": now,
        "last_accessed_at": now,
    }
    res = await db[Collections.ENROLLMENTS].insert_one(en_doc)
    await db[Collections.COURSES].update_one({"_id": oid}, {"$inc": {"enrollment_count": 1}})
    await record_user_activity(
        db=db,
        user_id=user_id,
        event_type="course_enrolled",
        minutes_spent=5,
        xp_earned=25,
        course_id=oid,
        metadata={"course_title": course.get("title")},
    )
    created = await db[Collections.ENROLLMENTS].find_one({"_id": res.inserted_id})
    return serialize_doc(created)


async def toggle_lesson_completion(
    db: AsyncIOMotorDatabase,
    course_id: str,
    user_id: ObjectId,
    lesson_id: str,
    completed: bool = True,
    minutes_spent: int = 15,
) -> dict:
    oid = parse_object_id(course_id, "course_id")
    course = await db[Collections.COURSES].find_one({"_id": oid})
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    enrollment = await db[Collections.ENROLLMENTS].find_one({"user_id": user_id, "course_id": oid})
    if not enrollment:
        await enroll_in_course(db, course_id, user_id)
        enrollment = await db[Collections.ENROLLMENTS].find_one({"user_id": user_id, "course_id": oid})

    completed_ids = list(enrollment.get("completed_lesson_ids", []))
    newly_completed = False
    if completed and lesson_id not in completed_ids:
        completed_ids.append(lesson_id)
        newly_completed = True
    elif not completed and lesson_id in completed_ids:
        completed_ids.remove(lesson_id)

    total_lessons = _count_total_lessons(course)
    progress = round((len(completed_ids) / total_lessons) * 100.0, 1) if total_lessons > 0 else 100.0
    now = datetime.now(timezone.utc)

    update_fields = {
        "completed_lesson_ids": completed_ids,
        "progress_percent": min(100.0, progress),
        "last_accessed_at": now,
    }
    update_ops: dict = {"$set": update_fields}
    if newly_completed:
        update_ops["$inc"] = {"study_minutes": minutes_spent}

    await db[Collections.ENROLLMENTS].update_one({"_id": enrollment["_id"]}, update_ops)

    if newly_completed:
        await record_user_activity(
            db=db,
            user_id=user_id,
            event_type="lesson_completed",
            minutes_spent=minutes_spent,
            xp_earned=40,
            course_id=oid,
            metadata={"lesson_id": lesson_id, "progress_percent": progress},
        )

    updated = await db[Collections.ENROLLMENTS].find_one({"_id": enrollment["_id"]})
    return serialize_doc(updated)
