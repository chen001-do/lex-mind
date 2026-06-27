# app/nlp/intent.py
"""意图识别 — 将用户输入分类为法律场景类型"""
import json
from dashscope import Generation
from app.core.config import DASHSCOPE_API_KEY, LLM_MODEL
from app.common.logger import logger

INTENT_PROMPT = """分析以下用户输入，判断其法律意图类别。

用户输入：{query}

请输出JSON（仅JSON，不要其他文字）：
{{
  "intent": "<类别>",
  "confidence": <0.0-1.0>,
  "sub_category": "<子类别或空字符串>"
}}

意图类别：
- statute_lookup: 查询特定法条原文、条款内容（如"民法典第1087条是什么"）
- case_search: 查找类似判例、了解裁判实践（如"类似离婚财产纠纷一般怎么判"）
- legal_consult: 法律问题咨询、分析、建议（如"公司违法解除劳动合同我该怎么维权"）
- document_draft: 法律文书辅助、合同审查、诉状写作
- general: 无法归入以上类别

置信度说明：0.0=完全不确定，1.0=非常确定"""


def recognize_intent(query: str) -> dict:
    """识别用户法律意图。返回 {"intent": str, "confidence": float, "sub_category": str}"""
    if not query or not query.strip():
        return {"intent": "general", "confidence": 0.0, "sub_category": ""}

    try:
        resp = Generation.call(
            model=LLM_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=INTENT_PROMPT.format(query=query[:800]),
            result_format="message",
            max_tokens=128,
            temperature=0.1,
        )
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content.strip()
            content = content.lstrip("```json").rstrip("```").strip()
            result = json.loads(content)
            return {
                "intent": result.get("intent", "legal_consult"),
                "confidence": max(0.0, min(1.0, float(result.get("confidence", 0.5)))),
                "sub_category": result.get("sub_category", ""),
            }
    except Exception as e:
        logger.warning(f"Intent recognition error: {e}")

    return {"intent": "legal_consult", "confidence": 0.5, "sub_category": ""}
