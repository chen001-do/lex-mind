# app/rag/hyde.py
import time
from dashscope import Generation
from app.core.config import DASHSCOPE_API_KEY, LLM_MODEL, HYDE_CACHE_TTL
from app.common.logger import logger

_hyde_cache: dict[str, tuple[float, str]] = {}

HYDE_PROMPT = """你是一位中国法律专家。请根据用户的问题，撰写一份假设性的法律分析回答。
这份回答不需要事实准确，但必须：
1. 引用可能相关的中国法律名称和条款编号
2. 使用正式的法律文书语言风格
3. 结构清晰，包含法条引用→分析→结论
{context}

用户问题：{query}

假设性法律回答："""


def generate_hypothetical_answer(query: str, context: str = "") -> str:
    """生成假设性法律回答用于增强检索。可选传入实体上下文提升精准度。"""
    if not query or not query.strip():
        return ""

    # 缓存 key 包含 context 以避免不同上下文冲突
    cache_key = f"{query}|{context}" if context else query

    now = time.time()
    if cache_key in _hyde_cache:
        ts, cached = _hyde_cache[cache_key]
        if now - ts < HYDE_CACHE_TTL:
            return cached

    context_block = ""
    if context:
        context_block = f"\n补充信息（已知的法律实体和上下文）：\n{context}"

    try:
        resp = Generation.call(
            model=LLM_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=HYDE_PROMPT.format(query=query, context=context_block),
            result_format="message",
            max_tokens=512,
            temperature=0.3,
        )
        if resp.status_code == 200:
            answer = resp.output.choices[0].message.content.strip()
            _hyde_cache[cache_key] = (now, answer)
            return answer
        else:
            logger.warning(f"HyDE generation failed: {resp.code} - {resp.message}, falling back to raw query")
            return query
    except Exception as e:
        logger.warning(f"HyDE generation error: {e}, falling back to raw query")
        return query
