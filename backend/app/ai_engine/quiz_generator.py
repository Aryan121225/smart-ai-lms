import logging
from typing import Dict, List, Optional

from app.ai_engine.llm_client import llm_client

logger = logging.getLogger(__name__)


async def generate_quiz_questions(
    topic: str,
    difficulty: str,
    num_questions: int,
    sources: List[Dict],
    course_title: Optional[str] = None,
) -> Dict:
    """Generate structured multiple-choice quiz JSON via OpenAI (with safe fallback)."""
    if not llm_client.is_configured:
        return _fallback_quiz(topic, difficulty, num_questions, course_title)

    context_text = ""
    if sources:
        snippets = [
            f"[{s['filename']}, p.{s['page_number']}]: {s['text']}"
            for s in sources[:6]
        ]
        context_text = "Ground questions strictly in these course excerpts:\n" + "\n\n".join(snippets)
    else:
        context_text = f"No PDF context provided. Generate rigorous questions on the topic: {topic}."

    system_prompt = (
        "You are an expert educational assessment designer. "
        "Return ONLY a valid JSON object matching this exact structure:\n"
        "{\n"
        '  "title": "Short Quiz Title",\n'
        '  "questions": [\n'
        "    {\n"
        '      "id": "q1",\n'
        '      "question": "Clear question text?",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "correct_index": 0,\n'
        '      "explanation": "Concise explanation of why this option is correct.",\n'
        '      "topic_tag": "1-3 word concept tag"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Rules:\n"
        "- Each question must have exactly 4 distinct options.\n"
        "- `correct_index` must be an integer 0, 1, 2, or 3.\n"
        "- Vary `correct_index` across questions.\n"
        "- Avoid trick questions; focus on conceptual understanding."
    )

    user_prompt = (
        f"Create a {difficulty}-level multiple-choice quiz with exactly {num_questions} questions "
        f"about \"{topic}\""
        + (f" for the course \"{course_title}\"." if course_title else ".")
        + f"\n\n{context_text}"
    )

    try:
        data = await llm_client.json_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.35,
            max_tokens=2200,
        )
        questions = _sanitize_questions(data.get("questions", []), topic)
        if not questions:
            return _fallback_quiz(topic, difficulty, num_questions, course_title)
        return {
            "title": str(data.get("title") or f"{topic} Quiz").strip()[:120],
            "questions": questions[:num_questions],
            "used_openai": True,
        }
    except Exception as exc:
        logger.warning("OpenAI quiz generation failed; using fallback quiz: %s", exc)
        return _fallback_quiz(topic, difficulty, num_questions, course_title)


def _sanitize_questions(raw_questions: List[Dict], fallback_topic: str) -> List[Dict]:
    cleaned: List[Dict] = []
    for idx, q in enumerate(raw_questions, start=1):
        if not isinstance(q, dict):
            continue
        question_text = str(q.get("question", "")).strip()
        options = [str(opt).strip() for opt in (q.get("options") or [])][:4]
        if not question_text or len(options) != 4:
            continue
        try:
            correct_idx = int(q.get("correct_index", 0))
        except (TypeError, ValueError):
            correct_idx = 0
        correct_idx = max(0, min(3, correct_idx))
        cleaned.append(
            {
                "id": f"q{idx}",
                "question": question_text,
                "options": options,
                "correct_index": correct_idx,
                "explanation": str(q.get("explanation") or "Review the core concept behind this question.").strip(),
                "topic_tag": str(q.get("topic_tag") or fallback_topic).strip()[:40],
            }
        )
    return cleaned


def _fallback_quiz(
    topic: str,
    difficulty: str,
    num_questions: int,
    course_title: Optional[str],
) -> Dict:
    display_topic = topic or course_title or "Smart AI LMS Concepts"
    bank = [
        {
            "question": f"What is the primary benefit of breaking {display_topic} into modular sub-concepts?",
            "options": [
                "It eliminates the need to practice",
                "It improves comprehension and long-term retention",
                "It removes all prerequisite knowledge",
                "It guarantees instant mastery without feedback",
            ],
            "correct_index": 1,
            "explanation": "Chunking complex material reduces cognitive load and strengthens memory recall.",
            "topic_tag": "Core Concepts",
        },
        {
            "question": f"When applying {display_topic} in practice, which habit best prevents common errors?",
            "options": [
                "Skipping validation and testing steps",
                "Memorizing definitions without examples",
                "Testing assumptions with concrete feedback loops",
                "Working only with default settings blindly",
            ],
            "correct_index": 2,
            "explanation": "Systematic testing and feedback expose misconceptions early.",
            "topic_tag": "Applied Practice",
        },
        {
            "question": f"Which strategy is most effective for mastering {display_topic} at an {difficulty} level?",
            "options": [
                "Active recall and spaced repetition quizzes",
                "Passive re-reading once without notes",
                "Avoiding difficult edge cases",
                "Ignoring mistakes from past attempts",
            ],
            "correct_index": 0,
            "explanation": "Active recall paired with spaced repetition consistently outperforms passive review.",
            "topic_tag": "Study Strategy",
        },
        {
            "question": "In a RAG-enhanced LMS, why are PDF documents split into overlapping chunks?",
            "options": [
                "To increase file size on disk",
                "To preserve context across chunk boundaries during retrieval",
                "To avoid storing embeddings",
                "To hide source page numbers from students",
            ],
            "correct_index": 1,
            "explanation": "Overlap ensures ideas spanning chunk edges remain intact for similarity search.",
            "topic_tag": "RAG Architecture",
        },
        {
            "question": "How does analytics-driven feedback improve learning outcomes?",
            "options": [
                "By highlighting weak topic tags for targeted review",
                "By removing course progress tracking",
                "By replacing all assessments with slides",
                "By locking users out of completed lessons",
            ],
            "correct_index": 0,
            "explanation": "Pinpointing weak topics directs study time where it creates the highest impact.",
            "topic_tag": "Learning Analytics",
        },
    ]
    questions = []
    for idx in range(min(num_questions, max(3, len(bank)))):
        item = bank[idx % len(bank)]
        questions.append({"id": f"q{idx + 1}", **item})
    return {
        "title": f"{display_topic} (Demo Quiz)",
        "questions": questions,
        "used_openai": False,
    }
