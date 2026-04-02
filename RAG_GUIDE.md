# RAG System Guide

A command-line Retrieval-Augmented Generation (RAG) system built on top of the distributed-systems knowledge base in `src/main/resources/data.txt`.

---

## What is RAG?

RAG combines a vector search database with an LLM. Instead of the model answering from memory, it first retrieves the most relevant chunks from your own data, then generates an answer grounded in those chunks.

```
Your Question
     │
     ▼
[ Embedding Model ]  ←─ all-MiniLM-L6-v2 (local, free)
     │
     ▼
[ ChromaDB ]  ──── cosine similarity search ────► Top-3 matching chunks
                                                        │
                                                        ▼
                                               [ Claude API ]
                                                        │
                                                        ▼
                                                    Answer
```

**Why this split?**
- Embeddings run locally via `sentence-transformers` — no API key, no cost, no data leaving your machine.
- Only the final generation step hits the Claude API, keeping costs low.

---

## Architecture

```
demo/
├── src/main/resources/data.txt   ← knowledge base (10 docs about distributed systems)
├── RAG_GUIDE.md                  ← this file
└── rag/
    ├── requirements.txt          ← Python dependencies
    ├── ingest.py                 ← parse data.txt → embed → store in ChromaDB
    ├── query.py                  ← CLI: question → retrieve → Claude → answer
    └── chroma_db/                ← auto-created by ChromaDB at runtime (gitignored)
```

| File | Role |
|---|---|
| `ingest.py` | One-time setup: reads `data.txt`, embeds each document, persists to ChromaDB |
| `query.py` | Query loop: embeds your question, retrieves top-3 matching docs, asks Claude |
| `chroma_db/` | Local vector store — delete this folder to reset the database |

**Data flow at query time:**
1. Your question is embedded with the same `all-MiniLM-L6-v2` model used during ingestion
2. ChromaDB returns the 3 most semantically similar document chunks (cosine similarity)
3. Those chunks are injected into a prompt sent to Claude
4. Claude answers using only the provided context

---

## Prerequisites

- Python 3.9 or higher (3.12 recommended; avoid 3.13 as PyTorch support lags)
- An Anthropic API key — get one at [console.anthropic.com](https://console.anthropic.com)
- ~3 GB free disk space for PyTorch + sentence-transformers model cache (one-time download, cached in `~/.cache/huggingface/`)

---

## Setup

```bash
# From the project root
cd rag

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Set your API key
export ANTHROPIC_API_KEY="sk-ant-..."
```

> **Note:** The first `pip install` downloads PyTorch and the sentence-transformer model (~2-3 GB total). Subsequent runs use the cache and are fast.

---

## Step 1 — Ingest the Knowledge Base

```bash
python ingest.py
```

Expected output:
```
Loading embedding model: all-MiniLM-L6-v2
Parsing documents from: .../src/main/resources/data.txt
Parsed 10 documents
Embedding and storing in ChromaDB...
Done. Collection 'distributed_systems' now has 10 documents.
ChromaDB persisted at: .../rag/chroma_db
```

The `chroma_db/` directory is created automatically. Run ingest only once — subsequent runs detect the existing collection and exit early.

To force a full re-ingest (e.g., after editing `data.txt`):
```bash
python ingest.py --force
```

---

## Step 2 — Query

**Single question:**
```bash
python query.py "What is the CAP theorem?"
```

**Interactive REPL (recommended for exploration):**
```bash
python query.py
```
```
RAG Query CLI — type your question and press Enter. Type 'quit' to exit.

> What is the CAP theorem?

The CAP theorem states that a distributed system can only guarantee two of
the following three properties simultaneously: Consistency, Availability,
and Partition Tolerance. Most real-world distributed systems prioritize
availability and partition tolerance, accepting eventual consistency.

> How does Redis differ from a traditional database?

Redis is an in-memory data structure store, meaning all data is held in RAM
for extremely fast access. Unlike traditional databases that persist data to
disk first, Redis uses memory as its primary storage, making it ideal for
caching, session management, and real-time leaderboards.

> quit
```

---

## Customization

**Change the Claude model** — edit `query.py` line with `model=`:
```python
model="claude-haiku-4-5-20251001"   # fast, cheap (default)
model="claude-sonnet-4-6"           # more capable
model="claude-opus-4-6"             # most capable
```

**Retrieve more context chunks** — edit `N_RESULTS` in `query.py`:
```python
N_RESULTS = 3   # default; increase for broader context, decrease for precision
```

**Add more documents** — append entries to `data.txt` following the existing format:
```
[DOC 11]
Title: Your New Topic
Content:
Your content here...

---
```
Then re-ingest:
```bash
python ingest.py --force
```

**Reset ChromaDB** — simply delete the folder:
```bash
rm -rf rag/chroma_db/
```
Then run `python ingest.py` again.

---

## Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `Collection not found` | `ingest.py` not run yet | `python ingest.py` |
| `ANTHROPIC_API_KEY not set` | API key missing | `export ANTHROPIC_API_KEY="sk-ant-..."` |
| `No module named chromadb` | venv not activated | `source .venv/bin/activate` |
| Slow first run | Downloading sentence-transformer model (~90 MB) | Wait — cached after first run |
| Out of disk space | PyTorch download (~2 GB) | Free up space in `~/.cache/huggingface/` |

---

## .gitignore Additions

Add these lines to your `.gitignore`:
```
rag/.venv/
rag/chroma_db/
rag/__pycache__/
```
