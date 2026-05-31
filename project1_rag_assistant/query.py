from __future__ import annotations

import argparse
from pathlib import Path

from config import DEFAULT_TOP_K, VECTOR_DIR
from rag_chain import answer_question


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question against the local RAG index.")
    parser.add_argument("question", help="Question to ask")
    parser.add_argument("--persist-dir", default=str(VECTOR_DIR))
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    parser.add_argument("--source", default=None, help="Optional PDF file name to restrict retrieval")
    parser.add_argument("--mode", default="专业详解", choices=["专业详解", "标准回答", "简洁摘要"])
    args = parser.parse_args()

    answer, chunks = answer_question(
        args.question,
        persist_dir=Path(args.persist_dir),
        top_k=args.top_k,
        source_filter=args.source,
        mode=args.mode,
    )
    print(answer)
    print("\n--- Retrieved chunks ---")
    for index, chunk in enumerate(chunks, start=1):
        print(f"{index}. {chunk.file_name} page {chunk.page_number} score={chunk.score:.3f}")


if __name__ == "__main__":
    main()
