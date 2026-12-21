from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.schemas.course import CourseCreate, CourseUpdate, LessonCompleteRequest
from app.services import course_service
from app.services.auth_service import get_current_user, require_roles

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("")
async def get_courses(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    enrolled_only: bool = Query(default=False),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    items = await course_service.list_courses(
        db=db,
        user_id=current_user["_id"],
        search=search,
        category=category,
        difficulty=difficulty,
        enrolled_only=enrolled_only,
    )
    return {"courses": items}


@router.get("/{course_id}")
async def get_course(
    course_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await course_service.get_course_detail(db=db, course_id=course_id, user_id=current_user["_id"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate,
    current_user: dict = Depends(require_roles("instructor", "admin")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await course_service.create_course(db=db, payload=payload, instructor=current_user)


@router.patch("/{course_id}")
async def update_course(
    course_id: str,
    payload: CourseUpdate,
    current_user: dict = Depends(require_roles("instructor", "admin")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    return await course_service.update_course(db=db, course_id=course_id, payload=payload, user=current_user)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    course_id: str,
    current_user: dict = Depends(require_roles("instructor", "admin")),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    await course_service.delete_course(db=db, course_id=course_id, user=current_user)


@router.post("/{course_id}/enroll")
async def enroll_course(
    course_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    enrollment = await course_service.enroll_in_course(db=db, course_id=course_id, user_id=current_user["_id"])
    return {"enrollment": enrollment}


@router.post("/{course_id}/lessons/complete")
async def complete_lesson(
    course_id: str,
    payload: LessonCompleteRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    enrollment = await course_service.toggle_lesson_completion(
        db=db,
        course_id=course_id,
        user_id=current_user["_id"],
        lesson_id=payload.lesson_id,
        completed=payload.completed,
        minutes_spent=payload.minutes_spent,
    )
    return {"enrollment": enrollment}
