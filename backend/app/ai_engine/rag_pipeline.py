import logging
import math
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pypdf import PdfReader

from app.ai_engine.llm_client import llm_client
from app.config import settings
from app.models.collections import Collections

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[a-zA-Z0-9]{2,}")
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "you", "your", "can", "will", "into",
    "about", "what", "when", "where", "which", "how", "why", "who", "all",
    "any", "our", "out", "use", "used", "using", "also", "than", "then",
}


def extract_pdf_pages(file_path: Path) -> List[Tuple[int, str]]:
    """Extract non-empty text per 1-indexed page from a PDF file."""
    reader = PdfReader(str(file_path))
    pages: List[Tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception as exc:
            logger.warning("Failed extracting page %s from %s: %s", idx, file_path.name, exc)
            text = ""
        # Normalize excessive whitespace while preserving sentence boundaries
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if text:
            pages.append((idx, text))
    return pages


def chunk_pages(
    pages: List[Tuple[int, str]],
    chunk_size: int = None,
    overlap: int = None,
) -> List[Dict]:
    """Split extracted PDF pages into overlapping chunks while keeping page metadata."""
    chunk_size = chunk_size or settings.RAG_CHUNK_SIZE
    overlap = overlap or settings.RAG_CHUNK_OVERLAP
    step = max(chunk_size - overlap, 100)

    chunks: List[Dict] = []
    chunk_index = 0
    for page_num, text in pages:
        if len(text) <= chunk_size:
            chunks.append(
                {
                    "page_number": page_num,
                    "chunk_index": chunk_index,
                    "text": text,
                    "token_count": max(1, len(text.split())),
                }
            )
            chunk_index += 1
            continue

        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            # Prefer breaking on a sentence or space near the end of the chunk
            if end < len(text):
                split_at = max(text.rfind(". ", start, end), text.rfind("\n", start, end))
                if split_at > start + int(chunk_size * 0.6):
                    end = split_at + 1
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    {
                        "page_number": page_num,
                        "chunk_index": chunk_index,
                        "text": piece,
                        "token_count": max(1, len(piece.split())),
                    }
                )
                chunk_index += 1
            if end >= len(text):
                break
            start = max(start + step, end - overlap)
    return chunks


async def embed_chunks(chunks: List[Dict]) -> Tuple[List[Dict], str]:
    """Attach OpenAI embeddings to chunks, falling back cleanly if API key is unset."""
    if not chunks:
        return chunks, "none"
    if not llm_client.is_configured:
        for ch in chunks:
            ch["embedding"] = []
        return chunks, "local-keyword-fallback"

    try:
        texts = [ch["text"] for ch in chunks]
        vectors = await llm_client.create_embeddings(texts)
        for ch, vec in zip(chunks, vectors):
            ch["embedding"] = vec
        return chunks, settings.OPENAI_EMBEDDING_MODEL
    except Exception as exc:
        logger.warning("OpenAI embeddings failed; falling back to keyword retrieval: %s", exc)
        for ch in chunks:
            ch["embedding"] = []
        return chunks, "local-keyword-fallback"


def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    denom = norm_a * norm_b
    if denom == 0.0:
        return 0.0
    return float(dot / denom)


def _lexical_score(query: str, text: str) -> float:
    q_tokens = [t.lower() for t in _WORD_RE.findall(query) if t.lower() not in _STOPWORDS]
    t_tokens = [t.lower() for t in _WORD_RE.findall(text) if t.lower() not in _STOPWORDS]
    if not q_tokens or not t_tokens:
        return 0.0
    q_counts = Counter(q_tokens)
    t_counts = Counter(t_tokens)
    overlap = sum(min(count, t_counts.get(tok, 0)) for tok, count in q_counts.items())
    return round(overlap / (len(q_tokens) ** 0.5 * (len(t_tokens) ** 0.25)), 4)


async def retrieve_relevant_chunks(
    db: AsyncIOMotorDatabase,
    query: str,
    course_id: Optional[ObjectId] = None,
    document_id: Optional[ObjectId] = None,
    top_k: int = None,
) -> List[Dict]:
    """Retrieve top-K relevant PDF chunks using vector similarity (or lexical fallback)."""
    top_k = top_k or settings.RAG_TOP_K
    mongo_filter: Dict = {}
    if document_id is not None:
        mongo_filter["document_id"] = document_id
    elif course_id is not None:
        mongo_filter["course_id"] = course_id

    cursor = db[Collections.DOCUMENT_CHUNKS].find(mongo_filter).limit(500)
    chunks = await cursor.to_list(length=500)
    if not chunks:
        return []

    query_embedding: Optional[List[float]] = None
    has_chunk_embeddings = any(bool(ch.get("embedding")) for ch in chunks)
    if has_chunk_embeddings and llm_client.is_configured:
        try:
            query_embedding = (await llm_client.create_embeddings([query]))[0]
        except Exception as exc:
            logger.warning("Query embedding failed, using lexical fallback: %s", exc)
            query_embedding = None

    scored: List[Tuple[float, Dict]] = []
    for ch in chunks:
        chunk_vec = ch.get("embedding") or []
        if query_embedding and chunk_vec and len(chunk_vec) == len(query_embedding):
            score = _cosine_similarity(query_embedding, chunk_vec)
        else:
            score = _lexical_score(query, ch.get("text", ""))
        scored.append((score, ch))

    scored.sort(key=lambda item: item[0], reverse=True)
    results: List[Dict] = []
    for score, ch in scored[:top_k]:
        if score <= 0 and len(results) > 0:
            continue
        snippet = ch.get("text", "").strip()
        if len(snippet) > 320:
            snippet = snippet[:317] + "..."
        results.append(
            {
                "document_id": str(ch["document_id"]),
                "course_id": str(ch["course_id"]) if ch.get("course_id") else None,
                "filename": ch.get("filename", "course_material.pdf"),
                "page_number": int(ch.get("page_number", 1)),
                "text": ch.get("text", ""),
                "snippet": snippet,
                "score": round(float(score), 3),
            }
        )
    return results
