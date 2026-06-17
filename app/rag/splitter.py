# app/rag/splitter.py
import re
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from app.core.config import CHUNK_SIZE, CHUNK_OVERLAP


def create_legal_splitter() -> RecursiveCharacterTextSplitter:
    """创建适合中文法律文本的分块器"""
    separators = [
        r"\n(?=第[一二三四五六七八九十百千]+[章节]|\n第[一二三四五六七八九十百千]+条)",
        r"\n\n",
        r"\n",
        r"。",
        r"；",
        r"，",
        r" ",
        "",
    ]
    return RecursiveCharacterTextSplitter(
        separators=separators,
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        is_separator_regex=True,
    )


def split_documents(docs: list[LCDocument]) -> list[LCDocument]:
    """将文档按法律文本特征分块"""
    splitter = create_legal_splitter()
    chunks = splitter.split_documents(docs)
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i
        # 尝试提取法条编号
        law_match = re.search(r'第[一二三四五六七八九十百千]+条', chunk.page_content[:100])
        if law_match:
            chunk.metadata["statute_ref"] = law_match.group()
    return chunks
