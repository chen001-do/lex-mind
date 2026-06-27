# app/nlp/entity.py
"""实体提取 — 从用户口语化输入中提取法律关键实体"""
import json
from dashscope import Generation
from app.core.config import DASHSCOPE_API_KEY, LLM_MODEL
from app.common.logger import logger

ENTITY_PROMPT = """从以下用户输入中提取法律相关实体信息。

用户输入：{query}

请输出JSON（仅JSON，不要其他文字）：
{{
  "case_type": "<案由，如'婚姻家庭/劳动纠纷/合同纠纷/侵权/刑事/房产/公司/知识产权'，无法判断则空字符串>",
  "law_names": ["<涉及的法律名称列表，如'民法典/劳动合同法/刑法'>"],
  "statute_refs": ["<涉及的法条编号列表，如'第1087条/第39条'>"],
  "parties": ["<涉及的当事人类型，如'用人单位/劳动者/买方/卖方/房东/租客'>"],
  "keywords": ["<3-5个核心法律关键词>"],
  "issue_focus": "<争议焦点简要描述>"
}}

注意：
- 只提取明确提到的信息，不要臆测
- 空值用空字符串或空数组表示
- 法条编号统一用"第X条"格式"""


def extract_entities(query: str) -> dict:
    """从用户输入提取法律实体。返回结构化实体字典。"""
    if not query or not query.strip():
        return {
            "case_type": "", "law_names": [], "statute_refs": [],
            "parties": [], "keywords": [], "issue_focus": "",
        }

    try:
        resp = Generation.call(
            model=LLM_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=ENTITY_PROMPT.format(query=query[:800]),
            result_format="message",
            max_tokens=256,
            temperature=0.1,
        )
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content.strip()
            content = content.lstrip("```json").rstrip("```").strip()
            result = json.loads(content)
            return {
                "case_type": result.get("case_type", ""),
                "law_names": result.get("law_names", []),
                "statute_refs": result.get("statute_refs", []),
                "parties": result.get("parties", []),
                "keywords": result.get("keywords", []),
                "issue_focus": result.get("issue_focus", ""),
            }
    except Exception as e:
        logger.warning(f"Entity extraction error: {e}")

    return {
        "case_type": "", "law_names": [], "statute_refs": [],
        "parties": [], "keywords": [], "issue_focus": "",
    }
