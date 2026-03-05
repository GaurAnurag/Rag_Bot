import os
import logging
from typing import List
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from src.search import RAGSearch

load_dotenv()

class FaviconFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return "favicon.ico" not in record.getMessage()


logging.getLogger("uvicorn.access").addFilter(FaviconFilter())

app = FastAPI(
    title="RAG Chatbot API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rag: RAGSearch | None = None


@app.on_event("startup")
async def startup_event():
    """
    Initialize RAGSearch on application startup.
    """
    global rag

    persist_dir = os.getenv("FAISS_PERSIST_DIR", "faiss_store")
    embedding_model = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    llm_model = os.getenv("LLM_MODEL", "llama3-8b-8192")
    data_dir = os.getenv("DATA_DIR", "../public/docs")

    rag = RAGSearch(
        persist_dir=persist_dir,
        embedding_model=embedding_model,
        llm_model=llm_model,
        data_dir=data_dir,
    )

    print("[INFO] RAGSearch initialized and ready.")

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)


@app.get("/")
def root():
    return {"status": "RAG API is running"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "rag_loaded": rag is not None,
    }

class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    query: str
    top_k: int = 2
    chat_history: List[Message] = []


class ChatResponse(BaseModel):
    answer: str

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if rag is None:
        raise HTTPException(
            status_code=503,
            detail="RAG model not loaded yet.",
        )

    try:
        history = [
            {"role": m.role, "content": m.content}
            for m in request.chat_history
        ]

        answer = rag.search_and_summarize(
            query=request.query,
            top_k=request.top_k,
            chat_history=history,
        )

        return ChatResponse(answer=answer)

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )

@app.post("/build-index")
async def build_index(data_dir: str = "data"):
    """
    Build or rebuild the FAISS index from documents.
    """
    try:
        from src.data_loader import load_all_documents
        from src.vectorstore import FaissVectorStore

        docs = load_all_documents(data_dir)
        if not docs:
            raise HTTPException(
                status_code=400,
                detail=f"No documents found in '{data_dir}'.",
            )

        vs = FaissVectorStore(
            persist_dir=os.getenv("FAISS_PERSIST_DIR", "faiss_store"),
            embedding_model=os.getenv(
                "EMBEDDING_MODEL",
                "all-MiniLM-L6-v2",
            ),
        )

        vs.build_from_documents(docs)

        return {
            "status": "Index built successfully",
            "documents_indexed": len(docs),
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )