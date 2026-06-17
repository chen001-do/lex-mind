# app/rag/vectorstore.py
import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document as LCDocument
from app.core.config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.embeddings import embedding_model
from app.common.logger import logger

def get_collection(collection_name: str) -> Chroma:
    """获取或创建 ChromaDB collection 对应的 LangChain Chroma wrapper"""
    return Chroma(
        collection_name=collection_name,
        embedding_function=embedding_model,
        persist_directory=CHROMA_PERSIST_DIR,
    )

def add_documents(collection_name: str, docs: list[LCDocument]) -> None:
    """批量添加文档到指定 collection"""
    vecstore = get_collection(collection_name)
    vecstore.add_documents(docs)
    logger.info(f"Added {len(docs)} chunks to collection '{collection_name}'")

def delete_documents(collection_name: str, doc_ids: list[str]) -> None:
    """按ID删除文档"""
    vecstore = get_collection(collection_name)
    vecstore.delete(ids=doc_ids)
    logger.info(f"Deleted {len(doc_ids)} docs from '{collection_name}'")

def get_doc_count(collection_name: str) -> int:
    """获取collection中的文档数量"""
    vecstore = get_collection(collection_name)
    return vecstore._collection.count()

def list_documents(collection_name: str) -> list[dict]:
    """列出collection中所有文档的元信息"""
    vecstore = get_collection(collection_name)
    result = vecstore._collection.get()
    docs = []
    if result["ids"]:
        for i, doc_id in enumerate(result["ids"]):
            meta = result["metadatas"][i] if result["metadatas"] else {}
            docs.append({
                "id": doc_id,
                "source": meta.get("source", "unknown"),
                "statute_ref": meta.get("statute_ref", ""),
                "chunk_id": meta.get("chunk_id", i),
            })
    return docs

def clear_collection(collection_name: str) -> None:
    """清空collection"""
    client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    try:
        client.delete_collection(collection_name)
        logger.info(f"Deleted collection '{collection_name}'")
    except Exception:
        pass
