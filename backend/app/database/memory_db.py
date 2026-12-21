"""Lightweight async in-memory MongoDB-compatible store for local dev when MongoDB is offline.

Real MongoDB (via Motor) is always preferred when reachable at MONGODB_URL.
This adapter exists solely so all 6 LMS modules run end-to-end without blocking on local setup.
"""

import copy
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from bson import ObjectId


@dataclass
class InsertOneResult:
    inserted_id: ObjectId


@dataclass
class InsertManyResult:
    inserted_ids: List[ObjectId]


@dataclass
class UpdateResult:
    matched_count: int
    modified_count: int


@dataclass
class DeleteResult:
    deleted_count: int


def _match_value(doc_val: Any, cond: Any) -> bool:
    if isinstance(cond, dict):
        for op, expected in cond.items():
            if op == "$in":
                if isinstance(doc_val, list):
                    if not any(v in expected for v in doc_val):
                        return False
                elif doc_val not in expected:
                    return False
            elif op == "$gte":
                if doc_val is None or doc_val < expected:
                    return False
            elif op == "$lte":
                if doc_val is None or doc_val > expected:
                    return False
            elif op == "$regex":
                flags = re.IGNORECASE if "i" in str(cond.get("$options", "")) else 0
                pattern = re.compile(str(expected), flags)
                if isinstance(doc_val, list):
                    if not any(pattern.search(str(item)) for item in doc_val):
                        return False
                elif not pattern.search(str(doc_val or "")):
                    return False
            elif op == "$options":
                continue
        return True
    if isinstance(doc_val, list):
        return cond in doc_val
    return doc_val == cond


def _matches_filter(doc: dict, mongo_filter: Optional[dict]) -> bool:
    if not mongo_filter:
        return True
    for key, expected in mongo_filter.items():
        if key == "$or":
            if not any(_matches_filter(doc, sub) for sub in expected):
                return False
        else:
            if not _match_value(doc.get(key), expected):
                return False
    return True


def _apply_update(doc: dict, update: dict) -> None:
    if "$set" in update:
        for k, v in update["$set"].items():
            doc[k] = copy.deepcopy(v)
    if "$inc" in update:
        for k, v in update["$inc"].items():
            doc[k] = (doc.get(k) or 0) + v
    if "$push" in update:
        for k, v in update["$push"].items():
            arr = doc.setdefault(k, [])
            if isinstance(v, dict) and "$each" in v:
                arr.extend(copy.deepcopy(v["$each"]))
            else:
                arr.append(copy.deepcopy(v))


class MemoryCursor:
    def __init__(self, docs: List[dict]) -> None:
        self._docs = docs
        self._limit: Optional[int] = None

    def sort(self, field: str, direction: int = 1) -> "MemoryCursor":
        reverse = direction < 0
        self._docs.sort(key=lambda d: (d.get(field) is None, d.get(field)), reverse=reverse)
        return self

    def limit(self, count: int) -> "MemoryCursor":
        self._limit = count
        return self

    async def to_list(self, length: Optional[int] = None) -> List[dict]:
        cap = self._limit if self._limit is not None else length
        sliced = self._docs[:cap] if cap is not None else self._docs
        return [copy.deepcopy(d) for d in sliced]


class MemoryAggregateCursor:
    def __init__(self, docs: List[dict]) -> None:
        self._docs = docs

    async def to_list(self, length: Optional[int] = None) -> List[dict]:
        sliced = self._docs[:length] if length is not None else self._docs
        return [copy.deepcopy(d) for d in sliced]


class MemoryCollection:
    def __init__(self, name: str) -> None:
        self.name = name
        self._docs: List[dict] = []

    async def create_index(self, *args, **kwargs) -> str:
        return "memory_index"

    async def count_documents(self, mongo_filter: Optional[dict] = None) -> int:
        return sum(1 for d in self._docs if _matches_filter(d, mongo_filter))

    async def find_one(self, mongo_filter: Optional[dict] = None) -> Optional[dict]:
        for d in self._docs:
            if _matches_filter(d, mongo_filter):
                return copy.deepcopy(d)
        return None

    def find(self, mongo_filter: Optional[dict] = None) -> MemoryCursor:
        matched = [d for d in self._docs if _matches_filter(d, mongo_filter)]
        return MemoryCursor(matched)

    async def insert_one(self, doc: dict) -> InsertOneResult:
        stored = copy.deepcopy(doc)
        if "_id" not in stored:
            stored["_id"] = ObjectId()
        self._docs.append(stored)
        return InsertOneResult(inserted_id=stored["_id"])

    async def insert_many(self, docs: List[dict]) -> InsertManyResult:
        ids: List[ObjectId] = []
        for doc in docs:
            res = await self.insert_one(doc)
            ids.append(res.inserted_id)
        return InsertManyResult(inserted_ids=ids)

    async def update_one(self, mongo_filter: dict, update: dict) -> UpdateResult:
        for d in self._docs:
            if _matches_filter(d, mongo_filter):
                _apply_update(d, update)
                return UpdateResult(matched_count=1, modified_count=1)
        return UpdateResult(matched_count=0, modified_count=0)

    async def delete_one(self, mongo_filter: dict) -> DeleteResult:
        for idx, d in enumerate(self._docs):
            if _matches_filter(d, mongo_filter):
                self._docs.pop(idx)
                return DeleteResult(deleted_count=1)
        return DeleteResult(deleted_count=0)

    async def delete_many(self, mongo_filter: dict) -> DeleteResult:
        kept = [d for d in self._docs if not _matches_filter(d, mongo_filter)]
        deleted = len(self._docs) - len(kept)
        self._docs = kept
        return DeleteResult(deleted_count=deleted)

    def aggregate(self, pipeline: List[dict]) -> MemoryAggregateCursor:
        rows = list(self._docs)
        for stage in pipeline:
            if "$match" in stage:
                rows = [d for d in rows if _matches_filter(d, stage["$match"])]
            elif "$group" in stage:
                spec = stage["$group"]
                id_expr = spec.get("_id")
                groups: Dict[Any, List[dict]] = defaultdict(list)
                for row in rows:
                    if isinstance(id_expr, str) and id_expr.startswith("$"):
                        key = row.get(id_expr[1:])
                    else:
                        key = id_expr
                    groups[key].append(row)
                aggregated: List[dict] = []
                for key, group_rows in groups.items():
                    out_row: dict = {"_id": key}
                    for field, agg in spec.items():
                        if field == "_id":
                            continue
                        if isinstance(agg, dict) and "$sum" in agg:
                            expr = agg["$sum"]
                            if expr == 1:
                                out_row[field] = len(group_rows)
                            elif isinstance(expr, str) and expr.startswith("$"):
                                col = expr[1:]
                                out_row[field] = sum(int(r.get(col) or 0) for r in group_rows)
                    aggregated.append(out_row)
                rows = aggregated
        return MemoryAggregateCursor(rows)


class MemoryDatabase:
    """Drop-in async database facade for local development fallback."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._collections: Dict[str, MemoryCollection] = {}

    def __getitem__(self, collection_name: str) -> MemoryCollection:
        if collection_name not in self._collections:
            self._collections[collection_name] = MemoryCollection(collection_name)
        return self._collections[collection_name]
