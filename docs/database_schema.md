# MongoDB Database Schema

Database name: `smart_ai_lms` (configurable via `MONGODB_DB_NAME`).

All collections use MongoDB `ObjectId` primary keys (`_id`), serialized as string `id` in API responses.

## 1. `users`
Stores students, instructors, and admins.

```json
{
  "_id": "ObjectId",
  "full_name": "Alex Rivera",
  "email": "alex@example.com",
  "hashed_password": "$2b$12$...",
  "role": "student | instructor | admin",
  "bio": "Computer Science undergrad",
  "learning_goal": "Master Machine Learning and FastAPI",
  "xp": 450,
  "level": 3,
  "streak_days": 5,
  "last_active_date": "2026-12-20",
  "is_active": true,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
**Indexes:** `email` (unique)

## 2. `courses`
Courses contain embedded `modules` and `lessons` for fast single-document reads.

```json
{
  "_id": "ObjectId",
  "title": "Applied Machine Learning",
  "description": "Hands-on introduction to supervised and unsupervised learning.",
  "category": "Artificial Intelligence",
  "difficulty": "beginner | intermediate | advanced",
  "instructor_id": "ObjectId -> users",
  "instructor_name": "Dr. Maya Patel",
  "tags": ["python", "ml", "scikit-learn"],
  "estimated_hours": 14,
  "thumbnail_gradient": "from-indigo-500 to-violet-600",
  "is_published": true,
  "modules": [
    {
      "id": "mod_1",
      "title": "Foundations",
      "lessons": [
        {
          "id": "les_1",
          "title": "What is Machine Learning?",
          "content": "Markdown or summary lesson content...",
          "duration_minutes": 25
        }
      ]
    }
  ],
  "enrollment_count": 1,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
**Indexes:** `category`, `instructor_id`, text index on `title` + `description` + `tags`

## 3. `enrollments`
Tracks user progress per course.

```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId -> users",
  "course_id": "ObjectId -> courses",
  "completed_lesson_ids": ["les_1", "les_2"],
  "progress_percent": 40.0,
  "study_minutes": 55,
  "enrolled_at": "ISODate",
  "last_accessed_at": "ISODate"
}
```
**Indexes:** unique compound `(user_id, course_id)`

## 4. `documents`
Metadata for uploaded PDF files linked to a course.

```json
{
  "_id": "ObjectId",
  "course_id": "ObjectId -> courses",
  "uploaded_by": "ObjectId -> users",
  "original_filename": "neural_networks_notes.pdf",
  "stored_filename": "uuid_neural_networks_notes.pdf",
  "file_path": "../uploads/uuid_neural_networks_notes.pdf",
  "file_size_bytes": 1245120,
  "page_count": 18,
  "chunk_count": 32,
  "embedding_model": "text-embedding-3-small | local-keyword-fallback",
  "status": "processed | failed | processing",
  "error_message": null,
  "created_at": "ISODate"
}
```
**Indexes:** `course_id`, `uploaded_by`

## 5. `document_chunks`
Text chunks and vector embeddings used by the RAG pipeline.

```json
{
  "_id": "ObjectId",
  "document_id": "ObjectId -> documents",
  "course_id": "ObjectId -> courses",
  "filename": "neural_networks_notes.pdf",
  "page_number": 4,
  "chunk_index": 7,
  "text": "Gradient descent updates model weights iteratively...",
  "embedding": [0.0123, -0.0442, "..."],
  "token_count": 210,
  "created_at": "ISODate"
}
```
**Indexes:** `document_id`, `course_id`

## 6. `chat_sessions`
AI Tutor conversations with embedded message history and RAG citations.

```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId -> users",
  "course_id": "ObjectId | null",
  "title": "Backpropagation Intuition",
  "mode": "tutor | summarize | eli5 | exam_prep",
  "messages": [
    {
      "role": "user | assistant",
      "content": "Explain vanishing gradients simply.",
      "sources": [
        {
          "document_id": "...",
          "filename": "neural_networks_notes.pdf",
          "page_number": 9,
          "snippet": "When gradients propagate backwards...",
          "score": 0.87
        }
      ],
      "created_at": "ISODate"
    }
  ],
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```
**Indexes:** compound `(user_id, updated_at desc)`

## 7. `quizzes`
AI-generated multiple-choice quizzes.

```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId -> users",
  "course_id": "ObjectId | null",
  "document_id": "ObjectId | null",
  "title": "Neural Networks Quiz",
  "topic": "Neural Networks",
  "difficulty": "beginner | intermediate | advanced",
  "source_mode": "rag | topic",
  "questions": [
    {
      "id": "q1",
      "question": "Which activation function mitigates vanishing gradients?",
      "options": ["Sigmoid", "Tanh", "ReLU", "Step"],
      "correct_index": 2,
      "explanation": "ReLU keeps gradient equal to 1 for positive inputs.",
      "topic_tag": "Activations"
    }
  ],
  "created_at": "ISODate"
}
```
**Indexes:** `(user_id, created_at desc)`, `course_id`

## 8. `quiz_attempts`
Graded quiz submissions powering mastery analytics.

```json
{
  "_id": "ObjectId",
  "quiz_id": "ObjectId -> quizzes",
  "user_id": "ObjectId -> users",
  "course_id": "ObjectId | null",
  "quiz_title": "Neural Networks Quiz",
  "topic": "Neural Networks",
  "difficulty": "intermediate",
  "answers": [
    {
      "question_id": "q1",
      "selected_index": 2,
      "correct_index": 2,
      "is_correct": true,
      "topic_tag": "Activations"
    }
  ],
  "score_count": 4,
  "total_questions": 5,
  "score_percent": 80.0,
  "xp_earned": 120,
  "duration_seconds": 95,
  "submitted_at": "ISODate"
}
```
**Indexes:** `(user_id, submitted_at desc)`

## 9. `learning_events`
Append-only telemetry stream for time-series analytics dashboards.

```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId -> users",
  "course_id": "ObjectId | null",
  "event_type": "lesson_completed | quiz_completed | ai_chat | pdf_uploaded | course_enrolled",
  "minutes_spent": 25,
  "xp_earned": 40,
  "metadata": {},
  "created_at": "ISODate"
}
```
**Indexes:** compound `(user_id, created_at desc)`
