# 法智 LexMind — 技术实现文档

> 一个面向律师和法学生的专业法律 AI 助手，基于 RAG 知识库增强生成，集成多轮反思检索、实体感知查询增强与实时流式交互。

---

## 1. 项目概述

**法智 LexMind** 是面向中国法律场景的智能问答系统。核心能力包括：法律咨询问答、知识库管理、法律文档分析。后端基于 **FastAPI + LangChain + LangGraph**，前端使用 **Vue 3 (Composition API) + Vite**。

### 技术栈

| 层级 | 技术选型 |
|------|----------|
| LLM | 阿里云 DashScope `qwen-plus` (openai-compatible) |
| Embedding | DashScope `text-embedding-v3` — 自定义兼容类 |
| 向量数据库 | ChromaDB + `langchain-chroma` wrapper |
| Agent 框架 | LangChain `create_agent` + LangGraph `SqliteSaver` |
| 后端 | FastAPI + SSE 流式响应 |
| 前端 | Vue 3 + Vue Router (hash mode) + marked |
| Reranker | DashScope `gte-rerank-v2` API |
| 搜索引擎 | TavilySearch (LangChain 集成) |
| 包管理 | uv (Python) / npm (前端) |

---

## 2. 系统架构

```
┌─────────────┐     SSE Stream      ┌──────────────┐
│  Vue 3 SPA  │ ◄────────────────── │   FastAPI     │
│  (Frontend) │                     │   (Backend)   │
└──────┬──────┘                     └──────┬───────┘
       │                                   │
       │  /api/v1/chat/stream              │
       │  /api/v1/knowledge/*              │
       │  /api/v1/document/*               │
       │                                   │
       │                    ┌──────────────┴──────────────┐
       │                    │     LangChain Agent          │
       │                    │  ┌─────────────────────────┐ │
       │                    │  │ search_law_knowledge     │ │──────┐
       │                    │  │ search_legal_cases       │ │──┐   │
       │                    │  │ web_search (Tavily)      │ │  │   │
       │                    │  └─────────────────────────┘ │  │   │
       │                    └──────────────┬──────────────┘  │   │
       │                                   │                 │   │
       │          ┌────────────────────────┼─────────────────┘   │
       │          │                        │                     │
       │          ▼                        ▼                     ▼
       │  ┌──────────────┐    ┌─────────────────────┐    ┌────────────┐
       │  │  RAG Pipeline │    │  NLP Processing     │    │  Case DB   │
       │  │  ──────────── │    │  ─────────────────  │    │  (SQLite)  │
       │  │  HyDE         │    │  意图识别             │    │  480 cases │
       │  │  Reranker     │    │  实体提取             │    └────────────┘
       │  │  Self-RAG     │    │  查询增强             │
       │  └──────┬───────┘    └─────────────────────┘
       │         │
       │         ▼
       │  ┌──────────────┐
       │  │  ChromaDB     │
       │  │  builtin_laws │
       │  │  user_uploads │
       │  └──────────────┘
```

---

## 3. 进阶检索管线 (核心亮点)

普通 RAG 的 `query → embedding → similarity_search → LLM` 链路在专业领域存在两个致命问题：**Embedding 召回不准** 和 **检索结果无法自评估**。本项目构建了四阶段检索优化管线：

```
用户输入 → 意图识别+实体提取 → HyDE(假设文档嵌入) → ChromaDB 粗排(20条)
→ DashScope Rerank API 精排 → Self-RAG 多轮反思 → 最终回答
```

### 3.1 HyDE — 假设文档嵌入

**问题**：用户输入"公司把我开了怎么办"是口语化表达，而法条原文是"用人单位单方解除劳动合同"。直接 Embedding 导致语义鸿沟，召回质量大幅下降。

**方案**：实现 HyDE (Hypothetical Document Embeddings) 策略。在检索前先让 LLM 生成一份"假设性法律回答"——不要求事实准确，只要求语言风格接近真实法条。然后用这份假设回答替代原始查询去做向量检索。

```python
# 核心逻辑简化示意
def generate_hypothetical_answer(query: str) -> str:
    prompt = """你是一位中国法律专家。请根据用户问题，撰写一份假设性的法律分析回答。
    必须引用可能相关的中国法律名称和条款编号，使用正式的法律文书语言风格。"""
    
    resp = Generation.call(
        model="qwen-plus",
        prompt=HYDE_PROMPT.format(query=query),
        temperature=0.3,
    )
    return resp.output.choices[0].message.content
```

**效果**：用户问"老板不给加班费怎么办"→ HyDE 生成包含《劳动法》第 44 条的假设回答 → 向量检索精准命中真实法条。配备 60 秒 TTL 缓存避免重复调用。

### 3.2 重排序器 (Reranker)

**问题**：Embedding 相似度 ≠ 语义相关性。ChromaDB 返回的 Top-K 候选可能存在"高分低相关"。

**方案**：在粗排召回 20 条候选后，接入 DashScope `gte-rerank-v2` 重排序 API，对候选文档进行语义级精排，截取 Top 5 送入 LLM。

```python
def rerank(query: str, documents: list[str], top_k: int = 5) -> list[tuple[int, float]]:
    resp = TextReRank.call(
        model="gte-rerank-v2",
        query=query,
        documents=documents,
        top_n=top_k,
    )
    # 返回 (原始索引, 相关性分数) 按得分降序
    return sorted([(item.index, item.relevance_score) for item in resp.output.results])
```

**容错设计**：Rerank API 调用失败时自动降级为原始 Embedding 相似度排序，保证服务可用性。

### 3.3 Self-RAG 多轮反思检索

**问题**：传统 RAG 一次性检索后直接生成回答，无法判断"检索到的文档是否足以回答问题"。

**方案**：实现 Self-RAG 反思机制，检索后由 LLM 评估结果充分性，不足则自动改写查询发起补充检索。

```python
def multi_round_search(query: str, max_rounds: int = 2) -> list[Document]:
    for round in range(1, max_rounds + 1):
        # 1. HyDE 查询增强
        hyde_query = generate_hypothetical_answer(query)
        
        # 2. 粗排召回 20 条
        docs = search_knowledge_raw(hyde_query, top_k=20)
        
        # 3. Rerank 精排 Top 5
        reranked = rerank(query, doc_texts, top_k=5)
        
        # 4. Self-RAG 评估
        eval = evaluate_retrieval(query, [d.page_content for d in top_docs])
        
        if eval["confidence"] >= 3:  # 1-5 评分
            break  # 信息充分
        
        # 5. 针对缺失方向改写查询，发起下一轮
        query = rewrite_query(query, eval["missing"])
    
    return all_docs[:5]
```

**评估模型**自行判断检索置信度（1-5 分），并描述缺失信息方向。改写模型根据缺失方向生成更精准的法律术语化查询词。最多两轮检索自动停止，防止无限循环。

### 3.4 用户输入处理层 (NLP Pipeline)

在检索管线之前，增加了意图识别 + 实体提取 + 查询增强三层预处理：

```
用户输入 → intent.py(意图识别) → entity.py(实体提取) → query_enhancer.py(查询增强)
```

**意图识别**：LLM 将用户输入分类为 `statute_lookup | case_search | legal_consult | document_draft | general`，并给出置信度。

**实体提取**：从口语化输入中结构化提取案由、法律名称、法条编号、当事人类型、法律关键词。例如："公司违法解除劳动合同我该怎么维权" → `{case_type: "劳动纠纷", law_names: ["劳动合同法"], statute_refs: ["第39条","第47条"], keywords: ["违法解除","赔偿金","维权"]}`。

**查询增强**：将原始口语 + 实体关键词 + 法条编号拼接为增强查询词，注入 HyDE 提示词中。同时输出结构化 `search_context`，供 LLM 作为参考上下文。

**效果**："公司不给加班费"经过预处理后，检索查询变为 `劳动法 第44条 劳动纠纷 公司不给加班费 加班工资 加班费计算`，大幅提升匹配精准度。

---

## 4. 自定义 Embedding 适配

DashScope 虽然提供了 OpenAI 兼容模式，但其 `/embeddings` 端点与 `langchain-openai` 的 `OpenAIEmbeddings` 不兼容（返回 400 错误）。因此自主实现了 `DashScopeEmbeddings` 类，直接调用 DashScope 原生 `TextEmbedding` API：

```python
class DashScopeEmbeddings(Embeddings):  # 继承 LangChain 基类
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings = []
        for text in texts:
            resp = TextEmbedding.call(
                model="text-embedding-v3",
                input=text,
                api_key=DASHSCOPE_API_KEY,
            )
            embeddings.append(resp.output["embeddings"][0]["embedding"])
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        # 同上，单条查询嵌入
```

该实现完整遵循 `langchain_core.embeddings.Embeddings` 接口规范，可无缝接入 ChromaDB、langchain-chroma 及其他 LangChain 组件。

---

## 5. 实时流式检索过程展示

**问题**：复杂法律问题的检索过程（意图识别 → 多轮检索 → Self-RAG）耗时 10-20 秒，用户在此期间看到空白等待，体验差。

**方案**：设计基于 SSE (Server-Sent Events) 的多阶段流式推送协议。

```
event: status → 意图识别结果 + 置信度
event: status → 实体提取结果（案由/法条/关键词）
event: status → 检索进度
event: sources → 检索到的法条列表（来源/法条引用/内容摘要）
event: content → 流式回答文本（逐 token 推送）
event: done → 完成信号
```

前端实时解析 SSE 事件流，渲染检索阶段卡片（橙色旋转加载 → 蓝色意图标签 → 黄色法条来源卡 → 白色回答气泡），用户能够明确感知系统正在做什么。

**实现要点**：
- 检索阶段（意图识别、实体提取、知识库检索）在 Agent 调用之前同步完成并推送 SSE 事件
- Agent 流式回答转换为 `event: content` 事件，每个 chunk 以 `{"text": "..."}` JSON 格式封装
- 向前兼容：前端同时支持旧版纯文本流和新版 SSE 事件流

---

## 6. 法律文本智能分块

法律文本结构特殊（章→节→条→款→项），通用 `RecursiveCharacterTextSplitter` 可能切断法条完整性。定制了正则分隔符栈，优先在"条"的边界分割：

```python
LEGAL_SEPARATORS = [
    r"\n第[零一二三四五六七八九十百]+章",   # 章标题
    r"\n第[零一二三四五六七八九十百]+节",   # 节标题
    r"\n第[零一二三四五六七八九十百]+条",   # 条 — 最高优先级
    r"\n（[一二三四五六七八九十]）",       # 款
    r"\n[一二三四五六七八九十]、",         # 项
    r"\n\n", r"\n", "。", "；", " ", ""
]
```

同时自动从块中提取法条引用元数据（如 `民法典 第1087条`），存入 ChromaDB metadata，支持前端展示来源引用。

---

## 7. Agent 多工具协作

使用 LangChain `create_agent` 构建了三工具 Agent：

| 工具 | 实现 | 用途 |
|------|------|------|
| `search_law_knowledge` | HyDE+Rerank+Self-RAG 管线 + ChromaDB | 法条原文检索 |
| `search_legal_cases` | SQLite 案例库（480 条 LLM 生成案例） | 判例参考 |
| `web_search` | TavilySearch API (LangChain 集成) | 最新政策/新闻 |

Agent 系统提示词明确定义了"检索策略"：
1. 优先使用 `search_law_knowledge` 检索法条原文
2. 涉及具体纠纷类型时同步调用 `search_legal_cases` 了解裁判实践
3. 知识库和案例库信息不足时使用 `web_search` 搜索互联网

采用 LangGraph `SqliteSaver` 作为 checkpointer，实现对话状态持久化和多轮对话记忆。

---

## 8. 法律案例数据生成

为构建案例库，设计了"种子场景 + LLM 变体生成"的数据增强方案：

1. 编写 80 个种子法律案例，覆盖 8 大类别（婚姻家庭、劳动纠纷、合同纠纷、侵权、刑事、房产、公司、知识产权）× 10 个场景
2. 每个种子通过 LLM 生成 5 个变体（不同事实细节、不同金额/时间/当事人）
3. 变体保持案由和法律依据的准确性，但引入该案由下的其他相关法条
4. 最终产出 480 条结构化案例（SQLite），每条包含：案由/关键词/事实摘要/法律依据/参考结论

---

## 9. 会话管理系统

在 LangGraph `SqliteSaver` 的 checkpoint 机制之上，新增独立的 `sessions` 表实现会话元数据管理：

```sql
CREATE TABLE sessions (
    thread_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
```

前端支持会话列表、切换、删除，移动端适配汉堡菜单 + 抽屉式侧边栏（768px 断点，`transform: translateX` 滑动动画）。

---

## 10. 系统工程化

| 工程实践 | 说明 |
|----------|------|
| 配置中心化 | 所有配置集中在 `app/core/config.py`，通过环境变量覆盖 |
| 优雅降级 | HyDE 失败 → 原始查询；Rerank 失败 → Embedding 排序；Self-RAG 失败 → 默认置信度 3 |
| 日志系统 | `app/common/logger.py` 统一日志，关键路径打点 |
| 包管理 | uv 管理 Python 依赖，使用清华镜像源加速 |
| 前端构建 | Vite 生产构建输出到 `app/static/`，FastAPI 直接挂载 |
| 前后端分离 | FastAPI 后端 + Vue 3 前端，开发时 Vite dev server 代理 |

---

## 11. 技术亮点速览

适合简历/面试提及的关键词和技术点：

- **HyDE 假设文档嵌入** — 解决法律口语化查询与法条书面语的语义鸿沟
- **DashScope Rerank 重排序** — 对 Embedding 粗排结果进行语义级精排，解决召回不准
- **Self-RAG 反思检索** — LLM 自评估检索充分性，置信度不足时自动改写查询词发起多轮补充检索
- **意图识别 + 实体提取** — 五类法律意图分类 + 七维法律实体结构化提取
- **SSE 多阶段流式推送** — 检索过程（意图/实体/来源/回答）实时可视化
- **自定义 Embedding 适配** — 解决 DashScope API 与 LangChain OpenAI 兼容层不兼容问题
- **法律文本专用分块器** — 正则优先在法条边界分割，保留法律结构完整性
- **LLM 数据增强** — 80 种子 → 480 结构案例的变体生成方案
- **优雅降级链** — 每层独立的 fallback 策略，保证单点故障不影响服务
