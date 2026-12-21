from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    major = Column(String(120), default="Computer Science")
    year_of_study = Column(String(60), default="Undergraduate")
    avatar_url = Column(String(255), default="")
    total_study_seconds = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="owner", cascade="all, delete-orphan")
    summaries = relationship("Summary", back_populates="owner", cascade="all, delete-orphan")
    question_banks = relationship("QuestionBank", back_populates="owner", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="owner", cascade="all, delete-orphan")
    study_tasks = relationship("StudyTask", back_populates="owner", cascade="all, delete-orphan")
    activities = relationship("ActivityLog", back_populates="owner", cascade="all, delete-orphan")
    user_settings = relationship("UserSettings", back_populates="owner", uselist=False, cascade="all, delete-orphan")
    placement_progress = relationship("PlacementProgress", back_populates="owner", cascade="all, delete-orphan")
    placement_attempts = relationship("PlacementAttempt", back_populates="owner", cascade="all, delete-orphan")
    study_time_logs = relationship("StudyTimeLog", back_populates="owner", cascade="all, delete-orphan")
    daily_study_logs = relationship("DailyStudyLog", back_populates="owner", cascade="all, delete-orphan")


class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    llm_provider = Column(String(40), default="local")  # local | openai | gemini
    api_key = Column(String(255), default="")
    model_name = Column(String(100), default="")
    top_k = Column(Integer, default=5)
    exam_name = Column(String(150), default="Midterm Examinations")
    exam_date = Column(String(30), default="")
    daily_goal_minutes = Column(Integer, default=90)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="user_settings")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf, docx, pptx, ppt
    file_size = Column(Integer, nullable=False, default=0)
    page_count = Column(Integer, nullable=False, default=0)
    chunk_count = Column(Integer, nullable=False, default=0)
    word_count = Column(Integer, nullable=False, default=0)
    status = Column(String(30), nullable=False, default="processing")  # processing, ready, error
    error_message = Column(Text, default="")
    subject = Column(String(120), default="General Studies")
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=False, default=1)
    heading = Column(String(255), default="")
    content = Column(Text, nullable=False)

    document = relationship("Document", back_populates="chunks")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False, default="New Conversation")
    document_ids_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="conversations")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    citations_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_ids_json = Column(Text, default="[]")
    document_names = Column(Text, default="")
    title = Column(String(255), nullable=False)
    mode = Column(String(20), nullable=False, default="short")  # short | detailed
    content_json = Column(Text, nullable=False)
    markdown_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="summaries")


class QuestionBank(Base):
    __tablename__ = "question_banks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    document_name = Column(String(255), default="")
    title = Column(String(255), nullable=False)
    questions_json = Column(Text, nullable=False)
    total_questions = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="question_banks")


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    document_name = Column(String(255), default="")
    title = Column(String(255), nullable=False)
    difficulty = Column(String(20), default="medium")
    questions_json = Column(Text, nullable=False)
    total_questions = Column(Integer, default=0)
    score = Column(Integer, nullable=True)
    percentage = Column(Float, nullable=True)
    submitted_answers_json = Column(Text, default="[]")
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="quizzes")


class StudyTask(Base):
    __tablename__ = "study_tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    subject = Column(String(120), default="General")
    due_date = Column(String(30), default="")
    priority = Column(String(20), default="medium")  # high | medium | low
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="study_tasks")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(40), nullable=False)  # upload | chat | summary | questions | quiz | task
    title = Column(String(255), nullable=False)
    detail = Column(String(255), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="activities")


class PlacementProgress(Base):
    __tablename__ = "placement_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = Column(String(30), nullable=False)  # tech | hr | checklist
    item_key = Column(String(120), nullable=False, index=True)
    title = Column(String(255), default="")
    category = Column(String(60), default="General")
    completed = Column(Boolean, default=False)
    draft_answer = Column(Text, default="")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="placement_progress")


class PlacementAttempt(Base):
    __tablename__ = "placement_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(40), default="All")
    total_questions = Column(Integer, default=0)
    score = Column(Integer, default=0)
    percentage = Column(Float, default=0.0)
    details_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="placement_attempts")


class StudyTimeLog(Base):
    __tablename__ = "study_time_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module = Column(String(40), nullable=False, index=True)  # quiz | summarizer | chat | questions | exam_prep | placement | documents | dashboard
    seconds = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="study_time_logs")


class DailyStudyLog(Base):
    __tablename__ = "daily_study_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    date_str = Column(String(12), nullable=False, index=True)  # YYYY-MM-DD (UTC)
    seconds = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="daily_study_logs")
