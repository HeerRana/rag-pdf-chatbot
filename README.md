---
title: DocuMind AI
emoji: 📄
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
---

# DocuMind AI — Intelligent RAG-Based PDF Chatbot

DocuMind AI is a modern, portfolio-grade **Retrieval-Augmented Generation (RAG)** web application built with **Python, LangChain, PyMuPDF, Hugging Face Sentence Transformers, ChromaDB, Google Gemini (with Groq & OpenAI fallback), and Streamlit**.

Upload single or multiple PDF documents (lecture notes, research papers, technical manuals, or business reports), ask natural-language questions, and receive grounded answers with **verifiable page-level source citations** and a clickable source page viewer.

---

## Architecture Overview

```mermaid
flowchart LR
    A[PDF Upload] --> B[PyMuPDF Text Extraction]
    B --> C[LangChain Text Chunking]
    C --> D[HuggingFace Embeddings<br/>all-MiniLM-L6-v2]
    D --> E[(ChromaDB Vector Store)]

    F[User Query + History] --> G[Query Contextualization]
    G --> H[Query Embedding]
    H --> E
    E --> I[Top-K Context Retrieval]
    I --> J[Grounded Prompt Assembly]
    J --> K[LLM Generation<br/>Gemini / Groq / OpenAI]
    K --> L[Answer + Source Citation Cards]
```

### Separation of Concerns
- **Document Processing Pipeline (`src/ingestion/`)**: Validates uploaded PDFs, extracts clean page-indexed text via PyMuPDF, and chunks text with overlap while preserving `doc_id`, `filename`, and `page` metadata.
- **Embeddings & Vector Store (`src/vectorstore/`)**: Encodes chunks using `sentence-transformers/all-MiniLM-L6-v2` and stores them persistently in ChromaDB alongside a lightweight document registry and page-text cache.
- **RAG & LLM Orchestration (`src/rag/`)**: Contextualizes follow-up queries using recent chat turns, performs semantic similarity search, constructs strictly grounded prompts, invokes the configured LLM with automatic fallback, and builds deduplicated source citations.
- **Frontend UI (`app.py`, `src/ui/`)**: Modern SaaS-inspired Streamlit interface with Light/Dark theme toggle, document management sidebar, study quick-actions, clickable source page modal, and Markdown export.

---

## Project Structure

```text
RAG-based-chatbot/
├── app.py                        # Streamlit web application entry point
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment variable template (no secrets)
├── .gitignore                    # Git ignore rules (.venv, .env, data/)
├── README.md                     # Documentation
├── src/
│   ├── __init__.py
│   ├── config.py                 # .env loader and AppConfig dataclass
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── pdf_loader.py         # PyMuPDF extraction + encrypted/empty PDF handling
│   │   └── text_splitter.py      # RecursiveCharacterTextSplitter with page metadata
│   ├── vectorstore/
│   │   ├── __init__.py
│   │   ├── embeddings.py         # Cached HuggingFaceEmbeddings loader
│   │   └── store.py              # ChromaDB operations, registry, page cache, deletion
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── prompts.py            # Grounded QA, contextualization, and study mode prompts
│   │   ├── llm_client.py         # Gemini / Groq / OpenAI client with fallback
│   │   └── chain.py              # End-to-end RAGPipeline + SourceReference models
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── styles.py             # Custom responsive CSS (Light & Dark themes)
│   │   └── components.py         # Sidebar cards, welcome hero, chat & source modal
│   └── utils/
│       ├── __init__.py
│       ├── validators.py         # File extension, size, and %PDF header validation
│       └── exporters.py          # Markdown export helpers for answers & chats
└── tests/
    ├── __init__.py
    ├── test_ingestion.py         # PDF validation, extraction, and chunking tests
    └── test_rag_pipeline.py      # ChromaDB semantic search, citations & deletion tests
```

---

## Core Features

- **Multi-PDF Ingestion & Management**: Upload one or multiple PDFs, view page counts, chunk counts, and status, scope search to a specific PDF or all PDFs, and delete documents cleanly from ChromaDB.
- **Grounded Conversational QA**: Semantic retrieval over ChromaDB with conversation history contextualization for follow-up questions. Explicitly refuses to hallucinate when answers are absent from the uploaded PDFs.
- **Verifiable Source Citations**: Every grounded answer displays citation cards with **filename**, **page number**, **relevance score**, **supporting excerpt**, and a clickable **View p.X** modal showing the full extracted page text.
- **Built-in Study & Analysis Modes**:
  - Summarize entire document
  - Summarize specific chapter or section
  - Generate important study questions & grounded answers
  - Explain complex topics in simple English
  - Generate structured bullet-point revision notes
- **Modern SaaS UI & Exports**: Light/Dark theme switcher, starter prompt suggestions, one-click Copy popover, single-answer `.md` download, and full conversation `.md` export.

---

## Setup & Installation

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd RAG-based-chatbot
```

### 2. Create and activate a Python virtual environment (Python 3.11 recommended)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure API keys
Copy `.env.example` to `.env` and add at least one LLM API key (primary default is Google Gemini):
```powershell
Copy-Item .env.example .env
```

Edit `.env`:
```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_actual_google_gemini_api_key
# Optional fallbacks:
# GROQ_API_KEY=your_actual_groq_api_key
# OPENAI_API_KEY=your_actual_openai_api_key
```

---

## Running the Application

```powershell
streamlit run app.py
```

Open the local URL shown in your terminal (typically `http://localhost:8501`).

---

## Running Automated Tests

```powershell
pytest -v
```

The test suite creates real multi-page PDFs in memory using PyMuPDF, validates error handling (corrupted, empty, non-PDF, image-only), indexes chunks into an isolated temporary ChromaDB instance with Hugging Face embeddings, and verifies grounded retrieval, section summarization, follow-up contextualization, absent-topic refusal, and document deletion.

---

## Deploying to Hugging Face Spaces (Docker, 16 GB Free Tier)

This repository includes a production `Dockerfile` configured for Hugging Face Spaces (Python 3.11, CPU-only PyTorch, non-root UID `1000`, port `7860`) and `.dockerignore`.

1. Create a new Space at https://huggingface.co/spaces and select **Docker** as the Space SDK (**CPU basic · 16 GB**).
2. In your Space **Settings → Variables and secrets**:
   - Add Secret: `GOOGLE_API_KEY` = your Gemini API key
   - Add Variables: `LLM_PROVIDER` = `gemini`, `GEMINI_MODEL` = `gemini-3.5-flash-lite`
3. Push this repository to your Space remote (using your Hugging Face username and Space name):
   ```bash
   git remote add hf https://huggingface.co/spaces/<your-hf-username>/<your-space-name>
   git push hf main --force
   ```
