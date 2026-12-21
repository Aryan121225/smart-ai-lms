from datetime import datetime
from typing import Any, Optional

from bson import ObjectId
from fastapi import HTTPException, status


def parse_object_id(value: str, field_name: str = "id") -> ObjectId:
    """Validate and parse a MongoDB ObjectId string."""
    if not ObjectId.is_valid(value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {field_name}: '{value}'",
        )
    return ObjectId(value)


def to_str_id(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, ObjectId):
        return str(value)
    return str(value)


def serialize_doc(doc: Optional[dict]) -> Optional[dict]:
    """Convert MongoDB ObjectIds and datetimes cleanly for JSON responses."""
    if doc is None:
        return None
    out: dict = {}
    for key, val in doc.items():
        if key == "_id":
            out["id"] = str(val)
        elif isinstance(val, ObjectId):
            out[key] = str(val)
        elif isinstance(val, datetime):
            out[key] = val.isoformat()
        elif isinstance(val, list):
            out[key] = [
                serialize_doc(item)
                if isinstance(item, dict)
                else (str(item) if isinstance(item, ObjectId) else (item.isoformat() if isinstance(item, datetime) else item))
                for item in val
            ]
        elif isinstance(val, dict):
            out[key] = serialize_doc(val)
        else:
            out[key] = val
    return out
