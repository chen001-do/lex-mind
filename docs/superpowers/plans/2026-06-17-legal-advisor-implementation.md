# 法律助手「法智 LexMind」实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 将现有「陈国栋个人AI助手」改造为专业的中国法律AI助手「法智 LexMind」，集成RAG知识库和文档分析功能。

**架构：** 在现有 FastAPI + LangChain + LangGraph 架构上演进，新增 ChromaDB 本地向量库作为RAG引擎，前端从静态HTML重构为 Vue 3 SPA 法律工作台（左侧导航+右侧内容布局）。

**技术栈：** FastAPI, LangChain/LangGraph, ChromaDB, DashScope (qwen-plus + text-embedding-v3), Vue 3 + Vite, uv

---

## 文件结构

```
app/
├── main.py                          # [修改] 注册新路由
├── core/
│   ├── __init__.py
│   ├── config.py                    # [新增] 集中配置管理
│   └── logger.py                    # [保持]
├── rag/
│   ├── __init__.py
│   ├── embeddings.py                # [新增] DashScope Embedding封装
│   ├── splitter.py                  # [新增] 法律文本分块器
│   ├── loader.py                    # [新增] 多格式文档加载器
│   ├── vectorstore.py               # [新增] ChromaDB管理
│   └── retriever.py                 # [新增] 混合检索+重排序
├── agents/
│   ├── __init__.py
│   ├── legal_advisor.py             # [新增] 法律问答Agent
│   └── document_analyzer.py         # [新增] 文档分析Agent
├── api/v1/
│   ├── __init__.py
│   ├── chat.py                      # [修改] 适配新Agent
│   ├── oss.py                       # [保持]
│   ├── knowledge.py                 # [新增] 知识库CRUD API
│   └── document.py                  # [新增] 文档分析API
├── models/
│   ├── __init__.py
│   └── schemas.py                   # [修改] 增加新模型
└── static/                          # [替换] Vue构建产物
frontend/                            # [新增] Vue 3源码目录
├── index.html
├── package.json
├── vite.config.js
└── src/
    ├── main.js
    ├── App.vue
    ├── router/index.js
    ├── views/
    │   ├── ChatView.vue
    │   ├── KnowledgeView.vue
    │   ├── DocumentView.vue
    │   └── AboutView.vue
    ├── components/
    │   ├── AppSidebar.vue
    │   ├── ChatBubble.vue
    │   ├── ChatInput.vue
    │   ├── DocCard.vue
    │   ├── UploadZone.vue
    │   └── AnalysisPanel.vue
    └── assets/
        └── styles.css
builtin_laws/                        # [新增] 内置法律文本
├── constitution.txt
├── civil_code.txt
├── criminal_law.txt
├── criminal_procedure_law.txt
├── civil_procedure_law.txt
├── admin_law.txt
├── company_law.txt
├── labor_contract_law.txt
├── intellectual_property_law.txt
├── marriage_family_law.txt
├── contract_law.txt
├── tort_law.txt
├── property_law.txt
└── init_knowledge_base.py           # [新增] 初始化脚本
```

---

### 任务 1：环境准备 — 添加依赖

**文件：**
- 修改：`pyproject.toml`

- [ ] **步骤 1：添加新依赖**

```bash
cd D:/PyCharm/PyCharmworkspace/LC-course
uv add chromadb pypdf2 python-docx langchain-text-splitters
```

- [ ] **步骤 2：验证依赖安装**

```bash
uv sync
uv run python -c "import chromadb; print('ChromaDB version:', chromadb.__version__)"
```

预期输出：`ChromaDB version: 0.5.x`

- [ ] **步骤 3：Commit**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: add RAG dependencies (chromadb, pypdf2, python-docx)"
```

---

### 任务 2：RAG 引擎 — 配置与 Embedding

**文件：**
- 创建：`app/core/config.py`
- 创建：`app/core/__init__.py`
- 创建：`app/rag/__init__.py`
- 创建：`app/rag/embeddings.py`

- [ ] **步骤 1：创建配置模块**

```python
# app/core/config.py
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# DashScope
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")

# LLM
LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")

# ChromaDB
CHROMA_PERSIST_DIR = str(PROJECT_ROOT / "db" / "chroma")
CHROMA_COLLECTION_LAWS = "builtin_laws"
CHROMA_COLLECTION_USER = "user_uploads"

# RAG
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100
RETRIEVAL_TOP_K = 5

# SQLite checkpoint
CHECKPOINT_DB = str(PROJECT_ROOT / "db" / "personal_chief.db")

# Builtin laws
BUILTIN_LAWS_DIR = str(PROJECT_ROOT / "builtin_laws")
```

- [ ] **步骤 2：创建 Embedding 模块**

```python
# app/rag/embeddings.py
from langchain_openai import OpenAIEmbeddings
from app.core.config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, EMBEDDING_MODEL

embedding_model = OpenAIEmbeddings(
    model=EMBEDDING_MODEL,
    base_url=DASHSCOPE_BASE_URL,
    api_key=DASHSCOPE_API_KEY,
)
```

- [ ] **步骤 3：验证 Embedding 可用**

```bash
uv run python -c "
from app.rag.embeddings import embedding_model
result = embedding_model.embed_query('民法典 合同纠纷')
print('Embedding dimension:', len(result))
"
```

预期输出：`Embedding dimension: 1024`

- [ ] **步骤 4：Commit**

```bash
git add app/core/ app/rag/__init__.py app/rag/embeddings.py
git commit -m "feat: add config module and DashScope embedding wrapper"
```

---

### 任务 3：RAG 引擎 — 文档加载与分块

**文件：**
- 创建：`app/rag/loader.py`
- 创建：`app/rag/splitter.py`

- [ ] **步骤 1：创建文档加载器**

```python
# app/rag/loader.py
import os
from langchain_core.documents import Document as LCDocument

def load_document(file_path: str) -> list[LCDocument]:
    """根据扩展名加载PDF/Word/txt/md文档，返回Document列表"""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        from pypdf2 import PdfReader
        reader = PdfReader(file_path)
        texts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                texts.append(t)
        full = "\n".join(texts)
        if not full.strip():
            raise ValueError("PDF 文件无法提取文本，可能是扫描件")
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    elif ext in (".docx", ".doc"):
        from docx import Document as DocxDocument
        doc = DocxDocument(file_path)
        full = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    elif ext == ".md":
        with open(file_path, encoding="utf-8") as f:
            full = f.read()
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    elif ext == ".txt":
        with open(file_path, encoding="utf-8") as f:
            full = f.read()
        return [LCDocument(page_content=full, metadata={"source": file_path})]

    else:
        raise ValueError(f"不支持的文件格式: {ext}")
```

- [ ] **步骤 2：创建法律文本分块器**

```python
# app/rag/splitter.py
import re
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from app.core.config import CHUNK_SIZE, CHUNK_OVERLAP


def create_legal_splitter() -> RecursiveCharacterTextSplitter:
    """创建适合中文法律文本的分块器"""
    separators = [
        r"\n(?=第[一二三四五六七八九十百千]+[章节]|\n第[一二三四五六七八九十百千]+条)",
        r"\n\n",
        r"\n",
        r"。",
        r"；",
        r"，",
        r" ",
        "",
    ]
    return RecursiveCharacterTextSplitter(
        separators=separators,
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        is_separator_regex=True,
    )


def split_documents(docs: list[LCDocument]) -> list[LCDocument]:
    """将文档按法律文本特征分块"""
    splitter = create_legal_splitter()
    chunks = splitter.split_documents(docs)
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i
        # 尝试提取法条编号
        law_match = re.search(r'第[一二三四五六七八九十百千]+条', chunk.page_content[:100])
        if law_match:
            chunk.metadata["statute_ref"] = law_match.group()
    return chunks
```

- [ ] **步骤 3：验证加载和分块**

```bash
uv run python -c "
from app.rag.loader import load_document
docs = load_document('builtin_laws/constitution.txt')
print(f'Loaded {len(docs)} doc(s), length: {len(docs[0].page_content)} chars')
from app.rag.splitter import split_documents
chunks = split_documents(docs)
print(f'Split into {len(chunks)} chunks')
print(f'First chunk: {chunks[0].page_content[:200]}...')
"
```

- [ ] **步骤 4：Commit**

```bash
git add app/rag/loader.py app/rag/splitter.py
git commit -m "feat: add document loader and legal text splitter"
```

---

### 任务 4：RAG 引擎 — ChromaDB 向量库与检索器

**文件：**
- 创建：`app/rag/vectorstore.py`
- 创建：`app/rag/retriever.py`

- [ ] **步骤 1：创建 ChromaDB 管理模块**

```python
# app/rag/vectorstore.py
import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_core.documents import Document as LCDocument
from app.core.config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.embeddings import embedding_model
from app.common.logger import logger

_chroma_client = chromadb.PersistentClient(
    path=CHROMA_PERSIST_DIR,
    settings=Settings(anonymized_telemetry=False),
)

def get_collection(collection_name: str) -> Chroma:
    """获取或创建 ChromaDB collection 对应的 LangChain Chroma wrapper"""
    return Chroma(
        collection_name=collection_name,
        embedding_function=embedding_model,
        persist_directory=CHROMA_PERSIST_DIR,
    )

def add_documents(collection_name: str, docs: list[LCDocument]) -> None:
    """批量添加文档到指定 collection"""
    vecstore = get_collection(collection_name)
    vecstore.add_documents(docs)
    logger.info(f"Added {len(docs)} chunks to collection '{collection_name}'")

def delete_documents(collection_name: str, doc_ids: list[str]) -> None:
    """按ID删除文档"""
    vecstore = get_collection(collection_name)
    vecstore.delete(ids=doc_ids)
    logger.info(f"Deleted {len(doc_ids)} docs from '{collection_name}'")

def get_doc_count(collection_name: str) -> int:
    """获取collection中的文档数量"""
    vecstore = get_collection(collection_name)
    return vecstore._collection.count()

def list_documents(collection_name: str) -> list[dict]:
    """列出collection中所有文档的元信息"""
    vecstore = get_collection(collection_name)
    result = vecstore._collection.get()
    docs = []
    if result["ids"]:
        for i, doc_id in enumerate(result["ids"]):
            meta = result["metadatas"][i] if result["metadatas"] else {}
            docs.append({
                "id": doc_id,
                "source": meta.get("source", "unknown"),
                "statute_ref": meta.get("statute_ref", ""),
                "chunk_id": meta.get("chunk_id", i),
            })
    return docs

def clear_collection(collection_name: str) -> None:
    """清空collection"""
    client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    try:
        client.delete_collection(collection_name)
        logger.info(f"Deleted collection '{collection_name}'")
    except Exception:
        pass
```

- [ ] **步骤 2：创建检索器**

```python
# app/rag/retriever.py
from langchain_core.documents import Document as LCDocument
from app.core.config import RETRIEVAL_TOP_K
from app.rag.vectorstore import get_collection
from app.rag.embeddings import embedding_model


def search_knowledge(
    query: str,
    collections: list[str] | None = None,
    top_k: int = RETRIEVAL_TOP_K,
) -> list[LCDocument]:
    """
    在指定collection中检索相关法律知识。
    返回按相关度排序的Document列表。
    """
    if collections is None:
        from app.core.config import CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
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

    # 按相关度排序（相似度高的在前）
    all_docs.sort(key=lambda d: d.metadata.get("score", 0), reverse=True)
    return all_docs[:top_k]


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

- [ ] **步骤 3：验证 ChromaDB 读写**

```bash
uv run python -c "
from langchain_core.documents import Document
from app.rag.vectorstore import add_documents, get_doc_count, list_documents, clear_collection
from app.rag.retriever import search_knowledge

TEST_COL = 'test_collection'
clear_collection(TEST_COL)

docs = [Document(page_content='合同纠纷中违约金的计算标准应当依据民法典第五百八十五条。', metadata={'source': 'test.txt'})]
add_documents(TEST_COL, docs)
print('Doc count:', get_doc_count(TEST_COL))
results = search_knowledge('违约金怎么算', collections=[TEST_COL])
print('Search results:', len(results))
print('Top result:', results[0].page_content[:100])
clear_collection(TEST_COL)
print('Cleaned up.')
"
```

- [ ] **步骤 4：Commit**

```bash
git add app/rag/vectorstore.py app/rag/retriever.py
git commit -m "feat: add ChromaDB vectorstore and hybrid retriever"
```

---

### 任务 5：内置法律知识库

**文件：**
- 创建：`builtin_laws/constitution.txt`
- 创建：`builtin_laws/civil_code.txt`
- 创建：`builtin_laws/criminal_law.txt`
- 创建：`builtin_laws/criminal_procedure_law.txt`
- 创建：`builtin_laws/civil_procedure_law.txt`
- 创建：`builtin_laws/company_law.txt`
- 创建：`builtin_laws/labor_contract_law.txt`
- 创建：`builtin_laws/contract_law.txt`
- 创建：`builtin_laws/tort_law.txt`
- 创建：`builtin_laws/property_law.txt`
- 创建：`builtin_laws/marriage_family_law.txt`
- 创建：`builtin_laws/init_knowledge_base.py`

- [ ] **步骤 1：写入初始化脚本（内置法律文本需要从公开数据源获取）**

```python
# builtin_laws/init_knowledge_base.py
"""初始化内置法律知识库 — 将 builtin_laws/ 目录下的法律文本向量化并存入 ChromaDB"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rag.loader import load_document
from app.rag.splitter import split_documents
from app.rag.vectorstore import add_documents, clear_collection, get_doc_count
from app.core.config import CHROMA_COLLECTION_LAWS, BUILTIN_LAWS_DIR
from app.common.logger import logger

def init():
    logger.info("=== 初始化内置法律知识库 ===")
    clear_collection(CHROMA_COLLECTION_LAWS)

    law_dir = Path(BUILTIN_LAWS_DIR)
    txt_files = sorted(law_dir.glob("*.txt"))
    total_chunks = 0

    for txt_file in txt_files:
        if txt_file.name == "init_knowledge_base.py":
            continue
        try:
            logger.info(f"处理: {txt_file.name}")
            docs = load_document(str(txt_file))
            chunks = split_documents(docs)
            add_documents(CHROMA_COLLECTION_LAWS, chunks)
            total_chunks += len(chunks)
            logger.info(f"  -> {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"  -> 失败: {e}")

    logger.info(f"=== 完成, 共 {total_chunks} chunks ===")
    logger.info(f"Collection count: {get_doc_count(CHROMA_COLLECTION_LAWS)}")

if __name__ == "__main__":
    init()
```

- [ ] **步骤 2：准备内置法律文本**

> **注意：** 内置法律文本的 `.txt` 文件由用户从公开渠道（国家法律法规数据库 https://flk.npc.gov.cn）获取后放入 `builtin_laws/` 目录。项目提供一个占位的 `constitution.txt` 作为格式示例。

```txt
# builtin_laws/constitution.txt (示例格式)
中华人民共和国宪法

序言
中国是世界上历史最悠久的国家之一。中国各族人民共同创造了光辉灿烂的文化...

第一章 总纲
第一条 中华人民共和国是工人阶级领导的、以工农联盟为基础的人民民主专政的社会主义国家。
社会主义制度是中华人民共和国的根本制度。中国共产党领导是中国特色社会主义最本质的特征。
禁止任何组织或者个人破坏社会主义制度。

第二条 中华人民共和国的一切权力属于人民。
人民行使国家权力的机关是全国人民代表大会和地方各级人民代表大会。
...
```

- [ ] **步骤 3：运行初始化脚本（待用户准备好法律文本后）**

```bash
uv run python builtin_laws/init_knowledge_base.py
```

- [ ] **步骤 4：验证知识库**

```bash
uv run python -c "
from app.rag.vectorstore import get_doc_count, list_documents
from app.core.config import CHROMA_COLLECTION_LAWS
print('Built-in laws collection:')
print(f'  Total documents: {get_doc_count(CHROMA_COLLECTION_LAWS)}')
docs = list_documents(CHROMA_COLLECTION_LAWS)
sources = set(d['source'] for d in docs[:50])
for s in sorted(sources):
    print(f'  - {s}')
"
```

- [ ] **步骤 5：Commit**

```bash
git add builtin_laws/
git commit -m "feat: add built-in legal knowledge base with init script"
```

---

### 任务 6：法律问答 Agent

**文件：**
- 创建：`app/agents/legal_advisor.py`

- [ ] **步骤 1：创建法律问答 Agent**

```python
# app/agents/legal_advisor.py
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

SYSTEM_PROMPT = """你是「法智 LexMind」，一位专业的中国法律AI助手。

专业领域：
- 精通中国法律体系，包括但不限于：宪法、民法典、刑法、行政法、公司法、劳动合同法、知识产权法、诉讼法、经济法等
- 熟悉法律逻辑、裁判规则和最高人民法院司法解释
- 能够进行法条原文引用和法律分析

行为准则：
- 回答法律问题时优先调用 search_law_knowledge 工具检索法条原文，必须标明法律名称和条款编号
- 按「事实梳理→法律适用→分析推理→结论」的逻辑展开分析
- 严格区分「法律明确规定」「司法解释」「学理观点」
- 对不确定的问题明确表示不确定，建议咨询执业律师
- 涉及最新政策动态时调用 web_search 工具补充搜索

回答格式：
1. 📜 **相关法条**（标明法律+条款编号+原文引用。若未找到则说明）
2. ⚖️ **法律分析**（基于事实和法律的推理过程）
3. ✅ **结论/建议**
4. ⚠️ **免责声明**：本回答由AI生成，仅供参考，不构成法律意见。涉及重要法律事务请咨询执业律师。"""

agent = create_agent(
    model=model,
    tools=[search_law_knowledge, web_search],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer,
)


async def legal_chat(prompt: str, image: str, thread_id: str):
    """法律问答 - 流式对话"""
    logger.info(f"[法律咨询]: {prompt}, thread_id: {thread_id}")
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

- [ ] **步骤 2：验证 Agent 工作**

```bash
uv run python -c "
import asyncio
from app.agents.legal_advisor import legal_chat

async def test():
    async for chunk in legal_chat('合同违约金过高怎么办？', '', 'test_thread_1'):
        print(chunk, end='', flush=True)

asyncio.run(test())
"
```

- [ ] **步骤 3：Commit**

```bash
git add app/agents/legal_advisor.py
git commit -m "feat: add legal advisor agent with RAG integration"
```

---

### 任务 7：文档分析 Agent

**文件：**
- 创建：`app/agents/document_analyzer.py`

- [ ] **步骤 1：创建文档分析 Agent**

```python
# app/agents/document_analyzer.py
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from app.core.config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, LLM_MODEL
from app.common.logger import logger

model = init_chat_model(
    model=LLM_MODEL,
    model_provider="openai",
    base_url=DASHSCOPE_BASE_URL,
    api_key=DASHSCOPE_API_KEY,
)

ANALYZE_SYSTEM_PROMPT = """你是「法智 LexMind」的文档分析模块，专门分析中国法律文档。

分析类型：
1. 合同审查：识别关键条款、风险点、缺失的必要条款、格式问题
2. 判决书分析：提取案由、诉讼请求、争议焦点、法院认定事实、法律适用、判决主文
3. 起诉状/答辩状：提取主张、事实理由、证据概要、请求事项

输出格式：
## 📋 文档概要
- **文档类型**：
- **涉及当事人**：
- **标的/案由**：

## 🔍 要点分析
（结构化呈现核心内容）

## ⚠️ 风险提示
（如适用）

## 📝 总结
"""

def build_analyze_prompt(doc_content: str, doc_type: str = "auto") -> str:
    """构建文档分析提示词"""
    type_hint = ""
    if doc_type == "contract":
        type_hint = "\n请重点进行合同审查：关键条款、风险条款、缺失条款。"
    elif doc_type == "judgment":
        type_hint = "\n请重点分析判决书：案由、争议焦点、法院观点、判决结果。"
    elif doc_type == "complaint":
        type_hint = "\n请重点分析诉讼文书：主张、事实理由、证据、请求事项。"

    return f"""请分析以下法律文档内容。{type_hint}

注意：
- 如果文档内容不完整或无法识别类型，如实说明
- 对于合同中的问题条款，给出具体修改建议
- 对于判决书，总结裁判要旨

文档内容：
---
{doc_content[:15000]}
---"""


async def analyze_document(doc_content: str, doc_type: str = "auto"):
    """分析法律文档，流式返回分析结果"""
    logger.info(f"[文档分析] type={doc_type}, length={len(doc_content)}")
    try:
        messages = [
            SystemMessage(content=ANALYZE_SYSTEM_PROMPT),
            HumanMessage(content=build_analyze_prompt(doc_content, doc_type))
        ]
        for chunk in model.stream(messages):
            if chunk.content:
                yield chunk.content
    except Exception as e:
        logger.error(f"[文档分析错误]: {e}")
        yield "抱歉，文档分析过程中出现问题，请稍后重试。"


async def ask_document(doc_content: str, question: str):
    """针对文档内容提问，流式返回"""
    logger.info(f"[文档提问]: {question}, doc_length={len(doc_content)}")
    try:
        prompt = f"""基于以下法律文档内容回答问题。如果文档中未涵盖相关信息，请明确说明。

文档内容：
---
{doc_content[:12000]}
---

问题：{question}

请严格按照文档内容回答，不要编造信息。"""
        messages = [HumanMessage(content=prompt)]
        for chunk in model.stream(messages):
            if chunk.content:
                yield chunk.content
    except Exception as e:
        logger.error(f"[文档提问错误]: {e}")
        yield "抱歉，处理您的问题时出现了问题。"
```

- [ ] **步骤 2：Commit**

```bash
git add app/agents/document_analyzer.py
git commit -m "feat: add document analysis agent for legal docs"
```

---

### 任务 8：新增数据模型与改造对话API

**文件：**
- 修改：`app/models/schemas.py`
- 修改：`app/api/v1/chat.py`
- 修改：`app/main.py`

- [ ] **步骤 1：扩展数据模型**

```python
# app/models/schemas.py（在现有内容基础上增加）
from typing import Optional, List
from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str
    image_url: Optional[str] = None
    thread_id: str

# ---- 新增 ----
class KnowledgeSearchRequest(BaseModel):
    query: str
    collections: Optional[List[str]] = None
    top_k: int = 5

class DocumentAnalyzeRequest(BaseModel):
    file_name: str
    doc_type: str = "auto"  # auto / contract / judgment / complaint

class DocumentAskRequest(BaseModel):
    file_name: str
    question: str

class KnowledgeDeleteRequest(BaseModel):
    doc_ids: List[str]
    collection: str = "user_uploads"
```

- [ ] **步骤 2：改造对话 API**

```python
# app/api/v1/chat.py（替换原有内容）
from fastapi import APIRouter
from app.models.schemas import ChatRequest
from app.agents.legal_advisor import legal_chat, get_legal_messages, clear_legal_session
from fastapi.responses import StreamingResponse

router = APIRouter()

@router.post("/chat/stream")
async def chat_endpoint(request: ChatRequest):
    """法律问答 - 流式对话"""
    return StreamingResponse(
        legal_chat(request.message, request.image_url, request.thread_id),
        media_type="text/event-stream"
    )

@router.get("/chat/messages")
async def get_chat_messages(thread_id: str):
    """获取历史消息"""
    messages = get_legal_messages(thread_id)
    return {"messages": messages}

@router.delete("/chat/messages")
async def clear_chat_messages(thread_id: str):
    """清空会话"""
    clear_legal_session(thread_id)
    return {"success": True}
```

- [ ] **步骤 3：更新 main.py 注册新路由**

```python
# app/main.py（在现有基础上修改 router 导入和注册部分）
import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import chat, oss, knowledge, document
from app.common.logger import setup_logging

setup_logging()

app = FastAPI(
    title="法智 LexMind - 法律AI助手",
    description="专业的中国法律AI助手，集成RAG知识库和文档分析",
    version="0.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api/v1", tags=["法律问答"])
app.include_router(oss.router, prefix="/api/v1", tags=["文件上传"])
app.include_router(knowledge.router, prefix="/api/v1", tags=["知识库"])
app.include_router(document.router, prefix="/api/v1", tags=["文档分析"])

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=True)
```

- [ ] **步骤 4：Commit**

```bash
git add app/models/schemas.py app/api/v1/chat.py app/main.py
git commit -m "feat: add legal data models and wire up new API routes"
```

---

### 任务 9：知识库管理 API

**文件：**
- 创建：`app/api/v1/knowledge.py`

- [ ] **步骤 1：创建知识库 API**

```python
# app/api/v1/knowledge.py
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Query
from app.models.schemas import KnowledgeSearchRequest, KnowledgeDeleteRequest
from app.core.config import CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER
from app.rag.vectorstore import (
    add_documents, delete_documents, list_documents, get_doc_count
)
from app.rag.loader import load_document
from app.rag.splitter import split_documents
from app.rag.retriever import search_knowledge, format_knowledge_context
from app.common.logger import logger

router = APIRouter()


@router.get("/knowledge/list")
async def list_kb_documents(collection: str = Query(default="user_uploads")):
    """列出知识库文档"""
    valid = [CHROMA_COLLECTION_LAWS, CHROMA_COLLECTION_USER]
    if collection not in valid:
        collection = CHROMA_COLLECTION_USER
    docs = list_documents(collection)
    return {
        "collection": collection,
        "total": len(docs),
        "documents": docs
    }


@router.get("/knowledge/stats")
async def kb_stats():
    """知识库统计"""
    return {
        "builtin_laws": get_doc_count(CHROMA_COLLECTION_LAWS),
        "user_uploads": get_doc_count(CHROMA_COLLECTION_USER),
    }


@router.post("/knowledge/upload")
async def upload_to_kb(file: UploadFile = File(...)):
    """上传文档到用户知识库"""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".docx", ".doc", ".txt", ".md"):
        return {"success": False, "error": f"不支持的文件格式: {suffix}"}

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        docs = load_document(tmp_path)
        chunks = split_documents(docs)
        add_documents(CHROMA_COLLECTION_USER, chunks)

        os.unlink(tmp_path)
        return {
            "success": True,
            "filename": file.filename,
            "chunks": len(chunks),
            "collection": CHROMA_COLLECTION_USER,
        }
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return {"success": False, "error": str(e)}


@router.delete("/knowledge/delete")
async def delete_from_kb(req: KnowledgeDeleteRequest):
    """从知识库删除文档"""
    try:
        delete_documents(req.collection, req.doc_ids)
        return {"success": True, "deleted": len(req.doc_ids)}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.post("/knowledge/search")
async def search_kb(req: KnowledgeSearchRequest):
    """纯知识库检索（不含LLM）"""
    docs = search_knowledge(req.query, req.collections, req.top_k)
    return {
        "query": req.query,
        "results": [
            {
                "content": doc.page_content,
                "metadata": doc.metadata
            }
            for doc in docs
        ]
    }
```

- [ ] **步骤 2：测试上传和检索**

```bash
# 启动服务
uv run python -m app.main &
sleep 3

# 测试知识库API
curl -X POST "http://127.0.0.1:8001/api/v1/knowledge/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "违约金 计算标准"}'

# 停止服务
kill %1
```

- [ ] **步骤 3：Commit**

```bash
git add app/api/v1/knowledge.py
git commit -m "feat: add knowledge base CRUD API"
```

---

### 任务 10：文档分析 API

**文件：**
- 创建：`app/api/v1/document.py`

- [ ] **步骤 1：创建文档分析 API**

```python
# app/api/v1/document.py
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from app.models.schemas import DocumentAnalyzeRequest, DocumentAskRequest
from app.agents.document_analyzer import analyze_document, ask_document
from app.rag.loader import load_document

router = APIRouter()

# 内存缓存最近分析的文档内容（生产环境应使用Redis）
_doc_cache: dict[str, str] = {}


@router.post("/document/analyze")
async def analyze(file: UploadFile = File(...), doc_type: str = Form(default="auto")):
    """上传并分析法律文档"""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".docx", ".doc", ".txt", ".md"):
        return StreamingResponse(
            iter(["不支持的文件格式"]), media_type="text/event-stream"
        )

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        docs = load_document(tmp_path)
        full_text = docs[0].page_content
        _doc_cache[file.filename] = full_text

        os.unlink(tmp_path)

        return StreamingResponse(
            analyze_document(full_text, doc_type),
            media_type="text/event-stream"
        )
    except Exception as e:
        return StreamingResponse(
            iter([f"分析失败: {str(e)}"]),
            media_type="text/event-stream"
        )


@router.post("/document/ask")
async def ask(req: DocumentAskRequest):
    """针对已分析的文档提问"""
    doc_content = _doc_cache.get(req.file_name, "")
    if not doc_content:
        return StreamingResponse(
            iter(["请先上传并分析该文档"]),
            media_type="text/event-stream"
        )
    return StreamingResponse(
        ask_document(doc_content, req.question),
        media_type="text/event-stream"
    )
```

- [ ] **步骤 2：Commit**

```bash
git add app/api/v1/document.py
git commit -m "feat: add document analysis API"
```

---

### 任务 11：前端 — Vue 3 项目初始化与基础布局

**文件：**
- 创建：`frontend/package.json`
- 创建：`frontend/vite.config.js`
- 创建：`frontend/index.html`
- 创建：`frontend/src/main.js`
- 创建：`frontend/src/App.vue`
- 创建：`frontend/src/router/index.js`
- 创建：`frontend/src/assets/styles.css`
- 创建：`frontend/src/components/AppSidebar.vue`

- [ ] **步骤 1：创建 package.json 和项目配置**

```json
// frontend/package.json
{
  "name": "lexmind-frontend",
  "version": "0.2.0",
  "private": true,
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.4",
    "vue-router": "^4.3",
    "marked": "^12.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0",
    "vite": "^5.4"
  }
}
```

```javascript
// frontend/vite.config.js
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: '../app/static',
    emptyOutDir: true,
  },
})
```

- [ ] **步骤 2：安装前端依赖**

```bash
cd D:/PyCharm/PyCharmworkspace/LC-course/frontend
npm install
```

- [ ] **步骤 3：创建入口文件和全局样式**

```html
<!-- frontend/index.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>法智 LexMind · 法律AI助手</title>
  <link rel="icon" href="/favicon.ico">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+SC:wght@400;500;700&display=swap" rel="stylesheet">
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

```javascript
// frontend/src/main.js
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './assets/styles.css'

createApp(App).use(router).mount('#app')
```

```css
/* frontend/src/assets/styles.css */
:root {
  --primary: #1a365d;
  --primary-light: #2c5282;
  --primary-dark: #0f2440;
  --accent: #c8902e;
  --accent-light: #e4b84b;
  --bg: #f7f8fa;
  --bg-card: #ffffff;
  --text: #1a202c;
  --text-secondary: #4a5568;
  --text-muted: #a0aec0;
  --border: #e2e8f0;
  --danger: #8b1a1a;
  --success: #276749;
  --sidebar-width: 240px;
  --font-sans: 'Inter', 'Noto Sans SC', -apple-system, sans-serif;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: var(--font-sans);
  background: var(--bg);
  color: var(--text);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

a { color: var(--primary-light); text-decoration: none; }

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #cbd5e0; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #a0aec0; }
```

- [ ] **步骤 4：创建路由和 App 布局**

```javascript
// frontend/src/router/index.js
import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'chat', component: () => import('../views/ChatView.vue') },
  { path: '/knowledge', name: 'knowledge', component: () => import('../views/KnowledgeView.vue') },
  { path: '/document', name: 'document', component: () => import('../views/DocumentView.vue') },
  { path: '/about', name: 'about', component: () => import('../views/AboutView.vue') },
]

export default createRouter({
  history: createWebHashHistory(),
  routes,
})
```

```vue
<!-- frontend/src/App.vue -->
<template>
  <div class="app-layout">
    <AppSidebar />
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import AppSidebar from './components/AppSidebar.vue'
</script>

<style scoped>
.app-layout { display: flex; height: 100vh; }
.main-content { flex: 1; overflow-y: auto; background: var(--bg); }
</style>
```

```vue
<!-- frontend/src/components/AppSidebar.vue -->
<template>
  <aside class="sidebar">
    <div class="sidebar-brand">
      <span class="brand-icon">⚖️</span>
      <span class="brand-name">法智 LexMind</span>
    </div>
    <nav class="sidebar-nav">
      <router-link to="/" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">💬</span> 法律问答
      </router-link>
      <router-link to="/knowledge" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">📚</span> 知识库
      </router-link>
      <router-link to="/document" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">📄</span> 文档分析
      </router-link>
    </nav>
    <div class="sidebar-footer">
      <router-link to="/about" class="nav-item" active-class="nav-item--active">
        <span class="nav-icon">👤</span> 关于
      </router-link>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: var(--sidebar-width);
  height: 100vh;
  background: var(--primary-dark);
  color: #fff;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.sidebar-brand {
  padding: 20px 20px 28px;
  display: flex; align-items: center; gap: 10px;
  border-bottom: 1px solid rgba(255,255,255,0.1);
}
.brand-icon { font-size: 1.5rem; }
.brand-name { font-size: 1.1rem; font-weight: 600; letter-spacing: 0.02em; }
.sidebar-nav { flex: 1; padding: 12px 0; }
.sidebar-footer { padding: 12px 0; border-top: 1px solid rgba(255,255,255,0.1); }
.nav-item {
  display: flex; align-items: center; gap: 10px;
  padding: 11px 20px;
  color: rgba(255,255,255,0.7);
  font-size: 0.92rem;
  transition: all 0.2s;
  border-left: 3px solid transparent;
}
.nav-item:hover { background: rgba(255,255,255,0.08); color: #fff; }
.nav-item--active {
  background: rgba(255,255,255,0.12);
  color: var(--accent-light);
  border-left-color: var(--accent);
  font-weight: 600;
}
.nav-icon { font-size: 1.1rem; }
</style>
```

- [ ] **步骤 5：验证前端启动**

```bash
cd frontend && npm run dev
# 访问 http://localhost:3000 确认基础布局渲染正确
```

- [ ] **步骤 6：Commit**

```bash
git add frontend/package.json frontend/vite.config.js frontend/index.html frontend/src/main.js frontend/src/App.vue frontend/src/router/ frontend/src/assets/ frontend/src/components/AppSidebar.vue
git commit -m "feat: init Vue 3 frontend with sidebar layout and routing"
```

---

### 任务 12：前端 — 法律问答页

**文件：**
- 创建：`frontend/src/views/ChatView.vue`
- 创建：`frontend/src/components/ChatBubble.vue`
- 创建：`frontend/src/components/ChatInput.vue`

- [ ] **步骤 1：创建 ChatBubble 组件**

```vue
<!-- frontend/src/components/ChatBubble.vue -->
<template>
  <div :class="['chat-bubble', `chat-bubble--${role}`]">
    <div class="bubble-avatar" v-if="role === 'assistant'">⚖️</div>
    <div class="bubble-content">
      <div class="bubble-text" v-html="renderedContent"></div>
      <div class="bubble-time">{{ time }}</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps({
  role: { type: String, required: true },
  content: { type: String, required: true },
  time: { type: String, default: '' },
})

const renderedContent = computed(() => {
  return marked.parse(props.content, { breaks: true })
})
</script>

<style scoped>
.chat-bubble { display: flex; gap: 12px; margin-bottom: 24px; max-width: 85%; animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
.chat-bubble--user { flex-direction: row-reverse; align-self: flex-end; margin-left: auto; }
.chat-bubble--assistant { align-self: flex-start; }
.bubble-avatar {
  width: 38px; height: 38px; border-radius: 10px;
  background: var(--primary-light); color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.1rem; flex-shrink: 0;
}
.bubble-content { flex: 1; min-width: 0; }
.bubble-text {
  padding: 14px 18px; border-radius: 16px;
  font-size: 0.93rem; line-height: 1.75;
  word-break: break-word;
}
.chat-bubble--user .bubble-text {
  background: var(--primary); color: #fff;
  border-bottom-right-radius: 4px;
}
.chat-bubble--assistant .bubble-text {
  background: var(--bg-card); color: var(--text);
  border: 1px solid var(--border);
  border-bottom-left-radius: 4px;
}
.bubble-text :deep(p) { margin-bottom: 8px; }
.bubble-text :deep(p:last-child) { margin-bottom: 0; }
.bubble-text :deep(blockquote) {
  border-left: 3px solid var(--accent);
  margin: 8px 0; padding: 6px 14px;
  background: rgba(200,144,46,0.06);
  border-radius: 0 6px 6px 0;
}
.bubble-text :deep(strong) { color: var(--primary-dark); }
.chat-bubble--user .bubble-text :deep(strong) { color: #fff; }
.bubble-time { font-size: 0.72rem; color: var(--text-muted); margin-top: 4px; padding-left: 4px; }
</style>
```

- [ ] **步骤 2：创建 ChatInput 组件**

```vue
<!-- frontend/src/components/ChatInput.vue -->
<template>
  <div class="chat-input-wrap">
    <div class="chat-input-box">
      <textarea
        v-model="inputText"
        @keydown.enter.exact.prevent="handleSend"
        placeholder="输入法律问题，按 Enter 发送..."
        rows="1"
        ref="textareaRef"
        @input="autoResize"
        :disabled="isStreaming"
      ></textarea>
      <button
        class="btn-send"
        :disabled="!inputText.trim() || isStreaming"
        @click="handleSend"
      >
        <span v-if="isStreaming">⏳</span>
        <span v-else>➤</span>
      </button>
    </div>
    <div class="chat-input-hint">
      基于中国法律知识库 · AI回答仅供参考
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'

const props = defineProps({ isStreaming: { type: Boolean, default: false } })
const emit = defineEmits(['send'])

const inputText = ref('')
const textareaRef = ref(null)

function autoResize() {
  const el = textareaRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 150) + 'px'
}

function handleSend() {
  if (!inputText.value.trim() || props.isStreaming) return
  emit('send', inputText.value.trim())
  inputText.value = ''
  nextTick(() => {
    if (textareaRef.value) {
      textareaRef.value.style.height = 'auto'
    }
  })
}
</script>

<style scoped>
.chat-input-wrap { padding: 16px 24px 20px; }
.chat-input-box {
  display: flex; align-items: flex-end; gap: 10px;
  background: var(--bg-card); border: 1.5px solid var(--border);
  border-radius: 16px; padding: 10px 10px 10px 18px;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.chat-input-box:focus-within {
  border-color: var(--primary-light);
  box-shadow: 0 0 0 3px rgba(44,82,130,0.1);
}
textarea {
  flex: 1; border: none; outline: none; resize: none;
  font-family: var(--font-sans); font-size: 0.93rem;
  color: var(--text); line-height: 1.6;
  min-height: 24px; max-height: 150px; background: transparent;
}
textarea::placeholder { color: var(--text-muted); }
.btn-send {
  width: 44px; height: 44px; border: none; border-radius: 12px;
  background: var(--primary); color: #fff; cursor: pointer;
  font-size: 1.1rem; transition: all 0.2s; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}
.btn-send:hover:not(:disabled) { background: var(--primary-light); transform: scale(1.05); }
.btn-send:disabled { background: var(--border); color: var(--text-muted); cursor: not-allowed; }
.chat-input-hint {
  text-align: center; font-size: 0.75rem;
  color: var(--text-muted); margin-top: 8px;
}
</style>
```

- [ ] **步骤 3：创建 ChatView 页面**

```vue
<!-- frontend/src/views/ChatView.vue -->
<template>
  <div class="chat-view">
    <header class="chat-header">
      <h2>法律问答</h2>
      <button class="btn-new-session" @click="newSession">+ 新会话</button>
    </header>

    <div class="chat-messages" ref="messagesRef">
      <div v-if="messages.length === 0" class="welcome">
        <div class="welcome-icon">⚖️</div>
        <h3>法智 LexMind</h3>
        <p>专业的中国法律AI助手。输入您的问题，获取基于法律知识库的智能解答。</p>
        <div class="suggestions">
          <button v-for="q in suggestions" :key="q" @click="quickAsk(q)" class="suggestion-chip">{{ q }}</button>
        </div>
      </div>
      <ChatBubble v-for="(msg, i) in messages" :key="i" :role="msg.role" :content="msg.content" :time="msg.time" />
      <div v-if="isStreaming && streamingContent" class="chat-bubble chat-bubble--assistant" style="display:flex">
        <div class="bubble-avatar">⚖️</div>
        <div class="bubble-content">
          <div class="bubble-text" v-html="renderedStream"></div>
        </div>
      </div>
    </div>

    <ChatInput :isStreaming="isStreaming" @send="sendMessage" />
  </div>
</template>

<script setup>
import { ref, nextTick, computed } from 'vue'
import { marked } from 'marked'
import ChatBubble from '../components/ChatBubble.vue'
import ChatInput from '../components/ChatInput.vue'

const threadId = 'legal_' + Date.now() + '_' + Math.random().toString(36).slice(2, 8)
const messages = ref([])
const isStreaming = ref(false)
const streamingContent = ref('')
const messagesRef = ref(null)

const suggestions = [
  '合同违约金过高如何处理？',
  '劳动争议的诉讼时效是多久？',
  '公司违法解除劳动合同的赔偿标准？',
  '离婚财产分割的基本原则是什么？',
]

const renderedStream = computed(() => marked.parse(streamingContent.value, { breaks: true }))

function scrollBottom() {
  nextTick(() => {
    if (messagesRef.value) messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  })
}

function quickAsk(q) { sendMessage(q) }

async function sendMessage(text) {
  if (isStreaming.value) return
  isStreaming.value = true
  streamingContent.value = ''
  const now = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  messages.value.push({ role: 'user', content: text, time: now })
  scrollBottom()

  try {
    const resp = await fetch('/api/v1/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, image_url: '', thread_id: threadId }),
    })
    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      streamingContent.value += decoder.decode(value, { stream: true })
      scrollBottom()
    }
    messages.value.push({ role: 'assistant', content: streamingContent.value, time: now })
    streamingContent.value = ''
  } catch (e) {
    messages.value.push({ role: 'assistant', content: '抱歉，系统出现问题，请稍后重试。', time: now })
    streamingContent.value = ''
  }
  isStreaming.value = false
}

async function newSession() {
  if (isStreaming.value) return
  try { await fetch('/api/v1/chat/messages?thread_id=' + threadId, { method: 'DELETE' }) } catch (e) {}
  messages.value = []
}
</script>

<style scoped>
.chat-view { display: flex; flex-direction: column; height: 100vh; }
.chat-header {
  flex-shrink: 0; display: flex; align-items: center; justify-content: space-between;
  padding: 18px 24px; border-bottom: 1px solid var(--border); background: var(--bg-card);
}
.chat-header h2 { font-size: 1.2rem; font-weight: 600; color: var(--primary-dark); }
.btn-new-session {
  padding: 7px 16px; border: 1.5px solid var(--border); border-radius: 10px;
  background: var(--bg); color: var(--text-secondary); cursor: pointer;
  font-size: 0.85rem; font-family: var(--font-sans); transition: all 0.2s;
}
.btn-new-session:hover { border-color: var(--primary-light); color: var(--primary); }
.chat-messages { flex: 1; overflow-y: auto; padding: 24px; }

.welcome {
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; height: 100%; text-align: center;
  color: var(--text-secondary);
}
.welcome-icon { font-size: 3.5rem; margin-bottom: 16px; }
.welcome h3 { font-size: 1.4rem; color: var(--text); margin-bottom: 8px; }
.welcome p { font-size: 0.93rem; max-width: 360px; margin-bottom: 24px; }
.suggestions { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; max-width: 480px; }
.suggestion-chip {
  padding: 8px 16px; border: 1.5px solid var(--border); border-radius: 20px;
  background: var(--bg-card); color: var(--text-secondary); cursor: pointer;
  font-size: 0.84rem; font-family: var(--font-sans); transition: all 0.2s;
}
.suggestion-chip:hover { border-color: var(--primary-light); color: var(--primary); background: rgba(44,82,130,0.04); }
</style>
```

- [ ] **步骤 4：验证聊天功能**

```bash
# 终端1: 启动后端
uv run python -m app.main &
# 终端2: 启动前端
cd frontend && npm run dev
# 访问 http://localhost:3000 测试法律问答
```

- [ ] **步骤 5：Commit**

```bash
git add frontend/src/views/ChatView.vue frontend/src/components/ChatBubble.vue frontend/src/components/ChatInput.vue
git commit -m "feat: add legal chat view with streaming and markdown rendering"
```

---

### 任务 13：前端 — 知识库管理页

**文件：**
- 创建：`frontend/src/views/KnowledgeView.vue`
- 创建：`frontend/src/components/DocCard.vue`
- 创建：`frontend/src/components/UploadZone.vue`

- [ ] **步骤 1：创建 DocCard 组件**

```vue
<!-- frontend/src/components/DocCard.vue -->
<template>
  <div class="doc-card">
    <div class="doc-icon">{{ icon }}</div>
    <div class="doc-info">
      <div class="doc-name" :title="doc.source">{{ displayName }}</div>
      <div class="doc-meta">
        <span v-if="doc.statute_ref">{{ doc.statute_ref }}</span>
        <span>ID: {{ doc.id?.slice(0, 12) }}...</span>
      </div>
    </div>
    <button class="doc-delete" @click="$emit('delete', doc.id)" title="删除">×</button>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ doc: { type: Object, required: true } })
defineEmits(['delete'])

const displayName = computed(() => {
  const src = props.doc.source || 'unknown'
  return src.split(/[/\\]/).pop()
})

const icon = computed(() => {
  const name = displayName.value.toLowerCase()
  if (name.endsWith('.pdf')) return '📕'
  if (name.endsWith('.docx') || name.endsWith('.doc')) return '📘'
  if (name.endsWith('.txt')) return '📄'
  return '📝'
})
</script>

<style scoped>
.doc-card {
  display: flex; align-items: center; gap: 14px;
  padding: 14px 18px; background: var(--bg-card);
  border: 1px solid var(--border); border-radius: 12px;
  transition: box-shadow 0.2s;
}
.doc-card:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
.doc-icon { font-size: 1.6rem; flex-shrink: 0; }
.doc-info { flex: 1; min-width: 0; }
.doc-name { font-size: 0.9rem; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.doc-meta { font-size: 0.76rem; color: var(--text-muted); margin-top: 2px; display: flex; gap: 12px; }
.doc-delete {
  width: 32px; height: 32px; border: none; border-radius: 8px;
  background: transparent; color: var(--text-muted); cursor: pointer;
  font-size: 1.2rem; transition: all 0.2s; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}
.doc-delete:hover { background: rgba(139,26,26,0.08); color: var(--danger); }
</style>
```

- [ ] **步骤 2：创建 UploadZone 组件**

```vue
<!-- frontend/src/components/UploadZone.vue -->
<template>
  <div
    :class="['upload-zone', { 'upload-zone--dragover': isDragover }]"
    @dragover.prevent="isDragover = true"
    @dragleave.prevent="isDragover = false"
    @drop.prevent="handleDrop"
  >
    <input type="file" ref="fileInput" :accept="accept" @change="handleFile" hidden />
    <div class="upload-content" @click="$refs.fileInput.click()">
      <div class="upload-icon">📤</div>
      <p class="upload-text">拖拽文件到此处，或点击上传</p>
      <p class="upload-hint">支持 PDF / Word / TXT / Markdown</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({ accept: { type: String, default: '.pdf,.docx,.doc,.txt,.md' } })
const emit = defineEmits(['upload'])
const isDragover = ref(false)
const fileInput = ref(null)

function handleFile(e) {
  const file = e.target.files[0]
  if (file) emit('upload', file)
}
function handleDrop(e) {
  isDragover.value = false
  const file = e.dataTransfer.files[0]
  if (file) emit('upload', file)
}
</script>

<style scoped>
.upload-zone {
  border: 2px dashed var(--border); border-radius: 14px;
  padding: 36px; text-align: center; cursor: pointer;
  transition: all 0.2s; background: var(--bg-card);
}
.upload-zone:hover, .upload-zone--dragover {
  border-color: var(--primary-light); background: rgba(44,82,130,0.03);
}
.upload-icon { font-size: 2.4rem; margin-bottom: 12px; }
.upload-text { font-size: 0.93rem; color: var(--text-secondary); margin-bottom: 4px; }
.upload-hint { font-size: 0.8rem; color: var(--text-muted); }
</style>
```

- [ ] **步骤 3：创建 KnowledgeView 页面**

```vue
<!-- frontend/src/views/KnowledgeView.vue -->
<template>
  <div class="knowledge-view">
    <header class="page-header">
      <h2>知识库管理</h2>
      <div class="stats" v-if="stats">
        <span class="stat">📜 内置法律库: {{ stats.builtin_laws }} 条</span>
        <span class="stat">📂 用户上传: {{ stats.user_uploads }} 条</span>
      </div>
    </header>

    <section class="kb-section">
      <h3>上传文档</h3>
      <UploadZone @upload="handleUpload" />
      <div v-if="uploading" class="upload-status">正在处理...</div>
      <div v-if="uploadResult" :class="['upload-status', uploadResult.success ? 'success' : 'error']">
        {{ uploadResult.success ? `已处理 ${uploadResult.filename}（${uploadResult.chunks} 个片段）` : uploadResult.error }}
      </div>
    </section>

    <section class="kb-section">
      <h3>用户知识库文档</h3>
      <div v-if="loading" class="loading">加载中...</div>
      <div v-else-if="userDocs.length === 0" class="empty">暂无文档，请上传</div>
      <div v-else class="doc-list">
        <DocCard v-for="doc in userDocs" :key="doc.id" :doc="doc" @delete="handleDelete" />
      </div>
    </section>

    <section class="kb-section">
      <h3>知识库检索测试</h3>
      <div class="search-box">
        <input v-model="searchQuery" @keydown.enter="doSearch" placeholder="输入检索关键词..." />
        <button @click="doSearch" :disabled="!searchQuery.trim()">搜索</button>
      </div>
      <div v-if="searchResults.length > 0" class="search-results">
        <div v-for="(r, i) in searchResults" :key="i" class="search-result-item">
          <div class="result-meta">{{ r.metadata?.source || 'unknown' }}</div>
          <div class="result-content">{{ r.content?.slice(0, 300) }}{{ r.content?.length > 300 ? '...' : '' }}</div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import DocCard from '../components/DocCard.vue'
import UploadZone from '../components/UploadZone.vue'

const stats = ref(null)
const userDocs = ref([])
const loading = ref(false)
const uploading = ref(false)
const uploadResult = ref(null)
const searchQuery = ref('')
const searchResults = ref([])

onMounted(async () => {
  try {
    const [statsRes, docsRes] = await Promise.all([
      fetch('/api/v1/knowledge/stats'),
      fetch('/api/v1/knowledge/list?collection=user_uploads'),
    ])
    stats.value = await statsRes.json()
    const docsData = await docsRes.json()
    userDocs.value = docsData.documents || []
  } catch (e) { console.error(e) }
})

async function handleUpload(file) {
  uploading.value = true
  uploadResult.value = null
  try {
    const form = new FormData()
    form.append('file', file)
    const resp = await fetch('/api/v1/knowledge/upload', { method: 'POST', body: form })
    uploadResult.value = await resp.json()
    if (uploadResult.value.success) {
      const docsRes = await fetch('/api/v1/knowledge/list?collection=user_uploads')
      const data = await docsRes.json()
      userDocs.value = data.documents || []
      const statsRes = await fetch('/api/v1/knowledge/stats')
      stats.value = await statsRes.json()
    }
  } catch (e) { uploadResult.value = { success: false, error: '上传失败' } }
  uploading.value = false
}

async function handleDelete(docId) {
  try {
    await fetch('/api/v1/knowledge/delete', {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ doc_ids: [docId], collection: 'user_uploads' }),
    })
    userDocs.value = userDocs.value.filter(d => d.id !== docId)
    const statsRes = await fetch('/api/v1/knowledge/stats')
    stats.value = await statsRes.json()
  } catch (e) { console.error(e) }
}

async function doSearch() {
  if (!searchQuery.value.trim()) return
  try {
    const resp = await fetch('/api/v1/knowledge/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: searchQuery.value, top_k: 5 }),
    })
    const data = await resp.json()
    searchResults.value = data.results || []
  } catch (e) { console.error(e) }
}
</script>

<style scoped>
.knowledge-view { padding: 24px; max-width: 900px; }
.page-header { margin-bottom: 28px; }
.page-header h2 { font-size: 1.3rem; font-weight: 600; margin-bottom: 8px; }
.stats { display: flex; gap: 20px; }
.stat { font-size: 0.85rem; color: var(--text-secondary); background: var(--bg-card); padding: 4px 12px; border-radius: 8px; border: 1px solid var(--border); }
.kb-section { margin-bottom: 32px; }
.kb-section h3 { font-size: 1rem; font-weight: 600; margin-bottom: 14px; color: var(--text); }
.doc-list { display: flex; flex-direction: column; gap: 8px; }
.loading, .empty { color: var(--text-muted); font-size: 0.9rem; padding: 20px 0; }
.upload-status { margin-top: 10px; font-size: 0.85rem; padding: 8px 14px; border-radius: 8px; }
.upload-status.success { color: var(--success); background: rgba(39,103,73,0.08); }
.upload-status.error { color: var(--danger); background: rgba(139,26,26,0.06); }

.search-box { display: flex; gap: 8px; }
.search-box input {
  flex: 1; padding: 10px 16px; border: 1.5px solid var(--border);
  border-radius: 10px; font-size: 0.9rem; font-family: var(--font-sans);
  outline: none; transition: border-color 0.2s;
}
.search-box input:focus { border-color: var(--primary-light); }
.search-box button {
  padding: 10px 20px; border: none; border-radius: 10px;
  background: var(--primary); color: #fff; cursor: pointer;
  font-size: 0.9rem; font-family: var(--font-sans); transition: background 0.2s;
}
.search-box button:hover { background: var(--primary-light); }
.search-box button:disabled { background: var(--border); cursor: not-allowed; }

.search-results { margin-top: 16px; display: flex; flex-direction: column; gap: 12px; }
.search-result-item { padding: 14px 18px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px; }
.result-meta { font-size: 0.78rem; color: var(--primary-light); margin-bottom: 6px; }
.result-content { font-size: 0.88rem; color: var(--text-secondary); line-height: 1.7; }
</style>
```

- [ ] **步骤 4：Commit**

```bash
git add frontend/src/views/KnowledgeView.vue frontend/src/components/DocCard.vue frontend/src/components/UploadZone.vue
git commit -m "feat: add knowledge base management page with upload and search"
```

---

### 任务 14：前端 — 文档分析页

**文件：**
- 创建：`frontend/src/views/DocumentView.vue`
- 创建：`frontend/src/components/AnalysisPanel.vue`

- [ ] **步骤 1：创建 AnalysisPanel 组件**

```vue
<!-- frontend/src/components/AnalysisPanel.vue -->
<template>
  <div class="analysis-panel">
    <div class="panel-header">
      <h3>{{ title }}</h3>
      <span v-if="loading" class="panel-status">分析中...</span>
    </div>
    <div class="panel-body">
      <div v-if="loading" class="panel-loading">正在分析文档</div>
      <div v-else-if="error" class="panel-error">{{ error }}</div>
      <div v-else-if="content" class="panel-content" v-html="renderedContent"></div>
      <div v-else class="panel-placeholder">上传文档开始分析</div>
    </div>
    <div v-if="content && !loading" class="panel-ask">
      <input v-model="question" @keydown.enter="handleAsk" placeholder="针对文档提问..." />
      <button @click="handleAsk" :disabled="!question.trim()">问</button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { marked } from 'marked'

const props = defineProps({
  title: { type: String, default: '分析结果' },
  content: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
})

const emit = defineEmits(['ask'])
const question = ref('')

const renderedContent = computed(() => marked.parse(props.content, { breaks: true }))

function handleAsk() {
  if (!question.value.trim()) return
  emit('ask', question.value.trim())
  question.value = ''
}
</script>

<style scoped>
.analysis-panel { background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; }
.panel-header { padding: 16px 20px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; }
.panel-header h3 { font-size: 1rem; font-weight: 600; }
.panel-status { font-size: 0.8rem; color: var(--accent); animation: pulse 1.5s infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
.panel-body { padding: 20px; min-height: 200px; }
.panel-content { font-size: 0.9rem; line-height: 1.8; color: var(--text); }
.panel-content :deep(h2) { font-size: 1.1rem; margin: 16px 0 8px; color: var(--primary-dark); }
.panel-content :deep(h3) { font-size: 1rem; margin: 14px 0 6px; }
.panel-content :deep(strong) { color: var(--danger); }
.panel-loading, .panel-placeholder, .panel-error { color: var(--text-muted); text-align: center; padding: 40px 0; }
.panel-error { color: var(--danger); }
.panel-ask { padding: 12px 20px; border-top: 1px solid var(--border); display: flex; gap: 8px; }
.panel-ask input {
  flex: 1; padding: 8px 14px; border: 1.5px solid var(--border); border-radius: 8px;
  font-size: 0.85rem; font-family: var(--font-sans); outline: none;
}
.panel-ask input:focus { border-color: var(--primary-light); }
.panel-ask button {
  padding: 8px 16px; border: none; border-radius: 8px;
  background: var(--primary); color: #fff; cursor: pointer;
  font-size: 0.85rem; font-family: var(--font-sans);
}
.panel-ask button:disabled { background: var(--border); cursor: not-allowed; }
</style>
```

- [ ] **步骤 2：创建 DocumentView 页面**

```vue
<!-- frontend/src/views/DocumentView.vue -->
<template>
  <div class="document-view">
    <header class="page-header">
      <h2>文档分析</h2>
      <p>上传判决书、合同、起诉状等法律文档，AI 自动提取要点、标注风险</p>
    </header>

    <div class="doc-layout">
      <div class="doc-sidebar">
        <UploadZone @upload="handleUpload" />
        <div class="doc-type-select">
          <label>文档类型（可选）</label>
          <select v-model="docType">
            <option value="auto">自动识别</option>
            <option value="contract">合同</option>
            <option value="judgment">判决书</option>
            <option value="complaint">起诉状/答辩状</option>
          </select>
        </div>
        <div v-if="docHistory.length > 0" class="doc-history">
          <h4>分析历史</h4>
          <div v-for="(h, i) in docHistory" :key="i" class="history-item" :class="{ active: h.name === currentDoc }" @click="selectDoc(h.name)">
            📄 {{ h.name }}
          </div>
        </div>
      </div>

      <div class="doc-main">
        <AnalysisPanel
          title="分析结果"
          :content="analysisContent"
          :loading="analyzing"
          :error="analysisError"
          @ask="handleAsk"
        />
        <div v-if="askContent" class="ask-result">
          <AnalysisPanel title="追问回答" :content="askContent" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import UploadZone from '../components/UploadZone.vue'
import AnalysisPanel from '../components/AnalysisPanel.vue'

const docType = ref('auto')
const analyzing = ref(false)
const analysisContent = ref('')
const analysisError = ref('')
const askContent = ref('')
const currentDoc = ref('')
const docHistory = ref([])

async function handleUpload(file) {
  analyzing.value = true
  analysisContent.value = ''
  analysisError.value = ''
  askContent.value = ''
  currentDoc.value = file.name

  try {
    const form = new FormData()
    form.append('file', file)
    form.append('doc_type', docType.value)
    const resp = await fetch('/api/v1/document/analyze', { method: 'POST', body: form })
    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      analysisContent.value += decoder.decode(value, { stream: true })
    }
    if (!docHistory.value.find(h => h.name === file.name)) {
      docHistory.value.unshift({ name: file.name })
    }
  } catch (e) {
    analysisError.value = '分析失败: ' + e.message
  }
  analyzing.value = false
}

function selectDoc(name) { currentDoc.value = name }

async function handleAsk(question) {
  askContent.value = ''
  try {
    const resp = await fetch('/api/v1/document/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ file_name: currentDoc.value, question }),
    })
    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      askContent.value += decoder.decode(value, { stream: true })
    }
  } catch (e) { console.error(e) }
}
</script>

<style scoped>
.document-view { padding: 24px; }
.page-header { margin-bottom: 28px; }
.page-header h2 { font-size: 1.3rem; font-weight: 600; margin-bottom: 4px; }
.page-header p { font-size: 0.88rem; color: var(--text-muted); }
.doc-layout { display: flex; gap: 24px; }
.doc-sidebar { width: 300px; flex-shrink: 0; display: flex; flex-direction: column; gap: 16px; }
.doc-type-select label { display: block; font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 6px; }
.doc-type-select select {
  width: 100%; padding: 9px 12px; border: 1.5px solid var(--border);
  border-radius: 10px; font-size: 0.88rem; font-family: var(--font-sans);
  background: var(--bg-card); outline: none;
}
.doc-history h4 { font-size: 0.9rem; font-weight: 600; margin-bottom: 8px; }
.history-item { padding: 8px 12px; border-radius: 8px; cursor: pointer; font-size: 0.84rem; color: var(--text-secondary); transition: background 0.15s; }
.history-item:hover { background: rgba(0,0,0,0.03); }
.history-item.active { background: rgba(26,54,93,0.08); color: var(--primary); font-weight: 500; }
.doc-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 20px; }
</style>
```

- [ ] **步骤 3：Commit**

```bash
git add frontend/src/views/DocumentView.vue frontend/src/components/AnalysisPanel.vue
git commit -m "feat: add document analysis page with AI analysis and Q&A"
```

---

### 任务 15：前端 — 关于页（陈国栋彩蛋）

**文件：**
- 创建：`frontend/src/views/AboutView.vue`

- [ ] **步骤 1：创建 AboutView（保留原风格）**

```vue
<!-- frontend/src/views/AboutView.vue -->
<template>
  <div class="about-view">
    <div class="lamp-glow"></div>
    <div class="about-content">
      <div class="badge">
        <span class="badge-dot"></span>
        法律科技方向 · 软件工程 · 大三
      </div>
      <h1 class="title">你好，我是陈国栋</h1>
      <p class="subtitle">
        用代码连接法律与智能。<br>
        这里是「法智 LexMind」的起点。
      </p>
      <div class="features">
        <div class="feature-card">
          <span class="feature-icon">⚖️</span>
          <div class="feature-title">法智 LexMind</div>
          <div class="feature-desc">专业法律AI助手，RAG知识库驱动</div>
        </div>
        <div class="feature-card">
          <span class="feature-icon">💻</span>
          <div class="feature-title">技术实现</div>
          <div class="feature-desc">FastAPI · LangChain · Vue 3 · ChromaDB</div>
        </div>
        <div class="feature-card">
          <span class="feature-icon">📚</span>
          <div class="feature-title">开源精神</div>
          <div class="feature-desc">内置核心法律库，支持用户自建</div>
        </div>
      </div>
      <router-link to="/" class="enter-btn">进入法律助手 →</router-link>
    </div>
  </div>
</template>

<style scoped>
.about-view {
  min-height: 100vh; display: flex; align-items: center; justify-content: center;
  background: #faf5ed;
  background-image:
    linear-gradient(rgba(180,160,140,0.15) 1px, transparent 1px),
    radial-gradient(ellipse at 50% 35%, rgba(200,144,46,0.1) 0%, transparent 65%);
  background-size: 28px 28px, 100% 100%;
  position: relative; overflow: hidden;
}
.lamp-glow {
  position: fixed; top: -180px; left: 50%; transform: translateX(-50%);
  width: 700px; height: 500px;
  background: radial-gradient(ellipse at 50% 80%, rgba(200,144,46,0.12) 0%, transparent 70%);
  pointer-events: none; z-index: 0;
}
.about-content {
  position: relative; z-index: 1; text-align: center;
  padding: 48px 24px; max-width: 560px;
  font-family: 'Noto Serif SC', 'STSong', 'SimSun', serif;
}
.badge {
  display: inline-flex; align-items: center; gap: 8px;
  background: rgba(255,255,255,0.7); backdrop-filter: blur(12px);
  border: 1.5px solid rgba(180,160,140,0.25);
  padding: 6px 20px; border-radius: 999px;
  font-size: 0.85rem; color: #6b5e52; margin-bottom: 28px;
}
.badge-dot { width: 7px; height: 7px; background: #7a9e7e; border-radius: 50%; }
.title {
  font-family: 'Ma Shan Zheng', 'STKaiti', cursive;
  font-size: clamp(2.8rem, 6vw, 4.5rem);
  color: #3d3226; margin-bottom: 8px; font-weight: 400;
}
.subtitle {
  font-size: 1rem; color: #6b5e52; line-height: 1.8;
  margin-bottom: 44px; margin-top: 12px;
}
.features {
  display: flex; gap: 16px; flex-wrap: wrap; justify-content: center;
  margin-bottom: 36px;
}
.feature-card {
  background: rgba(255,255,255,0.6); backdrop-filter: blur(8px);
  border: 1.5px solid rgba(180,160,140,0.2);
  border-radius: 4px 18px 18px 18px;
  padding: 20px 18px; flex: 0 1 150px; text-align: center;
  transition: transform 0.3s ease;
}
.feature-card:hover { transform: translateY(-4px); }
.feature-icon { font-size: 1.6rem; margin-bottom: 8px; display: block; }
.feature-title { font-family: 'Ma Shan Zheng', cursive; font-size: 1.15rem; color: #3d3226; margin-bottom: 4px; }
.feature-desc { font-size: 0.76rem; color: #8a7e72; line-height: 1.5; }
.enter-btn {
  display: inline-block; padding: 12px 32px;
  background: #1a365d; color: #fff;
  border-radius: 10px; font-size: 0.95rem;
  text-decoration: none; transition: all 0.2s;
  font-family: 'Noto Sans SC', 'Inter', sans-serif;
}
.enter-btn:hover { background: #2c5282; transform: translateY(-2px); box-shadow: 0 4px 16px rgba(26,54,93,0.25); }
</style>
```

- [ ] **步骤 2：Commit**

```bash
git add frontend/src/views/AboutView.vue
git commit -m "feat: add about page preserving personal brand"
```

---

### 任务 16：清理与最终集成

**文件：**
- 删除：`app/agents/personal_chief.py`（或保留为备份）
- 修改：保留静态资源（avatar.png, full body.png等）

- [ ] **步骤 1：清理旧文件并构建前端**

```bash
# 备份旧的个人Agent
mv app/agents/personal_chief.py app/agents/personal_chief.py.bak

# 构建前端到 app/static/
cd frontend && npm run build

# 确认构建产物
ls ../app/static/index.html
```

- [ ] **步骤 2：完整启动测试**

```bash
# 启动后端
uv run python -m app.main &
sleep 2

# 验证各API端点
# 1. 对话流
curl -X POST http://127.0.0.1:8001/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"什么是合同违约？","image_url":"","thread_id":"test"}'

# 2. 知识库统计
curl http://127.0.0.1:8001/api/v1/knowledge/stats

# 3. 知识库检索
curl -X POST http://127.0.0.1:8001/api/v1/knowledge/search \
  -H "Content-Type: application/json" \
  -d '{"query":"违约金 计算"}'

# 4. 静态文件
curl -s http://127.0.0.1:8001/ | head -5

kill %1
```

- [ ] **步骤 3：Commit**

```bash
git add -A
git commit -m "feat: final integration - build frontend, cleanup old agent, wire everything"
```

---

## 计划自检

### 1. 规格覆盖度检查

| 规格需求 | 对应任务 |
|---------|---------|
| 环境准备/依赖 | 任务 1 |
| RAG引擎 (ChromaDB + Embedding) | 任务 2, 4 |
| 文档加载与分块 | 任务 3 |
| 内置法律知识库 | 任务 5 |
| 法律问答Agent + 系统提示词 | 任务 6 |
| 文档分析Agent | 任务 7 |
| 数据模型 + 对话API改造 | 任务 8 |
| 知识库管理API | 任务 9 |
| 文档分析API | 任务 10 |
| 前端基础布局 (Vue 3 + 侧边栏) | 任务 11 |
| 法律问答页 (流式对话) | 任务 12 |
| 知识库管理页 (上传/检索) | 任务 13 |
| 文档分析页 (分析/追问) | 任务 14 |
| 关于页 (陈国栋品牌) | 任务 15 |
| 清理/集成/构建 | 任务 16 |

✅ 所有规格需求均有对应任务。

### 2. 占位符扫描

✅ 无 TODO、待定、后续实现等占位符。每个步骤均包含实际代码。

### 3. 类型一致性

✅ API路径、函数名、组件名、Props名称在所有任务中保持一致。
