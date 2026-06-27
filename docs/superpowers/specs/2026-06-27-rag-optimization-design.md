# 法智 LexMind — 检索管线优化与主动决策升级设计方案

日期: 2026-06-27
状态: 待审查

---

## 1. 目标

1. **进阶检索管线**: 实现 HyDE 假设文档嵌入 + DashScope Rerank 重排序，替代当前裸 `similarity_search`
2. **Self-RAG 反思机制**: 检索后评估充分性，不足时自动改写查询发起多轮检索（最多 2 轮）
3. **工具扩展**: 新增法律案例库 SQL 查询工具，与现有知识库检索 + 网页搜索组成三工具体系
4. **案例库数据**: 内置 80 个种子场景，通过 LLM 变体生成扩展至约 500 条结构化案例

---

## 2. 架构变更

```
当前:
  User Query → Embedding → similarity_search(top_k=5) → format → LLM 回答

优化后:
  User Query → HyDE 生成假设回答 → Embedding
  → similarity_search(扩大召回 top_k=20)
  → DashScope Rerank API 精排(top_k=5)
  → Self-RAG 评估 {confidence, missing}
     ├─ confidence ≥ 3 → 直接生成回答
     └─ confidence < 3 → 改写 query → 第二轮检索 → Rerank → 生成回答
```

---

## 3. 模块设计

### 3.1 `app/rag/hyde.py` — HyDE 假设文档嵌入

- **函数**: `generate_hypothetical_answer(query: str) -> str`
- **逻辑**: 调用 DashScope LLM（轻量 prompt），生成一份"假设性法律回答"作为检索锚点
- **Prompt 要点**: 不要求事实准确，只要求结构像法律文书，包含可能的法条引用格式
- **缓存**: 对相同 query 缓存结果（60 秒 TTl），避免重复调用 LLM

### 3.2 `app/rag/reranker.py` — DashScope Rerank 重排序

- **类**: `DashScopeReranker`
- **方法**: `rerank(query: str, documents: list[str], top_k: int) -> list[tuple[int, float]]`
- **API**: `dashscope.TextReRank.call()` — 使用 `gte-rerank-v2` 模型
- **输入**: 原始用户 query + 候选文档列表
- **输出**: 按重排序得分降序的 (索引, 分数) 列表，截取 top_k
- **容错**: API 调用失败时降级为原始顺序返回

### 3.3 `app/rag/self_rag.py` — 检索反思与多轮控制

- **函数 A**: `evaluate_retrieval(query: str, docs: list[str]) -> dict`
  - LLM 评估检索结果，返回 `{confidence: 1-5, missing: str}`
  - confidence: 1=完全不够, 3=基本够用, 5=非常充分
  - missing: 描述缺少哪方面信息

- **函数 B**: `rewrite_query(original_query: str, missing_info: str) -> str`
  - 根据缺失信息改写/扩展查询词，侧重法律术语化

- **函数 C**: `multi_round_search(query: str, max_rounds: int = 2) -> list[LCDocument]`
  - 编排完整检索流程：HyDE → 向量检索 → Rerank → 评估 → 可能改写重试
  - 最多 2 轮，每轮记录已检索文档防止重复

### 3.4 `app/rag/retriever.py` (修改)

- 保留 `format_knowledge_context()` 不变
- `search_knowledge()` → 内部改为调用 `multi_round_search()`
- 新增 `search_knowledge_raw()` 提供不经过 Self-RAG 的原始检索（用于 Agent 内部灵活调用）

### 3.5 `app/tools/case_db.py` — 案例库 SQLite 管理

- **数据库**: `db/legal_cases.db`
- **表结构**:
  ```sql
  CREATE TABLE legal_cases (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      case_type TEXT NOT NULL,        -- 案由: 婚姻家庭/劳动纠纷/合同/侵权/刑事/房产/公司/知产
      keywords TEXT NOT NULL,         -- 关键词，逗号分隔
      fact_summary TEXT NOT NULL,     -- 事实摘要 (200-500字)
      legal_basis TEXT NOT NULL,      -- 法律依据，含具体法条引用
      conclusion TEXT NOT NULL,       -- 参考结论
      difficulty TEXT DEFAULT 'common' -- common/complex
  );
  CREATE INDEX idx_case_type ON legal_cases(case_type);
  ```
- **函数**: `init_db()`, `insert_cases()`, `search_cases(case_type, keywords, limit)`, `get_case_count()`

### 3.6 `app/tools/case_search.py` — 案例库查询工具

- **LangChain Tool**: `search_legal_cases`
- **描述**: "搜索法律案例库，查找类似判例。输入含案由和关键词的描述，返回相关案例的事实摘要、法律依据和结论。"
- **实现**: 对 case_type + keywords 在 SQLite 中做 LIKE 模糊匹配，返回 top_k=3
- 如果 case_type 不明确，跨全部类型搜索

### 3.7 `scripts/generate_cases.py` — 案例数据生成脚本

- **80 个种子场景**: 硬编码，覆盖 8 大类别 × 10 个场景
  - 婚姻家庭: 离婚财产分割、子女抚养权、彩礼返还、家庭暴力...
  - 劳动纠纷: 违法解除劳动合同、加班费争议、工伤认定...
  - 合同: 买卖合同纠纷、租赁合同违约、借款合同利息...
  - 侵权: 交通事故赔偿、医疗损害赔偿、名誉权侵权...
  - 刑事: 盗窃罪量刑、故意伤害、交通肇事、诈骗...
  - 房产: 房屋买卖合同纠纷、租赁纠纷、拆迁补偿...
  - 公司: 股权转让、公司决议效力、股东知情权...
  - 知产: 商标侵权、著作权纠纷、专利侵权...
- **变体生成**: 每个种子调用 LLM 生成 8 个变体（不同问法/角度/细节），附带完整字段
- **去重**: 按 fact_summary 的语义相似度去重，目标最终 500 条
- **入库**: 写入 `db/legal_cases.db`

### 3.8 `app/agents/legal_advisor.py` (修改)

- **新增工具**: `search_legal_cases`
- **升级工具**: `search_law_knowledge` 内部集成 HyDE + Rerank
- **系统提示词更新**: 增加 Self-RAG 行为指令 + 案例库使用指引

### 3.9 `app/core/config.py` (修改)

新增配置项:
```python
HYDE_ENABLED = True
RERANK_MODEL = "gte-rerank-v2"
SELF_RAG_MAX_ROUNDS = 2
SELF_RAG_CONFIDENCE_THRESHOLD = 3  # 1-5 scale
RETRIEVAL_FETCH_K = 20  # 粗排阶段召回量
LEGAL_CASES_DB = str(PROJECT_ROOT / "db" / "legal_cases.db")
```

---

## 4. 数据流示例

```
用户: "公司在什么情况下可以单方面解除劳动合同？"

→ HyDE 生成假设回答:
  "根据《劳动合同法》第39条，劳动者有下列情形之一的，
   用人单位可以解除劳动合同：(一)在试用期间被证明不符合录用条件..."

→ 向量检索 (用假设回答 embedding)
→ 召回 20 条候选（含劳动合同法原文、司法解释、相关判例）

→ DashScope Rerank 精排取 top 5

→ Self-RAG 评估: confidence=5（已覆盖法条原文+常见情形+程序要求）

→ LLM 生成最终回答（附法条引用 + 分析）
```

---

## 5. 容错设计

| 故障点 | 降级策略 |
|--------|----------|
| HyDE LLM 调用失败 | 跳过 HyDE，用原始 query 检索 |
| Rerank API 失败 | 跳过精排，保留向量相似度排序 |
| Self-RAG 评估失败 | 默认 confidence=3，直接生成回答 |
| 案例库为空 | 工具返回"暂无相关案例"，不阻断主流程 |
| 第二轮检索仍不足 | 将现有结果 + missing 信息一起给 LLM，让 LLM 自行判断 |

---

## 6. 验收标准

1. HyDE 生成的假设回答包含法条引用格式
2. Rerank 精排后 top_k 文档的语义相关度明显优于纯 Embedding 排序
3. Self-RAG 评估对明显不足的检索结果能正确触发第二轮搜索
4. `search_legal_cases` 工具可被 Agent 正常调用并返回结构化结果
5. `python scripts/generate_cases.py` 可成功生成约 500 条案例数据
6. 现有聊天 API 不破坏，向后兼容
