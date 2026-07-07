# 🤖 Hybrid RAG Platform

> A production-ready Retrieval-Augmented Generation (RAG) platform built with **FastAPI**, **Qdrant**, **Rank-BM25**, **Google Gemini**, **Ragas**, and **React + Vite**.

This project combines **semantic vector search** and **keyword-based retrieval** to generate grounded, context-aware responses while minimizing hallucinations. It provides both a modern web interface and a fully interactive command-line interface for document ingestion and querying.

The platform also includes a dedicated **RAG evaluation pipeline powered by Ragas**. The evaluation framework measures the quality of generated answers and retrieved context using metrics such as **Faithfulness**, **Answer Relevancy**, **Context Precision**, and **Context Recall**. Evaluation inputs, generated RAG outputs, per-metric scores, partial results, and summary artifacts are stored under the `evaluation/` directory.

> **Evaluation note:** The committed evaluation run uses a representative subset of the complete evaluation dataset because of Gemini API quota and request limitations. The full evaluation dataset remains available, and evaluators can run or extend the evaluation using their own configured API credentials and quota.

---

## ✨ Features

### 🔍 Hybrid Retrieval Engine

* Dense semantic search using **Qdrant Vector Database**
* Sparse keyword retrieval using **Rank-BM25**
* Hybrid score fusion for improved retrieval accuracy
* Parent-child document chunking
* Configurable retrieval thresholds

### 🧠 Hallucination Guardrails

* Hybrid similarity threshold filtering
* Rejects low-confidence context
* Grounded prompting with retrieved documents
* Prevents unsupported AI responses

### 📄 Document Ingestion

Supports:

* PDF documents (`.pdf`)
* TXT documents (`.txt`)
* Word documents (`.docx`)
* Excel spreadsheets (`.xlsx`, `.xls`)

Features:

* Automatic parsing
* Recursive chunking
* Embedding generation
* Incremental indexing
* Drag-and-drop upload (Frontend)

### 💬 Modern Web Interface

* React + Vite SPA
* Streaming AI responses
* Chat history
* Typing animations
* User & AI avatars
* Mobile responsive
* Sidebar navigation
* Drag-and-drop document upload

### 🔎 Retrieval Pipeline Inspector

Inspect every retrieval step in real time.

* Final prompt context
* Vector search results
* BM25 matches
* Hybrid scores
* Processing timeline
* Similarity visualization

### 📊 RAG Evaluation with Ragas

The repository includes an evaluation pipeline for measuring both answer quality and retrieval quality.

* Faithfulness evaluation
* Answer relevancy evaluation
* Context precision evaluation
* Context recall evaluation
* Evaluation dataset with reference answers
* RAG output checkpointing
* Partial metric result preservation
* CSV score export
* JSON summary generation
* Gemini-based evaluator configuration
* Support for rerunning evaluation with different API credentials

### 💻 Interactive CLI

Manage your RAG system directly from the terminal.

* Interactive chat
* Document ingestion
* One-off queries
* Collection statistics

### 🐳 Production Ready

* Dockerized deployment
* Stateless containers
* Nginx frontend
* FastAPI backend
* Persistent Qdrant storage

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
│   ├── sample/
│   └── uploads/
│
├── evaluation/
│   ├── dataset/
│   │   └── eval_dataset.json
│   ├── results/
│   │   ├── rag_outputs.json
│   │   ├── ragas_scores.csv
│   │   ├── ragas_scores_partial.csv
│   │   └── summary.json
│   ├── __init__.py
│   ├── analyze_results.py
│   ├── rag_adapter.py
│   ├── ragas_compat.py
│   └── run_evaluation.py
│
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.js
│
├── scripts/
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

* Python 3.12+
* Node.js 18+
* Docker & Docker Compose *(recommended)*
* Google Gemini API Key

---

# ⚙️ Environment Setup

Create a local environment file.

```bash
cp .env.example .env
```

On Windows PowerShell, you can also use:

```powershell
Copy-Item .env.example .env
```

Update your API key.

```env
GEMINI_API_KEY=your_gemini_api_key
```

The same API key configuration is used by the RAG application and the evaluation pipeline.

---

# 🚀 Running the Project

## Option 1 — Docker (Recommended)

Build and start the complete application stack.

```bash
docker-compose up --build
```

---

## Accessing the Application

After Docker starts successfully:

| Service              | URL                             |
| -------------------- | ------------------------------- |
| 🌐 Frontend          | http://localhost                |
| ⚡ FastAPI API        | http://localhost:8000           |
| 📚 Swagger Docs      | http://localhost:8000/docs      |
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

Or, using **uv**:

```bash
pip install uv
uv sync
```

Run the backend.

```bash
python -m uvicorn app.main:app --reload
```

By default:

```text
http://localhost:8000
```

Swagger API:

```text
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

```text
http://localhost:5173
```

The frontend automatically connects to the FastAPI backend.

---

# 💻 Using the Platform

The project can be accessed in **two different ways**.

## 1. Web Application (Recommended)

Launch the frontend and open:

```text
http://localhost
```

or:

```text
http://localhost:5173
```

during local frontend development.

From the web interface you can:

* Upload PDF, TXT, DOCX, or XLSX files by drag-and-drop
* Chat with your indexed documents
* View streaming AI responses
* Inspect the hybrid retrieval pipeline
* See vector matches
* See BM25 matches
* View hybrid similarity scores
* Monitor processing timeline

---

## 2. Command-Line Interface (CLI)

The CLI provides full access without using the browser.

### Interactive Chat (Recommended)

```bash
python -m app.cli.commands chat
```

Features:

* Lists indexed documents
* Select a target document
* Interactive conversation
* Streaming AI responses
* Source citations

---

### Manual Ingest a Document

```bash
python -m app.cli.commands ingest path/to/document.pdf
```

Automatically:

* Parses document
* Splits into chunks
* Generates embeddings
* Stores vectors
* Updates BM25 index

---

### Manual Query the Knowledge Base

```bash
python -m app.cli.commands query "What is the hybrid retrieval threshold?"
```

Returns:

* AI response
* Retrieved sources
* Token usage
* Retrieval metadata

---

### View Database Statistics

```bash
python -m app.cli.commands stats
```

Displays:

* Collection name
* Vector dimension
* Distance metric
* Indexed documents
* Vector count

---

# 🔄 Retrieval Workflow

```text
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

| Method | Endpoint                      | Description                                    |
| ------ | ----------------------------- | ---------------------------------------------- |
| POST   | `/ingest/file`                | Ingest a PDF, TXT, DOCX, or XLSX document      |
| GET    | `/ingest/documents`           | List all ingested document names               |
| DELETE | `/ingest/document/{filename}` | Delete a document and its vectors              |
| POST   | `/query/stream`               | Stream answers using SSE with hybrid citations |
| GET    | `/stats`                      | Retrieve Qdrant collection statistics          |
| GET    | `/docs`                       | Swagger interactive API documentation          |

---

# 🛠 Technology Stack

## Backend

* FastAPI
* Pydantic
* Google Gemini
* Qdrant
* Rank-BM25
* Uvicorn

## RAG Evaluation

* Ragas
* Gemini evaluator LLM
* Gemini embeddings
* Hugging Face Datasets
* Pandas

## Frontend

* React 19
* Vite
* Lucide React
* CSS3

## Infrastructure

* Docker
* Docker Compose
* Nginx

---

# 📈 Highlights

* ✅ Hybrid Retrieval (Semantic + Keyword)
* ✅ Google Gemini Integration
* ✅ Ragas Evaluation Pipeline
* ✅ Faithfulness and Relevancy Evaluation
* ✅ Retrieval Context Evaluation
* ✅ Evaluation Checkpointing
* ✅ Drag-and-Drop File Upload
* ✅ Interactive CLI
* ✅ Streaming Responses
* ✅ Retrieval Debugger
* ✅ Mobile Responsive UI
* ✅ Docker Deployment
* ✅ Persistent Vector Storage
* ✅ Production Ready

---

# 📊 RAG Evaluation

The project includes a dedicated evaluation pipeline built with **Ragas**.

The evaluation system tests the RAG pipeline using predefined questions, reference answers, generated responses, and retrieved contexts.

The evaluation workflow is:

```text
Evaluation Dataset
        │
        ▼
Load Evaluation Question
        │
        ▼
Run Hybrid RAG Pipeline
        │
        ├── Vector Retrieval
        ├── BM25 Retrieval
        ├── Hybrid Fusion
        └── Context Selection
        │
        ▼
Generate Gemini Answer
        │
        ▼
Save RAG Output Checkpoint
        │
        ▼
Build Ragas Dataset
        │
        ▼
Run Ragas Metrics
        │
        ├── Faithfulness
        ├── Answer Relevancy
        ├── Context Precision
        └── Context Recall
        │
        ▼
Save CSV and JSON Results
```

## Evaluation Metrics

| Metric            | Purpose                                                                                                |
| ----------------- | ------------------------------------------------------------------------------------------------------ |
| Faithfulness      | Measures whether the generated answer is supported by the retrieved context                            |
| Answer Relevancy  | Measures how relevant the generated answer is to the user question                                     |
| Context Precision | Measures whether retrieved context chunks are relevant and useful                                      |
| Context Recall    | Measures whether the retrieved context contains the information needed to support the reference answer |

## Evaluation Directory

```text
evaluation/
├── dataset/
│   └── eval_dataset.json
│
├── results/
│   ├── rag_outputs.json
│   ├── ragas_scores.csv
│   ├── ragas_scores_partial.csv
│   └── summary.json
│
├── analyze_results.py
├── rag_adapter.py
├── ragas_compat.py
└── run_evaluation.py
```

### Evaluation Files

* `eval_dataset.json` contains the complete evaluation dataset with questions, categories, difficulty levels, source documents, and reference answers.
* `rag_adapter.py` connects the production RAG pipeline to the evaluation system.
* `ragas_compat.py` provides compatibility support required by the pinned Ragas and LangChain dependency combination.
* `run_evaluation.py` generates RAG outputs, checkpoints successful cases, builds the Ragas dataset, executes evaluation metrics, and saves results.
* `analyze_results.py` provides a separate entry point for result analysis.
* `rag_outputs.json` stores generated answers, retrieved contexts, and retrieval metadata.
* `ragas_scores.csv` stores the final per-case metric results.
* `ragas_scores_partial.csv` preserves partial metric results during evaluation.
* `summary.json` stores aggregate metric summaries.

## Running the Evaluation

The evaluation dependencies are installed inside the project's Python virtual environment. Activate the environment before running the evaluation.

### Windows PowerShell

From the project root:

```powershell
.venv\Scripts\Activate.ps1
```

The terminal prompt should show the active environment, for example:

```text
(rag-platform) PS D:\Sysquare\rag-platform>
```

Then run:

```powershell
python -m evaluation.run_evaluation
```

If the project is managed through `uv`, the recommended command is:

```powershell
uv run python -m evaluation.run_evaluation
```

Using `uv run` ensures that the evaluation uses the dependencies resolved for the project environment.

### Linux / macOS

Activate the environment:

```bash
source .venv/bin/activate
```

Then run:

```bash
python -m evaluation.run_evaluation
```

or:

```bash
uv run python -m evaluation.run_evaluation
```

## Evaluation Environment Configuration

Before running evaluation, ensure that `.env` contains a valid Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
```

The evaluation runner loads the project `.env` file and uses the configured Gemini credentials for answer generation and Ragas evaluator operations.

## Evaluation Dataset Scope and API Limitations

The repository contains a broader evaluation dataset, but the committed evaluation configuration runs a **representative subset of cases**.

This reduced evaluation scope is intentional because LLM-based Ragas metrics can require multiple model calls per test case. Under limited Gemini API quotas, running every evaluation case and every metric can result in:

* Rate-limit responses
* Request timeouts
* Long evaluation execution times
* Partial metric completion

The selected evaluation subset covers different RAG behaviors, including:

* Direct factual retrieval
* Grounded explanation
* Cross-context comparison
* Document summarization

Evaluators with their own API credentials and sufficient quota can expand `SELECTED_IDS` in:

```text
evaluation/run_evaluation.py
```

to run additional cases from:

```text
evaluation/dataset/eval_dataset.json
```

## Checkpoint and Resume Behavior

The evaluation pipeline saves generated RAG outputs after every successful case.

If answer generation stops because of an API error or quota limitation, rerunning the command resumes from the saved checkpoint instead of regenerating completed answers.

The checkpoint file is:

```text
evaluation/results/rag_outputs.json
```

When all selected RAG cases already exist in the checkpoint, the pipeline skips answer generation and proceeds directly to Ragas scoring.

This reduces repeated API usage and makes the evaluation process more resilient to temporary API limitations.

## Evaluation Results

Evaluation artifacts are written to:

```text
evaluation/results/
```

The main outputs are:

```text
rag_outputs.json
ragas_scores.csv
ragas_scores_partial.csv
summary.json
```

The committed results demonstrate successful end-to-end execution of the RAG evaluation pipeline. Under API request or timeout constraints, a metric may produce `NaN` rather than a numeric score. Such a value means that the metric job did not complete successfully; it should not be interpreted as a score of zero.

Evaluators can rerun the evaluation with their own Gemini API credentials and available quota to regenerate or extend the metric results.

---
