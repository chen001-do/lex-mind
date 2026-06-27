# app/rag/retriever.py
from langchain_core.documents import Document as LCDocument
from app.core.config import RETRIEVAL_TOP_K, CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.vectorstore import get_collection


def search_knowledge_raw(
    query: str,
    collections: list[str] | None = None,
    top_k: int = RETRIEVAL_TOP_K,
) -> list[LCDocument]:
    """
    原始向量相似度检索（不经 HyDE/Rerank/Self-RAG）。
    用于 Self-RAG 内部环节调用。
    """
    if collections is None:
        collections = [CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER]

    all_docs = []
    for col_name in collections:
        vecstore = get_collection(col_name)
        if vecstore._collection.count() == 0:
            continue
        docs = vecstore.similarity_search(query, k=top_k)
        for doc in docs:
            doc.metadata["collection"] = col_name
        all_docs.extend(docs)

    all_docs.sort(key=lambda d: d.metadata.get("score", 0), reverse=True)
    return all_docs[:top_k]


def search_knowledge(
    query: str,
    collections: list[str] | None = None,
    top_k: int = RETRIEVAL_TOP_K,
) -> list[LCDocument]:
    """
    进阶检索管线：HyDE → 粗排 → Rerank → Self-RAG 多轮。
    保留 top_k 参数兼容旧调用方。
    """
    from app.rag.self_rag import multi_round_search
    docs = multi_round_search(query, collections)
    return docs[:top_k]


def format_knowledge_context(docs: list[LCDocument]) -> str:
    """将检索到的文档格式化为LLM上下文"""
    if not docs:
        return "（知识库中未找到相关内容）"

    parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "未知来源")
        statute = doc.metadata.get("statute_ref", "")
        header = f"【参考资料 {i}】来源: {source}"
        if statute:
            header += f" | 法条: {statute}"
        parts.append(f"{header}\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)
