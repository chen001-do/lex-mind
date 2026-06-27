# LexMind

A legal intelligence assistant based on RAG + LLM, providing legal professionals with capabilities such as document analysis, legal consultation, and case retrieval.

## Project Overview

LexMind is an AI application focused on the legal domain, integrating advanced Retrieval-Augmented Generation (RAG) technology and Large Language Models (LLMs) to deliver precise and efficient legal information services.

## Technology Stack

- **Backend**: Python, FastAPI
- **Frontend**: Vue 3
- **Vector Database**: Chroma
- **Traditional Database**: SQLite
- **LLM Integration**: DashScope (Alibaba Cloud)
- **NLP**: Legal entity recognition, intent detection, query enhancement

## Core Features

### 1. Legal Consultation
- Intelligent legal Q&A with multi-turn conversation support
- Session history management
- Streaming response output

### 2. Document Analysis
- Intelligent parsing of legal documents
- Automatic document type identification
- Question answering based on document content

### 3. Knowledge Base Management
- Upload and management of legal regulations
- Vectorized storage and retrieval
- Knowledge statistics and search

### 4. Case Retrieval
- Legal case database
- Keyword-based search
- Multi-dimensional case querying

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Vue 3)                     │
├─────────────────────────────────────────────────────────┤
│  ChatView  │  DocumentView  │  KnowledgeView  │ About │
└─────────────────────────────────────────────────────────┘
                           │
                    FastAPI API
                           │
┌─────────────────────────────────────────────────────────┐
│                    Business Layer                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │  Agents     │  │    RAG      │  │    NLP      │    │
│  │ - legal     │  │ - hyde      │  │ - entity   │    │
│  │   advisor   │  │ - reranker  │  │ - intent   │    │
│  │ - document │  │ - self_rag  │  │ - query    │    │
│  │   analyzer │  │ - retriever │  │   enhancer │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
├─────────────────────────────────────────────────────────┤
│                    Data Layer                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │  Chroma    │  │  SQLite    │  │  DashScope  │    │
│  │ (Vector    │  │ (Case Data) │  │ (LLM API)   │    │
│  │  Store)    │  │              │  │              │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
└─────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+

### Installation

```bash
# Install Python dependencies
pip install -e .

# Install frontend dependencies
cd frontend
npm install
```

### Configuration

Create a `.env` file in the project root directory and configure required environment variables:

```
DASHSCOPE_API_KEY=your_api_key
```

### Run

```bash
# Start backend service
uvicorn app.main:app --reload

# Start frontend development server
cd frontend
npm run dev
```

## API Endpoints

### Chat API

- `POST /api/v1/chat/stream` - Streaming chat
- `GET /api/v1/chat/messages` - Retrieve chat history
- `GET /api/v1/chat/sessions` - List sessions
- `DELETE /api/v1/chat/sessions/{thread_id}` - Delete session

### Document API

- `POST /api/v1/document/analyze` - Analyze document
- `POST /api/v1/document/ask` - Document Q&A

### Knowledge Base API

- `GET /api/v1/knowledge/list` - List knowledge documents
- `GET /api/v1/knowledge/stats` - Knowledge base statistics
- `POST /api/v1/knowledge/upload` - Upload document
- `POST /api/v1/knowledge/search` - Search knowledge

## Core Module Details

### RAG Retrieval Pipeline

- **HyDE**: Hypothetical Document Embedding to improve retrieval effectiveness
- **Reranker**: Re-rank results to select top K candidates
- **Self-RAG**: Multi-turn reflective retrieval to optimize queries

### NLP Processing

- **Entity Extraction**: Identify legal entities (parties, clauses, dates, etc.)
- **Intent Recognition**: Understand user query intent
- **Query Enhancement**: Optimize user input to improve retrieval accuracy

## Directory Structure

```
lex-mind/
├── app/
│   ├── agents/          # Agent business logic
│   ├── api/v1/         # API endpoints
│   ├── core/           # Core configuration
│   ├── models/         # Data models
│   ├── nlp/            # NLP processing
│   ├── rag/            # RAG components
│   ├── tools/          # Utility functions
│   └── static/         # Static assets
├── frontend/           # Vue.js frontend
├── db/                 # Database files
├── docs/               # Technical documentation
└── tests/              # Unit tests
```

## Contribution Guidelines

Issues and pull requests are welcome!

## License

MIT License