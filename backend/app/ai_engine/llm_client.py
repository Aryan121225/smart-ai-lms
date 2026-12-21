import json
import logging
from typing import Dict, List, Optional

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Thin async wrapper around the OpenAI API with graceful fallback signaling."""

    def __init__(self) -> None:
        self._client: Optional[AsyncOpenAI] = None

    @property
    def is_configured(self) -> bool:
        return settings.openai_configured

    def _get_client(self) -> AsyncOpenAI:
        if not self.is_configured:
            raise RuntimeError("OPENAI_API_KEY is not configured in .env.")
        if self._client is None:
            self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.strip())
        return self._client

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: int = 1200,
    ) -> str:
        client = self._get_client()
        response = await client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=messages,
            temperature=settings.OPENAI_TEMPERATURE if temperature is None else temperature,
            max_tokens=max_tokens,
        )
        return (response.choices[0].message.content or "").strip()

    async def json_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> dict:
        client = self._get_client()
        response = await client.chat.completions.create(
            model=settings.OPENAI_CHAT_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
        raw = (response.choices[0].message.content or "{}").strip()
        return json.loads(raw)

    async def create_embeddings(self, texts: List[str], batch_size: int = 64) -> List[List[float]]:
        if not texts:
            return []
        client = self._get_client()
        vectors: List[List[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = [t.replace("\n", " ").strip()[:8000] for t in texts[i : i + batch_size]]
            resp = await client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=batch,
            )
            ordered = sorted(resp.data, key=lambda item: item.index)
            vectors.extend([item.embedding for item in ordered])
        return vectors


llm_client = LLMClient()
