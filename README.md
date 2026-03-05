# RAG Chatbot

A local Retrieval-Augmented Generation (RAG) chatbot that answers questions from your own documents using FAISS vector search and Groq LLM.

---

## How It Works

```
data/ (your documents)
      │
      ▼
data_loader.py   →  loads PDFs, Word, CSV, TXT, MD, Excel, JSON
      │
      ▼
embedding.py     →  splits into chunks, encodes to vectors
      │
      ▼
vectorstore.py   →  stores vectors in FAISS index (faiss_store/)
      │
      ▼  (at query time)
search.py        →  retrieves relevant chunks → injects into prompt → Groq LLM
      │
      ▼
streamlit_app.py →  chat UI in browser
```

---

## Tech Stack

| What | Why |
|------|-----|
| **FAISS** | Local vector search — no external database, fast and offline |
| **SentenceTransformers** (`all-mpnet-base-v2`) | Converts text to vectors locally — no API key, high accuracy |
| **Groq LLM** (`llama-3.3-70b-versatile`) | Fast, free-tier LLM API with strong reasoning quality |
| **LangChain Community** | Ready-made loaders for every file type (PDF, DOCX, CSV, etc.) |
| **Streamlit** | Quick browser UI with minimal code |
| **FastAPI + Uvicorn** | Lightweight REST API backend |
| **RecursiveCharacterTextSplitter** | Splits text on natural boundaries (paragraphs → sentences) to preserve meaning per chunk |
| **python-dotenv** | Keeps API keys out of code |

---

## Project Structure

```
├── src/
│   ├── data_loader.py      # File loading (PDF, DOCX, CSV, TXT, MD, XLSX, JSON)
│   ├── embedding.py        # Chunking + vector embedding
│   ├── vectorstore.py      # FAISS index build, save, load, query
│   └── search.py           # RAG pipeline + LLM query routing
├── data/                   # ← Put your documents here
├── faiss_store/            # Auto-generated index files (do not edit)
├── streamlit_app.py        # Chat UI
├── app.py                  # Startup script (runs both servers)
├── api.py                  # FastAPI backend
└── .env                    # API keys
```

---

## Setup

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Create `.env`**
```
GROQ_API_KEY=your_groq_api_key_here
```
Get a free key at https://console.groq.com

**3. Add your documents**
```bash

cp your_files/* data/
```

**Supported file types:** `.pdf` `.docx` `.txt` `.csv` `.md` `.xlsx` `.json`

---

## Running

```bash
python app.py
```

- Chat UI → http://localhost:8501

Or run Streamlit only:
```bash
streamlit run streamlit_app.py
```

---

## Key Settings

All tunable in `search.py` or the sidebar:

| Parameter | Default | What it controls |
|-----------|---------|-----------------|
| `DISTANCE_THRESHOLD` | `0.28` | Minimum similarity score to use a chunk (raise = stricter) |
| `top_k` | `5` | Chunks retrieved per query |
| `chunk_size` | `512` | Characters per chunk (lower = more precise) |
| `temperature` | `0.1` | LLM randomness (lower = more factual) |
| `max_tokens` | `800` | Max response length |

> After changing `chunk_size` or the embedding model, delete `faiss_store/` and rebuild the index.

---

## Rebuilding the Index

The index auto-rebuilds on startup when files change. To force a rebuild:
- Click **🔄 Build / Rebuild Index** in the Streamlit sidebar, or
- Delete the `faiss_store/` folder and restart

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "I don't have info on that" | Lower `DISTANCE_THRESHOLD` to `0.22`, or increase `top_k` to `8` |
| Answers cut off | Increase `max_tokens` to `1200` |
| Slow index build | Switch embedding model to `all-MiniLM-L6-v2` in the sidebar |
| GROQ_API_KEY missing | Add it to your `.env` file |
| Wrong answers after model change | Delete `faiss_store/` and rebuild |