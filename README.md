# EduGuide AI — Smart Learning Assistant

A full-stack, SaaS-style AI-powered educational platform built with **React.js, TypeScript, Tailwind CSS, Python, FastAPI, FAISS vector search, and SQLAlchemy (SQLite by default, PostgreSQL / Supabase ready)**.

## Key Features

- **Landing Page & Auth** — Clean SaaS landing page with Hero, Features, How It Works, About (RAG & Agentic AI architecture), Technology Stack, and JWT-authenticated student accounts.
- **Student Dashboard** — Welcome summary, uploaded document & page counts, recent files, learning activity chart, activity feed, and quick-access tools.
- **Document Management** — Drag-and-drop upload for `PDF`, `PPT`, `PPTX`, and `DOCX`. Extracts text page-by-page, chunks with overlap, and builds a persistent **FAISS** vector index. Includes search, type filter, extracted-text preview, download, and deletion.
- **AI Chat Assistant (RAG)** — ChatGPT-style interface with conversation history, document scope selector, inline document upload, context-aware answers with clickable document name & page citations, copy answer, and new chat.
- **Smart Summarizer** — Select one or more documents to generate **Short** or **Detailed** summaries with structured overview, key takeaways, section headings, bullet points, copy, and Markdown download.
- **Important Question Generator** — Generate **2-mark, 5-mark, and 10-mark** exam questions organized by topic, difficulty, page references, and expandable answer outlines, with `.md` export.
- **AI Quiz Generator** — Generate interactive MCQs with four options, progress tracking, server-side grading, concept explanations, final scores, and quiz history.
- **Exam Preparation** — Readiness score driven by real quiz accuracy and task completion, weak-topic insights, exam countdown, and interactive revision checklist.
- **Settings** — Manage profile, target exam date, retrieval Top-K, and optional **OpenAI** or **Google Gemini** API keys (works out-of-the-box offline with our built-in Local Hybrid RAG Engine).

## Project Structure

```
1M1B/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI REST API endpoints
│   │   ├── models.py        # SQLAlchemy database schema
│   │   ├── schemas.py       # Pydantic validation schemas
│   │   ├── parser.py        # PDF, DOCX, PPTX, PPT extraction & chunking
│   │   ├── rag.py           # Persistent FAISS vector store + hybrid reranker
│   │   ├── ai_engine.py     # Unified Local Hybrid RAG / OpenAI / Gemini engine
│   │   ├── sample_data.py   # Real sample PDF, DOCX & PPTX seeding
│   │   ├── security.py      # bcrypt hashing & JWT authentication
│   │   ├── database.py      # SQLite / PostgreSQL engine setup
│   │   └── config.py        # Environment configuration
│   ├── .env.example
│   ├── requirements.txt
│   └── run.py
└── frontend/
    ├── src/
    │   ├── components/      # Layout & reusable SaaS UI components
    │   ├── context/         # AuthContext & ToastContext
    │   ├── lib/             # Typed API client & utilities
    │   ├── pages/           # Landing, Auth, Dashboard, Docs, Chat, Summarizer, Questions, Quiz, Exam Prep, Settings
    │   └── types/           # TypeScript interfaces
    └── package.json
```

## Quick Start

### 1. Start the Backend (FastAPI)

```powershell
cd backend
python run.py
```

The API runs at `http://127.0.0.1:8000` (interactive docs at `http://127.0.0.1:8000/docs`).

On first launch, EduGuide AI automatically generates and FAISS-indexes 3 real study documents (`Introduction_to_Machine_Learning.pdf`, `Database_Management_Systems.docx`, `Operating_Systems_Concepts.pptx`) for the demo account:

- **Demo Email:** `alex@eduguide.ai`
- **Demo Password:** `EduGuide123!`

### 2. Start the Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests directly to `http://127.0.0.1:8000`.

## Optional Environment Configuration

Copy `backend/.env.example` to `backend/.env` to customize:

- **PostgreSQL / Supabase:** Set `DATABASE_URL=postgresql://user:pass@host:5432/dbname`
- **OpenAI:** Set `OPENAI_API_KEY` (or configure directly in Settings UI)
- **Google Gemini:** Set `GEMINI_API_KEY` (or configure directly in Settings UI)
