from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.ai_engine.rag_pipeline import retrieve_relevant_chunks
from app.database.mongodb import get_database
from app.models.serializers import parse_object_id
from app.schemas.ai import DocumentSearchRequest
from app.services import document_service
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/documents", tags=["Documents & RAG"])


@router.get("")
async def get_documents(
    course_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    docs = await document_service.list_documents(db=db, course_id=course_id)
    return {"documents": docs}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    course_id: Optional[str] = Form(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    doc = await document_service.upload_and_index_pdf(
        db=db,
        file=file,
        course_id=course_id or None,
        user=current_user,
    )
    return {"document": doc}


@router.post("/search")
async def search_documents(
    payload: DocumentSearchRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    course_oid = parse_object_id(payload.course_id, "course_id") if payload.course_id else None
    results = await retrieve_relevant_chunks(
        db=db,
        query=payload.query,
        course_id=course_oid,
        top_k=payload.top_k,
    )
    return {"results": results}


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    await document_service.delete_document(db=db, document_id=document_id, user=current_user)
