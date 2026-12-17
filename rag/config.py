from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
CORPUS_FILE = DATA_DIR / "gdpr_corpus.json"
DOCS_DIR = DATA_DIR / "documents"
EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
RERANKER_MODEL = os.getenv("RAG_RERANKER_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
TOP_K_SPARSE = int(os.getenv("RAG_TOP_K_SPARSE", "8"))
TOP_K_DENSE = int(os.getenv("RAG_TOP_K_DENSE", "8"))
TOP_K_FINAL = int(os.getenv("RAG_TOP_K_FINAL", "4"))
RRF_K = int(os.getenv("RAG_RRF_K", "60"))
