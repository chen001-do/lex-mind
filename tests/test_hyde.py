# tests/test_hyde.py
import pytest
from app.rag.hyde import generate_hypothetical_answer, _hyde_cache


@pytest.fixture(autouse=True)
def clear_cache():
    _hyde_cache.clear()


def test_hypothetical_answer_contains_legal_structure():
    """生成的假设回答应包含法律文书特征"""
    result = generate_hypothetical_answer("离婚时房子怎么分")
    assert isinstance(result, str)
    assert len(result) > 50
    # 应包含法条引用格式
    has_legal_pattern = any([
        "第" in result and "条" in result,
        "法》" in result,
        "民法典" in result,
    ])
    assert has_legal_pattern, f"结果缺少法律引用格式: {result[:200]}"


def test_hypothetical_answer_cache():
    """相同 query 应命中缓存"""
    result1 = generate_hypothetical_answer("工伤认定标准")
    result2 = generate_hypothetical_answer("工伤认定标准")
    assert result1 == result2  # 缓存命中返回相同结果


def test_empty_query_returns_empty():
    result = generate_hypothetical_answer("")
    assert result == ""
