import logging
from datetime import datetime, timedelta, timezone

import bcrypt
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.collections import Collections

logger = logging.getLogger(__name__)


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


async def seed_sample_data(db: AsyncIOMotorDatabase) -> None:
    """Populate realistic starter users, courses, enrollments, and analytics events."""
    existing_users = await db[Collections.USERS].count_documents({})
    if existing_users > 0:
        return

    now = datetime.now(timezone.utc)
    today_str = now.date().isoformat()

    instructor_doc = {
        "full_name": "Dr. Maya Patel",
        "email": "instructor@smartlms.ai",
        "hashed_password": _hash_password("Instructor123!"),
        "role": "instructor",
        "bio": "AI researcher and full-stack systems educator.",
        "learning_goal": "Build interactive, RAG-powered learning experiences.",
        "xp": 1850,
        "level": 6,
        "streak_days": 14,
        "last_active_date": today_str,
        "is_active": True,
        "created_at": now - timedelta(days=60),
        "updated_at": now,
    }
    student_doc = {
        "full_name": "Alex Rivera",
        "email": "student@smartlms.ai",
        "hashed_password": _hash_password("Student123!"),
        "role": "student",
        "bio": "Computer Science learner exploring AI, Python, and modern web engineering.",
        "learning_goal": "Master Applied Machine Learning and FastAPI in 6 weeks.",
        "xp": 620,
        "level": 4,
        "streak_days": 5,
        "last_active_date": today_str,
        "is_active": True,
        "created_at": now - timedelta(days=20),
        "updated_at": now,
    }

    inst_res = await db[Collections.USERS].insert_one(instructor_doc)
    stud_res = await db[Collections.USERS].insert_one(student_doc)
    instructor_id = inst_res.inserted_id
    student_id = stud_res.inserted_id

    sample_courses = [
        {
            "title": "Applied Machine Learning",
            "description": "Learn supervised and unsupervised learning, feature engineering, model evaluation, and deployment workflows.",
            "category": "Artificial Intelligence",
            "difficulty": "intermediate",
            "instructor_id": instructor_id,
            "instructor_name": instructor_doc["full_name"],
            "tags": ["python", "machine-learning", "scikit-learn", "evaluation"],
            "estimated_hours": 14,
            "thumbnail_gradient": "from-indigo-500 to-violet-600",
            "is_published": True,
            "enrollment_count": 1,
            "modules": [
                {
                    "id": "ml_mod_1",
                    "title": "Foundations of ML",
                    "lessons": [
                        {
                            "id": "ml_les_1",
                            "title": "Supervised vs Unsupervised Learning",
                            "content": "Understand labeled vs unlabeled datasets, regression, classification, clustering, and real-world use cases.",
                            "duration_minutes": 25,
                        },
                        {
                            "id": "ml_les_2",
                            "title": "Train/Validation/Test Splits & Bias-Variance",
                            "content": "Prevent data leakage and overfitting using cross-validation, regularization, and proper evaluation splits.",
                            "duration_minutes": 30,
                        },
                    ],
                },
                {
                    "id": "ml_mod_2",
                    "title": "Core Algorithms & Evaluation",
                    "lessons": [
                        {
                            "id": "ml_les_3",
                            "title": "Decision Trees, Random Forests & Boosting",
                            "content": "Compare tree ensembles, impurity metrics (Gini/Entropy), bagging vs boosting, and hyperparameter tuning.",
                            "duration_minutes": 40,
                        },
                        {
                            "id": "ml_les_4",
                            "title": "Precision, Recall, F1 & ROC-AUC",
                            "content": "Choose the right metric for imbalanced classification problems and interpret confusion matrices.",
                            "duration_minutes": 25,
                        },
                    ],
                },
            ],
            "created_at": now - timedelta(days=30),
            "updated_at": now - timedelta(days=2),
        },
        {
            "title": "Modern FastAPI & MongoDB Systems",
            "description": "Architect production async APIs with FastAPI, Pydantic v2, JWT auth, Motor MongoDB drivers, and clean layering.",
            "category": "Backend Engineering",
            "difficulty": "intermediate",
            "instructor_id": instructor_id,
            "instructor_name": instructor_doc["full_name"],
            "tags": ["fastapi", "mongodb", "python", "jwt", "async"],
            "estimated_hours": 10,
            "thumbnail_gradient": "from-emerald-500 to-teal-600",
            "is_published": True,
            "enrollment_count": 1,
            "modules": [
                {
                    "id": "fa_mod_1",
                    "title": "Async API Design",
                    "lessons": [
                        {
                            "id": "fa_les_1",
                            "title": "FastAPI Routers, Dependencies & Lifespan",
                            "content": "Organize scalable FastAPI services with modular routers, DI, and async lifespan hooks.",
                            "duration_minutes": 25,
                        },
                        {
                            "id": "fa_les_2",
                            "title": "MongoDB Schema Modeling & Indexing",
                            "content": "Decide when to embed vs reference documents in MongoDB and build compound indexes for fast queries.",
                            "duration_minutes": 35,
                        },
                    ],
                },
                {
                    "id": "fa_mod_2",
                    "title": "Security & Production Readiness",
                    "lessons": [
                        {
                            "id": "fa_les_3",
                            "title": "JWT Authentication & RBAC",
                            "content": "Hash passwords with bcrypt, issue signed JWTs, and enforce role-based route protection.",
                            "duration_minutes": 30,
                        },
                    ],
                },
            ],
            "created_at": now - timedelta(days=25),
            "updated_at": now - timedelta(days=1),
        },
        {
            "title": "LLM Apps & RAG Engineering",
            "description": "Build grounded AI tutors using PDF extraction, chunking, OpenAI embeddings, cosine retrieval, and prompt engineering.",
            "category": "Generative AI",
            "difficulty": "advanced",
            "instructor_id": instructor_id,
            "instructor_name": instructor_doc["full_name"],
            "tags": ["openai", "rag", "embeddings", "llm", "prompts"],
            "estimated_hours": 12,
            "thumbnail_gradient": "from-fuchsia-500 to-purple-600",
            "is_published": True,
            "enrollment_count": 0,
            "modules": [
                {
                    "id": "rag_mod_1",
                    "title": "Document Ingestion & Embeddings",
                    "lessons": [
                        {
                            "id": "rag_les_1",
                            "title": "PDF Parsing & Overlapping Chunking",
                            "content": "Extract clean page text from PDFs and split documents into semantically coherent overlapping chunks.",
                            "duration_minutes": 30,
                        },
                        {
                            "id": "rag_les_2",
                            "title": "Vector Similarity & Top-K Retrieval",
                            "content": "Compute cosine similarity between query and chunk embeddings and attach source page citations.",
                            "duration_minutes": 35,
                        },
                    ],
                },
                {
                    "id": "rag_mod_2",
                    "title": "Grounded Generation & Evaluation",
                    "lessons": [
                        {
                            "id": "rag_les_3",
                            "title": "Hallucination Guardrails & Structured JSON Quizzes",
                            "content": "Use system prompts, temperature tuning, and JSON schema outputs to build reliable AI tutors and quizzes.",
                            "duration_minutes": 35,
                        },
                    ],
                },
            ],
            "created_at": now - timedelta(days=18),
            "updated_at": now - timedelta(days=1),
        },
        {
            "title": "React.js & Tailwind UI Mastery",
            "description": "Create responsive, accessible dashboards and SaaS interfaces using React hooks, Axios services, Recharts, and Tailwind CSS.",
            "category": "Frontend Engineering",
            "difficulty": "beginner",
            "instructor_id": instructor_id,
            "instructor_name": instructor_doc["full_name"],
            "tags": ["react", "tailwind", "vite", "ui", "charts"],
            "estimated_hours": 8,
            "thumbnail_gradient": "from-sky-500 to-blue-600",
            "is_published": True,
            "enrollment_count": 0,
            "modules": [
                {
                    "id": "fe_mod_1",
                    "title": "Component Architecture",
                    "lessons": [
                        {
                            "id": "fe_les_1",
                            "title": "Reusable Cards, Layouts & Responsive Sidebars",
                            "content": "Compose clean React layouts with Tailwind utility classes and mobile-first navigation.",
                            "duration_minutes": 25,
                        },
                        {
                            "id": "fe_les_2",
                            "title": "Connecting React to FastAPI with Axios",
                            "content": "Manage auth tokens cleanly with Context API and Axios request/response interceptors.",
                            "duration_minutes": 30,
                        },
                    ],
                },
            ],
            "created_at": now - timedelta(days=14),
            "updated_at": now - timedelta(days=1),
        },
    ]

    inserted_courses = await db[Collections.COURSES].insert_many(sample_courses)
    ml_course_id = inserted_courses.inserted_ids[0]
    fa_course_id = inserted_courses.inserted_ids[1]

    # Seed starter indexed PDF knowledge base so RAG search & AI Tutor citations work immediately
    sample_doc_res = await db[Collections.DOCUMENTS].insert_one(
        {
            "course_id": ml_course_id,
            "uploaded_by": instructor_id,
            "original_filename": "ml_foundations_guide.pdf",
            "stored_filename": "seeded_ml_foundations_guide.pdf",
            "file_path": "",
            "file_size_bytes": 184320,
            "page_count": 3,
            "chunk_count": 3,
            "embedding_model": "local-keyword-fallback",
            "status": "processed",
            "error_message": None,
            "created_at": now - timedelta(days=10),
        }
    )
    sample_doc_id = sample_doc_res.inserted_id
    await db[Collections.DOCUMENT_CHUNKS].insert_many(
        [
            {
                "document_id": sample_doc_id,
                "course_id": ml_course_id,
                "filename": "ml_foundations_guide.pdf",
                "page_number": 1,
                "chunk_index": 0,
                "text": (
                    "Supervised learning trains models on labeled input-output pairs for tasks like "
                    "classification and regression. Unsupervised learning discovers hidden structure "
                    "such as clusters or principal components without target labels."
                ),
                "embedding": [],
                "token_count": 33,
                "created_at": now - timedelta(days=10),
            },
            {
                "document_id": sample_doc_id,
                "course_id": ml_course_id,
                "filename": "ml_foundations_guide.pdf",
                "page_number": 2,
                "chunk_index": 1,
                "text": (
                    "Overfitting happens when a model achieves very high training accuracy but poor "
                    "validation accuracy because it memorizes noise. Regularization (L1/L2), dropout, "
                    "cross-validation, and simpler model capacity reduce variance and improve generalization."
                ),
                "embedding": [],
                "token_count": 37,
                "created_at": now - timedelta(days=10),
            },
            {
                "document_id": sample_doc_id,
                "course_id": ml_course_id,
                "filename": "ml_foundations_guide.pdf",
                "page_number": 3,
                "chunk_index": 2,
                "text": (
                    "For imbalanced classification where false negatives are costly, recall and F1-score "
                    "are far more informative than raw accuracy. Precision measures positive prediction "
                    "correctness while recall measures how many actual positives the model caught."
                ),
                "embedding": [],
                "token_count": 38,
                "created_at": now - timedelta(days=10),
            },
        ]
    )

    # Enroll demo student in 2 courses with realistic progress
    await db[Collections.ENROLLMENTS].insert_many(
        [
            {
                "user_id": student_id,
                "course_id": ml_course_id,
                "completed_lesson_ids": ["ml_les_1", "ml_les_2"],
                "progress_percent": 50.0,
                "study_minutes": 85,
                "enrolled_at": now - timedelta(days=12),
                "last_accessed_at": now - timedelta(hours=6),
            },
            {
                "user_id": student_id,
                "course_id": fa_course_id,
                "completed_lesson_ids": ["fa_les_1"],
                "progress_percent": 33.3,
                "study_minutes": 40,
                "enrolled_at": now - timedelta(days=7),
                "last_accessed_at": now - timedelta(days=1),
            },
        ]
    )

    # Seed a sample quiz and attempt so Analytics looks rich immediately
    quiz_doc = {
        "user_id": student_id,
        "course_id": ml_course_id,
        "document_id": None,
        "title": "ML Foundations Checkpoint",
        "topic": "Machine Learning Foundations",
        "difficulty": "intermediate",
        "source_mode": "topic",
        "questions": [
            {
                "id": "q1",
                "question": "Which type of learning uses labeled input-output pairs during training?",
                "options": ["Clustering", "Supervised learning", "Reinforcement learning", "Dimensionality reduction"],
                "correct_index": 1,
                "explanation": "Supervised learning maps input features to known target labels.",
                "topic_tag": "Supervised Learning",
            },
            {
                "id": "q2",
                "question": "High training accuracy with poor validation accuracy typically indicates:",
                "options": ["Underfitting", "Data normalization", "Overfitting", "Ideal bias-variance tradeoff"],
                "correct_index": 2,
                "explanation": "Overfitting happens when a model memorizes training noise and generalizes poorly.",
                "topic_tag": "Bias-Variance",
            },
            {
                "id": "q3",
                "question": "Which metric is best when false negatives are very costly in an imbalanced dataset?",
                "options": ["Accuracy", "Recall", "Training loss", "R-squared"],
                "correct_index": 1,
                "explanation": "Recall measures the proportion of actual positives correctly identified.",
                "topic_tag": "Evaluation Metrics",
            },
            {
                "id": "q4",
                "question": "Random Forests reduce variance primarily by combining:",
                "options": ["Deep sequential boosting trees", "Multiple bagged decision trees", "Linear SVM layers", "PCA components"],
                "correct_index": 1,
                "explanation": "Bagging trains independent trees on bootstrapped samples and aggregates their predictions.",
                "topic_tag": "Ensembles",
            },
        ],
        "created_at": now - timedelta(days=3),
    }
    quiz_res = await db[Collections.QUIZZES].insert_one(quiz_doc)

    await db[Collections.QUIZ_ATTEMPTS].insert_one(
        {
            "quiz_id": quiz_res.inserted_id,
            "user_id": student_id,
            "course_id": ml_course_id,
            "quiz_title": quiz_doc["title"],
            "topic": quiz_doc["topic"],
            "difficulty": quiz_doc["difficulty"],
            "answers": [
                {"question_id": "q1", "selected_index": 1, "correct_index": 1, "is_correct": True, "topic_tag": "Supervised Learning"},
                {"question_id": "q2", "selected_index": 2, "correct_index": 2, "is_correct": True, "topic_tag": "Bias-Variance"},
                {"question_id": "q3", "selected_index": 0, "correct_index": 1, "is_correct": False, "topic_tag": "Evaluation Metrics"},
                {"question_id": "q4", "selected_index": 1, "correct_index": 1, "is_correct": True, "topic_tag": "Ensembles"},
            ],
            "score_count": 3,
            "total_questions": 4,
            "score_percent": 75.0,
            "xp_earned": 110,
            "duration_seconds": 124,
            "submitted_at": now - timedelta(days=2),
        }
    )

    # Seed 7 days of realistic learning events for the student's dashboard chart
    daily_minutes = [20, 35, 15, 45, 30, 50, 40]
    events = []
    for offset, mins in enumerate(reversed(daily_minutes)):
        ts = now - timedelta(days=offset, hours=2)
        events.append(
            {
                "user_id": student_id,
                "course_id": ml_course_id if offset % 2 == 0 else fa_course_id,
                "event_type": "lesson_completed" if offset % 2 == 0 else "ai_chat",
                "minutes_spent": mins,
                "xp_earned": 35 if offset % 2 == 0 else 15,
                "metadata": {"seeded": True},
                "created_at": ts,
            }
        )
    events.append(
        {
            "user_id": student_id,
            "course_id": ml_course_id,
            "event_type": "quiz_completed",
            "minutes_spent": 15,
            "xp_earned": 110,
            "metadata": {"score_percent": 75.0},
            "created_at": now - timedelta(days=2),
        }
    )
    await db[Collections.LEARNING_EVENTS].insert_many(events)

    logger.info("Seeded sample users, courses, enrollments, quiz, and learning events.")
