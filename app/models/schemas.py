from typing import Optional, List

from pydantic import BaseModel

# --- 2. 数据模型 ---
class ChatRequest(BaseModel):
    message: str
    image_url: Optional[str] = None
    thread_id: str


# ---- 新增 ----
class KnowledgeSearchRequest(BaseModel):
    query: str
    collections: Optional[List[str]] = None
    top_k: int = 5


class DocumentAnalyzeRequest(BaseModel):
    file_name: str
    doc_type: str = "auto"


class DocumentAskRequest(BaseModel):
    file_name: str
    question: str


class KnowledgeDeleteRequest(BaseModel):
    doc_ids: List[str]
    collection: str = "user_uploads"