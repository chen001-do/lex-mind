from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from app.core.config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, LLM_MODEL
from app.common.logger import logger

model = init_chat_model(
    model=LLM_MODEL,
    model_provider="openai",
    base_url=DASHSCOPE_BASE_URL,
    api_key=DASHSCOPE_API_KEY,
)

ANALYZE_SYSTEM_PROMPT = """你是「法智 LexMind」的文档分析模块，专门分析中国法律文档。

分析类型：
1. 合同审查：识别关键条款、风险点、缺失的必要条款、格式问题
2. 判决书分析：提取案由、诉讼请求、争议焦点、法院认定事实、法律适用、判决主文
3. 起诉状/答辩状：提取主张、事实理由、证据概要、请求事项

输出格式：
## 📋 文档概要
- **文档类型**：
- **涉及当事人**：
- **标的/案由**：

## 🔍 要点分析
（结构化呈现核心内容）

## ⚠️ 风险提示
（如适用）

## 📝 总结
"""


def build_analyze_prompt(doc_content: str, doc_type: str = "auto") -> str:
    """构建文档分析提示词"""
    type_hint = ""
    if doc_type == "contract":
        type_hint = "\n请重点进行合同审查：关键条款、风险条款、缺失条款。"
    elif doc_type == "judgment":
        type_hint = "\n请重点分析判决书：案由、争议焦点、法院观点、判决结果。"
    elif doc_type == "complaint":
        type_hint = "\n请重点分析诉讼文书：主张、事实理由、证据、请求事项。"

    return f"""请分析以下法律文档内容。{type_hint}

注意：
- 如果文档内容不完整或无法识别类型，如实说明
- 对于合同中的问题条款，给出具体修改建议
- 对于判决书，总结裁判要旨

文档内容：
---
{doc_content[:15000]}
---"""


async def analyze_document(doc_content: str, doc_type: str = "auto"):
    """分析法律文档，流式返回分析结果"""
    logger.info(f"[文档分析] type={doc_type}, length={len(doc_content)}")
    try:
        messages = [
            SystemMessage(content=ANALYZE_SYSTEM_PROMPT),
            HumanMessage(content=build_analyze_prompt(doc_content, doc_type))
        ]
        for chunk in model.stream(messages):
            if chunk.content:
                yield chunk.content
    except Exception as e:
        logger.error(f"[文档分析错误]: {e}")
        yield "抱歉，文档分析过程中出现问题，请稍后重试。"


async def ask_document(doc_content: str, question: str):
    """针对文档内容提问，流式返回"""
    logger.info(f"[文档提问]: {question}, doc_length={len(doc_content)}")
    try:
        prompt = f"""基于以下法律文档内容回答问题。如果文档中未涵盖相关信息，请明确说明。

文档内容：
---
{doc_content[:12000]}
---

问题：{question}

请严格按照文档内容回答，不要编造信息。"""
        messages = [HumanMessage(content=prompt)]
        for chunk in model.stream(messages):
            if chunk.content:
                yield chunk.content
    except Exception as e:
        logger.error(f"[文档提问错误]: {e}")
        yield "抱歉，处理您的问题时出现了问题。"
