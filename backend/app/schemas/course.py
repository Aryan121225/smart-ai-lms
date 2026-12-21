from typing import List, Literal, Optional

from pydantic import BaseModel, Field

DifficultyLevel = Literal["beginner", "intermediate", "advanced"]


class LessonSchema(BaseModel):
    id: str = Field(..., min_length=1, max_length=60)
    title: str = Field(..., min_length=2, max_length=160)
    content: str = Field(default="", max_length=5000)
    duration_minutes: int = Field(default=15, ge=1, le=300)


class ModuleSchema(BaseModel):
    id: str = Field(..., min_length=1, max_length=60)
    title: str = Field(..., min_length=2, max_length=160)
    lessons: List[LessonSchema] = Field(default_factory=list)


class CourseCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=180)
    description: str = Field(..., min_length=10, max_length=2000)
    category: str = Field(..., min_length=2, max_length=80)
    difficulty: DifficultyLevel = "beginner"
    tags: List[str] = Field(default_factory=list)
    estimated_hours: int = Field(default=4, ge=1, le=200)
    thumbnail_gradient: str = "from-indigo-500 to-violet-600"
    modules: List[ModuleSchema] = Field(default_factory=list)


class CourseUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=180)
    description: Optional[str] = Field(default=None, min_length=10, max_length=2000)
    category: Optional[str] = Field(default=None, min_length=2, max_length=80)
    difficulty: Optional[DifficultyLevel] = None
    tags: Optional[List[str]] = None
    estimated_hours: Optional[int] = Field(default=None, ge=1, le=200)
    thumbnail_gradient: Optional[str] = None
    is_published: Optional[bool] = None
    modules: Optional[List[ModuleSchema]] = None


class LessonCompleteRequest(BaseModel):
    lesson_id: str
    completed: bool = True
    minutes_spent: int = Field(default=15, ge=1, le=240)
