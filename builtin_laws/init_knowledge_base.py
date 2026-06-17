"""初始化内置法律知识库 — 将 builtin_laws/ 目录下的法律文本向量化并存入 ChromaDB"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rag.loader import load_document
from app.rag.splitter import split_documents
from app.rag.vectorstore import add_documents, clear_collection, get_doc_count
from app.core.config import CHROMA_COLLECTION_LAWS, BUILTIN_LAWS_DIR
from app.common.logger import logger, setup_logging

def init():
    setup_logging()
    logger.info("=== 初始化内置法律知识库 ===")
    clear_collection(CHROMA_COLLECTION_LAWS)

    law_dir = Path(BUILTIN_LAWS_DIR)
    if not law_dir.exists():
        logger.error(f"法律文本目录不存在: {law_dir}")
        return

    txt_files = sorted(law_dir.glob("*.txt"))
    txt_files = [f for f in txt_files if f.name not in ("init_knowledge_base.py", "README.txt")]

    if not txt_files:
        logger.warning("未找到任何 .txt 法律文本文件")
        logger.info("请将法律文本 .txt 文件放入 builtin_laws/ 目录后重新运行")
        return

    total_chunks = 0
    for txt_file in txt_files:
        try:
            logger.info(f"处理: {txt_file.name}")
            docs = load_document(str(txt_file))
            chunks = split_documents(docs)
            add_documents(CHROMA_COLLECTION_LAWS, chunks)
            total_chunks += len(chunks)
            logger.info(f"  -> {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"  -> 失败: {e}")

    logger.info(f"=== 完成, 共 {total_chunks} chunks ===")
    logger.info(f"Collection count: {get_doc_count(CHROMA_COLLECTION_LAWS)}")

if __name__ == "__main__":
    init()
