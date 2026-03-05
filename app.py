import os
import subprocess
import sys
from dotenv import load_dotenv
from src.vectorstore import FaissVectorStore

load_dotenv()

DATA_DIR        = os.getenv("DATA_DIR", "data")
PERSIST_DIR     = os.getenv("FAISS_PERSIST_DIR", "faiss_store")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-mpnet-base-v2")
STREAMLIT_PORT  = int(os.getenv("STREAMLIT_PORT", 8501))

if __name__ == "__main__":
    print("[INFO] Checking vector index...")
    store   = FaissVectorStore(persist_dir=PERSIST_DIR, embedding_model=EMBEDDING_MODEL)
    rebuilt = store.build_or_update(data_dir=DATA_DIR)

    if rebuilt:
        print("[INFO] Index rebuilt with latest documents.")
    else:
        print("[INFO] Index is up to date.")

    streamlit_cmd = [
        sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
        "--server.port", str(STREAMLIT_PORT),
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false",
        "--server.runOnSave", "false",
    ]
    print(f"[INFO] Starting Streamlit UI -> http://localhost:{STREAMLIT_PORT}")
    subprocess.run(streamlit_cmd)