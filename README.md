# 🤖 Hybrid RAG Platform

> A production-ready Retrieval-Augmented Generation (RAG) platform built with **FastAPI**, **Qdrant**, **Rank-BM25**, **Google Gemini**, and **React + Vite**.

This project combines **semantic vector search** and **keyword-based retrieval** to generate grounded, context-aware responses while minimizing hallucinations. It provides both a modern web interface and a fully interactive command-line interface for document ingestion and querying.

---

## ✨ Features

### 🔍 Hybrid Retrieval Engine

- Dense semantic search using **Qdrant Vector Database**
- Sparse keyword retrieval using **Rank-BM25**
- Hybrid score fusion for improved retrieval accuracy
- Parent-child document chunking
- Configurable retrieval thresholds

### 🧠 Hallucination Guardrails

- Hybrid similarity threshold filtering
- Rejects low-confidence context
- Grounded prompting with retrieved documents
- Prevents unsupported AI responses

### 📄 Document Ingestion

Supports:

- PDF documents (`.pdf`)
- TXT documents (`.txt`)
- Word documents (`.docx`)
- Excel spreadsheets (`.xlsx`, `.xls`)

Features:

- Automatic parsing
- Recursive chunking
- Embedding generation
- Incremental indexing
- Drag-and-drop upload (Frontend)

### 💬 Modern Web Interface

- React + Vite SPA
- Streaming AI responses
- Chat history
- Typing animations
- User & AI avatars
- Mobile responsive
- Sidebar navigation
- Drag-and-drop document upload

### 🔎 Retrieval Pipeline Inspector

Inspect every retrieval step in real time.

- Final prompt context
- Vector search results
- BM25 matches
- Hybrid scores
- Processing timeline
- Similarity visualization

### 💻 Interactive CLI

Manage your RAG system directly from the terminal.

- Interactive chat
- Document ingestion
- One-off queries
- Collection statistics

### 🐳 Production Ready

- Dockerized deployment
- Stateless containers
- Nginx frontend
- FastAPI backend
- Persistent Qdrant storage

---

# 📁 Project Structure

```text
rag-platform/
├── app/
│   ├── api/
│   ├── cli/
│   ├── config/
│   ├── embeddings/
│   ├── ingestion/
│   ├── llm/
│   ├── retrieval/
│   ├── schemas/
│   ├── services/
│   ├── vectordb/
│   └── main.py
│
├── data/
│   ├── qdrant_storage/
│   └── uploads/
│
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.js
│
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
└── README.md
```

---

# 📋 Prerequisites

Install the following before getting started.

- Python 3.12+
- Node.js 18+
- Docker & Docker Compose *(recommended)*
- Google Gemini API Key

---

# ⚙️ Environment Setup

Create a local environment file.

```bash
cp .env.example .env
```

Update your API key.

```env
GEMINI_API_KEY=your_gemini_api_key
```

---

# 🚀 Running the Project

## Option 1 — Docker (Recommended)

Build and start the complete application stack in the background (detached mode).

```bash
docker-compose up -d --build
```

This launches the following services silently:

- FastAPI Backend
- React Frontend
- Qdrant Database
- Nginx Reverse Proxy

To monitor the logs in real time if needed, you can run:

```bash
docker-compose logs -f
```

---

## Accessing the Application

After Docker starts successfully:

| Service | URL |
|----------|-----|
| 🌐 Frontend | http://localhost |
| ⚡ FastAPI API | http://localhost:8000 |
| 📚 Swagger Docs | http://localhost:8000/docs |
| 🗄️ Qdrant Dashboard | http://localhost:6333/dashboard |

The recommended way to interact with the RAG system is through the **Frontend**, where you can upload documents, inspect the retrieval pipeline, and chat with your indexed knowledge base.

---

# 🛠 Local Development

## Backend

Create a virtual environment.

```bash
python -m venv .venv
```

Activate it.

### Windows

```powershell
.venv\Scripts\Activate.ps1
```

### Linux / macOS

```bash
source .venv/bin/activate
```

Install dependencies.

```bash
pip install --upgrade pip
pip install .
```

or using **uv**

```bash
pip install uv
uv pip install --system -r pyproject.toml
```

Run the backend.

```bash
python -m uvicorn app.main:app --reload
```

By default:

```
http://localhost:8000
```

Swagger API:

```
http://localhost:8000/docs
```

---

### Frontend

Navigate to the frontend directory.

```bash
cd frontend
```

Install packages.

```bash
npm install
```

Run the development server.

```bash
npm run dev
```

Open:

```
http://localhost:5173
```

The frontend automatically connects to the FastAPI backend.

---

# 💻 Using the Platform

The project can be accessed in **two different ways**.

## 1. Web Application (Recommended)

Launch the frontend and open:

```
http://localhost
```

(or `http://localhost:5173` during development)

From the web interface you can:

- Upload PDF, TXT, DOCX, or XLSX files by drag-and-drop
- Chat with your indexed documents
- View streaming AI responses
- Inspect the hybrid retrieval pipeline
- See vector matches
- See BM25 matches
- View hybrid similarity scores
- Monitor processing timeline

---

## 2. Command-Line Interface (CLI)

The CLI provides full access without using the browser.

### Interactive Chat

```bash
python -m app.cli.commands chat
```

Features:

- Lists indexed documents
- Select a target document
- Interactive conversation
- Streaming AI responses
- Source citations

---

### Ingest a Document

```bash
python -m app.cli.commands ingest path/to/document.pdf
```

Automatically:

- Parses document
- Splits into chunks
- Generates embeddings
- Stores vectors
- Updates BM25 index

---

### Query the Knowledge Base

```bash
python -m app.cli.commands query "What is the hybrid retrieval threshold?"
```

Returns:

- AI response
- Retrieved sources
- Token usage
- Retrieval metadata

---

### View Database Statistics

```bash
python -m app.cli.commands stats
```

Displays:

- Collection name
- Vector dimension
- Distance metric
- Indexed documents
- Vector count

---

# 🔄 Retrieval Workflow

```
User Query
     │
     ▼
Generate Embedding
     │
     ▼
Semantic Search (Qdrant)
     │
     ├──────────────┐
     ▼              ▼
Vector Hits     BM25 Search
     │              │
     └──────┬───────┘
            ▼
Hybrid Score Fusion
            ▼
Threshold Filtering
            ▼
Context Construction
            ▼
Gemini Response Generation
            ▼
Streaming Answer
```

---

# 📡 API Endpoints

| Method | Endpoint | Description |
|---------|----------|-------------|
| POST | `/ingest/file` | Ingest a PDF/TXT document |
| GET | `/ingest/documents` | List all ingested document names |
| DELETE | `/ingest/document/{filename}` | Delete a document and its vectors |
| POST | `/query/stream` | Stream answers (SSE) with hybrid citations |
| GET | `/stats` | Retrieve Qdrant database collection stats |
| GET | `/docs` | Swagger interactive API documentation |

---

# 🛠 Technology Stack

## Backend

- FastAPI
- Pydantic
- Google Gemini
- Qdrant
- Rank-BM25
- Uvicorn

## Frontend

- React 19
- Vite
- Lucide React
- CSS3

## Infrastructure

- Docker
- Docker Compose
- Nginx

---

# 📈 Highlights

- ✅ Hybrid Retrieval (Semantic + Keyword)
- ✅ Google Gemini Integration
- ✅ Drag-and-Drop File Upload
- ✅ Interactive CLI
- ✅ Streaming Responses
- ✅ Retrieval Debugger
- ✅ Mobile Responsive UI
- ✅ Docker Deployment
- ✅ Persistent Vector Storage
- ✅ Production Ready

---

