from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import shutil

try:
    import pymupdf as fitz  # type: ignore
except ImportError:
    fitz = None  # type: ignore
from docx import Document as DocxDocument
from pptx import Presentation
from pptx.util import Inches, Pt
from sqlalchemy.orm import Session

from app.config import SAMPLE_DIR, UPLOAD_DIR
from app.models import (
    ActivityLog,
    ChatMessage,
    Conversation,
    Document,
    DocumentChunk,
    QuestionBank,
    Quiz,
    StudyTask,
    Summary,
    User,
    UserSettings,
)
from app.parser import chunk_pages, parse_document
from app.rag import rag_store
from app.security import hash_password


def _create_ml_pdf(out_path: Path) -> None:
    doc = fitz.open()
    pages_content = [
        (
            "Introduction to Machine Learning",
            [
                "Machine Learning is a subfield of artificial intelligence that enables software systems to learn patterns from data and improve task performance without being explicitly programmed for every rule.",
                "Supervised Learning trains models on labeled input-output pairs. Common algorithms include Linear Regression, Logistic Regression, Decision Trees, Support Vector Machines, and Neural Networks. Typical applications include spam detection, medical diagnosis, and house price prediction.",
                "Unsupervised Learning operates on unlabeled datasets to uncover hidden structure. K-Means Clustering partitions data points into distinct groups based on similarity, while Principal Component Analysis (PCA) performs dimensionality reduction by projecting features onto orthogonal axes of maximum variance.",
                "Reinforcement Learning trains an intelligent agent through sequential interaction with an environment. The agent selects actions according to a policy and receives numerical rewards or penalties to maximize long-term cumulative reward.",
            ],
        ),
        (
            "Model Evaluation and Generalization",
            [
                "Overfitting occurs when a model memorizes noise and specific details in the training set, achieving low training error but poor generalization on unseen validation or test data.",
                "Underfitting occurs when a model is too simple to capture underlying relationships in the data, producing high error on both training and test sets.",
                "Regularization discourages overly complex models by adding a penalty term to the loss function. L1 Regularization (Lasso) encourages sparsity by driving weak weights to zero, while L2 Regularization (Ridge) shrinks weights smoothly toward zero.",
                "Cross-Validation splits the dataset into k folds so that every sample is used for both training and validation. K-Fold Cross-Validation provides a reliable estimate of model generalization compared to a single train-test split.",
            ],
        ),
        (
            "Classification Metrics and Gradient Descent",
            [
                "Accuracy measures the proportion of correct predictions among total observations, but it can be misleading on imbalanced datasets.",
                "Precision measures the ratio of true positives to all predicted positives, focusing on minimizing false alarms. Recall measures the ratio of true positives to all actual positives, focusing on minimizing missed detections.",
                "F1-Score is the harmonic mean of precision and recall, providing a single balanced metric when false positives and false negatives carry comparable importance.",
                "Gradient Descent is an iterative optimization algorithm that minimizes a differentiable loss function by updating model parameters in the opposite direction of the gradient scaled by the learning rate.",
            ],
        ),
    ]
    for title, paras in pages_content:
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 68), title, fontsize=18, fontname="helv", color=(0.06, 0.12, 0.25))
        page.draw_line((50, 82), (545, 82), color=(0.15, 0.39, 0.92), width=1.5)
        y = 114
        for p in paras:
            rect = fitz.Rect(50, y, 545, y + 145)
            page.insert_textbox(rect, p, fontsize=11, fontname="helv", color=(0.18, 0.22, 0.28), lineheight=1.45)
            y += 140
        page.insert_text((50, 800), "EduGuide AI Sample Study Material — Machine Learning Notes", fontsize=8.5, color=(0.45, 0.5, 0.58))
    doc.save(str(out_path))
    doc.close()


def _create_dbms_docx(out_path: Path) -> None:
    d = DocxDocument()
    d.add_heading("Database Management Systems (DBMS)", level=0)

    d.add_heading("Relational Model and Keys", level=1)
    d.add_paragraph(
        "A Relational Database Management System (RDBMS) organizes data into structured tables called relations, composed of rows (tuples) and columns (attributes)."
    )
    d.add_paragraph(
        "Primary Key uniquely identifies each record within a table and cannot contain NULL values. Foreign Key establishes a referential integrity link between a column in one table and the primary key of another table."
    )
    d.add_paragraph(
        "Candidate Key is any minimal set of attributes capable of uniquely identifying a tuple. Composite Key combines two or more attributes to form a unique identifier."
    )

    d.add_heading("Database Normalization", level=1)
    d.add_paragraph(
        "Normalization is the systematic process of organizing relational schemas to eliminate data redundancy and prevent insertion, update, and deletion anomalies."
    )
    d.add_paragraph(
        "First Normal Form (1NF) enforces atomic attribute values and eliminates repeating groups. Second Normal Form (2NF) satisfies 1NF and removes partial dependencies on composite primary keys."
    )
    d.add_paragraph(
        "Third Normal Form (3NF) satisfies 2NF and eliminates transitive dependencies where non-key attributes depend on other non-key attributes. Boyce-Codd Normal Form (BCNF) strengthens 3NF by requiring every determinant to be a candidate key."
    )

    d.add_heading("Transactions and ACID Properties", level=1)
    d.add_paragraph(
        "A Database Transaction is a logical unit of work containing one or more SQL operations that must execute reliably even under system failures or concurrent access."
    )
    d.add_paragraph(
        "Atomicity ensures a transaction executes completely or rolls back entirely. Consistency ensures valid transactions transition the database from one consistent state to another. Isolation prevents concurrent transactions from interfering with each other's intermediate states. Durability guarantees committed changes persist permanently even after power failure."
    )
    d.save(str(out_path))


def _create_os_pptx(out_path: Path) -> None:
    prs = Presentation()
    slides_data = [
        (
            "Operating Systems Core Concepts",
            [
                "An Operating System manages hardware resources and provides common services for application software.",
                "Core responsibilities include process management, memory management, file systems, I/O control, and security.",
            ],
        ),
        (
            "Processes and CPU Scheduling",
            [
                "A Process is an executing program instance with its own address space, registers, and Process Control Block (PCB).",
                "CPU Scheduling determines which ready process runs next. Common algorithms include First-Come First-Served (FCFS), Shortest Job First (SJF), Priority Scheduling, and Round Robin.",
                "Context Switching saves the state of a running process and restores the state of the next scheduled process.",
            ],
        ),
        (
            "Deadlocks and Handling Strategies",
            [
                "Deadlock is a condition where two or more processes wait indefinitely for resources held by each other.",
                "Coffman Conditions required for deadlock: Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait.",
                "Deadlock Avoidance algorithms such as the Banker's Algorithm check whether resource allocation leaves the system in a safe state.",
            ],
        ),
        (
            "Virtual Memory and Paging",
            [
                "Virtual Memory creates the illusion of a large contiguous address space using secondary disk storage combined with physical RAM.",
                "Paging divides logical memory into fixed-size pages and physical memory into equal-sized frames tracked by a Page Table.",
                "Page Fault occurs when a referenced page is not present in physical memory, triggering retrieval from disk. Thrashing happens when excessive paging degrades CPU utilization.",
            ],
        ),
    ]
    for title, bullets in slides_data:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = title
        tf = slide.placeholders[1].text_frame
        tf.clear()
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = b
            p.font.size = Pt(17)
    prs.save(str(out_path))


def ensure_sample_files_on_disk() -> list[tuple[Path, str, str]]:
    ml_pdf = SAMPLE_DIR / "Introduction_to_Machine_Learning.pdf"
    db_docx = SAMPLE_DIR / "Database_Management_Systems.docx"
    os_pptx = SAMPLE_DIR / "Operating_Systems_Concepts.pptx"

    if not ml_pdf.exists() and fitz is not None:
        _create_ml_pdf(ml_pdf)
    if not db_docx.exists():
        _create_dbms_docx(db_docx)
    if not os_pptx.exists():
        _create_os_pptx(os_pptx)

    return [
        item
        for item in [
            (ml_pdf, "pdf", "Machine Learning") if ml_pdf.exists() else None,
            (db_docx, "docx", "Database Systems") if db_docx.exists() else None,
            (os_pptx, "pptx", "Operating Systems") if os_pptx.exists() else None,
        ]
        if item is not None
    ]


def seed_sample_docs_for_user(db: Session, user_id: int) -> list[Document]:
    samples = ensure_sample_files_on_disk()
    existing_names = {
        d.filename for d in db.query(Document).filter(Document.user_id == user_id).all()
    }
    created_docs: list[Document] = []

    for src_path, ftype, subject in samples:
        if src_path.name in existing_names:
            continue
        stored_name = f"u{user_id}_sample_{src_path.name}"
        dest_path = UPLOAD_DIR / stored_name
        shutil.copy2(src_path, dest_path)

        pages = parse_document(dest_path, ftype)
        chunks = chunk_pages(pages)
        word_count = sum(len(p.text.split()) for p in pages)

        doc = Document(
            user_id=user_id,
            filename=src_path.name,
            stored_filename=stored_name,
            file_type=ftype,
            file_size=dest_path.stat().st_size,
            page_count=len(pages),
            chunk_count=len(chunks),
            word_count=word_count,
            status="ready",
            subject=subject,
        )
        db.add(doc)
        db.flush()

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

        rag_store.add_document_chunks(user_id, doc.id, doc.filename, chunk_dicts)
        created_docs.append(doc)

        db.add(
            ActivityLog(
                user_id=user_id,
                action_type="upload",
                title=f"Indexed {src_path.name}",
                detail=f"{len(pages)} pages • {len(chunks)} vector chunks",
            )
        )

    db.commit()
    return created_docs


def seed_demo_account(db: Session) -> None:
    demo_email = "alex@eduguide.ai"
    existing = db.query(User).filter(User.email == demo_email).first()
    if existing:
        # Ensure FAISS index contains demo user's docs on restarts
        if (rag_store.index is not None and rag_store.index.ntotal == 0) or not rag_store.metadata:
            for d in db.query(Document).filter(Document.user_id == existing.id).all():
                chunks = [
                    {
                        "chunk_index": c.chunk_index,
                        "page_number": c.page_number,
                        "heading": c.heading,
                        "content": c.content,
                    }
                    for c in d.chunks
                ]
                rag_store.add_document_chunks(existing.id, d.id, d.filename, chunks)
        return

    demo_user = User(
        full_name="Alex Sharma",
        email=demo_email,
        hashed_password=hash_password("EduGuide123!"),
        major="Computer Science & Engineering",
        year_of_study="3rd Year B.Tech",
    )
    db.add(demo_user)
    db.flush()

    exam_date = (datetime.now(timezone.utc) + timedelta(days=18)).strftime("%Y-%m-%d")
    db.add(
        UserSettings(
            user_id=demo_user.id,
            llm_provider="local",
            top_k=5,
            exam_name="Semester Midterm Examinations",
            exam_date=exam_date,
            daily_goal_minutes=90,
        )
    )
    db.commit()

    docs = seed_sample_docs_for_user(db, demo_user.id)
    if not docs:
        return

    ml_doc = docs[0]
    db_doc = docs[1] if len(docs) > 1 else ml_doc

    # Seed one sample conversation
    conv = Conversation(
        user_id=demo_user.id,
        title="Overfitting vs Underfitting",
        document_ids_json=json.dumps([ml_doc.id]),
    )
    db.add(conv)
    db.flush()
    db.add(
        ChatMessage(
            conversation_id=conv.id,
            role="user",
            content="What is the difference between overfitting and underfitting, and how does regularization help?",
        )
    )
    db.add(
        ChatMessage(
            conversation_id=conv.id,
            role="assistant",
            content=(
                "### Answer (Grounded in *Model Evaluation and Generalization*)\n\n"
                "Overfitting occurs when a model memorizes noise and specific details in the training set, achieving low training error but poor generalization on unseen validation or test data. **[Introduction_to_Machine_Learning.pdf, p. 2]**\n\n"
                "**Key Details from Your Documents:**\n"
                "- Underfitting occurs when a model is too simple to capture underlying relationships in the data, producing high error on both training and test sets. **[Introduction_to_Machine_Learning.pdf, p. 2]**\n"
                "- Regularization discourages overly complex models by adding a penalty term to the loss function. L1 Regularization (Lasso) encourages sparsity by driving weak weights to zero, while L2 Regularization (Ridge) shrinks weights smoothly toward zero. **[Introduction_to_Machine_Learning.pdf, p. 2]**\n\n"
                "**Sources Referenced:** `Introduction_to_Machine_Learning.pdf (p. 2)`"
            ),
            citations_json=json.dumps(
                [
                    {
                        "document_id": ml_doc.id,
                        "document_name": ml_doc.filename,
                        "page_number": 2,
                        "heading": "Model Evaluation and Generalization",
                        "snippet": "Overfitting occurs when a model memorizes noise and specific details in the training set...",
                        "score": 0.91,
                    }
                ]
            ),
        )
    )

    # Seed one completed quiz so dashboard shows real analytics immediately
    sample_qs = [
        {
            "id": "mcq-1",
            "question": "Which property guarantees that committed database changes survive power failures?",
            "options": ["Atomicity", "Isolation", "Durability", "Consistency"],
            "correct_index": 2,
            "explanation": "From Database_Management_Systems.docx (p. 2): Durability guarantees committed changes persist permanently even after power failure.",
            "topic": "Transactions and ACID Properties",
            "difficulty": "medium",
            "page_reference": "p. 2",
        },
        {
            "id": "mcq-2",
            "question": "Which regularization method encourages sparsity by driving weak weights to zero?",
            "options": ["L2 Regularization (Ridge)", "L1 Regularization (Lasso)", "K-Fold Split", "PCA Projection"],
            "correct_index": 1,
            "explanation": "From Introduction_to_Machine_Learning.pdf (p. 2): L1 Regularization (Lasso) encourages sparsity by driving weak weights to zero.",
            "topic": "Model Evaluation and Generalization",
            "difficulty": "medium",
            "page_reference": "p. 2",
        },
        {
            "id": "mcq-3",
            "question": "What metric is the harmonic mean of precision and recall?",
            "options": ["Accuracy", "Loss", "F1-Score", "Entropy"],
            "correct_index": 2,
            "explanation": "From Introduction_to_Machine_Learning.pdf (p. 3): F1-Score is the harmonic mean of precision and recall.",
            "topic": "Classification Metrics and Gradient Descent",
            "difficulty": "easy",
            "page_reference": "p. 3",
        },
        {
            "id": "mcq-4",
            "question": "Which normal form eliminates transitive dependencies?",
            "options": ["1NF", "2NF", "3NF", "UNF"],
            "correct_index": 2,
            "explanation": "From Database_Management_Systems.docx (p. 2): Third Normal Form (3NF) satisfies 2NF and eliminates transitive dependencies.",
            "topic": "Database Normalization",
            "difficulty": "medium",
            "page_reference": "p. 2",
        },
    ]
    db.add(
        Quiz(
            user_id=demo_user.id,
            document_id=db_doc.id,
            document_name="Core CS Revision Quiz",
            title="Core CS Revision Quiz",
            difficulty="medium",
            questions_json=json.dumps(sample_qs),
            total_questions=4,
            score=3,
            percentage=75.0,
            submitted_answers_json=json.dumps({"mcq-1": 2, "mcq-2": 1, "mcq-3": 2, "mcq-4": 1}),
            completed_at=datetime.now(timezone.utc) - timedelta(hours=5),
        )
    )

    # Seed study tasks
    tasks = [
        ("Review L1 vs L2 Regularization notes", "Machine Learning", 2, "high", True),
        ("Practice 10-mark Normalization questions", "Database Systems", 4, "high", False),
        ("Revise Coffman Deadlock Conditions", "Operating Systems", 6, "medium", False),
        ("Complete ML Metrics mock quiz", "Machine Learning", 8, "medium", False),
    ]
    for title, subj, days, prio, done in tasks:
        db.add(
            StudyTask(
                user_id=demo_user.id,
                title=title,
                subject=subj,
                due_date=(datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%d"),
                priority=prio,
                completed=done,
            )
        )

    db.add(
        ActivityLog(
            user_id=demo_user.id,
            action_type="quiz",
            title="Completed Core CS Revision Quiz",
            detail="Scored 3/4 (75%)",
        )
    )
    db.add(
        ActivityLog(
            user_id=demo_user.id,
            action_type="chat",
            title="Asked about Overfitting vs Underfitting",
            detail="1 cited document • Machine Learning",
        )
    )
    db.commit()
