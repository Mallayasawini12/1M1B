from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=100)
    major: str = Field(default="Computer Science", max_length=120)
    year_of_study: str = Field(default="Undergraduate", max_length=60)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=100)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, min_length=5, max_length=255)
    major: Optional[str] = Field(default=None, max_length=120)
    year_of_study: Optional[str] = Field(default=None, max_length=60)


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    major: str
    year_of_study: str
    avatar_url: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ---------- Settings ----------
class SettingsUpdateRequest(BaseModel):
    llm_provider: Optional[str] = None  # local | openai | gemini
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=12)
    exam_name: Optional[str] = Field(default=None, max_length=150)
    exam_date: Optional[str] = Field(default=None, max_length=30)
    daily_goal_minutes: Optional[int] = Field(default=None, ge=10, le=600)


class SettingsResponse(BaseModel):
    llm_provider: str
    has_api_key: bool
    api_key_preview: str
    model_name: str
    top_k: int
    exam_name: str
    exam_date: str
    daily_goal_minutes: int
    env_openai_configured: bool
    env_gemini_configured: bool
    vector_store_engine: str
    database_engine: str


# ---------- Documents ----------
class DocumentChunkResponse(BaseModel):
    id: int
    chunk_index: int
    page_number: int
    heading: str
    content: str


class CreateTextDocumentRequest(BaseModel):
    title: str = Field(default="Pasted Notes", max_length=120)
    content: str = Field(..., min_length=10, max_length=500000)
    subject: str = Field(default="General Studies", max_length=120)


class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    page_count: int
    chunk_count: int
    word_count: int
    status: str
    error_message: str
    subject: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


class DocumentDetailResponse(DocumentResponse):
    pages: list[dict[str, Any]] = []


# ---------- Chat ----------
class CreateConversationRequest(BaseModel):
    title: Optional[str] = "New Conversation"
    document_ids: list[int] = []


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    document_ids: Optional[list[int]] = None


class CitationItem(BaseModel):
    document_id: int
    document_name: str
    page_number: int
    heading: str = ""
    snippet: str
    score: float


class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    citations: list[CitationItem] = []
    created_at: datetime


class ConversationResponse(BaseModel):
    id: int
    title: str
    document_ids: list[int] = []
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(ConversationResponse):
    messages: list[ChatMessageResponse] = []


# ---------- Summaries ----------
class GenerateSummaryRequest(BaseModel):
    document_ids: list[int] = Field(..., min_length=1)
    mode: str = Field(default="short")  # short | detailed


class SummarySection(BaseModel):
    heading: str
    bullets: list[str]
    page_reference: str = ""


class SummaryResponse(BaseModel):
    id: int
    title: str
    document_ids: list[int]
    document_names: str
    mode: str
    overview: str
    key_takeaways: list[str]
    sections: list[SummarySection]
    markdown_text: str
    created_at: datetime


# ---------- Questions ----------
class GenerateQuestionsRequest(BaseModel):
    document_id: int
    count_2_mark: int = Field(default=4, ge=0, le=12)
    count_5_mark: int = Field(default=3, ge=0, le=10)
    count_10_mark: int = Field(default=2, ge=0, le=8)
    difficulty: str = Field(default="mixed")  # easy | medium | hard | mixed


class ExamQuestionItem(BaseModel):
    id: str
    marks: int
    question: str
    topic: str
    difficulty: str
    page_reference: str
    answer_outline: str


class QuestionBankResponse(BaseModel):
    id: int
    document_id: Optional[int]
    document_name: str
    title: str
    questions: list[ExamQuestionItem]
    total_questions: int
    created_at: datetime


# ---------- Quiz ----------
class GenerateQuizRequest(BaseModel):
    document_id: int
    num_questions: int = Field(default=6, ge=3, le=15)
    difficulty: str = Field(default="medium")  # easy | medium | hard


class SubmitQuizRequest(BaseModel):
    answers: dict[str, int]  # question_id -> selected option index (0-3)


class QuizQuestionPublic(BaseModel):
    id: str
    question: str
    options: list[str]
    topic: str
    difficulty: str
    page_reference: str
    # Revealed after submission
    correct_index: Optional[int] = None
    explanation: Optional[str] = None
    selected_index: Optional[int] = None
    is_correct: Optional[bool] = None


class QuizResponse(BaseModel):
    id: int
    document_id: Optional[int]
    document_name: str
    title: str
    difficulty: str
    total_questions: int
    score: Optional[int]
    percentage: Optional[float]
    completed_at: Optional[datetime]
    created_at: datetime
    questions: list[QuizQuestionPublic] = []


# ---------- Study Tasks / Exam Prep ----------
class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    subject: str = Field(default="General", max_length=120)
    due_date: str = Field(default="", max_length=30)
    priority: str = Field(default="medium")


class UpdateTaskRequest(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    due_date: Optional[str] = None
    priority: Optional[str] = None
    completed: Optional[bool] = None


class StudyTaskResponse(BaseModel):
    id: int
    title: str
    subject: str
    due_date: str
    priority: str
    completed: bool
    created_at: datetime

    class Config:
        from_attributes = True
