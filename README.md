<<<<<<< HEAD
# Smart AI LMS

A full-stack **Smart AI Learning Management System** featuring a **React.js + Tailwind CSS** frontend, **FastAPI** backend, **MongoDB** database, **OpenAI API** integration, and a PDF **RAG (Retrieval-Augmented Generation)** pipeline.

## Key Features

- **JWT Authentication & RBAC**: Register/login as Student or Instructor, hashed passwords (`bcrypt`), protected API routes and React pages.
- **Course Management & Progress Tracking**: Browse, search, filter, create courses (instructors), enroll, and track lesson completions with automatic XP and study streaks.
- **PDF Knowledge Base & RAG Pipeline**: Upload course PDFs, extract text page-by-page (`pypdf`), chunk with overlap, generate OpenAI embeddings (`text-embedding-3-small`), and store vectors in MongoDB. Falls back cleanly to lexical similarity when `OPENAI_API_KEY` is unset.
- **AI Tutor**: Multi-turn RAG-grounded chat with citations (PDF filename + page + snippet), session history, and study modes (`Tutor`, `Summarize`, `ELI5`, `Exam Prep`).
- **AI Quiz Generator & Grading**: Generate adaptive multiple-choice quizzes from uploaded PDFs or any topic, take them interactively, get instant grading, explanations, XP rewards, and topic mastery tracking.
- **Learning Analytics**: KPI cards, 7/30-day study activity area chart, quiz score trend, topic mastery breakdown, course progress bars, and personalized study recommendations powered by Recharts.

## Project Structure

```text
smart-ai-lms/
├── frontend/
│   ├── src/
│   │   ├── components/    # Navbar, Sidebar, StatCard, CourseCard, Modal, Toast, etc.
│   │   ├── dashboard/     # ActivityChart, CourseProgressList, RecentQuizzes, Recommendations
│   │   ├── pages/         # Login, Register, Dashboard, Courses, AITutor, AIQuiz, Analytics
│   │   ├── services/      # Axios client & API service wrappers
│   │   ├── context/       # AuthContext & ToastContext
│   │   └── App.jsx
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── routers/       # auth, courses, documents, ai_tutor, quizzes, analytics
│   │   ├── models/        # MongoDB collection helpers
│   │   ├── schemas/       # Pydantic v2 schemas
│   │   ├── services/      # Business logic layer
│   │   ├── ai_engine/     # OpenAI client, RAG pipeline, tutor, quiz generator
│   │   ├── database/      # Motor MongoDB connection, indexes, sample seeder
│   │   ├── config.py
│   │   └── main.py
│   └── requirements.txt
├── uploads/               # Uploaded course PDFs
├── docs/                  # Architecture & MongoDB schema docs
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick Start (Local)

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** (with `npm`)
- **MongoDB 7+** (local instance or MongoDB Atlas connection string)
- **OpenAI API Key** (optional for browsing & fallback mode; required for live GPT answers & OpenAI embeddings)

### 1. Configure Environment
Update `d:\smart-ai-lms\.env` (copied from `.env.example`):
- Set `MONGODB_URL` (local `mongodb://localhost:27017` or Atlas URI)
- Set `OPENAI_API_KEY`
- Replace `SECRET_KEY` with a strong random secret

### 2. Run Backend (FastAPI)
```powershell
cd d:\smart-ai-lms\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### 3. Run Frontend (React + Vite + Tailwind)
```powershell
cd d:\smart-ai-lms\frontend
npm install
npm run dev
```
App URL: `http://localhost:5173`

### Demo Accounts (Seeded Automatically)
When `SEED_SAMPLE_DATA=true` and the database is empty:
- **Student:** `student@smartlms.ai` / `Student123!`
- **Instructor:** `instructor@smartlms.ai` / `Instructor123!`

## Quick Start (Docker)
```powershell
cd d:\smart-ai-lms
docker compose up --build
```

## Documentation
- [System Architecture](docs/architecture.md)
- [MongoDB Database Schema](docs/database_schema.md)
=======
# smart-ai-lms
Build a Smart AI Learning Management System that uses Artificial Intelligence to personalize student learning, generate quizzes, evaluate answers, recommend study materials, and track academic performance.
Technologies:* Python, FastAPI, React.js, Tailwind CSS, MongoDB, OpenAI API.

- Developed an AI-powered Learning Management System with role-based access for students, teachers and administrators.
- Integrated an AI learning assistant for interactive educational support.
- Implemented AI-powered quiz and study-note generation.
- Designed personalized learning recommendations based on student performance.
- Built REST APIs using FastAPI and MongoDB for scalable data management.
- Developed interactive dashboards for learning analytics and progress tracking.

*Key Features:* AI Tutor, PDF-based Learning, Smart Quiz Generation, Automated Evaluation, Personalized Recommendations and Learning Analytics.
>>>>>>> 8a7ea6faf69633e19fcd35e054cc7d0199019142
