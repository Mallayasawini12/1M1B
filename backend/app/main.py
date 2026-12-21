import json
import random
import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai_engine import (
    generate_chat_answer,
    generate_exam_questions,
    generate_mcq_quiz,
    generate_summary_content,
)
from app.config import AVATAR_DIR, UPLOAD_DIR, settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import (
    ActivityLog,
    ChatMessage,
    Conversation,
    DailyStudyLog,
    Document,
    DocumentChunk,
    PlacementAttempt,
    PlacementProgress,
    QuestionBank,
    Quiz,
    StudyTask,
    StudyTimeLog,
    Summary,
    User,
    UserSettings,
)
from app.parser import chunk_pages, parse_document
from app.aptitude_bank import APTITUDE_POOL
from app.placement_data import (
    DEFAULT_PLACEMENT_CHECKLIST,
    HR_QUESTIONS,
    ROLE_PROFILES,
    TECHNICAL_QUESTIONS,
    generate_resume_interview_questions,
)
from app.rag import rag_store
from app.sample_data import seed_demo_account, seed_sample_docs_for_user
from app.schemas import (
    AuthResponse,
    ConversationDetailResponse,
    ConversationResponse,
    CreateConversationRequest,
    CreateTaskRequest,
    CreateTextDocumentRequest,
    DocumentDetailResponse,
    DocumentResponse,
    GenerateQuestionsRequest,
    GenerateQuizRequest,
    GenerateSummaryRequest,
    LoginRequest,
    ProfileUpdateRequest,
    QuestionBankResponse,
    QuizResponse,
    RegisterRequest,
    SendMessageRequest,
    SettingsResponse,
    SettingsUpdateRequest,
    StudyTaskResponse,
    SubmitQuizRequest,
    SummaryResponse,
    UpdateTaskRequest,
    UserResponse,
)
from app.security import create_access_token, get_current_user, hash_password, verify_password

ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "ppt", "txt"}


def _log_activity(db: Session, user_id: int, action_type: str, title: str, detail: str = "") -> None:
    db.add(ActivityLog(user_id=user_id, action_type=action_type, title=title[:255], detail=detail[:255]))


def _get_or_create_settings(db: Session, user_id: int) -> UserSettings:
    us = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
    if not us:
        us = UserSettings(user_id=user_id, llm_provider="local", top_k=settings.RAG_TOP_K)
        db.add(us)
        db.commit()
        db.refresh(us)
    return us


def _sanitize_filename(name: str) -> str:
    base = Path(name).name
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base).strip()
    return cleaned or "document.pdf"


def _ensure_user_columns() -> None:
    """Safely add newly introduced columns on existing SQLite databases without losing data."""
    with engine.begin() as conn:
        if settings.DATABASE_URL.startswith("sqlite"):
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
            if "total_study_seconds" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN total_study_seconds INTEGER NOT NULL DEFAULT 0"))
            if "avatar_url" not in cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN avatar_url VARCHAR(255) DEFAULT ''"))
        else:
            conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS total_study_seconds INTEGER NOT NULL DEFAULT 0"))
            conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(255) DEFAULT ''"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_user_columns()
    db = SessionLocal()
    try:
        seed_demo_account(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=f"{settings.APP_NAME} API",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# HEALTH
# ============================================================
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "vector_store": "FAISS (IndexFlatIP + Hybrid Reranker)",
        "indexed_chunks": rag_store.index.ntotal if rag_store.index is not None else len(rag_store.metadata),
        "database": "SQLite (PostgreSQL/Supabase compatible)"
        if settings.DATABASE_URL.startswith("sqlite")
        else "PostgreSQL",
    }


# ============================================================
# AUTHENTICATION
# ============================================================
@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        major=payload.major.strip() or "Computer Science",
        year_of_study=payload.year_of_study.strip() or "Undergraduate",
    )
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id, llm_provider="local", top_k=settings.RAG_TOP_K))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@app.get("/api/auth/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@app.put("/api/auth/profile", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.email is not None:
        new_email = payload.email.strip().lower()
        if "@" not in new_email or "." not in new_email.split("@")[-1]:
            raise HTTPException(status_code=400, detail="Please enter a valid email address.")
        existing = db.query(User).filter(User.email == new_email, User.id != current_user.id).first()
        if existing:
            raise HTTPException(status_code=400, detail="An account with this email already exists.")
        current_user.email = new_email
    if payload.major is not None:
        current_user.major = payload.major.strip()
    if payload.year_of_study is not None:
        current_user.year_of_study = payload.year_of_study.strip()
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


ALLOWED_AVATAR_EXTS = {"png", "jpg", "jpeg", "webp", "gif"}


@app.post("/api/auth/avatar", response_model=UserResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing image filename.")
    ext = Path(file.filename).suffix.lower().lstrip(".")
    if ext not in ALLOWED_AVATAR_EXTS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Please upload PNG, JPG, JPEG, WEBP, or GIF.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="The selected image is empty.")
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Profile photo must be smaller than 5 MB.")

    # Remove previous avatar file if one exists
    old_url = current_user.avatar_url or ""
    if old_url.startswith("/api/auth/avatar/"):
        old_name = Path(old_url.rsplit("/", 1)[-1]).name
        old_path = AVATAR_DIR / old_name
        if old_path.exists():
            try:
                old_path.unlink()
            except Exception:
                pass

    stored_name = f"avatar_u{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    (AVATAR_DIR / stored_name).write_bytes(raw_bytes)
    current_user.avatar_url = f"/api/auth/avatar/{stored_name}"
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@app.delete("/api/auth/avatar", response_model=UserResponse)
def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    old_url = current_user.avatar_url or ""
    if old_url.startswith("/api/auth/avatar/"):
        old_name = Path(old_url.rsplit("/", 1)[-1]).name
        old_path = AVATAR_DIR / old_name
        if old_path.exists():
            try:
                old_path.unlink()
            except Exception:
                pass
    current_user.avatar_url = ""
    db.commit()
    db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@app.get("/api/auth/avatar/{filename}")
def get_avatar(filename: str):
    safe_name = Path(filename).name
    path = AVATAR_DIR / safe_name
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Profile photo not found.")
    return FileResponse(path=str(path))


# ============================================================
# DASHBOARD
# ============================================================
@app.get("/api/dashboard/stats")
def dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = current_user.id
    docs = db.query(Document).filter(Document.user_id == uid).order_by(Document.uploaded_at.desc()).all()
    convs = db.query(Conversation).filter(Conversation.user_id == uid).all()
    summaries = db.query(Summary).filter(Summary.user_id == uid).all()
    qbanks = db.query(QuestionBank).filter(QuestionBank.user_id == uid).all()
    quizzes = db.query(Quiz).filter(Quiz.user_id == uid).order_by(Quiz.created_at.desc()).all()
    activities = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == uid)
        .order_by(ActivityLog.created_at.desc())
        .limit(8)
        .all()
    )
    tasks = db.query(StudyTask).filter(StudyTask.user_id == uid).all()

    completed_quizzes = [q for q in quizzes if q.percentage is not None]
    avg_quiz = round(sum(q.percentage for q in completed_quizzes) / len(completed_quizzes), 1) if completed_quizzes else 0.0
    total_generated_questions = sum(b.total_questions for b in qbanks)
    total_pages = sum(d.page_count for d in docs)

    # Weekly study hours chart (last 7 days based on real tracked study time)
    today = datetime.now(timezone.utc).date()
    today_key = today.isoformat()
    day_keys = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    daily_rows = (
        db.query(DailyStudyLog)
        .filter(DailyStudyLog.user_id == uid, DailyStudyLog.date_str.in_(day_keys))
        .all()
    )
    day_seconds: dict[str, int] = {k: 0 for k in day_keys}
    for row in daily_rows:
        day_seconds[row.date_str] = int(row.seconds or 0)

    # Backfill today's bar with existing cumulative study time if no daily rows exist yet
    if not daily_rows and int(current_user.total_study_seconds or 0) > 0:
        day_seconds[today_key] = int(current_user.total_study_seconds or 0)

    weekly_activity = [
        {
            "day": datetime.fromisoformat(k).strftime("%a"),
            "seconds": day_seconds[k],
            "minutes": round(day_seconds[k] / 60, 1),
            "hours": round(day_seconds[k] / 3600, 2),
        }
        for k in day_keys
    ]

    us = _get_or_create_settings(db, uid)
    study_seconds = int(current_user.total_study_seconds or 0)

    module_rows = db.query(StudyTimeLog).filter(StudyTimeLog.user_id == uid).all()
    tracked_modules = {
        "quiz": 0,
        "summarizer": 0,
        "chat": 0,
        "questions": 0,
        "exam_prep": 0,
        "placement": 0,
        "documents": 0,
    }
    for row in module_rows:
        if row.module in tracked_modules:
            tracked_modules[row.module] = int(row.seconds or 0)

    return {
        "document_count": len(docs),
        "ready_document_count": sum(1 for d in docs if d.status == "ready"),
        "total_pages": total_pages,
        "conversation_count": len(convs),
        "study_time_seconds": study_seconds,
        "study_time_by_module": tracked_modules,
        "daily_goal_minutes": int(us.daily_goal_minutes or 90),
        "summary_count": len(summaries),
        "question_count": total_generated_questions,
        "quiz_count": len(completed_quizzes),
        "avg_quiz_score": avg_quiz,
        "pending_tasks": sum(1 for t in tasks if not t.completed),
        "completed_tasks": sum(1 for t in tasks if t.completed),
        "recent_documents": [
            {
                "id": d.id,
                "filename": d.filename,
                "file_type": d.file_type,
                "file_size": d.file_size,
                "page_count": d.page_count,
                "status": d.status,
                "error_message": d.error_message or "",
                "subject": d.subject,
                "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else "",
            }
            for d in docs[:5]
        ],
        "recent_activity": [
            {
                "id": a.id,
                "action_type": a.action_type,
                "title": a.title,
                "detail": a.detail,
                "created_at": a.created_at.isoformat() if a.created_at else "",
            }
            for a in activities
        ],
        "weekly_activity": weekly_activity,
    }


ALLOWED_STUDY_MODULES = {
    "quiz",
    "summarizer",
    "chat",
    "questions",
    "exam_prep",
    "placement",
    "documents",
    "dashboard",
}


@app.post("/api/dashboard/study-time")
def record_study_time(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        seconds = int(payload.get("seconds", 0))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid seconds value.")
    module = str(payload.get("module", "dashboard")).strip().lower()
    if module not in ALLOWED_STUDY_MODULES:
        module = "dashboard"

    # Clamp each heartbeat between 0 and 300 seconds to prevent runaway spikes
    seconds = max(0, min(seconds, 300))
    if seconds > 0:
        current_user.total_study_seconds = int(current_user.total_study_seconds or 0) + seconds
        log = (
            db.query(StudyTimeLog)
            .filter(StudyTimeLog.user_id == current_user.id, StudyTimeLog.module == module)
            .first()
        )
        if not log:
            log = StudyTimeLog(user_id=current_user.id, module=module, seconds=seconds)
            db.add(log)
        else:
            log.seconds = int(log.seconds or 0) + seconds

        today_key = datetime.now(timezone.utc).date().isoformat()
        dlog = (
            db.query(DailyStudyLog)
            .filter(DailyStudyLog.user_id == current_user.id, DailyStudyLog.date_str == today_key)
            .first()
        )
        if not dlog:
            # Preserve prior today's total if migrating from pre-DailyStudyLog tracking
            has_any_daily = (
                db.query(DailyStudyLog)
                .filter(DailyStudyLog.user_id == current_user.id)
                .first()
            )
            seed_secs = int(current_user.total_study_seconds or 0) if not has_any_daily else seconds
            dlog = DailyStudyLog(user_id=current_user.id, date_str=today_key, seconds=seed_secs)
            db.add(dlog)
        else:
            dlog.seconds = int(dlog.seconds or 0) + seconds

        db.commit()
        db.refresh(current_user)
    return {"total_study_seconds": int(current_user.total_study_seconds or 0), "module": module}


# ============================================================
# DOCUMENTS
# ============================================================
@app.get("/api/documents", response_model=list[DocumentResponse])
def list_documents(
    q: Optional[str] = Query(default=None),
    file_type: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Document).filter(Document.user_id == current_user.id)
    if file_type and file_type.lower() != "all":
        query = query.filter(Document.file_type == file_type.lower())
    docs = query.order_by(Document.uploaded_at.desc()).all()
    if q and q.strip():
        needle = q.strip().lower()
        docs = [d for d in docs if needle in d.filename.lower() or needle in (d.subject or "").lower()]
    return [DocumentResponse.model_validate(d) for d in docs]


@app.post("/api/documents/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    subject: str = Form(default="General Studies"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")
    clean_name = _sanitize_filename(file.filename)
    ext = clean_name.rsplit(".", 1)[-1].lower() if "." in clean_name else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '.{ext}'. Allowed formats: PDF, DOCX, PPTX, PPT, TXT.",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds the maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )

    stored_name = f"u{current_user.id}_{uuid.uuid4().hex[:10]}_{clean_name}"
    dest_path = UPLOAD_DIR / stored_name
    dest_path.write_bytes(raw_bytes)

    doc = Document(
        user_id=current_user.id,
        filename=clean_name,
        stored_filename=stored_name,
        file_type=ext,
        file_size=len(raw_bytes),
        status="processing",
        subject=subject.strip() or "General Studies",
    )
    db.add(doc)
    db.flush()

    if ext == "pdf":
        try:
            try:
                import pymupdf  # type: ignore
                with pymupdf.open(str(dest_path)) as _pdoc:
                    doc.page_count = len(_pdoc)
            except ImportError:
                from pypdf import PdfReader
                doc.page_count = len(PdfReader(str(dest_path)).pages)
        except Exception:
            pass

    try:
        user_settings = _get_or_create_settings(db, current_user.id)
        pages = parse_document(dest_path, ext, user_settings=user_settings)
        chunks = chunk_pages(
            pages,
            chunk_size=settings.RAG_CHUNK_SIZE,
            overlap=settings.RAG_CHUNK_OVERLAP,
        )
        word_count = sum(len(p.text.split()) for p in pages)

        doc.page_count = len(pages)
        doc.chunk_count = len(chunks)
        doc.word_count = word_count
        doc.status = "ready"

        chunk_dicts = []
        for c in chunks:
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=c.chunk_index,
                    page_number=c.page_number,
                    heading=c.heading,
                    content=c.content,
                )
            )
            chunk_dicts.append(
                {
                    "chunk_index": c.chunk_index,
                    "page_number": c.page_number,
                    "heading": c.heading,
                    "content": c.content,
                }
            )

        rag_store.add_document_chunks(current_user.id, doc.id, doc.filename, chunk_dicts)
        _log_activity(
            db,
            current_user.id,
            "upload",
            f"Uploaded {doc.filename}",
            f"{doc.page_count} pages • {doc.chunk_count} indexed chunks",
        )
        db.commit()
        db.refresh(doc)
        return DocumentResponse.model_validate(doc)
    except ValueError as exc:
        doc.status = "error"
        doc.error_message = str(exc)[:400]
        db.commit()
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        doc.status = "error"
        doc.error_message = str(exc)[:400]
        db.commit()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse and index '{clean_name}': {exc}",
        )


@app.post("/api/documents/text", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_text_document(
    payload: CreateTextDocumentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_text = payload.content.strip()
    if len(raw_text) < 10:
        raise HTTPException(status_code=400, detail="Please enter at least 10 characters of text.")

    base_title = _sanitize_filename(payload.title.strip() or "Pasted_Notes")
    clean_name = base_title if base_title.lower().endswith(".txt") else f"{base_title}.txt"
    raw_bytes = raw_text.encode("utf-8")

    stored_name = f"u{current_user.id}_{uuid.uuid4().hex[:10]}_{clean_name}"
    dest_path = UPLOAD_DIR / stored_name
    dest_path.write_bytes(raw_bytes)

    doc = Document(
        user_id=current_user.id,
        filename=clean_name,
        stored_filename=stored_name,
        file_type="txt",
        file_size=len(raw_bytes),
        status="processing",
        subject=payload.subject.strip() or "General Studies",
    )
    db.add(doc)
    db.flush()

    try:
        pages = parse_document(dest_path, "txt")
        chunks = chunk_pages(
            pages,
            chunk_size=settings.RAG_CHUNK_SIZE,
            overlap=settings.RAG_CHUNK_OVERLAP,
        )
        doc.page_count = len(pages)
        doc.chunk_count = len(chunks)
        doc.word_count = sum(len(p.text.split()) for p in pages)
        doc.status = "ready"

        chunk_dicts = []
        for c in chunks:
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=c.chunk_index,
                    page_number=c.page_number,
                    heading=c.heading,
                    content=c.content,
                )
            )
            chunk_dicts.append(
                {
                    "chunk_index": c.chunk_index,
                    "page_number": c.page_number,
                    "heading": c.heading,
                    "content": c.content,
                }
            )

        rag_store.add_document_chunks(current_user.id, doc.id, doc.filename, chunk_dicts)
        _log_activity(
            db,
            current_user.id,
            "upload",
            f"Saved text {doc.filename}",
            f"{doc.page_count} pages • {doc.chunk_count} indexed chunks",
        )
        db.commit()
        db.refresh(doc)
        return DocumentResponse.model_validate(doc)
    except Exception as exc:
        doc.status = "error"
        doc.error_message = str(exc)[:400]
        db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to index text '{clean_name}': {exc}")


@app.post("/api/documents/load-samples", response_model=list[DocumentResponse])
def load_samples(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    seed_sample_docs_for_user(db, current_user.id)
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )
    return [DocumentResponse.model_validate(d) for d in docs]


@app.get("/api/documents/{doc_id}", response_model=DocumentDetailResponse)
def get_document_detail(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
        .all()
    )
    pages_map: dict[int, dict] = {}
    for c in chunks:
        if c.page_number not in pages_map:
            pages_map[c.page_number] = {
                "page_number": c.page_number,
                "heading": c.heading or f"Page {c.page_number}",
                "content": c.content,
            }
        else:
            pages_map[c.page_number]["content"] += "\n\n" + c.content

    resp = DocumentDetailResponse.model_validate(doc)
    resp.pages = [pages_map[k] for k in sorted(pages_map.keys())]
    return resp


@app.get("/api/documents/{doc_id}/file")
def download_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = UPLOAD_DIR / doc.stored_filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk.")
    return FileResponse(path=str(file_path), filename=doc.filename)


@app.delete("/api/documents/{doc_id}")
def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    fname = doc.filename
    file_path = UPLOAD_DIR / doc.stored_filename
    rag_store.remove_document(doc.id)
    db.delete(doc)
    _log_activity(db, current_user.id, "upload", f"Deleted {fname}", "Removed from vector store")
    db.commit()
    if file_path.exists():
        try:
            file_path.unlink()
        except Exception:
            pass
    return {"deleted": True, "id": doc_id}


# ============================================================
# AI CHAT ASSISTANT (RAG)
# ============================================================
@app.get("/api/chats", response_model=list[ConversationResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    out = []
    for c in convs:
        out.append(
            ConversationResponse(
                id=c.id,
                title=c.title,
                document_ids=json.loads(c.document_ids_json or "[]"),
                message_count=len(c.messages),
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
        )
    return out


@app.post("/api/chats", response_model=ConversationDetailResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: CreateConversationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = Conversation(
        user_id=current_user.id,
        title=(payload.title or "New Conversation").strip()[:200],
        document_ids_json=json.dumps(payload.document_ids),
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        document_ids=payload.document_ids,
        message_count=0,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[],
    )


@app.get("/api/chats/{conv_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conv_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        document_ids=json.loads(conv.document_ids_json or "[]"),
        message_count=len(conv.messages),
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "citations": json.loads(m.citations_json or "[]"),
                "created_at": m.created_at,
            }
            for m in conv.messages
        ],
    )


@app.delete("/api/chats/{conv_id}")
def delete_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conv_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"deleted": True, "id": conv_id}


@app.post("/api/chats/{conv_id}/messages")
def send_chat_message(
    conv_id: int,
    payload: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conv_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    user_settings = _get_or_create_settings(db, current_user.id)
    doc_ids = payload.document_ids if payload.document_ids is not None else json.loads(conv.document_ids_json or "[]")
    if payload.document_ids is not None:
        conv.document_ids_json = json.dumps(doc_ids)

    question = payload.content.strip()
    if conv.title == "New Conversation" and len(conv.messages) == 0:
        conv.title = question[:56] + ("..." if len(question) > 56 else "")

    user_msg = ChatMessage(conversation_id=conv.id, role="user", content=question)
    db.add(user_msg)
    db.flush()

    top_k = user_settings.top_k or settings.RAG_TOP_K
    filter_ids = doc_ids if len(doc_ids) > 0 else None

    # Fetch scoped document metadata & chunks for intent-aware routing (overview, Q.N, page N)
    docs_q = db.query(Document).filter(Document.user_id == current_user.id, Document.status == "ready")
    if filter_ids is not None:
        docs_q = docs_q.filter(Document.id.in_(filter_ids))
    scoped_docs = docs_q.all()

    # Deduplicate identical filenames in scope (e.g., if user uploaded the same PDF twice)
    seen_doc_names: set[str] = set()
    unique_scoped_docs = []
    for d in scoped_docs:
        key = (d.filename.lower(), d.file_size)
        if key not in seen_doc_names:
            seen_doc_names.add(key)
            unique_scoped_docs.append(d)

    doc_meta_list = [
        {
            "id": d.id,
            "filename": d.filename,
            "file_type": d.file_type,
            "page_count": d.page_count,
            "word_count": d.word_count,
            "subject": d.subject,
        }
        for d in unique_scoped_docs
    ]
    all_scoped_chunks = []
    for d in unique_scoped_docs:
        rows = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == d.id)
            .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
            .all()
        )
        for r in rows:
            all_scoped_chunks.append(
                {
                    "document_id": d.id,
                    "document_name": d.filename,
                    "page_number": r.page_number,
                    "heading": r.heading,
                    "content": r.content,
                }
            )

    recent_history = [
        {"role": m.role, "content": m.content}
        for m in conv.messages[-7:-1]
    ]

    retrieved = rag_store.search(
        user_id=current_user.id,
        query=question,
        top_k=top_k,
        document_ids=[d.id for d in unique_scoped_docs] if filter_ids is not None else None,
    )

    answer_text, citations = generate_chat_answer(
        query=question,
        retrieved_chunks=retrieved,
        user_settings=user_settings,
        scoped_docs=doc_meta_list,
        all_scoped_chunks=all_scoped_chunks,
        history=recent_history,
    )

    asst_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=answer_text,
        citations_json=json.dumps(citations),
    )
    db.add(asst_msg)
    conv.updated_at = datetime.now(timezone.utc)

    _log_activity(
        db,
        current_user.id,
        "chat",
        f"Asked: {question[:60]}",
        f"{len(citations)} cited passage(s)",
    )
    db.commit()
    db.refresh(user_msg)
    db.refresh(asst_msg)

    return {
        "conversation_title": conv.title,
        "user_message": {
            "id": user_msg.id,
            "role": user_msg.role,
            "content": user_msg.content,
            "citations": [],
            "created_at": user_msg.created_at,
        },
        "assistant_message": {
            "id": asst_msg.id,
            "role": asst_msg.role,
            "content": asst_msg.content,
            "citations": citations,
            "created_at": asst_msg.created_at,
        },
    }


# ============================================================
# SUMMARIZER
# ============================================================
def _format_summary(s: Summary) -> SummaryResponse:
    content = json.loads(s.content_json)
    return SummaryResponse(
        id=s.id,
        title=s.title,
        document_ids=json.loads(s.document_ids_json or "[]"),
        document_names=s.document_names,
        mode=s.mode,
        overview=content.get("overview", ""),
        key_takeaways=content.get("key_takeaways", []),
        sections=content.get("sections", []),
        markdown_text=s.markdown_text,
        created_at=s.created_at,
    )


@app.get("/api/summaries", response_model=list[SummaryResponse])
def list_summaries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Summary)
        .filter(Summary.user_id == current_user.id)
        .order_by(Summary.created_at.desc())
        .all()
    )
    return [_format_summary(r) for r in rows]


@app.post("/api/summaries/generate", response_model=SummaryResponse, status_code=status.HTTP_201_CREATED)
def create_summary(
    payload: GenerateSummaryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mode = payload.mode.lower()
    if mode not in ("short", "detailed"):
        mode = "short"

    docs = (
        db.query(Document)
        .filter(Document.id.in_(payload.document_ids), Document.user_id == current_user.id)
        .all()
    )
    if not docs:
        raise HTTPException(status_code=404, detail="No valid documents found.")

    chunks_data = []
    for d in docs:
        c_rows = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == d.id)
            .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
            .all()
        )
        for c in c_rows:
            chunks_data.append(
                {
                    "document_name": d.filename,
                    "page_number": c.page_number,
                    "heading": c.heading,
                    "content": c.content,
                }
            )
    if not chunks_data:
        raise HTTPException(status_code=400, detail="Selected documents have no indexed text.")

    doc_names = ", ".join(d.filename for d in docs)
    user_settings = _get_or_create_settings(db, current_user.id)
    result = generate_summary_content(doc_names, chunks_data, mode=mode, user_settings=user_settings)

    summary = Summary(
        user_id=current_user.id,
        document_ids_json=json.dumps([d.id for d in docs]),
        document_names=doc_names,
        title=f"{docs[0].filename}" + (f" + {len(docs)-1} more" if len(docs) > 1 else ""),
        mode=mode,
        content_json=json.dumps(
            {
                "overview": result.get("overview", ""),
                "key_takeaways": result.get("key_takeaways", []),
                "sections": result.get("sections", []),
            }
        ),
        markdown_text=result.get("markdown_text", ""),
    )
    db.add(summary)
    _log_activity(
        db,
        current_user.id,
        "summary",
        f"Generated {mode} summary",
        doc_names[:200],
    )
    db.commit()
    db.refresh(summary)
    return _format_summary(summary)


@app.delete("/api/summaries/{summary_id}")
def delete_summary(
    summary_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.query(Summary).filter(Summary.id == summary_id, Summary.user_id == current_user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Summary not found.")
    db.delete(row)
    db.commit()
    return {"deleted": True}


# ============================================================
# QUESTION GENERATOR
# ============================================================
def _format_qbank(b: QuestionBank) -> QuestionBankResponse:
    return QuestionBankResponse(
        id=b.id,
        document_id=b.document_id,
        document_name=b.document_name,
        title=b.title,
        questions=json.loads(b.questions_json or "[]"),
        total_questions=b.total_questions,
        created_at=b.created_at,
    )


@app.get("/api/questions", response_model=list[QuestionBankResponse])
def list_question_banks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(QuestionBank)
        .filter(QuestionBank.user_id == current_user.id)
        .order_by(QuestionBank.created_at.desc())
        .all()
    )
    return [_format_qbank(r) for r in rows]


@app.post("/api/questions/generate", response_model=QuestionBankResponse, status_code=status.HTTP_201_CREATED)
def create_question_bank(
    payload: GenerateQuestionsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == payload.document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.status != "ready":
        raise HTTPException(status_code=400, detail=doc.error_message or "This document has no readable indexed text.")

    c_rows = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
        .all()
    )
    chunks_data = [
        {"page_number": c.page_number, "heading": c.heading, "content": c.content}
        for c in c_rows
    ]
    if not chunks_data:
        raise HTTPException(status_code=400, detail="Document has no indexed text.")

    user_settings = _get_or_create_settings(db, current_user.id)
    questions = generate_exam_questions(
        doc_name=doc.filename,
        chunks=chunks_data,
        count_2_mark=payload.count_2_mark,
        count_5_mark=payload.count_5_mark,
        count_10_mark=payload.count_10_mark,
        difficulty=payload.difficulty,
        user_settings=user_settings,
    )

    bank = QuestionBank(
        user_id=current_user.id,
        document_id=doc.id,
        document_name=doc.filename,
        title=f"{doc.filename} — Important Questions",
        questions_json=json.dumps(questions),
        total_questions=len(questions),
    )
    db.add(bank)
    _log_activity(
        db,
        current_user.id,
        "questions",
        f"Generated {len(questions)} exam questions",
        doc.filename,
    )
    db.commit()
    db.refresh(bank)
    return _format_qbank(bank)


@app.delete("/api/questions/{bank_id}")
def delete_question_bank(
    bank_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.query(QuestionBank).filter(QuestionBank.id == bank_id, QuestionBank.user_id == current_user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Question bank not found.")
    db.delete(row)
    db.commit()
    return {"deleted": True}


# ============================================================
# QUIZ GENERATOR (MCQs)
# ============================================================
def _format_quiz(q: Quiz) -> QuizResponse:
    raw_qs = json.loads(q.questions_json or "[]")
    submitted = json.loads(q.submitted_answers_json or "{}")
    if isinstance(submitted, list):
        submitted = {}
    is_done = q.completed_at is not None

    formatted_qs = []
    for item in raw_qs:
        sel = submitted.get(item["id"])
        correct_idx = item.get("correct_index", 0)
        formatted_qs.append(
            {
                "id": item["id"],
                "question": item["question"],
                "options": item["options"],
                "topic": item.get("topic", "General"),
                "difficulty": item.get("difficulty", q.difficulty),
                "page_reference": item.get("page_reference", ""),
                "correct_index": correct_idx if is_done else None,
                "explanation": item.get("explanation", "") if is_done else None,
                "selected_index": sel if is_done else None,
                "is_correct": (sel == correct_idx) if is_done and sel is not None else (False if is_done else None),
            }
        )

    return QuizResponse(
        id=q.id,
        document_id=q.document_id,
        document_name=q.document_name,
        title=q.title,
        difficulty=q.difficulty,
        total_questions=q.total_questions,
        score=q.score,
        percentage=q.percentage,
        completed_at=q.completed_at,
        created_at=q.created_at,
        questions=formatted_qs,
    )


@app.get("/api/quizzes", response_model=list[QuizResponse])
def list_quizzes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Quiz)
        .filter(Quiz.user_id == current_user.id)
        .order_by(Quiz.created_at.desc())
        .all()
    )
    return [_format_quiz(r) for r in rows]


@app.post("/api/quizzes/generate", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
def create_quiz(
    payload: GenerateQuizRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == payload.document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc.status != "ready":
        raise HTTPException(status_code=400, detail=doc.error_message or "This document has no readable indexed text.")

    c_rows = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
        .all()
    )
    chunks_data = [
        {"page_number": c.page_number, "heading": c.heading, "content": c.content}
        for c in c_rows
    ]
    if not chunks_data:
        raise HTTPException(status_code=400, detail="Document has no indexed text.")

    user_settings = _get_or_create_settings(db, current_user.id)
    questions = generate_mcq_quiz(
        doc_name=doc.filename,
        chunks=chunks_data,
        num_questions=payload.num_questions,
        difficulty=payload.difficulty,
        user_settings=user_settings,
    )
    if not questions:
        raise HTTPException(status_code=400, detail="Could not extract enough concepts for a quiz from this document.")

    quiz = Quiz(
        user_id=current_user.id,
        document_id=doc.id,
        document_name=doc.filename,
        title=f"{doc.filename} Quiz",
        difficulty=payload.difficulty,
        questions_json=json.dumps(questions),
        total_questions=len(questions),
        submitted_answers_json="{}",
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return _format_quiz(quiz)


@app.get("/api/quizzes/{quiz_id}", response_model=QuizResponse)
def get_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == current_user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return _format_quiz(q)


@app.post("/api/quizzes/{quiz_id}/submit", response_model=QuizResponse)
def submit_quiz(
    quiz_id: int,
    payload: SubmitQuizRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == current_user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    raw_qs = json.loads(q.questions_json or "[]")
    correct = 0
    for item in raw_qs:
        selected = payload.answers.get(item["id"])
        if selected is not None and int(selected) == int(item.get("correct_index", -1)):
            correct += 1

    pct = round((correct / len(raw_qs)) * 100, 1) if raw_qs else 0.0
    q.score = correct
    q.percentage = pct
    q.submitted_answers_json = json.dumps(payload.answers)
    q.completed_at = datetime.now(timezone.utc)

    _log_activity(
        db,
        current_user.id,
        "quiz",
        f"Completed {q.title}",
        f"Scored {correct}/{len(raw_qs)} ({pct}%)",
    )
    db.commit()
    db.refresh(q)
    return _format_quiz(q)


@app.delete("/api/quizzes/{quiz_id}")
def delete_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == current_user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    db.delete(q)
    db.commit()
    return {"deleted": True, "id": quiz_id}


# ============================================================
# EXAM PREPARATION
# ============================================================
@app.get("/api/exam-prep")
def get_exam_prep(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = current_user.id
    us = _get_or_create_settings(db, uid)
    docs = db.query(Document).filter(Document.user_id == uid).all()
    quizzes = db.query(Quiz).filter(Quiz.user_id == uid, Quiz.completed_at.isnot(None)).all()
    tasks = db.query(StudyTask).filter(StudyTask.user_id == uid).order_by(StudyTask.completed.asc(), StudyTask.due_date.asc()).all()

    # Calculate topic-wise accuracy from completed quizzes
    topic_stats: dict[str, dict[str, int]] = {}
    for quiz in quizzes:
        qs = json.loads(quiz.questions_json or "[]")
        ans = json.loads(quiz.submitted_answers_json or "{}")
        if not isinstance(ans, dict):
            continue
        for item in qs:
            t = item.get("topic", "General")
            if t not in topic_stats:
                topic_stats[t] = {"correct": 0, "total": 0}
            topic_stats[t]["total"] += 1
            if ans.get(item["id"]) == item.get("correct_index"):
                topic_stats[t]["correct"] += 1

    topic_mastery = [
        {
            "topic": topic,
            "correct": v["correct"],
            "total": v["total"],
            "accuracy": round((v["correct"] / v["total"]) * 100, 1) if v["total"] else 0,
            "status": "Needs Review" if (v["correct"] / v["total"]) < 0.7 else "Strong",
        }
        for topic, v in topic_stats.items()
    ]
    topic_mastery.sort(key=lambda x: x["accuracy"])

    # Countdown days
    days_remaining = None
    if us.exam_date:
        try:
            target = datetime.strptime(us.exam_date, "%Y-%m-%d").date()
            days_remaining = (target - datetime.now(timezone.utc).date()).days
        except ValueError:
            days_remaining = None

    done_tasks = sum(1 for t in tasks if t.completed)
    task_pct = (done_tasks / len(tasks) * 100) if tasks else 0
    avg_quiz = sum(q.percentage or 0 for q in quizzes) / len(quizzes) if quizzes else 0
    readiness = round(min(100, 0.35 * task_pct + 0.45 * avg_quiz + 0.20 * min(100, len(docs) * 25)), 1)

    return {
        "exam_name": us.exam_name or "Upcoming Exams",
        "exam_date": us.exam_date or "",
        "days_remaining": days_remaining,
        "daily_goal_minutes": us.daily_goal_minutes,
        "readiness_score": readiness,
        "topic_mastery": topic_mastery,
        "subjects": sorted({d.subject or "General Studies" for d in docs}),
        "tasks": [StudyTaskResponse.model_validate(t) for t in tasks],
    }


@app.post("/api/exam-prep/tasks", response_model=StudyTaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: CreateTaskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = StudyTask(
        user_id=current_user.id,
        title=payload.title.strip(),
        subject=payload.subject.strip() or "General",
        due_date=payload.due_date.strip(),
        priority=payload.priority if payload.priority in ("high", "medium", "low") else "medium",
    )
    db.add(task)
    _log_activity(db, current_user.id, "task", f"Added study task: {task.title}", task.subject)
    db.commit()
    db.refresh(task)
    return StudyTaskResponse.model_validate(task)


@app.patch("/api/exam-prep/tasks/{task_id}", response_model=StudyTaskResponse)
def update_task(
    task_id: int,
    payload: UpdateTaskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    if payload.title is not None:
        task.title = payload.title.strip()
    if payload.subject is not None:
        task.subject = payload.subject.strip()
    if payload.due_date is not None:
        task.due_date = payload.due_date.strip()
    if payload.priority is not None and payload.priority in ("high", "medium", "low"):
        task.priority = payload.priority
    if payload.completed is not None:
        task.completed = payload.completed
    db.commit()
    db.refresh(task)
    return StudyTaskResponse.model_validate(task)


@app.delete("/api/exam-prep/tasks/{task_id}")
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    db.delete(task)
    db.commit()
    return {"deleted": True}


# ============================================================
# PLACEMENT PREPARATION
# ============================================================
def _ensure_placement_checklist(db: Session, user_id: int) -> list[PlacementProgress]:
    rows = (
        db.query(PlacementProgress)
        .filter(PlacementProgress.user_id == user_id, PlacementProgress.item_type == "checklist")
        .order_by(PlacementProgress.id.asc())
        .all()
    )
    if not rows:
        for idx, item in enumerate(DEFAULT_PLACEMENT_CHECKLIST, start=1):
            db.add(
                PlacementProgress(
                    user_id=user_id,
                    item_type="checklist",
                    item_key=f"chk-{idx}",
                    title=item["title"],
                    category=item["category"],
                    completed=False,
                )
            )
        db.commit()
        rows = (
            db.query(PlacementProgress)
            .filter(PlacementProgress.user_id == user_id, PlacementProgress.item_type == "checklist")
            .order_by(PlacementProgress.id.asc())
            .all()
        )
    return rows


@app.get("/api/placement/overview")
def placement_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = current_user.id
    checklist = _ensure_placement_checklist(db, uid)
    attempts = (
        db.query(PlacementAttempt)
        .filter(PlacementAttempt.user_id == uid)
        .order_by(PlacementAttempt.created_at.desc())
        .all()
    )
    tech_mastered = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.user_id == uid,
            PlacementProgress.item_type == "tech",
            PlacementProgress.completed.is_(True),
        )
        .count()
    )
    hr_drafted = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.user_id == uid,
            PlacementProgress.item_type == "hr",
            PlacementProgress.draft_answer != "",
        )
        .count()
    )

    avg_apt = round(sum(a.percentage for a in attempts) / len(attempts), 1) if attempts else 0.0
    chk_done = sum(1 for c in checklist if c.completed)
    chk_pct = (chk_done / len(checklist) * 100) if checklist else 0
    tech_pct = (tech_mastered / max(len(TECHNICAL_QUESTIONS), 1)) * 100
    hr_pct = (hr_drafted / max(len(HR_QUESTIONS), 1)) * 100
    readiness = round(min(100, 0.30 * avg_apt + 0.35 * tech_pct + 0.15 * hr_pct + 0.20 * chk_pct), 1)

    return {
        "readiness_score": readiness,
        "aptitude_avg": avg_apt,
        "aptitude_attempts_count": len(attempts),
        "tech_mastered": tech_mastered,
        "tech_total": len(TECHNICAL_QUESTIONS),
        "hr_drafted": hr_drafted,
        "hr_total": len(HR_QUESTIONS),
        "checklist_done": chk_done,
        "checklist_total": len(checklist),
        "checklist": [
            {
                "id": c.id,
                "title": c.title,
                "category": c.category,
                "completed": c.completed,
            }
            for c in checklist
        ],
        "recent_attempts": [
            {
                "id": a.id,
                "category": a.category,
                "score": a.score,
                "total_questions": a.total_questions,
                "percentage": a.percentage,
                "created_at": a.created_at.isoformat() if a.created_at else "",
            }
            for a in attempts[:8]
        ],
    }


@app.get("/api/placement/aptitude")
def get_aptitude_questions(
    category: str = Query(default="All"),
    difficulty: str = Query(default="all"),
    count: int = Query(default=8, ge=3, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    qs = list(APTITUDE_POOL)
    if category and category.lower() != "all":
        qs = [q for q in qs if q["category"].lower() == category.lower()]
    if difficulty and difficulty.lower() != "all":
        qs = [q for q in qs if q["difficulty"].lower() == difficulty.lower()]

    total_pool = len(qs)
    if total_pool == 0:
        return {"set_number": 1, "total_pool": 0, "unseen_remaining": 0, "questions": []}

    # Collect previously answered question IDs so every new quiz rotates fresh questions!
    attempts = (
        db.query(PlacementAttempt)
        .filter(PlacementAttempt.user_id == current_user.id)
        .order_by(PlacementAttempt.created_at.desc())
        .all()
    )
    seen_ids: set[str] = set()
    for a in attempts:
        try:
            for item in json.loads(a.details_json or "[]"):
                if isinstance(item, dict) and item.get("id"):
                    seen_ids.add(item["id"])
        except Exception:
            continue

    unseen = [q for q in qs if q["id"] not in seen_ids]
    already_seen = [q for q in qs if q["id"] in seen_ids]

    rng = random.SystemRandom()
    rng.shuffle(unseen)
    rng.shuffle(already_seen)

    # Prioritize unseen questions first; top up with shuffled seen ones only when exhausted
    chosen = (unseen + already_seen)[: min(count, total_pool)]

    return {
        "set_number": len(attempts) + 1,
        "total_pool": total_pool,
        "unseen_remaining": len(unseen),
        "questions": [
            {
                "id": q["id"],
                "category": q["category"],
                "difficulty": q["difficulty"],
                "question": q["question"],
                "options": q["options"],
            }
            for q in chosen
        ],
    }


@app.post("/api/placement/aptitude/submit")
def submit_aptitude_test(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    answers = payload.get("answers", {}) or {}
    category = str(payload.get("category", "All"))
    q_ids = payload.get("question_ids") or list(answers.keys())
    lookup = {q["id"]: q for q in APTITUDE_POOL}

    selected_qs = [lookup[qid] for qid in q_ids if qid in lookup]
    if not selected_qs:
        raise HTTPException(status_code=400, detail="No valid aptitude questions submitted.")

    correct = 0
    results = []
    for q in selected_qs:
        sel = answers.get(q["id"])
        is_ok = sel is not None and int(sel) == q["correct_index"]
        if is_ok:
            correct += 1
        results.append(
            {
                "id": q["id"],
                "category": q["category"],
                "difficulty": q["difficulty"],
                "question": q["question"],
                "options": q["options"],
                "selected_index": int(sel) if sel is not None else None,
                "correct_index": q["correct_index"],
                "is_correct": is_ok,
                "explanation": q["explanation"],
            }
        )

    pct = round((correct / len(selected_qs)) * 100, 1)
    attempt = PlacementAttempt(
        user_id=current_user.id,
        category=category,
        total_questions=len(selected_qs),
        score=correct,
        percentage=pct,
        details_json=json.dumps(results),
    )
    db.add(attempt)
    _log_activity(
        db,
        current_user.id,
        "quiz",
        f"Placement Aptitude ({category})",
        f"Scored {correct}/{len(selected_qs)} ({pct}%)",
    )
    db.commit()
    return {
        "score": correct,
        "total_questions": len(selected_qs),
        "percentage": pct,
        "category": category,
        "results": results,
    }


@app.get("/api/placement/technical")
def get_technical_bank(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.user_id == current_user.id,
            PlacementProgress.item_type == "tech",
        )
        .all()
    )
    mastered_map = {r.item_key: bool(r.completed) for r in rows}
    return [
        {**q, "mastered": mastered_map.get(q["id"], False)}
        for q in TECHNICAL_QUESTIONS
    ]


@app.post("/api/placement/technical/{item_id}/toggle")
def toggle_technical_mastered(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    valid = {q["id"]: q for q in TECHNICAL_QUESTIONS}
    if item_id not in valid:
        raise HTTPException(status_code=404, detail="Technical question not found.")
    row = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.user_id == current_user.id,
            PlacementProgress.item_type == "tech",
            PlacementProgress.item_key == item_id,
        )
        .first()
    )
    if not row:
        row = PlacementProgress(
            user_id=current_user.id,
            item_type="tech",
            item_key=item_id,
            title=valid[item_id]["question"][:200],
            category=valid[item_id]["topic"],
            completed=True,
        )
        db.add(row)
    else:
        row.completed = not row.completed
    db.commit()
    return {"id": item_id, "mastered": bool(row.completed)}


@app.get("/api/placement/hr")
def get_hr_bank(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.user_id == current_user.id,
            PlacementProgress.item_type == "hr",
        )
        .all()
    )
    draft_map = {r.item_key: (r.draft_answer or "") for r in rows}
    return [
        {**q, "draft_answer": draft_map.get(q["id"], "")}
        for q in HR_QUESTIONS
    ]


@app.put("/api/placement/hr/{item_id}")
def save_hr_draft(
    item_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    valid = {q["id"]: q for q in HR_QUESTIONS}
    if item_id not in valid:
        raise HTTPException(status_code=404, detail="HR question not found.")
    draft = str(payload.get("draft_answer", "")).strip()
    row = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.user_id == current_user.id,
            PlacementProgress.item_type == "hr",
            PlacementProgress.item_key == item_id,
        )
        .first()
    )
    if not row:
        row = PlacementProgress(
            user_id=current_user.id,
            item_type="hr",
            item_key=item_id,
            title=valid[item_id]["question"][:200],
            category=valid[item_id]["category"],
            draft_answer=draft,
            completed=bool(draft),
        )
        db.add(row)
    else:
        row.draft_answer = draft
        row.completed = bool(draft)
    db.commit()
    return {"id": item_id, "draft_answer": draft, "saved": True}


@app.post("/api/placement/checklist")
def add_placement_checklist_item(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    title = str(payload.get("title", "")).strip()
    category = str(payload.get("category", "General")).strip() or "General"
    if len(title) < 2:
        raise HTTPException(status_code=400, detail="Title must be at least 2 characters.")
    row = PlacementProgress(
        user_id=current_user.id,
        item_type="checklist",
        item_key=f"chk-{uuid.uuid4().hex[:8]}",
        title=title[:250],
        category=category[:60],
        completed=False,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "title": row.title, "category": row.category, "completed": row.completed}


@app.patch("/api/placement/checklist/{item_id}")
def toggle_placement_checklist_item(
    item_id: int,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.id == item_id,
            PlacementProgress.user_id == current_user.id,
            PlacementProgress.item_type == "checklist",
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Checklist item not found.")
    row.completed = bool(payload.get("completed", not row.completed))
    db.commit()
    return {"id": row.id, "title": row.title, "category": row.category, "completed": row.completed}


@app.delete("/api/placement/checklist/{item_id}")
def delete_placement_checklist_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(PlacementProgress)
        .filter(
            PlacementProgress.id == item_id,
            PlacementProgress.user_id == current_user.id,
            PlacementProgress.item_type == "checklist",
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Checklist item not found.")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@app.post("/api/placement/resume-questions")
def placement_resume_questions(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc_id = payload.get("document_id")
    target_role = str(payload.get("target_role", "") or "").strip() or None
    if not doc_id:
        raise HTTPException(status_code=400, detail="Please select a document (e.g., your Resume).")
    doc = db.query(Document).filter(Document.id == int(doc_id), Document.user_id == current_user.id).first()
    if not doc or doc.status != "ready":
        raise HTTPException(status_code=404, detail="Selected document is missing or unreadable.")
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
        .all()
    )
    full_text = "\n".join(c.content for c in chunks)
    result = generate_resume_interview_questions(doc.filename, full_text, target_role_override=target_role)
    _log_activity(
        db,
        current_user.id,
        "questions",
        f"Analyzed {doc.filename} ({result['selected_role']})",
        f"Score {result['overall_score']}% • {len(result['detected_skills'])} skills",
    )
    db.commit()
    return result


# ============================================================
# SETTINGS
# ============================================================
def _format_settings(us: UserSettings) -> SettingsResponse:
    key = (us.api_key or "").strip()
    preview = f"{key[:6]}...{key[-4:]}" if len(key) > 10 else ("Configured" if key else "")
    return SettingsResponse(
        llm_provider=us.llm_provider or "local",
        has_api_key=bool(key),
        api_key_preview=preview,
        model_name=us.model_name or "",
        top_k=us.top_k or 5,
        exam_name=us.exam_name or "Midterm Examinations",
        exam_date=us.exam_date or "",
        daily_goal_minutes=us.daily_goal_minutes or 90,
        env_openai_configured=bool(settings.OPENAI_API_KEY),
        env_gemini_configured=bool(settings.GEMINI_API_KEY),
        vector_store_engine="FAISS (IndexFlatIP + Hybrid Reranker)",
        database_engine="SQLite" if settings.DATABASE_URL.startswith("sqlite") else "PostgreSQL / Supabase",
    )


@app.get("/api/settings", response_model=SettingsResponse)
def get_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    us = _get_or_create_settings(db, current_user.id)
    return _format_settings(us)


@app.put("/api/settings", response_model=SettingsResponse)
def update_settings(
    payload: SettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    us = _get_or_create_settings(db, current_user.id)
    if payload.llm_provider is not None and payload.llm_provider in ("local", "openai", "gemini"):
        us.llm_provider = payload.llm_provider
    if payload.api_key is not None:
        # Allow clearing with empty string only if explicitly changed
        if payload.api_key != "__KEEP__":
            us.api_key = payload.api_key.strip()
    if payload.model_name is not None:
        us.model_name = payload.model_name.strip()
    if payload.top_k is not None:
        us.top_k = payload.top_k
    if payload.exam_name is not None:
        us.exam_name = payload.exam_name.strip()
    if payload.exam_date is not None:
        us.exam_date = payload.exam_date.strip()
    if payload.daily_goal_minutes is not None:
        us.daily_goal_minutes = payload.daily_goal_minutes
    db.commit()
    db.refresh(us)
    return _format_settings(us)
