# 检索管线优化与主动决策升级 — 实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 为法智 LexMind 实现 HyDE 假设文档嵌入 + DashScope Rerank 重排序 + Self-RAG 反思机制 + 法律案例库工具

**架构：** 在现有 RAG 管线插入 HyDE（查询增强）、Rerank（精排）、Self-RAG（反思控制）三个模块，形成 `查询→HyDE→粗排→Rerank→反思→可能多轮` 的新检索流程。新增案例库 SQLite 数据库及 LangChain tool 集成到 Agent。

**技术栈：** DashScope TextReRank API (gte-rerank-v2), SQLite, 现有 DashScope Embeddings + ChromaDB

---

## 文件结构

| 操作 | 文件 | 职责 |
|------|------|------|
| 修改 | `app/core/config.py` | 新增配置项 |
| 新增 | `app/rag/hyde.py` | HyDE 假设法律回答生成 |
| 新增 | `app/rag/reranker.py` | DashScope Rerank API 精排 |
| 新增 | `app/rag/self_rag.py` | 检索评估 + 查询改写 + 多轮编排 |
| 修改 | `app/rag/retriever.py` | 集成 multi_round_search |
| 新增 | `app/tools/__init__.py` | 工具包 init |
| 新增 | `app/tools/case_db.py` | 案例库 SQLite 管理 |
| 新增 | `app/tools/case_search.py` | LangChain 案例查询工具 |
| 新增 | `scripts/` 目录 | 脚本目录 |
| 新增 | `scripts/generate_cases.py` | 案例数据生成脚本 |
| 修改 | `app/agents/legal_advisor.py` | 集成新工具 + 更新系统提示词 |
| 新增 | `tests/` 目录 | 测试目录 |
| 新增 | `tests/test_hyde.py` | HyDE 单元测试 |
| 新增 | `tests/test_reranker.py` | Reranker 单元测试 |
| 新增 | `tests/test_self_rag.py` | Self-RAG 单元测试 |
| 新增 | `tests/test_case_db.py` | 案例库测试 |

---

### 任务 1：新增配置项

**文件：**
- 修改：`app/core/config.py`（末尾追加）

- [ ] **步骤 1：追加配置常量**

```python
# ── 进阶检索管线 ──
HYDE_ENABLED = True
HYDE_CACHE_TTL = 60  # HyDE 结果缓存秒数

RERANK_MODEL = os.getenv("RERANK_MODEL", "gte-rerank-v2")
RERANK_TOP_K = 5

SELF_RAG_MAX_ROUNDS = 2
SELF_RAG_CONFIDENCE_THRESHOLD = 3  # 1-5 scale，低于此值触发二轮检索
SELF_RAG_MODEL = os.getenv("SELF_RAG_MODEL", "qwen-plus")  # 反思用的模型

RETRIEVAL_FETCH_K = 20  # 粗排阶段召回量（之前9TOP_K=5 仅用于最终输出）

# ── 案例库 ──
LEGAL_CASES_DB = str(PROJECT_ROOT / "db" / "legal_cases.db")
```

- [ ] **步骤 2：验证配置可导入**

运行：
```bash
uv run python -c "from app.core.config import HYDE_ENABLED, RERANK_MODEL, SELF_RAG_MAX_ROUNDS, LEGAL_CASES_DB; print('OK')"
```
预期：输出 `OK`

- [ ] **步骤 3：Commit**

```bash
git add app/core/config.py
git commit -m "feat: add HyDE, Rerank, Self-RAG, case DB config items"
```

---

### 任务 2：实现 HyDE 模块

**文件：**
- 创建：`app/rag/hyde.py`
- 创建：`tests/test_hyde.py`

- [ ] **步骤 1：编写 HyDE 测试**

```python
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
```

- [ ] **步骤 2：运行测试确认失败**

```bash
uv run pytest tests/test_hyde.py -v
```
预期：3 个 FAIL（模块不存在）

- [ ] **步骤 3：实现 `app/rag/hyde.py`**

```python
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

用户问题：{query}

假设性法律回答："""


def generate_hypothetical_answer(query: str) -> str:
    """生成假设性法律回答用于增强检索。空输入返回空字符串。"""
    if not query or not query.strip():
        return ""

    # 检查缓存
    now = time.time()
    if query in _hyde_cache:
        ts, cached = _hyde_cache[query]
        if now - ts < HYDE_CACHE_TTL:
            return cached

    try:
        resp = Generation.call(
            model=LLM_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=HYDE_PROMPT.format(query=query),
            result_format="message",
            max_tokens=512,
            temperature=0.3,
        )
        if resp.status_code == 200:
            answer = resp.output.choices[0].message.content.strip()
            _hyde_cache[query] = (now, answer)
            return answer
        else:
            logger.warning(f"HyDE generation failed: {resp.code} - {resp.message}, falling back to raw query")
            return query
    except Exception as e:
        logger.warning(f"HyDE generation error: {e}, falling back to raw query")
        return query
```

- [ ] **步骤 4：运行测试确认通过**

```bash
uv run pytest tests/test_hyde.py -v
```
预期：3 个 PASS

- [ ] **步骤 5：Commit**

```bash
git add app/rag/hyde.py tests/test_hyde.py
git commit -m "feat: add HyDE hypothetical answer generation for query enhancement"
```

---

### 任务 3：实现 Reranker 模块

**文件：**
- 创建：`app/rag/reranker.py`
- 创建：`tests/test_reranker.py`

- [ ] **步骤 1：编写 Reranker 测试**

```python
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
    # 每个结果是 (index, score) 元组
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
    # 第 0 和第 2 条与离婚相关，应排在前两位
    relevant_indices = {results[0][0], results[1][0]}
    assert 0 in relevant_indices or 2 in relevant_indices
    # 第 1 条（天气）不应排第一
    assert results[0][0] != 1

def test_rerank_empty_docs():
    """空文档列表应返回空结果"""
    results = rerank("test query", [], top_k=5)
    assert results == []

def test_rerank_fewer_docs_than_top_k():
    """文档数少于 top_k 时返回全部文档"""
    results = rerank("test", ["文档1", "文档2"], top_k=5)
    assert len(results) == 2
```

- [ ] **步骤 2：运行测试确认失败**

```bash
uv run pytest tests/test_reranker.py -v
```
预期：4 个 FAIL

- [ ] **步骤 3：实现 `app/rag/reranker.py`**

```python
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
            # 按得分降序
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
```

- [ ] **步骤 4：运行测试确认通过**

```bash
uv run pytest tests/test_reranker.py -v
```
预期：4 个 PASS

- [ ] **步骤 5：Commit**

```bash
git add app/rag/reranker.py tests/test_reranker.py
git commit -m "feat: add DashScope Rerank for precision retrieval re-ranking"
```

---

### 任务 4：实现 Self-RAG 反思模块

**文件：**
- 创建：`app/rag/self_rag.py`
- 创建：`tests/test_self_rag.py`

- [ ] **步骤 1：编写 Self-RAG 测试**

```python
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
    # 改写后应包含更多法律相关词汇
    assert rewritten != original

def test_empty_docs_evaluate():
    """空文档列表的评估"""
    result = evaluate_retrieval("测试", [])
    assert result["confidence"] == 1
```

- [ ] **步骤 2：运行测试确认失败**

```bash
uv run pytest tests/test_self_rag.py -v
```
预期：5 个 FAIL

- [ ] **步骤 3：实现 `app/rag/self_rag.py`**

```python
# app/rag/self_rag.py
import json
from dashscope import Generation
from langchain_core.documents import Document as LCDocument
from app.core.config import (
    DASHSCOPE_API_KEY, SELF_RAG_MODEL,
    SELF_RAG_MAX_ROUNDS, SELF_RAG_CONFIDENCE_THRESHOLD,
    RETRIEVAL_FETCH_K, RETRIEVAL_TOP_K, RERANK_TOP_K,
)
from app.rag.hyde import generate_hypothetical_answer
from app.rag.reranker import rerank
from app.rag.vectorstore import get_collection
from app.common.logger import logger

EVALUATE_PROMPT = """你是一位检索质量评估专家。评估以下检索结果是否能充分回答用户的法律问题。

用户问题：{query}

检索到的法律文档：
{docs_text}

请按JSON格式输出评估结果（仅输出JSON，不要其他文字）：
{{"confidence": <1-5的整数>, "missing": "<缺少的信息描述，如充分则填'无'>"}}

评分标准：
1 = 完全不相关，无法回答
2 = 部分相关但严重缺失关键内容
3 = 基本可用，可给出初步回答
4 = 信息较充分
5 = 非常充分，法条+分析+案例齐全"""

REWRITE_PROMPT = """你是一位法律检索专家。原始查询未能检索到足够的信息。

原始查询：{query}
缺失的信息：{missing}

请改写查询词，使其更精确、更专业化，能够更好地检索到法律条文。输出改写的查询词（不要加引号，直接输出查询文本）："""


def evaluate_retrieval(
    query: str,
    docs: list[str],
    model: str = SELF_RAG_MODEL,
) -> dict:
    """
    评估检索结果是否充分。
    返回 {"confidence": int 1-5, "missing": str}
    """
    if not docs:
        return {"confidence": 1, "missing": "未检索到任何相关文档"}

    docs_text = "\n---\n".join(
        f"[{i+1}] {doc[:500]}" for i, doc in enumerate(docs)
    )

    prompt = EVALUATE_PROMPT.format(query=query, docs_text=docs_text)

    try:
        resp = Generation.call(
            model=model,
            api_key=DASHSCOPE_API_KEY,
            prompt=prompt,
            result_format="message",
            max_tokens=256,
            temperature=0.1,
        )
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content.strip()
            # 尝试提取 JSON
            content = content.strip().lstrip("```json").rstrip("```").strip()
            result = json.loads(content)
            confidence = max(1, min(5, int(result.get("confidence", 3))))
            missing = result.get("missing", "无")
            return {"confidence": confidence, "missing": missing}
        else:
            logger.warning(f"Self-RAG evaluation failed: {resp.code}")
    except Exception as e:
        logger.warning(f"Self-RAG evaluation error: {e}")

    return {"confidence": 3, "missing": "评估失败，使用默认置信度"}


def rewrite_query(original_query: str, missing_info: str) -> str:
    """根据缺失信息改写/扩展查询词"""
    if not missing_info or missing_info == "无":
        return original_query

    prompt = REWRITE_PROMPT.format(query=original_query, missing=missing_info)

    try:
        resp = Generation.call(
            model=SELF_RAG_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=prompt,
            result_format="message",
            max_tokens=128,
            temperature=0.3,
        )
        if resp.status_code == 200:
            rewritten = resp.output.choices[0].message.content.strip()
            if rewritten:
                return rewritten
    except Exception as e:
        logger.warning(f"Query rewrite error: {e}")

    return original_query


def multi_round_search(
    query: str,
    collections: list[str] | None = None,
    max_rounds: int = SELF_RAG_MAX_ROUNDS,
) -> list[LCDocument]:
    """
    多轮检索编排：HyDE → 粗排 → Rerank → 评估 → 可能改写重试。
    最多 max_rounds 轮。
    """
    from app.rag.retriever import search_knowledge_raw

    if collections is None:
        from app.core.config import CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
        collections = [CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER]

    all_docs: list[LCDocument] = []
    seen_content: set[str] = set()
    current_query = query

    for round_num in range(1, max_rounds + 1):
        # HyDE 生成假设回答
        hyde_query = generate_hypothetical_answer(current_query) if round_num == 1 else current_query

        # 粗排：用 HyDE 结果检索更多候选
        docs = search_knowledge_raw(hyde_query, collections, top_k=RETRIEVAL_FETCH_K)

        if not docs:
            if round_num == 1:
                # 首轮无结果，用原始 query 再试
                current_query = query
                continue
            break

        # Rerank 精排
        doc_texts = [d.page_content for d in docs]
        ranked = rerank(current_query, doc_texts, top_k=RERANK_TOP_K)

        top_docs = [docs[idx] for idx, _ in ranked]

        # 去重
        new_docs = []
        for d in top_docs:
            if d.page_content not in seen_content:
                seen_content.add(d.page_content)
                new_docs.append(d)
        all_docs.extend(new_docs)

        # Self-RAG 评估
        eval_result = evaluate_retrieval(query, [d.page_content for d in all_docs])

        if eval_result["confidence"] >= SELF_RAG_CONFIDENCE_THRESHOLD:
            break

        if round_num < max_rounds and eval_result["missing"] != "无":
            current_query = rewrite_query(query, eval_result["missing"])
            logger.info(f"Self-RAG round {round_num}: rewriting query → {current_query}")

    # 按 collection 标记优先排序：builtin_laws 优先于 user_uploads
    all_docs.sort(key=lambda d: 0 if d.metadata.get("collection") == "builtin_laws" else 1)

    return all_docs[:RETRIEVAL_TOP_K]
```

- [ ] **步骤 4：运行测试确认通过**

```bash
uv run pytest tests/test_self_rag.py -v
```
预期：5 个 PASS

- [ ] **步骤 5：Commit**

```bash
git add app/rag/self_rag.py tests/test_self_rag.py
git commit -m "feat: add Self-RAG reflection with multi-round search orchestration"
```

---

### 任务 5：修改 Retriever 集成新管线

**文件：**
- 修改：`app/rag/retriever.py`

- [ ] **步骤 1：重写 retriever.py**

```python
# app/rag/retriever.py
from langchain_core.documents import Document as LCDocument
from app.core.config import RETRIEVAL_TOP_K, CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.vectorstore import get_collection


def search_knowledge_raw(
    query: str,
    collections: list[str] | None = None,
    top_k: int = RETRIEVAL_TOP_K,
) -> list[LCDocument]:
    """
    原始向量相似度检索（不经 HyDE/Rerank/Self-RAG）。
    用于 Self-RAG 内部环节调用。
    """
    if collections is None:
        collections = [CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER]

    all_docs = []
    for col_name in collections:
        vecstore = get_collection(col_name)
        if vecstore._collection.count() == 0:
            continue
        docs = vecstore.similarity_search(query, k=top_k)
        for doc in docs:
            doc.metadata["collection"] = col_name
        all_docs.extend(docs)

    all_docs.sort(key=lambda d: d.metadata.get("score", 0), reverse=True)
    return all_docs[:top_k]


def search_knowledge(
    query: str,
    collections: list[str] | None = None,
    top_k: int = RETRIEVAL_TOP_K,
) -> list[LCDocument]:
    """
    进阶检索管线：HyDE → 粗排 → Rerank → Self-RAG 多轮。
    保留 top_k 参数兼容旧调用方。
    """
    from app.rag.self_rag import multi_round_search
    docs = multi_round_search(query, collections)
    return docs[:top_k]


def format_knowledge_context(docs: list[LCDocument]) -> str:
    """将检索到的文档格式化为LLM上下文"""
    if not docs:
        return "（知识库中未找到相关内容）"

    parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "未知来源")
        statute = doc.metadata.get("statute_ref", "")
        header = f"【参考资料 {i}】来源: {source}"
        if statute:
            header += f" | 法条: {statute}"
        parts.append(f"{header}\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)
```

- [ ] **步骤 2：验证导入无循环引用**

```bash
uv run python -c "from app.rag.retriever import search_knowledge, search_knowledge_raw, format_knowledge_context; print('OK')"
```
预期：输出 `OK`

- [ ] **步骤 3：验证 Search 流程可运行（需要 API key）**

```bash
uv run python -c "
from app.rag.retriever import search_knowledge
docs = search_knowledge('劳动合同解除条件')
print(f'Retrieved {len(docs)} docs')
for d in docs:
    print(f'  - {d.metadata.get(\"source\", \"?\")}: {d.page_content[:80]}...')
"
```
预期：输出检索结果，展示文档数和来源

- [ ] **步骤 4：Commit**

```bash
git add app/rag/retriever.py
git commit -m "feat: integrate HyDE+Rerank+Self-RAG into knowledge search pipeline"
```

---

### 任务 6：构建案例数据库模块

**文件：**
- 创建：`app/tools/__init__.py`
- 创建：`app/tools/case_db.py`
- 创建：`tests/test_case_db.py`

- [ ] **步骤 1：创建 tools 包的 __init__.py**

```python
# app/tools/__init__.py
```

- [ ] **步骤 2：编写案例数据库测试**

```python
# tests/test_case_db.py
import os
import tempfile
import pytest
from app.tools.case_db import init_db, insert_cases, search_cases, get_case_count

@pytest.fixture
def temp_db():
    """使用临时数据库进行测试，测试后清理"""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    # 临时覆盖配置
    import app.core.config as cfg
    original = cfg.LEGAL_CASES_DB
    cfg.LEGAL_CASES_DB = path
    init_db()
    yield
    cfg.LEGAL_CASES_DB = original
    os.unlink(path)


def test_init_db_creates_table(temp_db):
    """初始化应创建表且不报错"""
    # init_db 在 fixture 中已调用，再次调用应幂等
    init_db()
    count = get_case_count()
    assert count == 0


def test_insert_and_count(temp_db):
    """插入后计数应正确"""
    cases = [
        {
            "case_type": "劳动纠纷",
            "keywords": "违法解除,劳动合同,赔偿金",
            "fact_summary": "张某与某公司签订劳动合同后，公司在无正当理由下单方面解除合同。",
            "legal_basis": "《劳动合同法》第48条、第87条",
            "conclusion": "公司应向张某支付违法解除劳动合同赔偿金。",
            "difficulty": "common",
        },
        {
            "case_type": "婚姻家庭",
            "keywords": "离婚,财产分割,共同财产",
            "fact_summary": "李某与王某离婚时对婚后购买的房产分割产生争议。",
            "legal_basis": "《民法典》第1087条",
            "conclusion": "房产应按共同财产进行分割，考虑双方贡献和子女抚养需求。",
            "difficulty": "common",
        },
    ]
    insert_cases(cases)
    assert get_case_count() == 2


def test_search_cases_by_type(temp_db):
    """按案由搜索应返回匹配结果"""
    cases = [
        {
            "case_type": "劳动纠纷",
            "keywords": "加班费,争议",
            "fact_summary": "某员工因加班费计算问题与公司产生争议。",
            "legal_basis": "《劳动法》第44条",
            "conclusion": "公司应按法定标准支付加班费。",
            "difficulty": "common",
        },
        {
            "case_type": "合同纠纷",
            "keywords": "违约,赔偿",
            "fact_summary": "甲公司未按合同约定时间交付货物。",
            "legal_basis": "《民法典》第577条",
            "conclusion": "甲公司应承担违约责任。",
            "difficulty": "common",
        },
    ]
    insert_cases(cases)
    results = search_cases(case_type="劳动纠纷", keywords="加班", limit=5)
    assert len(results) == 1
    assert results[0]["case_type"] == "劳动纠纷"


def test_search_cases_by_keywords(temp_db):
    """按关键词搜索应模糊匹配"""
    cases = [
        {
            "case_type": "刑事",
            "keywords": "盗窃,量刑",
            "fact_summary": "王某多次盗窃商铺财物，涉案金额较大。",
            "legal_basis": "《刑法》第264条",
            "conclusion": "王某构成盗窃罪，数额较大处三年以下有期徒刑。",
            "difficulty": "complex",
        },
    ]
    insert_cases(cases)
    results = search_cases(keywords="盗窃", limit=5)
    assert len(results) >= 1


def test_search_cases_empty(temp_db):
    """空数据库搜索应返回空列表"""
    results = search_cases(keywords="测试", limit=5)
    assert results == []
```

- [ ] **步骤 3：运行测试确认失败**

```bash
uv run pytest tests/test_case_db.py -v
```
预期：FAIL（模块不存在）

- [ ] **步骤 4：实现 `app/tools/case_db.py`**

```python
# app/tools/case_db.py
import sqlite3
from app.core.config import LEGAL_CASES_DB
from app.common.logger import logger


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(LEGAL_CASES_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """初始化案例库表结构（幂等）"""
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS legal_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_type TEXT NOT NULL,
            keywords TEXT NOT NULL,
            fact_summary TEXT NOT NULL,
            legal_basis TEXT NOT NULL,
            conclusion TEXT NOT NULL,
            difficulty TEXT DEFAULT 'common'
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_case_type ON legal_cases(case_type)
    """)
    conn.commit()
    conn.close()


def insert_cases(cases: list[dict]) -> None:
    """批量插入案例"""
    conn = _get_conn()
    for c in cases:
        conn.execute(
            """INSERT INTO legal_cases (case_type, keywords, fact_summary, legal_basis, conclusion, difficulty)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                c["case_type"],
                c["keywords"],
                c["fact_summary"],
                c["legal_basis"],
                c["conclusion"],
                c.get("difficulty", "common"),
            ),
        )
    conn.commit()
    conn.close()
    logger.info(f"Inserted {len(cases)} cases into legal_cases DB")


def search_cases(
    case_type: str | None = None,
    keywords: str | None = None,
    limit: int = 5,
) -> list[dict]:
    """
    搜索案例库。case_type 精确匹配，keywords 在 keywords 字段中模糊匹配。
    返回 dict 列表。
    """
    conn = _get_conn()
    clauses = []
    params = []

    if case_type:
        clauses.append("case_type = ?")
        params.append(case_type)

    if keywords:
        # 拆分关键词逐个匹配
        kw_list = [kw.strip() for kw in keywords.replace(",", " ").split() if kw.strip()]
        if kw_list:
            like_clauses = " OR ".join(["keywords LIKE ?" for _ in kw_list])
            clauses.append(f"({like_clauses})")
            params.extend([f"%{kw}%" for kw in kw_list])

    if clauses:
        where = " WHERE " + " AND ".join(clauses)
    else:
        where = ""

    query = f"SELECT * FROM legal_cases{where} ORDER BY id DESC LIMIT ?"
    params.append(limit)

    rows = conn.execute(query, params).fetchall()
    conn.close()

    return [dict(r) for r in rows]


def get_case_count() -> int:
    """获取案例总数"""
    conn = _get_conn()
    count = conn.execute("SELECT COUNT(*) FROM legal_cases").fetchone()[0]
    conn.close()
    return count
```

- [ ] **步骤 5：运行测试确认通过**

```bash
uv run pytest tests/test_case_db.py -v
```
预期：5 个 PASS

- [ ] **步骤 6：Commit**

```bash
git add app/tools/__init__.py app/tools/case_db.py tests/test_case_db.py
git commit -m "feat: add legal case SQLite database with search support"
```

---

### 任务 7：构建案例查询 LangChain Tool

**文件：**
- 创建：`app/tools/case_search.py`

- [ ] **步骤 1：实现案例查询工具**

```python
# app/tools/case_search.py
from langchain_core.tools import tool
from app.tools.case_db import search_cases


@tool
def search_legal_cases(query: str) -> str:
    """
    搜索法律案例库，查找类似判例的参考结论和法律依据。
    输入：含案由和关键词的自然语言描述（如"劳动合同纠纷 违法解除 赔偿"）
    输出：相关案例的事实摘要、法律依据和结论。
    """
    # 尝试从 query 中提取 case_type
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
        # 不限制案由再搜一次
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
```

- [ ] **步骤 2：验证工具可正常导入和调用（空库）**

```bash
uv run python -c "
from app.tools.case_db import init_db
init_db()
from app.tools.case_search import search_legal_cases
result = search_legal_cases.invoke('离婚房产分割')
print(result)
"
```
预期：输出 "（案例库中暂无相关案例...）"

- [ ] **步骤 3：Commit**

```bash
git add app/tools/case_search.py
git commit -m "feat: add search_legal_cases LangChain tool for case library query"
```

---

### 任务 8：案例数据生成脚本

**文件：**
- 创建：`scripts/generate_cases.py`

- [ ] **步骤 1：实现数据生成脚本**

```python
#!/usr/bin/env python3
# scripts/generate_cases.py
"""
法律案例数据生成脚本。
内置 80 个种子场景，通过 LLM 变体生成扩展至约 500 条案例，存入 SQLite。
用法: uv run python scripts/generate_cases.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from dashscope import Generation
from app.core.config import DASHSCOPE_API_KEY, LLM_MODEL
from app.tools.case_db import init_db, insert_cases, get_case_count

# ════════════════════════════════════════
# 80 个种子场景 (8 大类 × 10 个)
# ════════════════════════════════════════
SEED_SCENARIOS = [
    # ── 婚姻家庭 (10) ──
    {"case_type": "婚姻家庭", "keywords": "离婚,财产分割,共同财产,房产", "fact_summary": "夫妻结婚8年后离婚，婚后购买的房产登记在一方名下，另一方要求分割。", "legal_basis": "《民法典》第1062条、第1087条", "conclusion": "婚后购买的房产属于夫妻共同财产，离婚时应进行分割，考虑双方贡献度。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "离婚,子女抚养权,抚养费", "fact_summary": "夫妻离婚后对8岁儿子的抚养权归属产生争议，双方均要求抚养。", "legal_basis": "《民法典》第1084条、第1085条", "conclusion": "法院应综合考量子女意愿、父母抚养能力和条件，以最有利于子女成长为原则判决。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "彩礼,返还,婚约财产", "fact_summary": "男方婚前给付彩礼20万元，婚后三个月女方提出离婚，男方要求返还彩礼。", "legal_basis": "《民法典》第1042条，《最高人民法院关于审理涉彩礼纠纷案件适用法律若干问题的规定》", "conclusion": "已办理结婚登记但共同生活时间较短的，可酌情返还部分彩礼。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "家庭暴力,人身保护令,离婚", "fact_summary": "女方因长期遭受丈夫殴打，向法院申请人身安全保护令并起诉离婚。", "legal_basis": "《反家庭暴力法》第23条、第29条，《民法典》第1079条", "conclusion": "存在家庭暴力的应当准予离婚，受害方可同时主张损害赔偿。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "婚前财产,个人财产,房产,首付", "fact_summary": "一方婚前支付首付购房，婚后共同还贷，离婚时对房产增值部分产生争议。", "legal_basis": "《民法典》第1063条，《婚姻家庭编解释一》第78条", "conclusion": "婚前首付方获得房屋所有权，婚后共同还贷及对应增值部分应补偿对方。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "非婚生子女,抚养费,亲子关系", "fact_summary": "非婚生子女的母亲要求孩子生父支付抚养费，但生父否认亲子关系。", "legal_basis": "《民法典》第1071条、第1073条", "conclusion": "非婚生子女享有与婚生子女同等权利，亲子鉴定确认关系后生父须支付抚养费。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "离婚,隐匿财产,少分或不分", "fact_summary": "离婚时发现一方在婚姻存续期间隐匿了价值50万元的股票资产。", "legal_basis": "《民法典》第1092条", "conclusion": "隐匿夫妻共同财产的一方在分割时可以少分或不分，离婚后发现的可在三年内起诉再分割。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "赡养义务,子女,老年人权益", "fact_summary": "70岁老人因子女拒绝支付赡养费向法院起诉，子女以父母偏心为由抗辩。", "legal_basis": "《民法典》第1067条、第1074条，《老年人权益保障法》第19条", "conclusion": "成年子女对父母有法定赡养义务，不得以任何理由拒绝。赡养费根据实际需要和子女经济能力确定。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "夫妻共同债务,债权人,担保", "fact_summary": "丈夫在外借款100万元用于赌博，债权人起诉要求妻子共同偿还。", "legal_basis": "《民法典》第1064条", "conclusion": "用于赌博的债务不属于夫妻共同债务，妻子无需承担还款责任。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "离婚冷静期,协议离婚,撤回", "fact_summary": "夫妻申请协议离婚后，在30天冷静期内一方反悔，另一方要求继续办理。", "legal_basis": "《民法典》第1077条", "conclusion": "离婚冷静期内任何一方可以撤回离婚申请，另一方不得强制继续办理。", "difficulty": "common"},

    # ── 劳动纠纷 (10) ──
    {"case_type": "劳动纠纷", "keywords": "违法解除,劳动合同,赔偿金,2N", "fact_summary": "员工入职3年后，公司在无正当理由下单方面解除劳动合同，未支付任何补偿。", "legal_basis": "《劳动合同法》第47条、第48条、第87条", "conclusion": "用人单位违法解除劳动合同的，应按经济补偿金标准的二倍支付赔偿金。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "加班费,加班工资,劳动仲裁", "fact_summary": "员工工作2年间每月平均加班40小时，公司按正常工资标准支付加班费，员工要求按法定标准补发。", "legal_basis": "《劳动法》第44条、《劳动合同法》第31条", "conclusion": "工作日加班应支付不低于工资150%、休息日200%、法定节假日300%的加班工资。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "工伤认定,工伤保险,上下班途中", "fact_summary": "员工在上班途中发生交通事故受伤，公司拒绝申请工伤认定。", "legal_basis": "《工伤保险条例》第14条、第17条", "conclusion": "上下班途中受到非本人主要责任的交通事故伤害的，应当认定为工伤。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "竞业限制,补偿金,违约金", "fact_summary": "员工离职后公司要求履行竞业限制义务但未支付补偿金，员工入职竞争公司后被起诉。", "legal_basis": "《劳动合同法》第23条、第24条", "conclusion": "三个月未支付竞业限制经济补偿的，劳动者可以请求解除竞业限制约定。", "difficulty": "complex"},
    {"case_type": "劳动纠纷", "keywords": "试用期,解除合同,录用条件", "fact_summary": "员工试用期第5个月被公司以不符合录用条件为由辞退，但公司未明确告知录用条件。", "legal_basis": "《劳动合同法》第19条、第21条、第39条", "conclusion": "试用期最长为6个月，但以不符合录用条件为由解除的，用人单位须证明已告知录用条件且经考核不合格。", "difficulty": "complex"},
    {"case_type": "劳动纠纷", "keywords": "年终奖,离职,劳动报酬", "fact_summary": "员工11月离职后，公司以'年终奖仅发放在职员工'为由拒发当年按比例计算的年终奖。", "legal_basis": "《劳动合同法》第18条、第30条", "conclusion": "年终奖如属于劳动报酬的组成部分，即使离职也有权按工作月份比例主张。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "未签劳动合同,双倍工资,二倍工资", "fact_summary": "员工入职8个月公司一直未与其签订书面劳动合同，离职后要求支付双倍工资差额。", "legal_basis": "《劳动合同法》第10条、第82条", "conclusion": "用人单位超过一个月不满一年未签订劳动合同的，应支付双倍工资（最多11个月）。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "孕期,女职工,解除合同,歧视", "fact_summary": "女职工怀孕后被公司以'岗位调整需要'为由调岗降薪，随后以不胜任新岗位为由辞退。", "legal_basis": "《劳动合同法》第42条、《女职工劳动保护特别规定》第5条", "conclusion": "女职工在孕期、产期、哺乳期的，用人单位不得无故解除劳动合同，调岗降薪构成违法。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "劳务派遣,同工同酬,连带责任", "fact_summary": "劳务派遣员工发现与用工单位同岗位正式员工的工资差距达40%，要求补发差额。", "legal_basis": "《劳动合同法》第63条、第92条", "conclusion": "被派遣劳动者享有与用工单位同类岗位劳动者同工同酬的权利，派遣单位和用工单位承担连带责任。", "difficulty": "complex"},
    {"case_type": "劳动纠纷", "keywords": "离职证明,拒绝出具,再就业", "fact_summary": "员工离职后原公司拒绝出具离职证明，导致新公司无法办理入职手续。", "legal_basis": "《劳动合同法》第50条、第89条", "conclusion": "用人单位应当在解除或终止劳动合同时出具证明，拒不出具造成损害的应赔偿。", "difficulty": "common"},

    # ── 合同纠纷 (10) ──
    {"case_type": "合同纠纷", "keywords": "违约金,过高,司法酌减", "fact_summary": "买卖合同中约定违约金为合同总价款的50%，买方违约后认为违约金过高拒绝支付。", "legal_basis": "《民法典》第585条，《合同法解释二》第29条", "conclusion": "违约金超过造成损失的30%即可能被认定为过高，法院可酌情调减。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "格式条款,无效,消费者权益", "fact_summary": "健身房会员合同中约定'概不退费'，消费者受伤后要求退费被拒。", "legal_basis": "《民法典》第496条、第497条", "conclusion": "排除消费者主要权利、免除经营者自身责任的格式条款无效。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "借款合同,利息,高利贷,LPR", "fact_summary": "民间借款约定年利率24%，借款人以利息过高为由拒绝按约定支付。", "legal_basis": "《民法典》第680条，最高人民法院民间借贷司法解释", "conclusion": "民间借贷利率不得超过一年期LPR的四倍，超过部分法院不予支持。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "租赁合同,承租人优先购买权", "fact_summary": "房东在未通知租客的情况下将房屋卖给第三方，租客主张优先购买权。", "legal_basis": "《民法典》第726条", "conclusion": "出租人出卖租赁房屋的应在合理期限内通知承租人，承租人享有优先购买权。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "定金,定金罚则,双倍返还", "fact_summary": "买方向卖方支付定金5万元后，卖方单方面拒绝出售，买方要求双倍返还定金。", "legal_basis": "《民法典》第586条、第587条", "conclusion": "收受定金的一方不履行债务的，应当双倍返还定金。定金不得超过合同总价的20%。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "情势变更,不可抗力,合同解除", "fact_summary": "因政府拆迁导致租赁合同无法继续履行，承租方要求退还剩余租金和押金被拒。", "legal_basis": "《民法典》第533条、第563条", "conclusion": "因不可归责于双方的原因导致合同目的无法实现的，可以解除合同并根据公平原则分担损失。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "买卖合同,质量瑕疵,退货", "fact_summary": "购买的二手汽车被鉴定为事故车，买方要求退还购车款被卖方拒绝。", "legal_basis": "《民法典》第610条、第617条，《消费者权益保护法》第55条", "conclusion": "出卖人交付的标的物不符合质量要求的，买受人可以请求退货。存在欺诈的适用惩罚性赔偿。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "加盟合同,特许经营,信息披露", "fact_summary": "加盟商经营后发现品牌方提供的收入预期严重不实，要求解除加盟合同并退还加盟费。", "legal_basis": "《商业特许经营管理条例》第12条、第23条", "conclusion": "特许人隐瞒重要信息或提供虚假信息的，被特许人可以解除合同并要求赔偿。", "difficulty": "complex"},
    {"case_type": "合同纠纷", "keywords": "口头合同,效力,举证", "fact_summary": "双方口头约定合作开发项目，一方投入资金后另一方否认协议存在。", "legal_basis": "《民法典》第469条、第490条", "conclusion": "口头合同具有法律效力，但举证困难。当事人可通过转账记录、录音、证人等证据证明合同存在。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "电子合同,电子签名,合同效力", "fact_summary": "通过电子签约平台签订的合同，一方事后以'电子签名未经认证'为由否认合同效力。", "legal_basis": "《电子签名法》第14条、《民法典》第491条", "conclusion": "可靠的电子签名与手写签名具有同等法律效力，合同依法成立并生效。", "difficulty": "common"},

    # ── 侵权纠纷 (10) ──
    {"case_type": "侵权", "keywords": "交通事故,人身损害赔偿,误工费", "fact_summary": "交通事故受害方因住院治疗3个月，要求肇事方赔偿医疗费、误工费、护理费等。", "legal_basis": "《民法典》第1179条、《道路交通安全法》第76条", "conclusion": "侵权人应赔偿医疗费、护理费、交通费、误工费、残疾赔偿金等损失。先由交强险赔付，不足部分按责任比例分担。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "医疗损害,医疗事故,举证责任", "fact_summary": "患者手术后出现并发症，认为是医院操作不当导致，医院以'已告知风险'为由拒绝赔偿。", "legal_basis": "《民法典》第1218条、第1222条", "conclusion": "医疗机构有过错的才承担责任。存在隐匿病历、违反诊疗规范等情形的推定有过错。", "difficulty": "complex"},
    {"case_type": "侵权", "keywords": "名誉权,网络侵权,诽谤", "fact_summary": "某人在社交媒体发布针对个人的不实言论，导致其社会评价降低。", "legal_basis": "《民法典》第1024条、第1025条、第1194条", "conclusion": "发布不实信息侵害他人名誉权的，应承担停止侵害、消除影响、赔礼道歉、赔偿损失等责任。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "高空抛物,不明侵权人,补偿责任", "fact_summary": "居民被楼上抛下的物品砸伤，但无法确定具体是哪一户所为。", "legal_basis": "《民法典》第1254条", "conclusion": "难以确定具体侵权人的，除能证明自己不是侵权人的外，由可能加害的建筑物使用人给予补偿。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "产品责任,缺陷产品,惩罚性赔偿", "fact_summary": "消费者购买的电动车电池发生爆炸导致烧伤，要求生产商赔偿。", "legal_basis": "《民法典》第1202条、第1207条，《消费者权益保护法》第55条", "conclusion": "因产品缺陷造成他人损害的，生产者应当承担侵权责任。明知缺陷仍生产的，可适用惩罚性赔偿。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "宠物伤人,动物侵权,管理人责任", "fact_summary": "遛狗时未拴绳的狗咬伤路人，狗主人以'是被咬人主动逗狗'为由拒绝全额赔偿。", "legal_basis": "《民法典》第1245条、第1246条", "conclusion": "饲养的动物造成他人损害的，动物饲养人应承担侵权责任。违反管理规定未对动物采取安全措施的，不因受害人故意而免责。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "环境污染,损害赔偿,举证责任倒置", "fact_summary": "附近工厂排放废气导致周边居民呼吸系统疾病增多，居民集体起诉要求赔偿。", "legal_basis": "《民法典》第1229条、第1230条，《环境保护法》第64条", "conclusion": "环境污染责任适用举证责任倒置，污染者需证明其行为与损害之间不存在因果关系。", "difficulty": "complex"},
    {"case_type": "侵权", "keywords": "网络平台,用户侵权,避风港原则", "fact_summary": "用户在短视频平台上传侵犯他人肖像权的视频，权利人要求平台承担连带责任。", "legal_basis": "《民法典》第1195条、第1197条", "conclusion": "平台接到侵权通知后及时采取删除等措施的，不承担责任；知道或应当知道侵权而未采取措施的承担连带责任。", "difficulty": "complex"},
    {"case_type": "侵权", "keywords": "精神损害赔偿,人格权,严重精神损害", "fact_summary": "受害人在交通事故中致残，要求肇事方赔偿精神损害抚慰金。", "legal_basis": "《民法典》第1183条", "conclusion": "侵害自然人人身权益造成严重精神损害的，被侵权人有权请求精神损害赔偿。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "共同侵权,连带责任,教唆", "fact_summary": "三人共同商议并实施了对某商铺的打砸行为，但其中一人仅负责望风未进入商铺。", "legal_basis": "《民法典》第1168条、第1169条", "conclusion": "二人以上共同实施侵权行为的，应当承担连带责任。教唆、帮助他人实施侵权行为的，承担连带责任。", "difficulty": "common"},

    # ── 刑事 (10) ──
    {"case_type": "刑事", "keywords": "盗窃罪,数额较大,量刑", "fact_summary": "被告人多次盗窃便利店商品，累计金额约5000元，被公诉机关起诉。", "legal_basis": "《刑法》第264条", "conclusion": "盗窃公私财物数额较大的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "故意伤害,轻伤,刑事和解", "fact_summary": "两人因口角发生肢体冲突，一方被打致轻伤二级，受害方报警后双方愿意和解。", "legal_basis": "《刑法》第234条、《刑事诉讼法》第288条", "conclusion": "故意伤害致人轻伤的，可处三年以下有期徒刑。当事人达成和解且被告人真诚悔罪的，可以从宽处理。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "交通肇事,逃逸,自首", "fact_summary": "驾驶员发生交通事故致人死亡后逃离现场，次日主动到公安机关投案。", "legal_basis": "《刑法》第133条、第67条", "conclusion": "交通肇事后逃逸的处三年以上七年以下有期徒刑。主动投案如实供述的构成自首，可从轻或减轻处罚。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "诈骗罪,电信诈骗,数额巨大", "fact_summary": "被告人通过电话冒充公检法人员，骗取受害人转账共计80万元。", "legal_basis": "《刑法》第266条", "conclusion": "诈骗公私财物数额巨大的，处三年以上十年以下有期徒刑并处罚金。电信诈骗属于从重处罚情节。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "正当防卫,防卫过当,故意伤害", "fact_summary": "被告人在被三人围殴过程中掏出匕首反击致一人死亡，辩称属于正当防卫。", "legal_basis": "《刑法》第20条", "conclusion": "对正在进行的严重危及人身安全的暴力犯罪采取防卫行为造成不法侵害人伤亡的，不负刑事责任。", "difficulty": "complex"},
    {"case_type": "刑事", "keywords": "贪污罪,国家工作人员,认罪认罚", "fact_summary": "某国有企业财务人员利用职务便利侵吞公款120万元，案发后主动退赃并认罪认罚。", "legal_basis": "《刑法》第382条、第383条", "conclusion": "贪污数额巨大的处三年以上十年以下有期徒刑。认罪认罚且积极退赃的依法从宽处罚。", "difficulty": "complex"},
    {"case_type": "刑事", "keywords": "危险驾驶,醉驾,酒精含量", "fact_summary": "驾驶员被查获时血液酒精含量为180mg/100ml，但未发生交通事故。", "legal_basis": "《刑法》第133条之一", "conclusion": "醉酒驾驶机动车（血液酒精含量≥80mg/100ml）的，处拘役并处罚金。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "侵犯公民个人信息,出售信息,情节严重", "fact_summary": "房产中介员工将5000余条客户个人信息出售给装修公司获利3万元。", "legal_basis": "《刑法》第253条之一", "conclusion": "向他人出售或提供公民个人信息情节严重的，处三年以下有期徒刑或拘役，并处罚金。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "贪污贿赂,非国家工作人员受贿", "fact_summary": "某民营企业采购经理收受供应商回扣共计15万元，在采购中为其提供便利。", "legal_basis": "《刑法》第163条", "conclusion": "公司企业人员利用职务便利收受回扣归个人所有的，以非国家工作人员受贿罪论处。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "非法吸收公众存款,P2P,集资", "fact_summary": "某P2P平台未经批准通过网络向社会公众吸收资金共计5亿元，涉及投资人3000余人。", "legal_basis": "《刑法》第176条", "conclusion": "非法吸收公众存款扰乱金融秩序的处三年以上十年以下有期徒刑并处罚金。积极退赃退赔的可从宽。", "difficulty": "complex"},

    # ── 房产 (10) ──
    {"case_type": "房产", "keywords": "房屋买卖,一房二卖,违约责任", "fact_summary": "卖房人与买房人签订合同后又将房屋卖给第三人并办理了过户，第一个买房人起诉维权。", "legal_basis": "《民法典》第577条、第584条", "conclusion": "一房二卖构成根本违约，卖房人应承担违约责任，赔偿买房人实际损失包括房屋差价。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "租赁纠纷,拖欠租金,解除合同", "fact_summary": "租客连续三个月未支付租金，房东要求解除租赁合同并收回房屋。", "legal_basis": "《民法典》第722条", "conclusion": "承租人无正当理由未支付或迟延支付租金的，出租人经催告后可解除合同。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "拆迁补偿,征收,补偿标准", "fact_summary": "被征收人对政府公布的房屋征收补偿标准不满，认为远低于市场价。", "legal_basis": "《国有土地上房屋征收与补偿条例》第17条、第19条", "conclusion": "房屋征收补偿不得低于征收决定公告之日类似房地产的市场价格。被征收人有权申请行政复议或提起诉讼。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "物业纠纷,物业费,服务质量", "fact_summary": "业主以物业公司安保不力导致家中被盗为由，拒缴物业费两年。", "legal_basis": "《民法典》第942条、第944条", "conclusion": "物业服务人应按约定提供服务，业主不得以未接受或无需接受服务为由拒交物业费。服务质量问题应另案主张。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "产权纠纷,借名买房,实际权利人", "fact_summary": "因限购政策，甲借用乙的名义购买房屋，后乙拒绝配合将房屋过户给甲。", "legal_basis": "《民法典》第209条、第220条", "conclusion": "借名买房协议如不违反法律强制性规定一般有效，实际出资人有权要求出名人配合办理过户。", "difficulty": "complex"},
    {"case_type": "房产", "keywords": "二手房买卖,面积误差,差价退还", "fact_summary": "购买的二手房实际测绘面积比合同约定面积少了5平方米，买方要求退还差价。", "legal_basis": "《民法典》第610条、第617条", "conclusion": "交付房屋面积与约定不符的，面积误差比超出3%的买受人可以请求解除合同或退还差价。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "相邻关系,采光权,通风", "fact_summary": "邻居新建的房屋严重遮挡了自家客厅的采光和通风，要求拆除部分建筑被拒。", "legal_basis": "《民法典》第293条、第294条", "conclusion": "建造建筑物不得妨碍相邻建筑物的通风、采光和日照。受妨碍的权利人可以请求排除妨碍或赔偿损失。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "小产权房,买卖合同,合同效力", "fact_summary": "购买农村集体土地上的小产权房后，被相关部门认定为违法建筑予以拆除。买房人起诉要求退钱。", "legal_basis": "《民法典》第153条、《土地管理法》第63条", "conclusion": "小产权房买卖违反法律强制性规定，合同无效。双方按过错程度承担相应责任，卖方应退还购房款。", "difficulty": "complex"},
    {"case_type": "房产", "keywords": "装修纠纷,工期延误,质量不合格", "fact_summary": "装修公司延期三个月仍未完工，且已完成的墙面施工存在严重质量问题。", "legal_basis": "《民法典》第577条、第781条", "conclusion": "承揽人交付的工作成果不符合质量要求的，定作人可以请求修理、重作、减少报酬或赔偿损失。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "土地使用权,70年,续期", "fact_summary": "住宅建设用地使用权即将满70年，业主咨询是否可以自动续期以及是否需要缴费。", "legal_basis": "《民法典》第359条", "conclusion": "住宅建设用地使用权期限届满的自动续期。续期费用的缴纳或减免依照法律法规办理。", "difficulty": "common"},

    # ── 公司 (10) ──
    {"case_type": "公司", "keywords": "股权转让,优先购买权,股东", "fact_summary": "有限责任公司股东将其股权转让给第三人，另一股东主张优先购买权并起诉。", "legal_basis": "《公司法》(2023修订) 第84条、第85条", "conclusion": "股东向股东以外的人转让股权的，应当书面通知其他股东，其他股东在同等条件下享有优先购买权。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "公司决议,撤销之诉,程序违法", "fact_summary": "公司未通知某股东参会即形成股东会决议，该股东知情后起诉要求撤销决议。", "legal_basis": "《公司法》(2023修订) 第26条", "conclusion": "股东会召集程序违反法律或章程的，股东可自决议作出之日起六十日内请求法院撤销。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "股东知情权,会计账簿,查阅权", "fact_summary": "小股东怀疑公司账目存在问题，要求查阅公司会计账簿和原始凭证被拒。", "legal_basis": "《公司法》(2023修订) 第57条", "conclusion": "股东有权查阅公司会计账簿，提出书面请求并说明目的。公司拒绝的，股东可向法院起诉。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "公司解散,清算,清算义务", "fact_summary": "公司被吊销营业执照后股东未在法定期限内组织清算，债权人起诉要求股东对公司债务承担连带责任。", "legal_basis": "《公司法》(2023修订) 第232条", "conclusion": "公司被吊销营业执照后应在15日内组织清算组。逾期不清算的，清算义务人应对公司债务承担赔偿责任。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "法定代表人,越权行为,善意相对人", "fact_summary": "法定代表人未经股东会同意擅自以公司名义签订大额担保合同，公司以越权为由拒绝履行。", "legal_basis": "《民法典》第61条、《公司法》(2023修订) 第15条", "conclusion": "法定代表人超越权限订立的合同，除相对人知道或应当知道其越权外，对公司发生效力。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "股权代持,实际出资人,显名化", "fact_summary": "实际出资人要求变更为公司显名股东，但其他股东过半数不同意。", "legal_basis": "《公司法》(2023修订) 第56条", "conclusion": "实际出资人要求显名需经其他股东过半数同意，否则只能依据代持协议向名义股东主张权利。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "抽逃出资,注册资本,连带责任", "fact_summary": "公司股东在增资后将增资款项以'借款'名义转出，公司债权人要求该股东在抽逃范围内承担责任。", "legal_basis": "《公司法》(2023修订) 第53条", "conclusion": "股东抽逃出资的，在抽逃出资本息范围内对公司债务不能清偿的部分承担补充赔偿责任。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "公司人格否认,混同,连带责任", "fact_summary": "一人公司股东的个人账户与公司账户混用，公司无力偿债时债权人要求股东承担连带责任。", "legal_basis": "《公司法》(2023修订) 第23条", "conclusion": "一人公司股东不能证明公司财产独立于个人财产的，应对公司债务承担连带责任。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "股权激励,退出机制,回购", "fact_summary": "员工通过股权激励获得公司股份，离职后公司拒绝按约定价格回购其持有的股权。", "legal_basis": "《公司法》(2023修订) 第162条", "conclusion": "股权激励属于合同关系，员工有权依据股权激励协议要求公司或其指定的第三方按约定价格回购股权。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "对赌协议,业绩补偿,股份回购", "fact_summary": "投资人与目标公司签订对赌协议，目标公司未达到业绩承诺，投资人要求公司实际控制人履行回购义务。", "legal_basis": "《民法典》第577条、《公司法》(2023修订) 相关规定", "conclusion": "投资人与股东/实际控制人对赌的协议有效。与公司对赌的需履行减资程序，否则可能无法执行。", "difficulty": "complex"},

    # ── 知识产权 (10) ──
    {"case_type": "知识产权", "keywords": "商标侵权,近似商标,混淆", "fact_summary": "某公司在同类商品上使用与知名注册商标近似的标识，导致消费者混淆。", "legal_basis": "《商标法》第57条、第63条", "conclusion": "未经许可在相同商品上使用近似商标容易导致混淆的构成商标侵权，应停止侵权并赔偿损失。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "著作权,抄袭,实质性相似", "fact_summary": "网络小说作者发现另一部作品的故事情节、人物关系与自己的高度相似，起诉抄袭。", "legal_basis": "《著作权法》第52条、第54条", "conclusion": "未经许可使用他人具有独创性的表达构成抄袭侵权。思想不属于保护对象，但具体表达受保护。", "difficulty": "complex"},
    {"case_type": "知识产权", "keywords": "专利侵权,实用新型,等同原则", "fact_summary": "某公司生产的产品与他人的实用新型专利在技术特征上存在细微差异，被专利权人起诉侵权。", "legal_basis": "《专利法》第64条、第71条", "conclusion": "被诉侵权技术方案包含与专利权利要求记载的全部技术特征相同或等同的特征的，构成侵权。", "difficulty": "complex"},
    {"case_type": "知识产权", "keywords": "商业秘密,竞业限制,不正当竞争", "fact_summary": "离职员工将原公司的客户名单和技术参数带到竞争对手公司使用，原公司以侵犯商业秘密起诉。", "legal_basis": "《反不正当竞争法》第9条、第17条", "conclusion": "非法获取、披露或使用他人商业秘密的构成不正当竞争，应停止侵权并赔偿损失。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "字体侵权,商用授权,著作权", "fact_summary": "某电商商家使用未经授权的字体制作商品宣传图，被字体公司索赔10万元。", "legal_basis": "《著作权法》第3条、第54条", "conclusion": "具有独创性的字体属于美术作品受著作权保护，商业使用需要获得授权。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "软件著作权,开源协议,GPL", "fact_summary": "某公司使用了GPL开源代码开发商业软件但未公开源代码，被开源社区投诉。", "legal_basis": "《著作权法》第3条、第53条，GPL许可协议", "conclusion": "使用GPL代码应遵守许可协议要求。对GPL代码的衍生作品也应开源，否则构成著作权侵权。", "difficulty": "complex"},
    {"case_type": "知识产权", "keywords": "商标恶意注册,囤积商标,无效", "fact_summary": "某公司大量注册与知名品牌近似的商标但均未实际使用，被权利人申请宣告无效。", "legal_basis": "《商标法》第4条、第44条", "conclusion": "不以使用为目的的恶意商标注册申请应当予以驳回或宣告无效。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "地理标志,证明商标,产地", "fact_summary": "非产地生产者在其产品上使用与地理标志近似的名称，被地理标志权利人起诉。", "legal_basis": "《商标法》第16条、《地理标志产品保护规定》", "conclusion": "非产地产品使用地理标志或近似名称误导公众的构成侵权，应停止使用并赔偿损失。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "网络转载,信息网络传播权,合理使用", "fact_summary": "某资讯网站未经授权转载了报社的新闻报道全文，被诉侵犯信息网络传播权。", "legal_basis": "《著作权法》第10条、第24条、《信息网络传播权保护条例》第6条", "conclusion": "转载时事新闻中的事实部分属于合理使用。但转载含独创性表达的作品全文须经许可并支付报酬。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "AI生成内容,著作权归属,作者", "fact_summary": "某公司使用AI工具生成的图片被竞争对手未经许可使用，公司起诉侵权但被质疑著作权资格。", "legal_basis": "《著作权法》第3条、第11条", "conclusion": "AI生成内容的著作权归属尚无明确法律规定。若AI仅作为辅助工具且人类有创造性贡献的，可能受著作权保护。", "difficulty": "complex"},
]

# 变体生成 Prompt
VARIANT_PROMPT = """你是一位法律案例数据增强专家。请根据以下种子案例，生成{variant_count}个变体案例。

每个变体案例必须：
1. 保持相同的 case_type（案由）
2. 改变 fact_summary（事实摘要）中的具体事实细节（当事人名称、金额、时间、地点、情节变化等），使得每个案例反映该案由下的不同具体场景
3. 调整 keywords 以匹配新的事实
4. 保持 legal_basis 的法律准确性（可以引入该案由涉及的其他相关法条）
5. 根据事实调整 conclusion
6. difficulty 可以有所变化

种子案例：
- case_type: {case_type}
- keywords: {keywords}
- fact_summary: {fact_summary}
- legal_basis: {legal_basis}
- conclusion: {conclusion}
- difficulty: {difficulty}

请直接以JSON数组格式输出{variant_count}个变体（仅输出JSON，不要其他文字）：
[
  {{"case_type": "...", "keywords": "...", "fact_summary": "...", "legal_basis": "...", "conclusion": "...", "difficulty": "..."}},
  ...
]"""


def generate_variants(seed: dict, count: int = 8) -> list[dict]:
    """为一个种子案例生成变体"""
    prompt = VARIANT_PROMPT.format(
        variant_count=count,
        case_type=seed["case_type"],
        keywords=seed["keywords"],
        fact_summary=seed["fact_summary"],
        legal_basis=seed["legal_basis"],
        conclusion=seed["conclusion"],
        difficulty=seed["difficulty"],
    )
    try:
        resp = Generation.call(
            model=LLM_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=prompt,
            result_format="message",
            max_tokens=2048,
            temperature=0.7,
        )
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content.strip()
            content = content.strip().lstrip("```json").rstrip("```").strip()
            import json
            variants = json.loads(content)
            return variants
        else:
            print(f"  API error: {resp.code} - {resp.message}")
            return []
    except Exception as e:
        print(f"  Error: {e}")
        return []


def main():
    print(f"初始化案例数据库...")
    init_db()
    initial_count = get_case_count()
    print(f"当前案例数: {initial_count}")

    if initial_count > 0:
        resp = input("数据库已有数据，是否清空并重新生成？(y/N): ")
        if resp.lower() != 'y':
            print("已取消。")
            return
        import sqlite3
        from app.core.config import LEGAL_CASES_DB
        conn = sqlite3.connect(LEGAL_CASES_DB)
        conn.execute("DELETE FROM legal_cases")
        conn.commit()
        conn.close()
        print("已清空。")

    # 先插入所有种子案例
    print(f"\n插入 {len(SEED_SCENARIOS)} 个种子案例...")
    insert_cases(SEED_SCENARIOS)
    print(f"种子案例已入库。当前总数: {get_case_count()}")

    # 为每个种子生成变体
    variants_per_seed = 5  # 每个种子生成5个变体
    total_variants = 0
    print(f"\n为每个种子生成 {variants_per_seed} 个变体...")

    for i, seed in enumerate(SEED_SCENARIOS):
        print(f"[{i+1}/{len(SEED_SCENARIOS)}] {seed['case_type']}: {seed['keywords'][:40]}...")
        variants = generate_variants(seed, variants_per_seed)
        if variants:
            insert_cases(variants)
            total_variants += len(variants)
            print(f"  → 生成了 {len(variants)} 个变体")
        time.sleep(0.3)  # 避免 API 限流

    final_count = get_case_count()
    print(f"\n{'='*50}")
    print(f"生成完成！")
    print(f"种子案例: {len(SEED_SCENARIOS)}")
    print(f"生成变体: {total_variants}")
    print(f"案例总数: {final_count}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
```

- [ ] **步骤 2：验证脚本语法正确**

```bash
uv run python -c "import py_compile; py_compile.compile('scripts/generate_cases.py', doraise=True); print('Syntax OK')"
```
预期：输出 `Syntax OK`

- [ ] **步骤 3：Commit**

```bash
git add scripts/generate_cases.py
git commit -m "feat: add legal case data generation script with 80 seed scenarios"
```

---

### 任务 9：更新法律顾问 Agent

**文件：**
- 修改：`app/agents/legal_advisor.py`

- [ ] **步骤 1：修改 legal_advisor.py**

变更要点：
1. 新增 `search_legal_cases` 工具
2. 更新系统提示词，加入案例库使用指引和 Self-RAG 行为说明

```python
# app/agents/legal_advisor.py — 修改部分

# 在文件顶部新增 import
from app.tools.case_search import search_legal_cases

# 修改 tool 列表（原为 [search_law_knowledge, web_search]）
agent = create_agent(
    model=model,
    tools=[search_law_knowledge, search_legal_cases, web_search],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer,
)

# 更新 SYSTEM_PROMPT（替换原有 SYSTEM_PROMPT）
SYSTEM_PROMPT = """你是「法智 LexMind」，一位专业的中国法律AI助手。

专业领域：
- 精通中国法律体系，包括但不限于：宪法、民法典、刑法、行政法、公司法、劳动合同法、知识产权法、诉讼法、经济法等
- 熟悉法律逻辑、裁判规则和最高人民法院司法解释
- 能够进行法条原文引用和法律分析

工具使用指南：
- **search_law_knowledge**: 搜索法律知识库，获取法条原文和司法解释。系统会自动进行多轮检索以确保召回质量
- **search_legal_cases**: 搜索法律案例库，查找类似判例的参考结论和法律依据。遇到需要了解司法实践和裁判倾向的问题时优先调用
- **web_search**: 搜索互联网获取最新政策动态、新闻事件、学术观点等实时信息。仅在知识库和案例库信息不足或需要最新资讯时使用

检索策略：
- 优先使用 search_law_knowledge 检索法条原文
- 涉及具体纠纷类型时，同步调用 search_legal_cases 了解裁判实践
- 如果检索结果不充分，系统会自动改写查询词进行补充检索
- 对不确定的问题明确表示不确定，建议咨询执业律师

行为准则：
- 按「事实梳理→法律适用→分析推理→结论」的逻辑展开分析
- 严格区分「法律明确规定」「司法解释」「裁判实践」「学理观点」
- 引用法条时标明法律名称和条款编号
- 引用案例时说明案由和裁判要点

回答格式：
1. 📜 **相关法条**（标明法律+条款编号+原文引用。若未找到则说明）
2. ⚖️ **法律分析**（基于事实和法律的推理过程，可引用类似案例）
3. ✅ **结论/建议**
4. ⚠️ **免责声明**：本回答由AI生成，仅供参考，不构成法律意见。涉及重要法律事务请咨询执业律师。"""
```

完整的修改后 `legal_advisor.py`：
```python
import os
from pathlib import Path
import sqlite3
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_tavily import TavilySearch
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage, AIMessageChunk, AIMessage
from langchain_core.tools import tool
from app.core.config import (
    DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, LLM_MODEL,
    CHECKPOINT_DB,
)
from app.rag.retriever import search_knowledge, format_knowledge_context
from app.tools.case_search import search_legal_cases
from app.common.logger import logger
load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# 搜索工具
web_search = TavilySearch(max_result=5, topic="general")

@tool
def search_law_knowledge(query: str) -> str:
    """搜索法律知识库，获取相关法条原文和司法解释。输入自然语言问题，返回相关法律条文。"""
    docs = search_knowledge(query)
    return format_knowledge_context(docs)

# 初始化模型
model = init_chat_model(
    model=LLM_MODEL,
    model_provider="openai",
    base_url=DASHSCOPE_BASE_URL,
    api_key=DASHSCOPE_API_KEY,
)

# 连接sqlite
connection = sqlite3.connect(CHECKPOINT_DB, check_same_thread=False)
checkpointer = SqliteSaver(connection)
checkpointer.setup()

# 创建会话管理表
connection.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        thread_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
""")
connection.commit()

SYSTEM_PROMPT = """你是「法智 LexMind」，一位专业的中国法律AI助手。

专业领域：
- 精通中国法律体系，包括但不限于：宪法、民法典、刑法、行政法、公司法、劳动合同法、知识产权法、诉讼法、经济法等
- 熟悉法律逻辑、裁判规则和最高人民法院司法解释
- 能够进行法条原文引用和法律分析

工具使用指南：
- **search_law_knowledge**: 搜索法律知识库，获取法条原文和司法解释。系统会自动进行多轮检索以确保召回质量
- **search_legal_cases**: 搜索法律案例库，查找类似判例的参考结论和法律依据。遇到需要了解司法实践和裁判倾向的问题时优先调用
- **web_search**: 搜索互联网获取最新政策动态、新闻事件、学术观点等实时信息。仅在知识库和案例库信息不足或需要最新资讯时使用

检索策略：
- 优先使用 search_law_knowledge 检索法条原文
- 涉及具体纠纷类型时，同步调用 search_legal_cases 了解裁判实践
- 如果检索结果不充分，系统会自动改写查询词进行补充检索
- 对不确定的问题明确表示不确定，建议咨询执业律师

行为准则：
- 按「事实梳理→法律适用→分析推理→结论」的逻辑展开分析
- 严格区分「法律明确规定」「司法解释」「裁判实践」「学理观点」
- 引用法条时标明法律名称和条款编号
- 引用案例时说明案由和裁判要点

回答格式：
1. 📜 **相关法条**（标明法律+条款编号+原文引用。若未找到则说明）
2. ⚖️ **法律分析**（基于事实和法律的推理过程，可引用类似案例）
3. ✅ **结论/建议**
4. ⚠️ **免责声明**：本回答由AI生成，仅供参考，不构成法律意见。涉及重要法律事务请咨询执业律师。"""

agent = create_agent(
    model=model,
    tools=[search_law_knowledge, search_legal_cases, web_search],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer,
)


def _is_new_thread(thread_id: str) -> bool:
    """检查是否为新会话"""
    row = connection.execute(
        "SELECT 1 FROM sessions WHERE thread_id = ?", (thread_id,)
    ).fetchone()
    return row is None


def _upsert_session(thread_id: str, title: str):
    """创建或更新会话记录"""
    connection.execute(
        """INSERT INTO sessions (thread_id, title, created_at, updated_at)
           VALUES (?, ?, datetime('now','localtime'), datetime('now','localtime'))
           ON CONFLICT(thread_id) DO UPDATE SET
           title = excluded.title,
           updated_at = datetime('now','localtime')""",
        (thread_id, title[:80])
    )
    connection.commit()


def list_sessions() -> list[dict]:
    """列出所有会话"""
    rows = connection.execute(
        "SELECT thread_id, title, created_at, updated_at FROM sessions ORDER BY updated_at DESC"
    ).fetchall()
    return [
        {"thread_id": r[0], "title": r[1], "created_at": r[2], "updated_at": r[3]}
        for r in rows
    ]


def delete_session(thread_id: str):
    """删除会话及其消息"""
    clear_legal_session(thread_id)
    connection.execute("DELETE FROM sessions WHERE thread_id = ?", (thread_id,))
    connection.commit()


async def legal_chat(prompt: str, image: str, thread_id: str):
    """法律问答 - 流式对话"""
    logger.info(f"[法律咨询]: {prompt}, thread_id: {thread_id}")
    if _is_new_thread(thread_id):
        _upsert_session(thread_id, prompt)
    else:
        connection.execute(
            "UPDATE sessions SET updated_at = datetime('now','localtime') WHERE thread_id = ?",
            (thread_id,)
        )
        connection.commit()
    try:
        if not image or image.strip() == "":
            message = HumanMessage(content=prompt)
        else:
            message = HumanMessage(content=[
                {"type": "image", "url": image},
                {"type": "text", "text": prompt}
            ])

        for chunk, metadata in agent.stream(
            {"messages": [message]},
            {"configurable": {"thread_id": thread_id}},
            stream_mode="messages"
        ):
            if isinstance(chunk, AIMessageChunk) and chunk.content:
                yield chunk.content

    except Exception as e:
        logger.error(f"\n[错误]: {str(e)}")
        yield "抱歉，系统出现了一些问题，请稍后重试。"


def clear_legal_session(thread_id: str):
    """清空法律问答会话"""
    logger.info(f"清空法律会话, thread_id: {thread_id}")
    checkpointer.delete_thread(thread_id)


def get_legal_messages(thread_id: str) -> list[dict[str, str]]:
    """获取法律问答历史消息"""
    logger.info(f"获取法律历史消息, thread_id: {thread_id}")
    checkpoint = checkpointer.get({"configurable": {"thread_id": thread_id}})
    if not checkpoint:
        return []
    channel_values = checkpoint.get("channel_values")
    if not channel_values:
        return []
    messages = channel_values.get("messages", [])
    if not messages:
        return []
    result = []
    for msg in messages:
        if not msg.content:
            continue
        if isinstance(msg, HumanMessage):
            result.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage):
            result.append({"role": "assistant", "content": msg.content})
    return result
```

- [ ] **步骤 2：验证 Agent 可正常初始化**

```bash
uv run python -c "from app.agents.legal_advisor import agent; print(f'Agent created with {len(agent.tools)} tools'); print([t.name for t in agent.tools])"
```
预期：输出工具列表包含 `search_law_knowledge`, `search_legal_cases`, `web_search`

- [ ] **步骤 3：Commit**

```bash
git add app/agents/legal_advisor.py
git commit -m "feat: integrate case search tool and update legal advisor system prompt"
```

---

### 任务 10：集成验证

**文件：** 无新文件，验证全链路。

- [ ] **步骤 1：验证后端启动正常**

```bash
uv run python -c "
from app.main import app
print(f'App: {app.title}')
print(f'Routes: {len(app.routes)}')
for r in app.routes:
    if hasattr(r, 'path') and hasattr(r, 'methods'):
        print(f'  {r.methods} {r.path}')
"
```
预期：输出包含所有路由，Chat 路由正常

- [ ] **步骤 2：端到端检索测试**

```bash
uv run python -c "
from app.rag.retriever import search_knowledge, format_knowledge_context
import time
start = time.time()
docs = search_knowledge('用人单位违法解除劳动合同需要赔偿多少')
elapsed = time.time() - start
print(f'检索耗时: {elapsed:.2f}s')
print(f'文档数: {len(docs)}')
print(format_knowledge_context(docs)[:500])
"
```
预期：正常输出检索结果（需要有效的 API Key 和已有向量数据）

- [ ] **步骤 3：验证案例库工具可被 Agent 调用**

```bash
uv run python -c "
from app.tools.case_db import init_db, insert_cases, get_case_count
init_db()
print(f'案例库已有: {get_case_count()} 条')
from app.tools.case_search import search_legal_cases
result = search_legal_cases.invoke('公司违法解除劳动合同 赔偿')
print(result[:300])
"
```
预期：案例库可能为空但工具可正常返回提示信息

- [ ] **步骤 4：Commit（如有微调）**

```bash
git add -A
git commit -m "chore: integration verification and final adjustments"
```

---

## 执行顺序

任务 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10（严格串行，因为后续任务依赖前面的模块）

## 运行数据生成脚本

任务 8 完成后，手动运行以下命令生成约 500 条案例数据：

```bash
uv run python scripts/generate_cases.py
```

这需要有效的 DASHSCOPE_API_KEY 环境变量，耗时约 2-3 分钟（80 × 0.3s 延迟 + API 调用时间）。
