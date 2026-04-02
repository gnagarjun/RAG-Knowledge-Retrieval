# RAG (Retrieval-Augmented Generation) Application

A command-line RAG system that retrieves information from a local knowledge base and generates contextual answers using Claude AI.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Commands](#commands)
- [How It Works](#how-it-works)
- [Customization](#customization)
- [Troubleshooting](#troubleshooting)
- [Project Structure](#project-structure)

---

## Overview

This RAG application combines:
- **Local Vector Database**: ChromaDB for storing and retrieving document embeddings
- **Free Embeddings**: sentence-transformers (all-MiniLM-L6-v2) for converting text to vectors
- **LLM Generation**: Claude API for generating human-readable answers

The app reads data from `src/main/resources/data.txt`, embeds and indexes it, then answers questions by retrieving relevant context and passing it to Claude.

### Why RAG?

Instead of relying solely on the LLM's training data, RAG grounds responses in your actual documents. This ensures:
- ✅ Answers are based on your specific data
- ✅ No hallucinations or made-up information
- ✅ Complete control over the knowledge base
- ✅ Cost-efficient (embeddings run locally, only LLM generation is paid)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     RAG Application                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. INGESTION PHASE (One-time setup)                       │
│  ────────────────────────────────────────                  │
│  data.txt → Parse → Chunk → Embed → Store in ChromaDB      │
│             (ingest.py)                                     │
│                                                             │
│  2. QUERY PHASE (Continuous)                               │
│  ────────────────────────────────────────                  │
│  Question → Embed → Search ChromaDB → Retrieve Top-3       │
│                      ↓                                      │
│             Prompt Claude with Context → Answer             │
│             (query.py)                                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Component Breakdown

| Component | Purpose | Technology |
|-----------|---------|-----------|
| **ingest.py** | Parse data.txt, create embeddings, store in vector DB | ChromaDB + sentence-transformers |
| **query.py** | Accept questions, retrieve context, generate answers | ChromaDB + Anthropic API |
| **chroma_db/** | Local persistent vector database | ChromaDB |
| **requirements.txt** | Python dependencies | pip |

---

## Prerequisites

### System Requirements
- **Python**: 3.9 or higher (3.12 recommended; avoid 3.13)
- **Disk Space**: ~3 GB for PyTorch and model cache (one-time download)
- **Internet**: Required for Anthropic API calls (embeddings run locally)

### Accounts & Keys
- **Anthropic API Key**: Get one at [https://platform.claude.com/settings/keys](https://platform.claude.com/settings/keys)

---

## Installation

### Step 1: Navigate to the RAG Directory

```bash
cd path/to/demo/rag
```

### Step 2: Create a Virtual Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate it
source .venv/bin/activate       # macOS/Linux
# or
.venv\Scripts\activate          # Windows
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `chromadb>=0.4.22` - Vector database
- `sentence-transformers>=2.7.0` - Local embedding model (includes PyTorch)
- `anthropic>=0.28.0` - Claude API client

**Note:** First installation downloads ~2-3 GB (PyTorch + sentence-transformers model). Subsequent runs use cached files.

---

## Configuration

### Set Your API Key

Before running the application, set your Anthropic API key as an environment variable:

```bash
# macOS/Linux
export ANTHROPIC_API_KEY="sk-ant-..."

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="sk-ant-..."

# Windows (Command Prompt)
set ANTHROPIC_API_KEY=sk-ant-...
```

**To get your API key:**
1. Go to [https://platform.claude.com/settings/keys](https://platform.claude.com/settings/keys)
2. Click **Create Key** or copy an existing key
3. The key starts with `sk-ant-`
4. Use the value from step 3 above

### Verify Configuration

```bash
echo $ANTHROPIC_API_KEY    # macOS/Linux
echo %ANTHROPIC_API_KEY%   # Windows Command Prompt
```

Should display your API key (starting with `sk-ant-`).

---

## Usage

### Phase 1: Ingest Data (One-time Setup)

Before querying, you must ingest the knowledge base:

```bash
python ingest.py
```

**Expected Output:**
```
Loading embedding model: all-MiniLM-L6-v2
Parsing documents from: .../src/main/resources/data.txt
Parsed 10 documents
Embedding and storing in ChromaDB...
Done. Collection 'distributed_systems' now has 10 documents.
ChromaDB persisted at: .../rag/chroma_db
```

This process:
1. Reads all documents from `data.txt`
2. Converts them to vector embeddings using sentence-transformers
3. Stores embeddings in ChromaDB for fast semantic search
4. Creates a `chroma_db/` folder with the vector database

**Note:** This is idempotent — running it again detects existing data and exits safely.

### Phase 2: Query the Knowledge Base

#### Interactive Mode (Recommended)

```bash
python query.py
```

The terminal opens an interactive prompt:

```
RAG Query CLI — type your question and press Enter. Type 'quit' to exit.

> What is the CAP theorem?

The CAP theorem states that a distributed system can only guarantee
two of the following three properties simultaneously: Consistency,
Availability, and Partition Tolerance. Most real-world systems choose
availability and partition tolerance.

> How does Redis work?

Redis is an in-memory data structure store that holds all data in RAM
for extremely fast access, making it ideal for caching and real-time
operations...

> quit
```

Type any question and press Enter. Type `quit`, `exit`, or `q` to exit.

#### Single Question Mode

```bash
python query.py "What is the CAP theorem?"
```

Returns the answer and exits immediately. Useful for automation or scripts.

---

## Commands

### ingest.py

**Standard ingestion:**
```bash
python ingest.py
```
Parses `data.txt`, creates embeddings, stores in ChromaDB.

**Force re-ingestion:**
```bash
python ingest.py --force
```
Deletes existing ChromaDB collection and re-ingests all data. Use this if you modify `data.txt`.

### query.py

**Interactive mode:**
```bash
python query.py
```
Keeps terminal open for continuous questions until you type `quit`.

**Single question:**
```bash
python query.py "Your question here"
```
Answers one question and exits.

---

## How It Works

### Data Flow

```
1. User Types Question
   ↓
2. Question Embedded (all-MiniLM-L6-v2)
   ↓
3. ChromaDB Semantic Search (cosine similarity)
   ↓
4. Top-3 Matching Chunks Retrieved
   ↓
5. Chunks + Question Sent to Claude
   ↓
6. Claude Generates Answer Based on Context
   ↓
7. Answer Displayed to User
```

### Embedding & Retrieval

- **Embedding Model**: `all-MiniLM-L6-v2` (384-dimensional vectors)
- **Similarity Metric**: Cosine similarity
- **Retrieval Count**: Top-3 most similar documents
- **Distance Metric**: ChromaDB returns cosine distances (0 = identical, 2 = opposite)

### LLM Generation

The Claude prompt is structured as:

```
System Prompt:
"You are a helpful assistant that answers questions about 
distributed systems and software architecture. Answer ONLY 
based on the provided context..."

User Message:
"Context from knowledge base:
[Document 1]
...

[Document 2]
...

[Document 3]
...

Question: <user question>

Answer:"
```

This ensures Claude only uses provided context and doesn't hallucinate.

---

## Customization

### Change the Claude Model

Edit `query.py` and find this line:

```python
model="claude-haiku-4-5-20251001"
```

Replace with:
```python
model="claude-sonnet-4-6"        # More capable
model="claude-opus-4-6"          # Most capable, slower
model="claude-haiku-4-5-20251001" # Fastest, cheapest (default)
```

**Model Comparison:**

| Model | Speed | Cost | Quality |
|-------|-------|------|---------|
| haiku | ⚡⚡⚡ | $ | Good |
| sonnet | ⚡⚡ | $$ | Better |
| opus | ⚡ | $$$ | Best |

### Retrieve More or Fewer Chunks

Edit `query.py` and change:

```python
N_RESULTS = 3   # Number of chunks to retrieve
```

- Lower (1-2): More focused, less context
- Higher (5-10): Broader context, may include less relevant info

### Add More Documents to Knowledge Base

1. Edit `src/main/resources/data.txt`
2. Add new documents in this format:

```
[DOC 11]
Title: Your Topic Name
Content:
Your detailed content here...

---
```

3. Re-ingest:
```bash
python ingest.py --force
```

### Reset the Database

Delete the ChromaDB folder to start fresh:

```bash
rm -rf chroma_db/
python ingest.py  # Re-ingest from data.txt
```

---

## Troubleshooting

### Error: "Collection not found"

**Cause**: You haven't run ingestion yet.

**Solution**:
```bash
python ingest.py
```

### Error: "ANTHROPIC_API_KEY environment variable is not set"

**Cause**: API key not configured.

**Solution**:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
python query.py
```

Verify with:
```bash
echo $ANTHROPIC_API_KEY
```

### Error: "No module named chromadb"

**Cause**: Virtual environment not activated or dependencies not installed.

**Solution**:
```bash
source .venv/bin/activate       # Activate venv
pip install -r requirements.txt # Install dependencies
```

### Slow First Run

**Cause**: Downloading sentence-transformer model (~90 MB).

**Solution**: Wait. Models are cached in `~/.cache/huggingface/` and won't be re-downloaded.

### Out of Disk Space

**Cause**: PyTorch/model cache is large (~2-3 GB).

**Solution**: 
- Clear cache: `rm -rf ~/.cache/huggingface/`
- Or free up disk space before installation

### Questions Return "No relevant information"

**Cause**: Question is outside the knowledge base scope.

**Solution**:
1. Add relevant documents to `data.txt`
2. Re-ingest with `python ingest.py --force`
3. Try rephrasing the question

---

## Project Structure

```
demo/
├── src/
│   └── main/
│       └── resources/
│           └── data.txt              ← Your knowledge base (10 docs)
├── rag/
│   ├── Readme.md                     ← This file
│   ├── requirements.txt              ← Python dependencies
│   ├── ingest.py                     ← Ingestion script
│   ├── query.py                      ← Query script
│   ├── .venv/                        ← Virtual environment (gitignored)
│   ├── chroma_db/                    ← Vector database (gitignored)
│   └── __pycache__/                  ← Python cache (gitignored)
└── RAG_GUIDE.md                      ← Quick start guide
```

### Key Files

| File | Purpose |
|------|---------|
| `ingest.py` | Parses data.txt and builds the vector database |
| `query.py` | Main query interface (interactive or single-shot) |
| `requirements.txt` | Lists all Python dependencies |
| `chroma_db/` | Persistent vector database storage |

---

## Git Integration

Add to `.gitignore`:

```
rag/.venv/
rag/chroma_db/
rag/__pycache__/
*.pyc
.DS_Store
```

This prevents committing:
- Virtual environment (large)
- Vector database (auto-generated from data.txt)
- Python cache files

---

## Performance Notes

- **Embedding**: Local, ~100ms per question
- **ChromaDB Search**: ~10-50ms for 10 documents
- **Claude API Call**: ~1-3 seconds depending on model
- **Total latency**: ~2-5 seconds per question

---

## Next Steps

1. ✅ Install dependencies: `pip install -r requirements.txt`
2. ✅ Set API key: `export ANTHROPIC_API_KEY="sk-ant-..."`
3. ✅ Ingest data: `python ingest.py`
4. ✅ Start querying: `python query.py`

---

## Support

For issues:
- Check the [Troubleshooting](#troubleshooting) section
- Verify API key is set: `echo $ANTHROPIC_API_KEY`
- Ensure ingest completed: `ls chroma_db/`
- Check data.txt exists: `cat ../src/main/resources/data.txt`
