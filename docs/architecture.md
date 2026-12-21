# System Architecture

The Smart AI Learning Management System follows a modular, layered architecture powered by **React.js + Tailwind CSS**, **FastAPI**, **MongoDB**, and **OpenAI API** with a custom PDF **RAG (Retrieval-Augmented Generation)** pipeline.

```mermaid
flowchart TD
    A[User] --> B[React Frontend + Tailwind CSS]
    B --> C[FastAPI Backend]
    C --> D[JWT Authentication & RBAC]
    C --> E[(MongoDB Database)]
    C --> F[AI Engine]
    F --> G[OpenAI API]
    F --> H[RAG Pipeline]
    H --> I[PDF Documents]
    H --> E
    C --> J[Learning Analytics Service]
    J --> E
    J --> B
```

## Layer Breakdown

1. **Frontend (`frontend/src/`)**
   - `pages/`: Full views (`Login`, `Register`, `Dashboard`, `Courses`, `AITutor`, `AIQuiz`, `Analytics`).
   - `components/`: Reusable UI primitives (`Navbar`, `Sidebar`, `StatCard`, `CourseCard`, `Modal`, `Toast`, `ProtectedRoute`, `EmptyState`).
   - `dashboard/`: Specialized dashboard data visualizations and widgets (`ActivityChart`, `CourseProgressList`, `RecentQuizzes`, `StudyRecommendations`).
   - `services/`: Typed Axios HTTP wrappers with automatic JWT injection and error handling.
   - `context/`: Global `AuthContext` and `ToastContext`.

2. **Backend (`backend/app/`)**
   - `routers/`: Thin FastAPI HTTP endpoints with OpenAPI docs and request validation.
   - `services/`: Business logic for auth, courses, document ingestion, quizzes, and analytics.
   - `ai_engine/`: OpenAI client wrapper, PDF text extraction/chunking/embedding RAG pipeline, AI tutor prompt builder, and adaptive quiz generator.
   - `models/`: MongoDB collection names and document builder helpers.
   - `schemas/`: Pydantic v2 request/response contracts.
   - `database/`: Async Motor MongoDB connection lifecycle, index creation, and idempotent sample data seeding.

3. **RAG Pipeline Flow**
   1. Instructor or student uploads a PDF to `POST /api/documents/upload`.
   2. File is validated (MIME type + size limit) and saved under `uploads/`.
   3. `pypdf` extracts page-by-page text.
   4. Text is split into overlapping chunks (`RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP`).
   5. Each chunk is embedded using OpenAI `text-embedding-3-small` and stored in MongoDB `document_chunks`.
   6. When a student asks the AI Tutor or generates a course-grounded quiz, the query is embedded and ranked via cosine similarity (with automatic lexical TF-overlap fallback if `OPENAI_API_KEY` is not yet configured).
   7. Top-K chunks with filenames and page citations are injected into the OpenAI prompt.
