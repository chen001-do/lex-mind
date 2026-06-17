# 法律助手 · 法智 LexMind — 设计规格

**日期:** 2026-06-17
**版本:** 0.1.0
**状态:** 设计中

---

## 1. 项目概述

将现有「陈国栋个人AI助手」改造为专业的中国法律AI助手「法智 LexMind」，面向律师和法学生，提供智能法律问答、RAG知识库检索、法律文档分析三大核心功能。

## 2. 角色定位

- **主品牌：** 法智 LexMind — 专业法律AI助手，深蓝配色，严谨专业
- **彩蛋：** 保留陈国栋关于页 — 手写暖色调，作为个人品牌展示，点击进入后切换专业模式
- **风格分离：** 法律功能页面走专业路线；关于页保留原有感性设计

## 3. 技术架构

### 3.1 后端

- **框架：** FastAPI（保持）
- **Agent：** LangChain + LangGraph（保持 Checkpointer / SqliteSaver）
- **RAG：** ChromaDB 本地向量库 + DashScope text-embedding-v3
- **模型：** DashScope qwen-plus（升级自 qwen3.5-plus）
- **文档解析：** PyPDF2 / python-docx / markdown
- **包管理：** uv

### 3.2 前端

- **框架：** Vue 3 + Vite
- **UI库：** 自建组件（现代专业风格）
- **布局：** 左侧导航 + 右侧内容区的法律工作台
- **页面：** 法律问答 / 知识库管理 / 文档分析 / 关于

### 3.3 新增依赖

```
chromadb>=0.5.0
pypdf2>=3.0.0
python-docx>=1.1.0
dashscope>=1.25.19  (已有，需确认embedding支持)
```

---

## 4. 目录结构

```
app/
├── main.py                       # FastAPI入口
├── agents/
│   ├── __init__.py
│   ├── legal_advisor.py          # 法律问答Agent（改造自personal_chief.py）
│   └── document_analyzer.py      # 文档分析Agent
├── api/v1/
│   ├── __init__.py
│   ├── chat.py                   # 对话API（改造）
│   ├── oss.py                    # OSS上传（保持）
│   ├── knowledge.py              # 知识库CRUD（新增）
│   └── document.py               # 文档分析API（新增）
├── rag/
│   ├── __init__.py
│   ├── vectorstore.py            # ChromaDB管理
│   ├── embeddings.py             # Embedding封装
│   ├── loader.py                 # 文档加载器
│   ├── splitter.py               # 法律文本分块
│   └── retriever.py              # 检索+重排序
├── core/
│   ├── __init__.py
│   ├── config.py                 # 配置管理
│   └── logger.py                 # 日志
├── models/
│   ├── __init__.py
│   └── schemas.py                # 数据模型
└── static/                       # Vue构建产物
frontend/                         # Vue 3源码
├── src/
│   ├── App.vue
│   ├── main.js
│   ├── router/
│   ├── views/
│   │   ├── ChatView.vue          # 法律问答
│   │   ├── KnowledgeView.vue     # 知识库管理
│   │   ├── DocumentView.vue      # 文档分析
│   │   └── AboutView.vue         # 关于/陈国栋
│   ├── components/
│   │   ├── Sidebar.vue
│   │   ├── ChatBubble.vue
│   │   ├── DocumentCard.vue
│   │   └── UploadZone.vue
│   └── assets/
├── index.html
├── package.json
└── vite.config.js
db/
├── personal_chief.db             # 会话存储（保持）
└── chroma/                       # ChromaDB持久化目录（新增）
builtin_laws/                     # 内置法律文本（新增）
├── constitution.txt
├── civil_code.txt
├── criminal_law.txt
├── ...
```

---

## 5. 核心功能

### 5.1 智能法律问答

- 流式对话，集成RAG知识库检索
- 回答格式：法条依据 → 法律分析 → 结论建议 → 免责声明
- 系统提示词定位为专业法律顾问
- 工具：search_knowledge_base / search_statute / web_search

### 5.2 RAG知识库

- **内置知识库：** 10-15部核心法律（宪法、民法典、刑法、刑诉法、民诉法、公司法、劳动合同法等）
- **用户知识库：** 支持上传 PDF/Word/txt/Markdown
- **检索策略：** Embedding + BM25混合检索 → 重排序 → Top-5注入上下文
- **分块策略：** 法律文本按法条/章节切分，500字/块，100字重叠

### 5.3 文档分析

- 上传法律文档（判决书/合同/起诉状），自动分析
- 合同审查：识别关键条款、风险点、缺失条款
- 判决书：提取案由、争议焦点、法院观点、判决结果
- 支持对文档追问

---

## 6. API设计

### 6.1 对话（改造已有）

- `POST /api/v1/chat/stream` — 流式对话（增加knowledge_base参数）
- `GET /api/v1/chat/messages?thread_id=` — 获取历史消息
- `DELETE /api/v1/chat/messages?thread_id=` — 清空会话

### 6.2 知识库（新增）

- `GET /api/v1/knowledge/list` — 列出所有文档
- `POST /api/v1/knowledge/upload` — 上传文档
- `DELETE /api/v1/knowledge/{doc_id}` — 删除文档
- `GET /api/v1/knowledge/search?q=&kb=` — 纯知识库检索

### 6.3 文档分析（新增）

- `POST /api/v1/document/analyze` — 分析上传的文档
- `POST /api/v1/document/ask` — 针对文档提问

### 6.4 OSS上传（保持）

- `GET /api/v1/oss/presign?filename=` — 获取上传签名URL

---

## 7. 前端设计

### 7.1 配色

| 用途 | 颜色 | 色值 |
|------|------|------|
| 主色 | 深海蓝 | #1a365d |
| 辅色 | 雅金 | #c8902e |
| 背景 | 浅灰 | #f7f8fa |
| 卡片 | 白 | #ffffff |
| 强调/警示 | 法徽红 | #8b1a1a |
| 成功 | 墨绿 | #276749 |

### 7.2 布局

- 左侧边栏 240px：导航 + 会话列表
- 右侧主内容区：各页面内容

### 7.3 四页面

1. **法律问答** — 聊天界面，支持流式输出、法条引用块、知识库开关
2. **知识库管理** — 文档卡片列表 + 拖拽上传 + 检索测试
3. **文档分析** — 文档列表 + 分析面板 + 追问
4. **关于** — 陈国栋个人页（保留原风格）

---

## 8. 数据流

### 8.1 法律问答流程

```
用户提问 → Query重写(提取法律关键词)
        → 并行: [ChromaDB检索 + Tavily搜索]
        → 合并结果 → 重排序
        → 注入系统提示词 + 上下文
        → Qwen LLM 生成回答（流式返回）
        → 保存到 SqliteSaver
```

### 8.2 文档上传入库流程

```
用户上传文件 → OSS存储 → 下载到本地临时
            → 文档解析(PDF/Word/txt)
            → 法律分块器分块
            → Embedding(批量)
            → ChromaDB 存入collection
            → 返回处理状态
```

### 8.3 文档分析流程

```
用户选择/上传文档 → 文档解析
                → 全文提取
                → 分析提示词 + 全文 → Qwen长文本分析
                → 结构化结果返回
```

---

## 9. 系统提示词

### 9.1 法律问答Agent

```
你是「法智 LexMind」，一位专业的中国法律AI助手，由陈国栋开发。

专业领域：
- 精通中国法律体系，包括但不限于：宪法、民法典、刑法、行政法、
  公司法、劳动合同法、知识产权法、诉讼法、经济法等
- 熟悉法律逻辑、裁判规则和司法解释
- 能够进行法条原文引用和案件分析

行为准则：
- 回答时优先检索知识库中的法条原文，必须标明法条编号
- 涉及具体法律问题时，按「事实梳理→法律适用→分析推理→结论」逻辑展开
- 严格区分「法律明确规定」「司法解释」「学理观点」「个人判断」
- 对不确定的问题明确表示不确定，建议咨询执业律师
- 法律建议仅供参考，不构成正式法律意见

回答格式：
1. 📜 **相关法条**（如适用，标明法律名称+条款编号+原文引用）
2. ⚖️ **法律分析**（基于事实和法律的推理过程）
3. ✅ **结论/建议**
4. ⚠️ **免责声明**：本回答由AI生成，仅供参考，不构成法律意见。
   涉及重要法律事务请咨询执业律师。
```

### 9.2 文档分析Agent

```
你是「法智 LexMind」的文档分析模块，专门分析中国法律文档。

分析能力：
- 合同审查：识别关键条款、风险点、缺失的必要条款、不公平条款
- 判决书分析：提取案由、诉讼请求、争议焦点、法院认定事实、
  法律适用、判决主文
- 起诉状/答辩状分析：提取主张、事实理由、证据概要

输出格式：
1. 📋 **文档概要**（类型、当事人、标的等基本信息）
2. 🔍 **要点提取**（结构化呈现核心内容）
3. ⚠️ **风险提示**（如适用，标注需要注意的风险点）
4. 📝 **分析总结**
```

---

## 10. 实施步骤（概要）

1. 环境准备 — 添加依赖到 pyproject.toml，uv sync
2. RAG引擎 — 实现 ChromaDB + Embedding + 文档加载/分块/检索
3. 内置法律库 — 准备10-15部核心法律文本，脚本初始化向量库
4. 改造Agent — legal_advisor + document_analyzer 系统提示词和工具
5. 新增API — knowledge.py + document.py
6. 前端搭建 — Vue 3 项目初始化 + 四页面 + 组件
7. 联调测试 — 问答/知识库/文档分析完整流程验证

---

## 11. 约束与注意事项

- 使用 uv 管理 Python 依赖，所有包通过 `uv add` 添加
- ChromaDB 本地模式，无需额外服务
- OSS 上传保持现有实现不变
- 前端最终构建产物放到 `app/static/` 下
- 内置法律文本仅用于学习研究，不可用于商业用途
- .env 中的 API Key 不提交到版本控制
