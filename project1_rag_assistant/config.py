from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploaded"
CHUNKS_JSON = DATA_DIR / "chunks.json"
VECTOR_DIR = ROOT_DIR / "vector_db"
OUTPUT_DIR = ROOT_DIR / "outputs"

COLLECTION_NAME = "academic_papers"
EMBEDDING_MODEL = "local-hashing-char-ngram"

DEFAULT_CHUNK_SIZE = 900
DEFAULT_CHUNK_OVERLAP = 160
DEFAULT_TOP_K = 6
