from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from config import COLLECTION_NAME, DEFAULT_TOP_K, VECTOR_DIR
from ingest import open_collection


load_dotenv()

DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")


@dataclass
class RetrievedChunk:
    text: str
    file_name: str
    page_number: int
    score: float
    chunk_index: int = 0
    source_hash: str = ""


def retrieve(
    question: str,
    persist_dir: Path = VECTOR_DIR,
    collection_name: str = COLLECTION_NAME,
    top_k: int = DEFAULT_TOP_K,
    source_filter: str | None = None,
) -> list[RetrievedChunk]:
    if not question.strip():
        return []

    collection = open_collection(Path(persist_dir), collection_name=collection_name)
    if collection.count() == 0:
        return []

    query_kwargs = {"query_texts": [question], "n_results": top_k}
    if source_filter:
        query_kwargs["where"] = {"file_name": source_filter}
    result = collection.query(**query_kwargs)

    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    chunks: list[RetrievedChunk] = []
    for text, metadata, distance in zip(documents, metadatas, distances):
        score = max(0.0, min(1.0, 1.0 - float(distance)))
        chunks.append(
            RetrievedChunk(
                text=text,
                file_name=str(metadata.get("file_name", "")),
                page_number=int(metadata.get("page_number", 0)),
                score=score,
                chunk_index=int(metadata.get("chunk_index", 0)),
                source_hash=str(metadata.get("source_hash", "")),
            )
        )
    return chunks


def _answer_style(mode: str) -> str:
    if mode == "简洁摘要":
        return """请用 1 段回答核心结论，再用 2-3 条依据列出页码。不要展开无关细节。"""
    if mode == "标准回答":
        return """请用 3-5 个要点回答，覆盖核心方法、主要结果和意义。每个关键结论都要有页码依据。"""
    return """请尽量详细、成体系地解释。建议按以下结构输出：
1. 研究背景/问题：说明论文要解决什么问题，以及为什么重要。
2. 核心方法：拆解关键模块、技术路线和改进动机。
3. 实验设计与结果：列出关键指标、对比对象和提升幅度。
4. 结论与意义：说明方法价值、适用场景和局限。

如果用户的问题更具体，可以调整小标题，但回答应覆盖关键细节、指标和页码依据。"""


def build_prompt(question: str, chunks: list[RetrievedChunk], mode: str = "专业详解") -> str:
    context_blocks = []
    for index, chunk in enumerate(chunks, start=1):
        context_blocks.append(
            f"[{index}] file={chunk.file_name}, page={chunk.page_number}, score={chunk.score:.3f}\n{chunk.text}"
        )

    context = "\n\n".join(context_blocks)
    return f"""你是一个严谨的论文和专利 RAG 阅读助手。

回答必须只基于下面检索到的原文片段。不要编造原文中没有的信息。
如果资料不足，请明确说：不确定，原文中没有明确说明。
请使用中文，语言要专业、清晰，适合放在作品集项目演示中。

回答深度：
{_answer_style(mode)}

输出格式：
回答：
...

依据：
- [文件名 page X] 简短依据或原文摘要

问题：
{question}

检索到的资料：
{context}
"""


def answer_with_llm(question: str, chunks: list[RetrievedChunk], mode: str = "专业详解") -> str | None:
    if not chunks:
        return None

    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    if deepseek_key:
        client = OpenAI(api_key=deepseek_key, base_url=DEEPSEEK_BASE_URL)
        model = DEEPSEEK_MODEL
    elif openai_key:
        client = OpenAI(api_key=openai_key)
        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    else:
        return None

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "你必须基于给定资料回答，并给出文件名和页码依据；不要编造。",
            },
            {"role": "user", "content": build_prompt(question, chunks, mode=mode)},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content or ""


def answer_extractively(question: str, chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "回答：\n不确定，当前向量库没有检索到相关原文片段。\n\n依据：\n无"

    best = chunks[0]
    snippet = best.text[:700].strip()
    citations = "\n".join(
        f"[{chunk.file_name} page {chunk.page_number}] {chunk.text[:260].strip()}..."
        for chunk in chunks
    )
    return (
        "回答：\n"
        "当前未配置 DEEPSEEK_API_KEY 或 OPENAI_API_KEY，因此使用检索式摘要模式。最相关片段如下：\n"
        f"{snippet}\n\n"
        "依据：\n"
        f"{citations}"
    )


def answer_question(
    question: str,
    persist_dir: Path = VECTOR_DIR,
    top_k: int = DEFAULT_TOP_K,
    source_filter: str | None = None,
    mode: str = "专业详解",
) -> tuple[str, list[RetrievedChunk]]:
    chunks = retrieve(question, persist_dir=persist_dir, top_k=top_k, source_filter=source_filter)
    answer = answer_with_llm(question, chunks, mode=mode) or answer_extractively(question, chunks)
    return answer, chunks
