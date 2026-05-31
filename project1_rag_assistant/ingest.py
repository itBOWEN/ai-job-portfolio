from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

import chromadb
from pypdf import PdfReader
from sklearn.feature_extraction.text import HashingVectorizer

from config import COLLECTION_NAME, EMBEDDING_MODEL
from text_utils import clean_text, split_text


@dataclass
class Chunk:
    id: str
    text: str
    file_name: str
    page_number: int
    chunk_index: int
    source_hash: str


@dataclass
class IndexReport:
    document_count: int
    page_count: int
    chunk_count: int
    skipped_files: list[str] = field(default_factory=list)


def file_hash(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()[:12]


def extract_pdf_pages(pdf_path: Path) -> list[tuple[int, str]]:
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF does not exist: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Only PDF files are supported: {pdf_path}")

    reader = PdfReader(str(pdf_path))
    pages: list[tuple[int, str]] = []
    for index, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            pages.append((index, text))
    return pages


def build_chunks(pdf_paths: Iterable[Path], chunk_size: int = 900, overlap: int = 160) -> list[Chunk]:
    all_chunks: list[Chunk] = []
    for pdf_path in pdf_paths:
        doc_id = file_hash(pdf_path)
        chunk_counter = 0
        for page_number, page_text in extract_pdf_pages(pdf_path):
            for text in split_text(page_text, chunk_size=chunk_size, overlap=overlap):
                chunk_id = f"{doc_id}-p{page_number}-c{chunk_counter}"
                all_chunks.append(
                    Chunk(
                        id=chunk_id,
                        text=text,
                        file_name=pdf_path.name,
                        page_number=page_number,
                        chunk_index=chunk_counter,
                        source_hash=doc_id,
                    )
                )
                chunk_counter += 1
    return all_chunks


class LocalHashingEmbeddingFunction:
    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self.model_name = model_name
        self.vectorizer = HashingVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 5),
            n_features=1024,
            alternate_sign=False,
            norm="l2",
        )

    def name(self) -> str:
        return self.model_name

    def __call__(self, input: list[str] | str) -> list[list[float]]:
        if isinstance(input, str):
            texts = [input]
        else:
            texts = [str(item) for item in input]
        texts = [text.encode("utf-8", errors="ignore").decode("utf-8", errors="ignore") for text in texts]
        return self.vectorizer.transform(texts).toarray().tolist()

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self(input)

    def embed_query(self, input: list[str] | str) -> list[list[float]]:
        return self(input)


def get_embedding_function(model_name: str = EMBEDDING_MODEL):
    return LocalHashingEmbeddingFunction(model_name=model_name)


def reset_collection(persist_dir: Path, collection_name: str = COLLECTION_NAME) -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(persist_dir))
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass
    return client.get_or_create_collection(
        name=collection_name,
        embedding_function=get_embedding_function(),
        metadata={"hnsw:space": "cosine"},
    )


def open_collection(persist_dir: Path, collection_name: str = COLLECTION_NAME) -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(persist_dir))
    return client.get_or_create_collection(
        name=collection_name,
        embedding_function=get_embedding_function(),
        metadata={"hnsw:space": "cosine"},
    )


def add_chunks(collection: chromadb.Collection, chunks: list[Chunk], batch_size: int = 128) -> None:
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        collection.add(
            ids=[chunk.id for chunk in batch],
            documents=[chunk.text for chunk in batch],
            metadatas=[
                {
                    "file_name": chunk.file_name,
                    "page_number": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "source_hash": chunk.source_hash,
                }
                for chunk in batch
            ],
        )


def index_pdfs(
    pdf_paths: Iterable[Path],
    persist_dir: Path,
    chunks_json: Path,
    chunk_size: int = 900,
    overlap: int = 160,
) -> IndexReport:
    pdf_paths = [Path(p) for p in pdf_paths]
    valid_paths: list[Path] = []
    skipped_files: list[str] = []

    for path in pdf_paths:
        if path.exists() and path.suffix.lower() == ".pdf":
            valid_paths.append(path)
        else:
            skipped_files.append(str(path))

    chunks = build_chunks(valid_paths, chunk_size=chunk_size, overlap=overlap)

    persist_dir.mkdir(parents=True, exist_ok=True)
    chunks_json.parent.mkdir(parents=True, exist_ok=True)

    collection = reset_collection(persist_dir)
    if chunks:
        add_chunks(collection, chunks)

    chunks_json.write_text(
        json.dumps([asdict(chunk) for chunk in chunks], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    page_count = len({(chunk.file_name, chunk.page_number) for chunk in chunks})
    return IndexReport(
        document_count=len(valid_paths),
        page_count=page_count,
        chunk_count=len(chunks),
        skipped_files=skipped_files,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Index PDF files into Chroma.")
    parser.add_argument("pdfs", nargs="+", help="PDF paths to index")
    parser.add_argument("--persist-dir", default="vector_db", help="Chroma persistence directory")
    parser.add_argument("--chunks-json", default="data/chunks.json", help="Chunk metadata output path")
    parser.add_argument("--chunk-size", type=int, default=900)
    parser.add_argument("--overlap", type=int, default=160)
    args = parser.parse_args()

    report = index_pdfs(
        [Path(p) for p in args.pdfs],
        persist_dir=Path(args.persist_dir),
        chunks_json=Path(args.chunks_json),
        chunk_size=args.chunk_size,
        overlap=args.overlap,
    )
    print(
        f"Indexed {report.chunk_count} chunks from "
        f"{report.document_count} document(s), {report.page_count} page(s)."
    )
    if report.skipped_files:
        print("Skipped files:")
        for skipped in report.skipped_files:
            print(f"- {skipped}")


if __name__ == "__main__":
    main()
