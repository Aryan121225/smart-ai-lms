import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.ai_engine.rag_pipeline import chunk_pages, embed_chunks, extract_pdf_pages
from app.config import settings
from app.models.collections import Collections
from app.models.serializers import parse_object_id, serialize_doc
from app.services.auth_service import record_user_activity

logger = logging.getLogger(__name__)


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", Path(name).name)
    return cleaned or "document.pdf"


async def upload_and_index_pdf(
    db: AsyncIOMotorDatabase,
    file: UploadFile,
    course_id: Optional[str],
    user: dict,
) -> dict:
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported for RAG indexing.",
        )

    course_oid: Optional[ObjectId] = None
    if course_id:
        course_oid = parse_object_id(course_id, "course_id")
        exists = await db[Collections.COURSES].find_one({"_id": course_oid})
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced course not found.")

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded PDF file is empty.")
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"PDF exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    safe_name = _safe_filename(filename)
    stored_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
    dest_path = settings.resolved_upload_dir / stored_name
    dest_path.write_bytes(raw_bytes)

    now = datetime.now(timezone.utc)
    doc_record = {
        "course_id": course_oid,
        "uploaded_by": user["_id"],
        "original_filename": filename,
        "stored_filename": stored_name,
        "file_path": str(dest_path),
        "file_size_bytes": len(raw_bytes),
        "page_count": 0,
        "chunk_count": 0,
        "embedding_model": "pending",
        "status": "processing",
        "error_message": None,
        "created_at": now,
    }
    insert_res = await db[Collections.DOCUMENTS].insert_one(doc_record)
    doc_oid = insert_res.inserted_id

    try:
        pages = extract_pdf_pages(dest_path)
        chunks = chunk_pages(pages)
        chunks, embedding_model = await embed_chunks(chunks)

        chunk_docs = [
            {
                "document_id": doc_oid,
                "course_id": course_oid,
                "filename": filename,
                "page_number": ch["page_number"],
                "chunk_index": ch["chunk_index"],
                "text": ch["text"],
                "embedding": ch.get("embedding", []),
                "token_count": ch.get("token_count", 0),
                "created_at": now,
            }
            for ch in chunks
        ]
        if chunk_docs:
            await db[Collections.DOCUMENT_CHUNKS].insert_many(chunk_docs)

        await db[Collections.DOCUMENTS].update_one(
            {"_id": doc_oid},
            {
                "$set": {
                    "page_count": len(pages),
                    "chunk_count": len(chunk_docs),
                    "embedding_model": embedding_model,
                    "status": "processed",
                }
            },
        )
        await record_user_activity(
            db=db,
            user_id=user["_id"],
            event_type="pdf_uploaded",
            minutes_spent=5,
            xp_earned=25,
            course_id=course_oid,
            metadata={"filename": filename, "chunks": len(chunk_docs)},
        )
    except Exception as exc:
        logger.exception("Failed to process PDF %s", filename)
        await db[Collections.DOCUMENTS].update_one(
            {"_id": doc_oid},
            {"$set": {"status": "failed", "error_message": str(exc)[:300]}},
        )

    final_doc = await db[Collections.DOCUMENTS].find_one({"_id": doc_oid})
    return serialize_doc(final_doc)


async def list_documents(
    db: AsyncIOMotorDatabase,
    course_id: Optional[str] = None,
) -> List[dict]:
    query: dict = {}
    if course_id:
        query["course_id"] = parse_object_id(course_id, "course_id")
    docs = await db[Collections.DOCUMENTS].find(query).sort("created_at", -1).to_list(length=200)
    return [serialize_doc(d) for d in docs]


async def delete_document(db: AsyncIOMotorDatabase, document_id: str, user: dict) -> None:
    doc_oid = parse_object_id(document_id, "document_id")
    doc = await db[Collections.DOCUMENTS].find_one({"_id": doc_oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    if user.get("role") not in ("admin", "instructor") and doc.get("uploaded_by") != user["_id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this document.")

    raw_path = doc.get("file_path") or ""
    if raw_path:
        file_path = Path(raw_path)
        if file_path.is_file():
            try:
                file_path.unlink()
            except OSError as exc:
                logger.warning("Could not remove PDF file %s: %s", file_path, exc)

    await db[Collections.DOCUMENT_CHUNKS].delete_many({"document_id": doc_oid})
    await db[Collections.DOCUMENTS].delete_one({"_id": doc_oid})
