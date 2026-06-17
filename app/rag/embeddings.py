# app/rag/embeddings.py
from typing import List
from dashscope import TextEmbedding
from langchain_core.embeddings import Embeddings
from app.core.config import DASHSCOPE_API_KEY, EMBEDDING_MODEL


class DashScopeEmbeddings(Embeddings):
    """LangChain-compatible embedding wrapper for DashScope TextEmbedding."""

    def __init__(
        self,
        model: str = EMBEDDING_MODEL,
        api_key: str | None = DASHSCOPE_API_KEY,
    ):
        self.model = model
        self.api_key = api_key

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents using DashScope."""
        embeddings: List[List[float]] = []
        for text in texts:
            resp = TextEmbedding.call(
                model=self.model,
                input=text,
                api_key=self.api_key,
            )
            if resp.status_code != 200:
                raise RuntimeError(
                    f"DashScope embedding failed: {resp.code} - {resp.message}"
                )
            embeddings.append(resp.output["embeddings"][0]["embedding"])
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query using DashScope."""
        resp = TextEmbedding.call(
            model=self.model,
            input=text,
            api_key=self.api_key,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"DashScope embedding failed: {resp.code} - {resp.message}"
            )
        return resp.output["embeddings"][0]["embedding"]


embedding_model = DashScopeEmbeddings()
