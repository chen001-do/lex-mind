# app/rag/reranker.py
from dashscope import TextReRank
from app.core.config import DASHSCOPE_API_KEY, RERANK_MODEL, RERANK_TOP_K
from app.common.logger import logger


def rerank(
    query: str,
    documents: list[str],
    top_k: int = RERANK_TOP_K,
) -> list[tuple[int, float]]:
    """
    使用 DashScope TextReRank API 对候选文档重排序。
    返回按得分降序的 (原始索引, 相关性分数) 列表。
    失败时降级返回原始顺序。
    """
    if not documents:
        return []

    if len(documents) <= top_k:
        return [(i, 1.0) for i in range(len(documents))]

    try:
        resp = TextReRank.call(
            model=RERANK_MODEL,
            api_key=DASHSCOPE_API_KEY,
            query=query,
            documents=documents,
            top_n=min(top_k, len(documents)),
            return_documents=False,
        )
        if resp.status_code == 200:
            results = []
            for item in resp.output.results:
                results.append((item.index, item.relevance_score))
            results.sort(key=lambda x: x[1], reverse=True)
            return results[:top_k]
        else:
            logger.warning(
                f"Rerank API failed: {resp.code} - {resp.message}, "
                f"falling back to original order"
            )
    except Exception as e:
        logger.warning(f"Rerank error: {e}, falling back to original order")

    # 降级：返回原始顺序 + 递减分数
    return [(i, 1.0 - i * 0.01) for i in range(min(top_k, len(documents)))]
