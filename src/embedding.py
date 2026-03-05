from typing import List, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import numpy as np


class EmbeddingPipeline:
    """
    Handles document chunking and embedding generation.

    Tuned defaults:
      - chunk_size=512   : smaller chunks → more precise retrieval hits
      - chunk_overlap=80 : ~15% overlap keeps sentence context without bloat
      - model=all-mpnet-base-v2 : ~5-10% accuracy gain over MiniLM-L6-v2
    """

    def __init__(
        self,
        model_name: str = "all-mpnet-base-v2",
        chunk_size: int = 512,
        chunk_overlap: int = 80,
    ):
        self.chunk_size    = chunk_size
        self.chunk_overlap = chunk_overlap
        self.model         = SentenceTransformer(model_name)
        print(f"[INFO] Embedding model loaded: {model_name}  "
              f"(chunk_size={chunk_size}, overlap={chunk_overlap})")

    def chunk_documents(self, documents: List[Any]) -> List[Any]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = splitter.split_documents(documents)
        print(f"[INFO] {len(documents)} document(s) → {len(chunks)} chunk(s)")
        return chunks

    def embed_chunks(self, chunks: List[Any]) -> np.ndarray:
        texts = [c.page_content for c in chunks]
        print(f"[INFO] Generating embeddings for {len(texts)} chunks…")
        embeddings = self.model.encode(
            texts,
            batch_size=64,
            show_progress_bar=True,
            normalize_embeddings=True,   # pre-normalize → skip repeat step
        )
        print(f"[INFO] Embeddings shape: {embeddings.shape}")
        return embeddings