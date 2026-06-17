import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from app.models.schemas import DocumentAnalyzeRequest, DocumentAskRequest
from app.agents.document_analyzer import analyze_document, ask_document
from app.rag.loader import load_document

router = APIRouter()

# 内存缓存最近分析的文档内容
_doc_cache: dict[str, str] = {}


@router.post("/document/analyze")
async def analyze(file: UploadFile = File(...), doc_type: str = Form(default="auto")):
    """上传并分析法律文档"""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".docx", ".doc", ".txt", ".md"):
        return StreamingResponse(
            iter(["不支持的文件格式"]), media_type="text/event-stream"
        )

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        docs = load_document(tmp_path)
        full_text = docs[0].page_content
        _doc_cache[file.filename] = full_text

        os.unlink(tmp_path)

        return StreamingResponse(
            analyze_document(full_text, doc_type),
            media_type="text/event-stream"
        )
    except Exception as e:
        return StreamingResponse(
            iter([f"分析失败: {str(e)}"]),
            media_type="text/event-stream"
        )


@router.post("/document/ask")
async def ask(req: DocumentAskRequest):
    """针对已分析的文档提问"""
    doc_content = _doc_cache.get(req.file_name, "")
    if not doc_content:
        return StreamingResponse(
            iter(["请先上传并分析该文档"]),
            media_type="text/event-stream"
        )
    return StreamingResponse(
        ask_document(doc_content, req.question),
        media_type="text/event-stream"
    )
