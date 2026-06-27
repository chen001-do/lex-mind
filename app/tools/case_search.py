from langchain_core.tools import tool
from app.tools.case_db import search_cases


@tool
def search_legal_cases(query: str) -> str:
    """
    搜索法律案例库，查找类似判例的参考结论和法律依据。
    输入：含案由和关键词的自然语言描述（如"劳动合同纠纷 违法解除 赔偿"）
    输出：相关案例的事实摘要、法律依据和结论。
    """
    case_types = [
        "婚姻家庭", "劳动纠纷", "合同纠纷", "侵权", "刑事",
        "房产", "公司", "知识产权",
    ]
    detected_type = None
    for ct in case_types:
        if ct in query:
            detected_type = ct
            break

    results = search_cases(case_type=detected_type, keywords=query, limit=3)

    if not results:
        results = search_cases(keywords=query, limit=3)

    if not results:
        return "（案例库中暂无相关案例，建议检索法律知识库或咨询专业律师）"

    parts = []
    for i, r in enumerate(results, 1):
        parts.append(
            f"【参考案例 {i}】案由: {r['case_type']}\n"
            f"关键词: {r['keywords']}\n"
            f"事实摘要: {r['fact_summary']}\n"
            f"法律依据: {r['legal_basis']}\n"
            f"参考结论: {r['conclusion']}"
        )
    return "\n\n---\n\n".join(parts)
