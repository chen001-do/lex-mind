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

# ── 进阶检索管线 ──
HYDE_ENABLED = True
HYDE_CACHE_TTL = 60  # HyDE 结果缓存秒数

RERANK_MODEL = os.getenv("RERANK_MODEL", "gte-rerank-v2")
RERANK_TOP_K = 5

SELF_RAG_MAX_ROUNDS = 2
SELF_RAG_CONFIDENCE_THRESHOLD = 3  # 1-5 scale，低于此值触发二轮检索
SELF_RAG_MODEL = os.getenv("SELF_RAG_MODEL", "qwen-plus")  # 反思用的模型

RETRIEVAL_FETCH_K = 20  # 粗排阶段召回量（之前 TOP_K=5 仅用于最终输出）

# ── 案例库 ──
LEGAL_CASES_DB = str(PROJECT_ROOT / "db" / "legal_cases.db")
