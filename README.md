# 法智 LexMind

基于 RAG + LLM 的法律智能助手，为法律专业人士提供文档分析、法律咨询、案例检索等能力。

## 项目简介

法智 LexMind 是一款专注于法律领域的人工智能应用，融合了先进的检索增强生成（RAG）技术和大型语言模型（LLM），为用户提供精准、高效的法律信息服务。

## 技术栈

- **后端**: Python, FastAPI
- **前端**: Vue 3
- **向量数据库**: Chroma
- **传统数据库**: SQLite
- **LLM 集成**: DashScope (阿里云)
- **NLP**: 法律实体识别、意图识别、查询增强

## 核心功能

### 1. 法律咨询
- 智能法律问答，支持多轮对话
- 会话历史管理
- 流式响应输出

### 2. 文档分析
- 法律文档智能解析
- 文档类型自动识别
- 基于文档内容的问答

### 3. 知识库管理
- 法律法规上传与管理
- 向量化存储与检索
- 知识统计与搜索

### 4. 案例检索
- 法律案例数据库
- 关键词检索
- 多维度案例查询

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    前端 (Vue 3)                        │
├─────────────────────────────────────────────────────────┤
│  ChatView  │  DocumentView  │  KnowledgeView  │ About │
└─────────────────────────────────────────────────────────┘
                           │
                    FastAPI API
                           │
┌─────────────────────────────────────────────────────────┐
│                    业务层                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │  Agents     │  │    RAG      │  │    NLP      │    │
│  │ - legal     │  │ - hyde      │  │ - entity   │    │
│  │   advisor   │  │ - reranker  │  │ - intent   │    │
│  │ - document │  │ - self_rag  │  │ - query    │    │
│  │   analyzer │  │ - retriever │  │   enhancer│    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
├─────────────────────────────────────────────────────────┤
│                    数据层                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │  Chroma    │  │  SQLite    │  │  DashScope  │    │
│  │ (向量存储) │  │ (案例数据) │  │ (LLM API)   │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
└─────────────────────────────────────────────────────────┘
```

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+

### 安装

```bash
# 安装 Python 依赖
pip install -e .

# 安装前端依赖
cd frontend
npm install
```

### 配置

在项目根目录创建 `.env` 文件，配置必要的环境变量：

```
DASHSCOPE_API_KEY=your_api_key
```

### 运行

```bash
# 启动后端服务
uvicorn app.main:app --reload

# 启动前端开发服务器
cd frontend
npm run dev
```

## API 接口

### 聊天接口

- `POST /api/v1/chat/stream` - 流式聊天
- `GET /api/v1/chat/messages` - 获取聊天记录
- `GET /api/v1/chat/sessions` - 获取会话列表
- `DELETE /api/v1/chat/sessions/{thread_id}` - 删除会话

### 文档接口

- `POST /api/v1/document/analyze` - 分析文档
- `POST /api/v1/document/ask` - 文档问答

### 知识库接口

- `GET /api/v1/knowledge/list` - 列出知识库文档
- `GET /api/v1/knowledge/stats` - 知识库统计
- `POST /api/v1/knowledge/upload` - 上传文档
- `POST /api/v1/knowledge/search` - 搜索知识

## 核心模块说明

### RAG 检索管线

- **HyDE**: 假设文档嵌入，提升检索效果
- **Reranker**: 重排序，精选 Top K 结果
- **Self-RAG**: 多轮反思检索，优化查询

### NLP 处理

- **实体提取**: 识别法律实体（当事人、条款、日期等）
- **意图识别**: 理解用户查询意图
- **查询增强**: 优化用户输入，提升检索准确率

## 目录结构

```
lex-mind/
├── app/
│   ├── agents/          # Agent 业务逻辑
│   ├── api/v1/         # API 接口
│   ├── core/           # 核心配置
│   ├── models/         # 数据模型
│   ├── nlp/            # NLP 处理
│   ├── rag/            # RAG 组件
│   ├── tools/          # 工具函数
│   └── static/         # 静态资源
├── frontend/           # Vue.js 前端
├── db/                 # 数据库文件
├── docs/               # 技术文档
└── tests/              # 单元测试
```

## 贡献指南

欢迎提交 Issue 和 Pull Request！

## 许可证

MIT License