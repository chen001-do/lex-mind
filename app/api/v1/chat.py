from fastapi import APIRouter
from app.models.schemas import ChatRequest
from app.agents.legal_advisor import (
    legal_chat, get_legal_messages, clear_legal_session,
    list_sessions, delete_session,
)
from fastapi.responses import StreamingResponse

router = APIRouter()

@router.post("/chat/stream")
async def chat_endpoint(request: ChatRequest):
    """法律问答 - 流式对话"""
    return StreamingResponse(
        legal_chat(request.message, request.image_url, request.thread_id),
        media_type="text/event-stream"
    )

@router.get("/chat/messages")
async def get_chat_messages(thread_id: str):
    """获取历史消息"""
    messages = get_legal_messages(thread_id)
    return {"messages": messages}

@router.delete("/chat/messages")
async def clear_chat_messages(thread_id: str):
    """清空会话"""
    clear_legal_session(thread_id)
    return {"success": True}

@router.get("/chat/sessions")
async def get_sessions():
    """获取所有会话列表"""
    sessions = list_sessions()
    return {"sessions": sessions}

@router.delete("/chat/sessions/{thread_id}")
async def del_session(thread_id: str):
    """删除指定会话及其消息"""
    delete_session(thread_id)
    return {"success": True}