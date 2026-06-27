# app/rag/self_rag.py
import json
from dashscope import Generation
from langchain_core.documents import Document as LCDocument
from app.core.config import (
    DASHSCOPE_API_KEY, SELF_RAG_MODEL,
    SELF_RAG_MAX_ROUNDS, SELF_RAG_CONFIDENCE_THRESHOLD,
    RETRIEVAL_FETCH_K, RETRIEVAL_TOP_K, RERANK_TOP_K,
)
from app.rag.hyde import generate_hypothetical_answer
from app.rag.reranker import rerank
from app.common.logger import logger

EVALUATE_PROMPT = """你是一位检索质量评估专家。评估以下检索结果是否能充分回答用户的法律问题。

用户问题：{query}

检索到的法律文档：
{docs_text}

请按JSON格式输出评估结果（仅输出JSON，不要其他文字）：
{{"confidence": <1-5的整数>, "missing": "<缺少的信息描述，如充分则填'无'>"}}

评分标准：
1 = 完全不相关，无法回答
2 = 部分相关但严重缺失关键内容
3 = 基本可用，可给出初步回答
4 = 信息较充分
5 = 非常充分，法条+分析+案例齐全"""

REWRITE_PROMPT = """你是一位法律检索专家。原始查询未能检索到足够的信息。

原始查询：{query}
缺失的信息：{missing}

请改写查询词，使其更精确、更专业化，能够更好地检索到法律条文。输出改写的查询词（不要加引号，直接输出查询文本）："""


def evaluate_retrieval(
    query: str,
    docs: list[str],
    model: str = SELF_RAG_MODEL,
) -> dict:
    """
    评估检索结果是否充分。
    返回 {"confidence": int 1-5, "missing": str}
    """
    if not docs:
        return {"confidence": 1, "missing": "未检索到任何相关文档"}

    docs_text = "\n---\n".join(
        f"[{i+1}] {doc[:500]}" for i, doc in enumerate(docs)
    )

    prompt = EVALUATE_PROMPT.format(query=query, docs_text=docs_text)

    try:
        resp = Generation.call(
            model=model,
            api_key=DASHSCOPE_API_KEY,
            prompt=prompt,
            result_format="message",
            max_tokens=256,
            temperature=0.1,
        )
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content.strip()
            content = content.strip().lstrip("```json").rstrip("```").strip()
            result = json.loads(content)
            confidence = max(1, min(5, int(result.get("confidence", 3))))
            missing = result.get("missing", "无")
            return {"confidence": confidence, "missing": missing}
        else:
            logger.warning(f"Self-RAG evaluation failed: {resp.code} - {resp.message}")
    except Exception as e:
        logger.warning(f"Self-RAG evaluation error: {e}")

    return {"confidence": 3, "missing": "评估失败，使用默认置信度"}


def rewrite_query(original_query: str, missing_info: str) -> str:
    """根据缺失信息改写/扩展查询词"""
    if not missing_info or missing_info == "无":
        return original_query

    prompt = REWRITE_PROMPT.format(query=original_query, missing=missing_info)

    try:
        resp = Generation.call(
            model=SELF_RAG_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=prompt,
            result_format="message",
            max_tokens=128,
            temperature=0.3,
        )
        if resp.status_code == 200:
            rewritten = resp.output.choices[0].message.content.strip()
            if rewritten:
                return rewritten
    except Exception as e:
        logger.warning(f"Query rewrite error: {e}")

    return original_query


# 存储最近一次查询增强的上下文（供外部使用）
_last_search_context: str = ""


def get_last_search_context() -> str:
    return _last_search_context


def multi_round_search(
    query: str,
    collections: list[str] | None = None,
    max_rounds: int = SELF_RAG_MAX_ROUNDS,
) -> list[LCDocument]:
    """
    多轮检索编排：意图识别+实体提取 → HyDE → 粗排 → Rerank → 评估 → 可能改写重试。
    最多 max_rounds 轮。
    """
    global _last_search_context
    from app.rag.retriever import search_knowledge_raw

    if collections is None:
        from app.core.config import CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
        collections = [CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER]

    # 用户输入处理：意图识别 + 实体提取
    from app.nlp.query_enhancer import enhance_query
    enhanced = enhance_query(query)
    _last_search_context = enhanced.get("search_context", "")

    # 使用增强后的查询词进行检索（实体+关键词+原始查询）
    search_query = enhanced.get("enhanced", query)

    all_docs: list[LCDocument] = []
    seen_content: set[str] = set()
    current_query = search_query

    for round_num in range(1, max_rounds + 1):
        hyde_context = enhanced.get("search_context", "")
        hyde_query = (
            generate_hypothetical_answer(current_query, context=hyde_context)
            if round_num == 1
            else current_query
        )

        docs = search_knowledge_raw(hyde_query, collections, top_k=RETRIEVAL_FETCH_K)

        if not docs:
            if round_num == 1:
                current_query = search_query
                continue
            break

        doc_texts = [d.page_content for d in docs]
        ranked = rerank(current_query, doc_texts, top_k=RERANK_TOP_K)

        top_docs = [docs[idx] for idx, _ in ranked]

        new_docs = []
        for d in top_docs:
            if d.page_content not in seen_content:
                seen_content.add(d.page_content)
                new_docs.append(d)
        all_docs.extend(new_docs)

        eval_result = evaluate_retrieval(query, [d.page_content for d in all_docs])

        if eval_result["confidence"] >= SELF_RAG_CONFIDENCE_THRESHOLD:
            break

        if round_num < max_rounds and eval_result["missing"] != "无":
            current_query = rewrite_query(query, eval_result["missing"])
            logger.info(f"Self-RAG round {round_num}: rewriting query → {current_query}")

    all_docs.sort(key=lambda d: 0 if d.metadata.get("collection") == "builtin_laws" else 1)

    return all_docs[:RETRIEVAL_TOP_K]
