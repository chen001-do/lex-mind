import os
import tempfile
import pytest
from app.tools.case_db import init_db, insert_cases, search_cases, get_case_count

@pytest.fixture
def temp_db():
    """使用临时数据库进行测试，测试后清理"""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    import app.core.config as cfg
    original = cfg.LEGAL_CASES_DB
    cfg.LEGAL_CASES_DB = path
    init_db()
    yield
    cfg.LEGAL_CASES_DB = original
    os.unlink(path)


def test_init_db_creates_table(temp_db):
    init_db()
    count = get_case_count()
    assert count == 0


def test_insert_and_count(temp_db):
    cases = [
        {"case_type": "劳动纠纷", "keywords": "违法解除,劳动合同,赔偿金", "fact_summary": "张某与某公司签订劳动合同后，公司在无正当理由下单方面解除合同。", "legal_basis": "《劳动合同法》第48条、第87条", "conclusion": "公司应向张某支付违法解除劳动合同赔偿金。", "difficulty": "common"},
        {"case_type": "婚姻家庭", "keywords": "离婚,财产分割,共同财产", "fact_summary": "李某与王某离婚时对婚后购买的房产分割产生争议。", "legal_basis": "《民法典》第1087条", "conclusion": "房产应按共同财产进行分割，考虑双方贡献和子女抚养需求。", "difficulty": "common"},
    ]
    insert_cases(cases)
    assert get_case_count() == 2


def test_search_cases_by_type(temp_db):
    cases = [
        {"case_type": "劳动纠纷", "keywords": "加班费,争议", "fact_summary": "某员工因加班费计算问题与公司产生争议。", "legal_basis": "《劳动法》第44条", "conclusion": "公司应按法定标准支付加班费。", "difficulty": "common"},
        {"case_type": "合同纠纷", "keywords": "违约,赔偿", "fact_summary": "甲公司未按合同约定时间交付货物。", "legal_basis": "《民法典》第577条", "conclusion": "甲公司应承担违约责任。", "difficulty": "common"},
    ]
    insert_cases(cases)
    results = search_cases(case_type="劳动纠纷", keywords="加班", limit=5)
    assert len(results) == 1
    assert results[0]["case_type"] == "劳动纠纷"


def test_search_cases_by_keywords(temp_db):
    cases = [
        {"case_type": "刑事", "keywords": "盗窃,量刑", "fact_summary": "王某多次盗窃商铺财物，涉案金额较大。", "legal_basis": "《刑法》第264条", "conclusion": "王某构成盗窃罪，数额较大处三年以下有期徒刑。", "difficulty": "complex"},
    ]
    insert_cases(cases)
    results = search_cases(keywords="盗窃", limit=5)
    assert len(results) >= 1


def test_search_cases_empty(temp_db):
    results = search_cases(keywords="测试", limit=5)
    assert results == []
