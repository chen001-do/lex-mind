# app/rag/retriever.py
from langchain_core.documents import Document as LCDocument
from app.core.config import RETRIEVAL_TOP_K, CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.vectorstore import get_collection


def search_knowledge(
    query: str,
    collections: list[str] | None = None,
    top_k: int = RETRIEVAL_TOP_K,
) -> list[LCDocument]:
    """
    在指定collection中检索相关法律知识。
    返回按相关度排序的Document列表。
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

    # 按相关度排序（相似度高的在前）
    all_docs.sort(key=lambda d: d.metadata.get("score", 0), reverse=True)
    return all_docs[:top_k]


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
