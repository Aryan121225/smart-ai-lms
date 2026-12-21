import logging
from typing import Dict, List, Optional, Tuple

from app.ai_engine.llm_client import llm_client

logger = logging.getLogger(__name__)

MODE_INSTRUCTIONS = {
    "tutor": (
        "Act as a supportive, Socratic AI tutor. Explain concepts clearly step-by-step, "
        "use concrete examples, and end with one short follow-up check-in question."
    ),
    "summarize": (
        "Produce a crisp, structured summary using bullet points, key definitions, "
        "and a 1-sentence takeaway at the end."
    ),
    "eli5": (
        "Explain the concept as if to a curious beginner using intuitive everyday analogies, "
        "short sentences, and minimal jargon."
    ),
    "exam_prep": (
        "Focus on high-yield exam takeaways, common pitfalls, key formulas/terms, "
        "and include 2 quick self-test questions at the bottom."
    ),
}


def _build_context_block(sources: List[Dict]) -> str:
    if not sources:
        return "No uploaded PDF context matched this question. Answer using accurate subject knowledge and note that no course PDF citation was used."
    lines = ["Use the following retrieved PDF excerpts as primary grounding. Cite them inline as [filename, p.X]:"]
    for idx, src in enumerate(sources, start=1):
        lines.append(
            f"\n--- Source {idx}: [{src['filename']}, p.{src['page_number']}] ---\n{src['text']}"
        )
    return "\n".join(lines)


async def generate_tutor_reply(
    user_message: str,
    history: List[Dict],
    sources: List[Dict],
    mode: str = "tutor",
    course_title: Optional[str] = None,
) -> Tuple[str, bool]:
    """Return (assistant_reply, used_openai_api)."""
    mode_prompt = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["tutor"])
    course_ctx = f"Course focus: {course_title}." if course_title else "Course focus: General study."

    system_prompt = (
        "You are Smart AI LMS Tutor, an expert academic assistant inside a Learning Management System. "
        f"{course_ctx}\n"
        f"{mode_prompt}\n"
        "Use clean Markdown formatting (headings, bullet lists, bold key terms, code blocks when helpful). "
        "Do not fabricate PDF citations—only cite sources provided below.\n\n"
        f"{_build_context_block(sources)}"
    )

    if not llm_client.is_configured:
        return _offline_fallback_reply(user_message, sources, mode, course_title), False

    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for msg in history[-8:]:
        if msg.get("role") in ("user", "assistant") and msg.get("content"):
            messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    try:
        reply = await llm_client.chat_completion(messages, max_tokens=1100)
        return reply, True
    except Exception as exc:
        logger.warning("OpenAI tutor completion failed: %s", exc)
        return (
            "I couldn't reach the OpenAI API right now. Please verify your `OPENAI_API_KEY` and quota in `.env`.\n\n"
            + _offline_fallback_reply(user_message, sources, mode, course_title),
            False,
        )


def _offline_fallback_reply(
    user_message: str,
    sources: List[Dict],
    mode: str,
    course_title: Optional[str],
) -> str:
    header = (
        f"**[Demo Mode — Set `OPENAI_API_KEY` in `.env` for live GPT responses]**\n\n"
        f"Mode: `{mode}`"
        + (f" | Course: **{course_title}**" if course_title else "")
        + f"\n\nYou asked: *\"{user_message}\"*\n\n"
    )
    if sources:
        bullets = "\n".join(
            f"- **[{s['filename']}, p.{s['page_number']}]** *(score: {s['score']})*: {s['snippet']}"
            for s in sources
        )
        return (
            header
            + "Here are the most relevant excerpts retrieved from your uploaded course PDFs via the RAG pipeline:\n\n"
            + bullets
            + "\n\nOnce `OPENAI_API_KEY` is configured, I will synthesize these excerpts into a tailored, step-by-step explanation."
        )
    return (
        header
        + "No matching PDF chunks were found yet. Upload a PDF inside **Courses → Course Materials**, "
        "and add your `OPENAI_API_KEY` in `.env` to unlock full GPT-powered tutoring with vector citations."
    )
