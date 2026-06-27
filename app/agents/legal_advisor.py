import os
import json
from pathlib import Path
import sqlite3
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_tavily import TavilySearch
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage, AIMessageChunk, AIMessage
from langchain_core.tools import tool
from app.core.config import (
    DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, LLM_MODEL,
    CHECKPOINT_DB,
)
from app.rag.retriever import search_knowledge, format_knowledge_context, search_knowledge_raw
from app.common.logger import logger
from app.tools.case_search import search_legal_cases
load_dotenv()

INTENT_NAMES = {
    "statute_lookup": "法条查询",
    "case_search": "案例检索",
    "legal_consult": "法律咨询",
    "document_draft": "文书辅助",
    "general": "通用咨询",
}

def _sse_event(event: str, data: str) -> str:
    """格式化 SSE 事件"""
    return f"event: {event}\ndata: {data}\n\n"

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# 搜索工具
web_search = TavilySearch(max_result=5, topic="general")

@tool
def search_law_knowledge(query: str) -> str:
    """搜索法律知识库，获取相关法条原文和司法解释。输入自然语言问题，返回相关法律条文。"""
    docs = search_knowledge(query)
    # 注入实体识别上下文
    from app.rag.self_rag import get_last_search_context
    ctx = get_last_search_context()
    result = format_knowledge_context(docs)
    if ctx:
        result = f"[检索上下文]\n{ctx}\n\n{result}"
    return result

# 初始化模型
model = init_chat_model(
    model=LLM_MODEL,
    model_provider="openai",
    base_url=DASHSCOPE_BASE_URL,
    api_key=DASHSCOPE_API_KEY,
)

# 连接sqlite
connection = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
checkpointer = SqliteSaver(connection)
checkpointer.setup()

# 创建会话管理表
connection.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        thread_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
""")
connection.commit()

SYSTEM_PROMPT = """你是「法智 LexMind」，一位专业的中国法律AI助手。

专业领域：
- 精通中国法律体系，包括但不限于：宪法、民法典、刑法、行政法、公司法、劳动合同法、知识产权法、诉讼法、经济法等
- 熟悉法律逻辑、裁判规则和最高人民法院司法解释
- 能够进行法条原文引用和法律分析

工具使用指南：
- **search_law_knowledge**: 搜索法律知识库，获取法条原文和司法解释。系统会自动进行多轮检索以确保召回质量
- **search_legal_cases**: 搜索法律案例库，查找类似判例的参考结论和法律依据。遇到需要了解司法实践和裁判倾向的问题时优先调用
- **web_search**: 搜索互联网获取最新政策动态、新闻事件、学术观点等实时信息。仅在知识库和案例库信息不足或需要最新资讯时使用

检索策略：
- 优先使用 search_law_knowledge 检索法条原文
- 涉及具体纠纷类型时，同步调用 search_legal_cases 了解裁判实践
- 如果检索结果不充分，系统会自动改写查询词进行补充检索
- 对不确定的问题明确表示不确定，建议咨询执业律师

行为准则：
- 按「事实梳理→法律适用→分析推理→结论」的逻辑展开分析
- 严格区分「法律明确规定」「司法解释」「裁判实践」「学理观点」
- 引用法条时标明法律名称和条款编号
- 引用案例时说明案由和裁判要点

回答格式：
1. 📜 **相关法条**（标明法律+条款编号+原文引用。若未找到则说明）
2. ⚖️ **法律分析**（基于事实和法律的推理过程，可引用类似案例）
3. ✅ **结论/建议**
4. ⚠️ **免责声明**：本回答由AI生成，仅供参考，不构成法律意见。涉及重要法律事务请咨询执业律师。"""

agent = create_agent(
    model=model,
    tools=[search_law_knowledge, search_legal_cases, web_search],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer,
)


def _is_new_thread(thread_id: str) -> bool:
    """检查是否为新会话"""
    row = connection.execute(
        "SELECT 1 FROM sessions WHERE thread_id = ?", (thread_id,)
    ).fetchone()
    return row is None


def _upsert_session(thread_id: str, title: str):
    """创建或更新会话记录"""
    connection.execute(
        """INSERT INTO sessions (thread_id, title, created_at, updated_at)
           VALUES (?, ?, datetime('now','localtime'), datetime('now','localtime'))
           ON CONFLICT(thread_id) DO UPDATE SET
           title = excluded.title,
           updated_at = datetime('now','localtime')""",
        (thread_id, title[:80])
    )
    connection.commit()


def list_sessions() -> list[dict]:
    """列出所有会话"""
    rows = connection.execute(
        "SELECT thread_id, title, created_at, updated_at FROM sessions ORDER BY updated_at DESC"
    ).fetchall()
    return [
        {"thread_id": r[0], "title": r[1], "created_at": r[2], "updated_at": r[3]}
        for r in rows
    ]


def delete_session(thread_id: str):
    """删除会话及其消息"""
    clear_legal_session(thread_id)
    connection.execute("DELETE FROM sessions WHERE thread_id = ?", (thread_id,))
    connection.commit()


async def legal_chat(prompt: str, image: str, thread_id: str):
    """法律问答 - 流式对话，包含检索过程实时推送"""
    logger.info(f"[法律咨询]: {prompt}, thread_id: {thread_id}")
    if _is_new_thread(thread_id):
        _upsert_session(thread_id, prompt)
    else:
        connection.execute(
            "UPDATE sessions SET updated_at = datetime('now','localtime') WHERE thread_id = ?",
            (thread_id,)
        )
        connection.commit()

    # ── 阶段 1：意图识别 ──
    from app.nlp.intent import recognize_intent
    intent_result = recognize_intent(prompt)
    intent_name = INTENT_NAMES.get(intent_result.get("intent", ""), "法律咨询")
    yield _sse_event("status", json.dumps({
        "phase": "intent",
        "message": f"识别意图: {intent_name}",
        "confidence": intent_result.get("confidence", 0),
        "sub_category": intent_result.get("sub_category", ""),
    }, ensure_ascii=False))

    # ── 阶段 2：实体提取 ──
    from app.nlp.entity import extract_entities
    entities = extract_entities(prompt)
    if entities.get("case_type") or entities.get("law_names"):
        detail_parts = []
        if entities.get("case_type"):
            detail_parts.append(f"案由: {entities['case_type']}")
        if entities.get("law_names"):
            detail_parts.append(f"涉及: {', '.join(entities['law_names'])}")
        if entities.get("statute_refs"):
            detail_parts.append(f"法条: {', '.join(entities['statute_refs'])}")
        yield _sse_event("status", json.dumps({
            "phase": "entities",
            "message": "提取法律实体",
            "detail": " | ".join(detail_parts),
            "keywords": entities.get("keywords", []),
        }, ensure_ascii=False))

    # ── 阶段 3：初始知识库检索 ──
    yield _sse_event("status", json.dumps({"phase": "searching", "message": "检索知识库中..."}, ensure_ascii=False))

    try:
        # 执行检索（触发 HyDE+Rerank+Self-RAG 管线）
        docs = search_knowledge(prompt)

        if docs:
            sources = []
            for d in docs:
                source_name = (d.metadata.get("source", "") or "").replace("\\", "/").split("/")[-1]
                sources.append({
                    "source": source_name[:80],
                    "statute": d.metadata.get("statute_ref", "")[:60],
                    "snippet": d.page_content[:200].replace("\n", " "),
                })
            yield _sse_event("sources", json.dumps(sources, ensure_ascii=False))
            yield _sse_event("status", json.dumps({
                "phase": "found",
                "message": f"找到 {len(docs)} 条相关法条，正在生成回答..."
            }, ensure_ascii=False))
        else:
            yield _sse_event("status", json.dumps({"phase": "notfound", "message": "知识库中未找到直接匹配，尝试联网搜索..."}, ensure_ascii=False))
    except Exception as e:
        logger.warning(f"Pre-retrieval error: {e}")
        yield _sse_event("status", json.dumps({"phase": "error", "message": f"检索异常: {e}"}, ensure_ascii=False))

    # ── 阶段 4：Agent 流式回答 ──
    try:
        if not image or image.strip() == "":
            message = HumanMessage(content=prompt)
        else:
            message = HumanMessage(content=[
                {"type": "image", "url": image},
                {"type": "text", "text": prompt}
            ])

        for chunk, metadata in agent.stream(
            {"messages": [message]},
            {"configurable": {"thread_id": thread_id}},
            stream_mode="messages"
        ):
            if isinstance(chunk, AIMessageChunk) and chunk.content:
                yield _sse_event("content", json.dumps({"text": chunk.content}, ensure_ascii=False))

    except Exception as e:
        logger.error(f"\n[错误]: {str(e)}")
        yield _sse_event("error", json.dumps({"message": "抱歉，系统出现了一些问题，请稍后重试。"}, ensure_ascii=False))

    yield _sse_event("done", "{}")


def clear_legal_session(thread_id: str):
    """清空法律问答会话"""
    logger.info(f"清空法律会话, thread_id: {thread_id}")
    checkpointer.delete_thread(thread_id)


def get_legal_messages(thread_id: str) -> list[dict[str, str]]:
    """获取法律问答历史消息"""
    logger.info(f"获取法律历史消息, thread_id: {thread_id}")
    checkpoint = checkpointer.get({"configurable": {"thread_id": thread_id}})
    if not checkpoint:
        return []
    channel_values = checkpoint.get("channel_values")
    if not channel_values:
        return []
    messages = channel_values.get("messages", [])
    if not messages:
        return []
    result = []
    for msg in messages:
        if not msg.content:
            continue
        if isinstance(msg, HumanMessage):
            result.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage):
            result.append({"role": "assistant", "content": msg.content})
    return result
