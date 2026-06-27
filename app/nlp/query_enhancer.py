# app/nlp/query_enhancer.py
"""查询增强 — 将意图 + 实体 + 原始查询 组合为优化后的检索查询"""
from app.nlp.intent import recognize_intent
from app.nlp.entity import extract_entities
from app.common.logger import logger


def enhance_query(query: str) -> dict:
    """
    完整的用户输入处理管线：
    意图识别 → 实体提取 → 构造增强查询

    返回 {
        "original": str,         # 原始查询
        "intent": dict,          # 意图识别结果
        "entities": dict,        # 实体提取结果
        "enhanced": str,         # 实体增强查询词（用于向量检索）
        "search_context": str,   # 结构化搜索上下文（可注入 LLM prompt）
    }
    """
    if not query or not query.strip():
        return {
            "original": query,
            "intent": {"intent": "general", "confidence": 0.0, "sub_category": ""},
            "entities": {},
            "enhanced": query,
            "search_context": "",
        }

    intent = recognize_intent(query)
    entities = extract_entities(query)

    # 构造增强查询词：实体信息 + 原始口语查询
    enhanced_parts = [query]

    if entities.get("case_type"):
        enhanced_parts.insert(0, entities["case_type"])

    law_terms = []
    if entities.get("law_names"):
        law_terms.extend(entities["law_names"])
    if entities.get("statute_refs"):
        law_terms.extend(entities["statute_refs"])
    if law_terms:
        enhanced_parts.insert(0, " ".join(law_terms))

    if entities.get("keywords"):
        enhanced_parts.append(" ".join(entities["keywords"]))

    enhanced = " ".join(enhanced_parts)

    # 构造搜索上下文（结构化信息，可供 LLM 使用）
    context_parts = []
    if intent.get("intent") and intent["intent"] != "general":
        intent_names = {
            "statute_lookup": "法条查询",
            "case_search": "案例检索",
            "legal_consult": "法律咨询",
            "document_draft": "文书辅助",
        }
        ctx_intent = intent_names.get(intent["intent"], intent["intent"])
        context_parts.append(f"意图: {ctx_intent}")
        if intent.get("sub_category"):
            context_parts.append(f"({intent['sub_category']})")

    if entities.get("case_type"):
        context_parts.append(f"案由: {entities['case_type']}")
    if entities.get("law_names"):
        context_parts.append(f"涉及法律: {', '.join(entities['law_names'])}")
    if entities.get("statute_refs"):
        context_parts.append(f"相关法条: {', '.join(entities['statute_refs'])}")
    if entities.get("parties"):
        context_parts.append(f"当事人: {', '.join(entities['parties'])}")
    if entities.get("issue_focus"):
        context_parts.append(f"争议焦点: {entities['issue_focus']}")

    search_context = "\n".join(context_parts) if context_parts else ""

    logger.info(
        f"[QueryEnhancer] intent={intent.get('intent')}, "
        f"case_type={entities.get('case_type')}, "
        f"laws={entities.get('law_names')}, "
        f"keywords={entities.get('keywords')}"
    )

    return {
        "original": query,
        "intent": intent,
        "entities": entities,
        "enhanced": enhanced,
        "search_context": search_context,
    }
