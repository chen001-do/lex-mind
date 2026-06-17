# app/rag/loader.py
import os
from langchain_core.documents import Document as LCDocument


def load_document(file_path: str) -> list[LCDocument]:
    """根据扩展名加载PDF/Word/txt/md文档，返回Document列表"""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        from pypdf2 import PdfReader
        reader = PdfReader(file_path)
        texts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                texts.append(t)
        full = "\n".join(texts)
        if not full.strip():
            raise ValueError("PDF 文件无法提取文本，可能是扫描件")
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    elif ext in (".docx", ".doc"):
        from docx import Document as DocxDocument
        doc = DocxDocument(file_path)
        full = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    elif ext == ".md":
        with open(file_path, encoding="utf-8") as f:
            full = f.read()
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    elif ext == ".txt":
        with open(file_path, encoding="utf-8") as f:
            full = f.read()
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    else:
        raise ValueError(f"不支持的文件格式: {ext}")
