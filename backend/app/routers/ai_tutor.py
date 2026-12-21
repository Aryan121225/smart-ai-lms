from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.ai_engine.rag_pipeline import retrieve_relevant_chunks
from app.ai_engine.tutor_engine import generate_tutor_reply
from app.database.mongodb import get_database
from app.models.collections import Collections
from app.models.serializers import parse_object_id, serialize_doc
from app.schemas.ai import ChatRequest, ChatSessionUpdate
from app.services.auth_service import get_current_user, record_user_activity

router = APIRouter(prefix="/ai", tags=["AI Tutor"])


@router.get("/sessions")
async def list_sessions(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    sessions = (
        await db[Collections.CHAT_SESSIONS]
        .find({"user_id": current_user["_id"]})
        .sort("updated_at", -1)
        .to_list(length=50)
    )
    summaries = []
    for s in sessions:
        data = serialize_doc(s)
        data["message_count"] = len(s.get("messages", []))
        data.pop("messages", None)
        summaries.append(data)
    return {"sessions": summaries}


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    oid = parse_object_id(session_id, "session_id")
    session = await db[Collections.CHAT_SESSIONS].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    return {"session": serialize_doc(session)}


@router.patch("/sessions/{session_id}")
async def rename_session(
    session_id: str,
    payload: ChatSessionUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    oid = parse_object_id(session_id, "session_id")
    res = await db[Collections.CHAT_SESSIONS].update_one(
        {"_id": oid, "user_id": current_user["_id"]},
        {"$set": {"title": payload.title.strip(), "updated_at": datetime.now(timezone.utc)}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    updated = await db[Collections.CHAT_SESSIONS].find_one({"_id": oid})
    return {"session": serialize_doc(updated)}


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    oid = parse_object_id(session_id, "session_id")
    res = await db[Collections.CHAT_SESSIONS].delete_one({"_id": oid, "user_id": current_user["_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")


@router.post("/chat")
async def chat_with_tutor(
    payload: ChatRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    user_id: ObjectId = current_user["_id"]
    now = datetime.now(timezone.utc)

    session = None
    course_oid: Optional[ObjectId] = None
    course_title: Optional[str] = None

    if payload.session_id:
        s_oid = parse_object_id(payload.session_id, "session_id")
        session = await db[Collections.CHAT_SESSIONS].find_one({"_id": s_oid, "user_id": user_id})
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
        course_oid = session.get("course_id")

    if payload.course_id:
        course_oid = parse_object_id(payload.course_id, "course_id")

    if course_oid:
        course = await db[Collections.COURSES].find_one({"_id": course_oid})
        if course:
            course_title = course.get("title")

    # Retrieve RAG citations from uploaded PDFs
    sources = []
    if payload.use_rag:
        sources = await retrieve_relevant_chunks(
            db=db,
            query=payload.message,
            course_id=course_oid,
        )

    history = session.get("messages", []) if session else []
    reply_text, used_openai = await generate_tutor_reply(
        user_message=payload.message,
        history=history,
        sources=sources,
        mode=payload.mode,
        course_title=course_title,
    )

    citations = [
        {
            "document_id": s.get("document_id"),
            "filename": s.get("filename", "document.pdf"),
            "page_number": s.get("page_number", 1),
            "snippet": s.get("snippet", ""),
            "score": s.get("score", 0.0),
        }
        for s in sources
    ]

    user_msg = {"role": "user", "content": payload.message.strip(), "sources": [], "created_at": now}
    assistant_msg = {"role": "assistant", "content": reply_text, "sources": citations, "created_at": now}

    if session is None:
        title = payload.message.strip()[:56] + ("..." if len(payload.message.strip()) > 56 else "")
        new_doc = {
            "user_id": user_id,
            "course_id": course_oid,
            "title": title,
            "mode": payload.mode,
            "messages": [user_msg, assistant_msg],
            "created_at": now,
            "updated_at": now,
        }
        res = await db[Collections.CHAT_SESSIONS].insert_one(new_doc)
        session = await db[Collections.CHAT_SESSIONS].find_one({"_id": res.inserted_id})
    else:
        await db[Collections.CHAT_SESSIONS].update_one(
            {"_id": session["_id"]},
            {
                "$push": {"messages": {"$each": [user_msg, assistant_msg]}},
                "$set": {"mode": payload.mode, "course_id": course_oid, "updated_at": now},
            },
        )
        session = await db[Collections.CHAT_SESSIONS].find_one({"_id": session["_id"]})

    await record_user_activity(
        db=db,
        user_id=user_id,
        event_type="ai_chat",
        minutes_spent=4,
        xp_earned=10,
        course_id=course_oid,
        metadata={"mode": payload.mode, "citations": len(citations)},
    )

    return {
        "session": serialize_doc(session),
        "reply": serialize_doc(assistant_msg),
        "used_openai": used_openai,
    }
