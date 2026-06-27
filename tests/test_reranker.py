# tests/test_reranker.py
import pytest
from app.rag.reranker import rerank


def test_rerank_returns_top_k():
    """重排序应返回指定数量的结果"""
    query = "劳动合同解除的法定条件"
    docs = [
        "今天天气很好适合出去玩",
        "根据《劳动合同法》第39条，劳动者在试用期间被证明不符合录用条件的，用人单位可以解除劳动合同",
        "用人单位单方解除劳动合同需要符合法定情形",
        "劳动者提前三十日书面通知可以解除劳动合同",
        "节假日加班费按三倍工资计算",
    ]
    results = rerank(query, docs, top_k=3)
    assert len(results) == 3
    for item in results:
        assert isinstance(item, tuple)
        assert len(item) == 2
        assert isinstance(item[0], int)
        assert isinstance(item[1], float)


def test_rerank_prioritizes_relevant():
    """相关文档应排在无关文档前面"""
    query = "离婚财产分割原则"
    docs = [
        "离婚时夫妻共同财产由双方协议处理",
        "今天气温25度适合户外运动",
        "协议不成的由法院根据财产具体情况判决",
    ]
    results = rerank(query, docs, top_k=3)
    relevant_indices = {results[0][0], results[1][0]}
    assert 0 in relevant_indices or 2 in relevant_indices
    assert results[0][0] != 1  # 天气的不应排第一


def test_rerank_empty_docs():
    """空文档列表应返回空结果"""
    results = rerank("test query", [], top_k=5)
    assert results == []


def test_rerank_fewer_docs_than_top_k():
    """文档数少于 top_k 时返回全部文档"""
    results = rerank("test", ["文档1", "文档2"], top_k=5)
    assert len(results) == 2
