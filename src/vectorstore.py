import os
import hashlib
import json
import faiss
import numpy as np
import pickle
from pathlib import Path
from typing import List, Any, Dict

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".csv", ".md", ".xlsx", ".docx", ".json"}


class FaissVectorStore:
    """
    FAISS-backed vector store with incremental rebuild support.

    Key changes vs original:
      - Embeddings are already L2-normalised by EmbeddingPipeline, so
        _normalize() is a no-op guard rather than doing double-work.
      - build_or_update() is the single entry point; call it on startup.
      - get_kb_stats() is fast (reads cached JSON, no FS scan at query time).
    """

    def __init__(
        self,
        persist_dir: str = "faiss_store",
        embedding_model: str = "all-mpnet-base-v2",
        chunk_size: int = 512,
        chunk_overlap: int = 80,
    ):
        self.persist_dir     = persist_dir
        self.embedding_model = embedding_model
        self.chunk_size      = chunk_size
        self.chunk_overlap   = chunk_overlap
        self.index           = None
        self.metadata: List[dict] = []

        self._faiss_path    = os.path.join(persist_dir, "faiss.index")
        self._meta_path     = os.path.join(persist_dir, "metadata.pkl")
        self._manifest_path = os.path.join(persist_dir, "file_manifest.json")
        self._kb_stats_path = os.path.join(persist_dir, "kb_stats.json")

        os.makedirs(persist_dir, exist_ok=True)

        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(embedding_model)
        print(f"[INFO] Embedding model loaded: {embedding_model}")

    # ── Public API ────────────────────────────────────────────────────────────

    def get_kb_stats(self) -> Dict:
        if os.path.exists(self._kb_stats_path):
            with open(self._kb_stats_path) as f:
                return json.load(f)
        return {}

    def build_or_update(self, data_dir: str = "data") -> bool:
        """
        Compares current file hashes vs saved manifest.
        Rebuilds only when something changed.
        Returns True if index was rebuilt, False if loaded from cache.
        """
        data_path = Path(data_dir).resolve()
        current   = self._scan_data_dir(str(data_path))
        manifest  = self._load_manifest()

        index_exists  = os.path.exists(self._faiss_path) and os.path.exists(self._meta_path)
        new_files     = {p for p in current if p not in manifest}
        changed_files = {p for p in current if p in manifest and current[p] != manifest[p]}
        removed_files = {p for p in manifest if p not in current}
        up_to_date    = index_exists and not new_files and not changed_files and not removed_files

        if up_to_date:
            print("[INFO] Index is up to date — loading from disk.")
            self.load()
            if not os.path.exists(self._kb_stats_path):
                self._rebuild_kb_stats(str(data_path))
            return False

        # Log what changed
        for label, items in [("New", new_files), ("Modified", changed_files), ("Removed", removed_files)]:
            if items:
                print(f"[INFO] {label} files: {sorted(items)}")
        if not index_exists:
            print("[INFO] No existing index — building from scratch.")

        from src.data_loader import load_all_documents
        docs = load_all_documents(str(data_path))

        if not docs:
            print("[WARN] No documents found — clearing index.")
            for p in [self._faiss_path, self._meta_path, self._manifest_path, self._kb_stats_path]:
                if os.path.exists(p):
                    os.remove(p)
            self.index    = None
            self.metadata = []
            return False

        self.index    = None
        self.metadata = []
        self._build_from_documents(docs, str(data_path))
        self._save_manifest(current)
        return True

    def query(self, query_text: str, top_k: int = 5) -> List[dict]:
        """Encode query and search the FAISS index."""
        if self.index is None:
            return []
        print(f"[INFO] Query: '{query_text[:80]}…'  top_k={top_k}")
        emb = self.model.encode([query_text], normalize_embeddings=True).astype("float32")
        return self._search(emb, top_k=top_k)

    # ── Internal build helpers ─────────────────────────────────────────────────

    def _build_from_documents(self, documents: List[Any], data_dir: str):
        from src.embedding import EmbeddingPipeline
        pipe       = EmbeddingPipeline(self.embedding_model, self.chunk_size, self.chunk_overlap)
        chunks     = pipe.chunk_documents(documents)
        embeddings = pipe.embed_chunks(chunks).astype("float32")

        metadatas = [
            {"text": c.page_content, "source": c.metadata.get("source", "")}
            for c in chunks
        ]
        self._add_to_index(embeddings, metadatas)
        self._save()

        # Write KB stats
        stats = self._compute_kb_stats(data_dir, chunks)
        with open(self._kb_stats_path, "w") as f:
            json.dump(stats, f, indent=2)
        print(f"[INFO] Index built: {stats['total_files']} files, {stats['total_chunks']} chunks.")

    def _add_to_index(self, embeddings: np.ndarray, metadatas: List[dict]):
        dim = embeddings.shape[1]
        if self.index is None:
            self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings)
        self.metadata.extend(metadatas)
        print(f"[INFO] Added {len(embeddings)} vectors to FAISS (total={self.index.ntotal}).")

    def _save(self):
        faiss.write_index(self.index, self._faiss_path)
        with open(self._meta_path, "wb") as f:
            pickle.dump(self.metadata, f)
        print(f"[INFO] Saved index to {self.persist_dir}")

    def load(self) -> bool:
        if not os.path.exists(self._faiss_path):
            print("[WARN] No FAISS index on disk.")
            return False
        self.index = faiss.read_index(self._faiss_path)
        with open(self._meta_path, "rb") as f:
            self.metadata = pickle.load(f)
        print(f"[INFO] Loaded index ({self.index.ntotal} vectors).")
        return True

    def _search(self, query_emb: np.ndarray, top_k: int) -> List[dict]:
        D, I = self.index.search(query_emb, top_k)
        results = []
        for idx, score in zip(I[0], D[0]):
            if 0 <= idx < len(self.metadata):
                results.append({
                    "index":    int(idx),
                    "distance": float(score),
                    "metadata": self.metadata[idx],
                })
        return results

    # ── Manifest & stats ───────────────────────────────────────────────────────

    def _file_hash(self, filepath: str) -> str:
        h = hashlib.md5()
        with open(filepath, "rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                h.update(block)
        return h.hexdigest()

    def _scan_data_dir(self, data_dir: str) -> dict:
        data_path = Path(data_dir).resolve()
        result = {}
        for ext in SUPPORTED_EXTENSIONS:
            for fp in data_path.glob(f"**/*{ext}"):
                rel = str(fp.relative_to(data_path))
                result[rel] = self._file_hash(str(fp))
        return result

    def _load_manifest(self) -> dict:
        if os.path.exists(self._manifest_path):
            with open(self._manifest_path) as f:
                return json.load(f)
        return {}

    def _save_manifest(self, manifest: dict):
        with open(self._manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)

    def _compute_kb_stats(self, data_dir: str, chunks: list) -> dict:
        data_path = Path(data_dir).resolve()
        file_info: Dict[str, dict] = {}

        for ext in SUPPORTED_EXTENSIONS:
            for fp in data_path.glob(f"**/*{ext}"):
                rel = str(fp.relative_to(data_path))
                file_info[rel] = {
                    "name":    rel,
                    "type":    ext.lstrip(".").upper(),
                    "size_kb": round(fp.stat().st_size / 1024, 1),
                    "chunks":  0,
                }
        for chunk in chunks:
            src = chunk.metadata.get("source", "")
            if src:
                try:
                    rel = str(Path(src).relative_to(data_path))
                except ValueError:
                    rel = Path(src).name
                if rel in file_info:
                    file_info[rel]["chunks"] += 1

        return {
            "total_files":  len(file_info),
            "total_chunks": len(chunks),
            "data_dir":     str(data_path),
            "files":        list(file_info.values()),
        }

    def _rebuild_kb_stats(self, data_dir: str):
        """Regenerate kb_stats.json from loaded metadata (post-upgrade path)."""
        data_path = Path(data_dir).resolve()
        file_info: Dict[str, dict] = {}

        for ext in SUPPORTED_EXTENSIONS:
            for fp in data_path.glob(f"**/*{ext}"):
                rel = str(fp.relative_to(data_path))
                file_info[rel] = {
                    "name":    rel,
                    "type":    ext.lstrip(".").upper(),
                    "size_kb": round(fp.stat().st_size / 1024, 1),
                    "chunks":  0,
                }
        for meta in self.metadata:
            src = meta.get("source", "") if isinstance(meta, dict) else ""
            if src:
                try:
                    rel = str(Path(src).relative_to(data_path))
                except ValueError:
                    rel = Path(src).name
                if rel in file_info:
                    file_info[rel]["chunks"] += 1

        stats = {
            "total_files":  len(file_info),
            "total_chunks": len(self.metadata),
            "data_dir":     str(data_path),
            "files":        list(file_info.values()),
        }
        with open(self._kb_stats_path, "w") as f:
            json.dump(stats, f, indent=2)
        print(f"[INFO] KB stats regenerated: {stats['total_files']} files, {stats['total_chunks']} chunks.")