# app/core/config.py
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# DashScope
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")

# LLM
LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")

# ChromaDB
CHROMA_PERSIST_DIR = str(PROJECT_ROOT / "db" / "chroma")
CHROMA_COLLECTION_LAWS = "builtin_laws"
CHROMA_COLLECTION_USER = "user_uploads"

# RAG
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100
RETRIEVAL_TOP_K = 5

# SQLite checkpoint
CHECKPOINT_DB = str(PROJECT_ROOT / "db" / "personal_chief.db")

# Builtin laws
BUILTIN_LAWS_DIR = str(PROJECT_ROOT / "builtin_laws")
