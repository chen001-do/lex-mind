import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Query
from app.models.schemas import KnowledgeSearchRequest, KnowledgeDeleteRequest
from app.core.config import CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.vectorstore import (
    add_documents, delete_documents, list_documents, get_doc_count
)
from app.rag.loader import load_document
from app.rag.splitter import split_documents
from app.rag.retriever import search_knowledge
from app.common.logger import logger

router = APIRouter()


@router.get("/knowledge/list")
async def list_kb_documents(collection: str = Query(default="user_uploads")):
    """列出知识库文档"""
    valid = [CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER]
    if collection not in valid:
        collection = CHROMA_COLLECTION_USER
    docs = list_documents(collection)
    return {
        "collection": collection,
        "total": len(docs),
        "documents": docs
    }


@router.get("/knowledge/stats")
async def kb_stats():
    """知识库统计"""
    return {
        "builtin_laws": get_doc_count(CHROMA_COLLECTION_LAWS),
        "user_uploads": get_doc_count(CHROMA_COLLECTION_USER),
    }


@router.post("/knowledge/upload")
async def upload_to_kb(file: UploadFile = File(...)):
    """上传文档到用户知识库"""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".docx", ".doc", ".txt", ".md"):
        return {"success": False, "error": f"不支持的文件格式: {suffix}"}

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        docs = load_document(tmp_path)
        chunks = split_documents(docs)
        add_documents(CHROMA_COLLECTION_USER, chunks)

        os.unlink(tmp_path)
        return {
            "success": True,
            "filename": file.filename,
            "chunks": len(chunks),
            "collection": CHROMA_COLLECTION_USER,
        }
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return {"success": False, "error": str(e)}


@router.delete("/knowledge/delete")
async def delete_from_kb(req: KnowledgeDeleteRequest):
    """从知识库删除文档"""
    try:
        delete_documents(req.collection, req.doc_ids)
        return {"success": True, "deleted": len(req.doc_ids)}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/knowledge/search")
async def search_kb(req: KnowledgeSearchRequest):
    """纯知识库检索（不含LLM）"""
    docs = search_knowledge(req.query, req.collections, req.top_k)
    return {
        "query": req.query,
        "results": [
            {
                "content": doc.page_content,
                "metadata": doc.metadata
            }
            for doc in docs
        ]
    }
