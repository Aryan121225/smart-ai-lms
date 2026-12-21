from typing import List, Literal, Optional

from pydantic import BaseModel, Field

TutorMode = Literal["tutor", "summarize", "eli5", "exam_prep"]


class SourceCitation(BaseModel):
    document_id: Optional[str] = None
    filename: str
    page_number: int = 1
    snippet: str
    score: float = 0.0


class DocumentSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)
    course_id: Optional[str] = None
    top_k: int = Field(default=4, ge=1, le=12)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None
    course_id: Optional[str] = None
    mode: TutorMode = "tutor"
    use_rag: bool = True


class ChatSessionUpdate(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)


class QuizGenerateRequest(BaseModel):
    course_id: Optional[str] = None
    document_id: Optional[str] = None
    topic: Optional[str] = Field(default=None, max_length=200)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    num_questions: int = Field(default=5, ge=3, le=15)


class QuizAnswerItem(BaseModel):
    question_id: str
    selected_index: int = Field(..., ge=0, le=3)


class QuizSubmitRequest(BaseModel):
    answers: List[QuizAnswerItem] = Field(..., min_length=1)
    duration_seconds: int = Field(default=0, ge=0, le=7200)
