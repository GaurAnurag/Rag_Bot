from pathlib import Path
from typing import List, Any
from langchain_community.document_loaders import PyPDFLoader, TextLoader, CSVLoader
from langchain_community.document_loaders import Docx2txtLoader
from langchain_community.document_loaders.excel import UnstructuredExcelLoader
from langchain_community.document_loaders import JSONLoader

_LOADERS = {
    ".pdf":  lambda p: PyPDFLoader(p),
    ".txt":  lambda p: TextLoader(p, autodetect_encoding=True),
    ".csv":  lambda p: CSVLoader(p),
    ".md":   lambda p: TextLoader(p, autodetect_encoding=True),
    ".xlsx": lambda p: UnstructuredExcelLoader(p),
    ".docx": lambda p: Docx2txtLoader(p),
    ".json": lambda p: JSONLoader(p, jq_schema=".", text_content=False),
}

def load_all_documents(data_dir: str) -> List[Any]:
    data_path = Path(data_dir).resolve()
    if not data_path.exists():
        print(f"[WARN] Data directory does not exist: {data_path}")
        return []

    print(f"[INFO] Scanning: {data_path}")
    documents: List[Any] = []

    for ext, loader_factory in _LOADERS.items():
        files = list(data_path.glob(f"**/*{ext}"))
        if not files:
            continue
        print(f"[INFO] Found {len(files)} {ext.upper()} file(s)")
        for fp in files:
            try:
                loader = loader_factory(str(fp))
                loaded = loader.load()
                for doc in loaded:
                    doc.metadata.setdefault("source", str(fp))
                documents.extend(loaded)
                print(f"  ✓ {fp.name}  ({len(loaded)} doc(s))")
            except Exception as e:
                print(f"  ✗ {fp.name}: {e}")

    print(f"[INFO] Total documents loaded: {len(documents)}")
    return documents