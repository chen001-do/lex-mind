# tests/test_self_rag.py
import pytest
from app.rag.self_rag import evaluate_retrieval, rewrite_query


def test_evaluate_retrieval_returns_structured_result():
    """评估应返回包含 confidence 和 missing 的字典"""
    query = "工伤认定需要什么条件"
    docs = [
        "《工伤保险条例》第14条规定了应当认定为工伤的七种情形",
        "申请工伤认定需要提交工伤认定申请表、劳动关系证明、医疗诊断证明",
    ]
    result = evaluate_retrieval(query, docs)
    assert isinstance(result, dict)
    assert "confidence" in result
    assert "missing" in result
    assert 1 <= result["confidence"] <= 5


def test_evaluate_retrieval_high_confidence_for_good_results():
    """充分的法律文档应获得高置信度"""
    query = "合同违约金的法律规定"
    docs = [
        "《民法典》第585条规定：当事人可以约定违约金。约定的违约金过分高于造成的损失的，人民法院或者仲裁机构可以根据当事人的请求予以适当减少",
        "违约金应当以实际损失为基础，兼顾合同履行情况、当事人过错程度等因素",
    ]
    result = evaluate_retrieval(query, docs)
    assert result["confidence"] >= 3


def test_evaluate_retrieval_low_confidence_for_irrelevant():
    """不相关文档应获得低置信度"""
    query = "如何申请商标注册"
    docs = ["今天天气很好", "晚饭吃什么"]
    result = evaluate_retrieval(query, docs)
    assert result["confidence"] <= 2


def test_rewrite_query_adds_legal_terms():
    """改写应增加法律术语"""
    original = "老板不给加班费怎么办"
    missing = "缺少关于加班费计算标准的法条"
    rewritten = rewrite_query(original, missing)
    assert isinstance(rewritten, str)
    assert len(rewritten) > 0
    assert rewritten != original


def test_empty_docs_evaluate():
    """空文档列表的评估"""
    result = evaluate_retrieval("测试", [])
    assert result["confidence"] == 1
