from __future__ import annotations

import json
import os

import streamlit as st
from dotenv import load_dotenv

from config import CHUNKS_JSON, DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, DEFAULT_TOP_K, UPLOAD_DIR, VECTOR_DIR
from ingest import index_pdfs
from rag_chain import answer_question


load_dotenv()

st.set_page_config(page_title="Academic Paper RAG Assistant", layout="wide")

st.markdown(
    """
    <style>
    .block-container {
        max-width: 1180px;
        padding-top: 2.5rem;
    }
    .app-kicker {
        color: #64748b;
        font-size: 0.92rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }
    .app-title {
        color: #0f172a;
        font-size: 2.8rem;
        font-weight: 800;
        letter-spacing: 0;
        line-height: 1.05;
        margin-bottom: 0.45rem;
    }
    .app-subtitle {
        color: #475569;
        font-size: 1.04rem;
        line-height: 1.7;
        margin-bottom: 1.3rem;
        max-width: 780px;
    }
    div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 0.75rem 0.9rem;
    }
    div[data-testid="stTextInput"] input {
        border-radius: 8px;
    }
    div[data-testid="stExpander"] {
        border-radius: 8px;
        border-color: #e2e8f0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="app-kicker">RAG PDF Reading System</div>', unsafe_allow_html=True)
st.markdown('<div class="app-title">Academic Paper RAG Assistant</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="app-subtitle">上传论文或专利 PDF，系统会先抽取文本并建立本地向量索引，再把检索到的原文证据交给 DeepSeek 生成带页码依据的回答。</div>',
    unsafe_allow_html=True,
)

if "last_report" not in st.session_state:
    st.session_state.last_report = None
if "history" not in st.session_state:
    st.session_state.history = []


def load_chunks() -> list[dict]:
    if not CHUNKS_JSON.exists():
        return []
    try:
        return json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    except Exception:
        return []


def existing_chunk_count() -> int:
    return len(load_chunks())


def indexed_documents() -> list[str]:
    docs = {str(chunk.get("file_name", "")) for chunk in load_chunks() if chunk.get("file_name")}
    return sorted(docs)


def api_status() -> str:
    if os.getenv("DEEPSEEK_API_KEY"):
        return f"DeepSeek: {os.getenv('DEEPSEEK_MODEL', 'deepseek-v4-flash')}"
    if os.getenv("OPENAI_API_KEY"):
        return f"OpenAI: {os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')}"
    return "未配置 API，使用检索式摘要"


with st.sidebar:
    st.header("文档索引")
    uploaded_files = st.file_uploader("上传 PDF 文件", type=["pdf"], accept_multiple_files=True)
    chunk_size = st.slider("Chunk 大小", min_value=400, max_value=1600, value=DEFAULT_CHUNK_SIZE, step=100)
    overlap = st.slider("重叠长度", min_value=40, max_value=300, value=DEFAULT_CHUNK_OVERLAP, step=20)

    if st.button("构建 / 重建索引", type="primary", use_container_width=True):
        if not uploaded_files:
            st.warning("请至少上传一个 PDF。")
        else:
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            pdf_paths = []
            for uploaded in uploaded_files:
                path = UPLOAD_DIR / uploaded.name
                path.write_bytes(uploaded.getbuffer())
                pdf_paths.append(path)

            with st.spinner("正在读取 PDF、切分文本并构建 Chroma 向量索引..."):
                try:
                    report = index_pdfs(
                        pdf_paths,
                        persist_dir=VECTOR_DIR,
                        chunks_json=CHUNKS_JSON,
                        chunk_size=chunk_size,
                        overlap=overlap,
                    )
                except Exception as exc:
                    st.error(f"索引构建失败：{exc}")
                else:
                    st.session_state.last_report = report
                    st.success(
                        f"已从 {report.document_count} 个文档、{report.page_count} 页中构建 "
                        f"{report.chunk_count} 个 chunks。"
                    )

    st.divider()
    report = st.session_state.last_report
    if report:
        st.metric("文档数", report.document_count)
        st.metric("页数", report.page_count)
        st.metric("Chunks", report.chunk_count)
    elif existing_chunk_count():
        st.metric("已有 chunks", existing_chunk_count())
        st.caption("检测到已有索引文件。你可以直接提问，也可以重建索引。")

    st.divider()
    st.caption(api_status())

docs = indexed_documents()
col_a, col_b, col_c = st.columns([1.5, 1, 1])
with col_a:
    source_choice = st.selectbox("检索范围", ["全部文档", *docs], index=0)
with col_b:
    answer_mode = st.selectbox("回答深度", ["专业详解", "标准回答", "简洁摘要"], index=0)
with col_c:
    top_k = st.slider("引用数量", min_value=1, max_value=10, value=DEFAULT_TOP_K)

question = st.text_input(
    "问题",
    placeholder="例如：这篇论文的核心方法是什么？实验结果如何？",
)

if st.button("生成回答", type="primary"):
    if not question.strip():
        st.warning("请先输入问题。")
    elif not VECTOR_DIR.exists():
        st.warning("请先上传 PDF 并构建索引。")
    else:
        source_filter = None if source_choice == "全部文档" else source_choice
        with st.spinner("正在检索相关片段并生成回答..."):
            try:
                answer, chunks = answer_question(
                    question,
                    persist_dir=VECTOR_DIR,
                    top_k=top_k,
                    source_filter=source_filter,
                    mode=answer_mode,
                )
            except Exception as exc:
                st.error(f"问答失败：{exc}")
                st.stop()

        st.session_state.history.append({"question": question, "answer": answer, "chunks": chunks})

        st.subheader("回答")
        st.markdown(answer)

        st.subheader("来源")
        if not chunks:
            st.info("没有检索到相关片段。请确认已经构建索引，或尝试换一种问法。")
        for index, chunk in enumerate(chunks, start=1):
            with st.expander(
                f"{index}. {chunk.file_name} | page {chunk.page_number} | score {chunk.score:.3f}",
                expanded=index == 1,
            ):
                st.write(chunk.text)

if st.session_state.history:
    st.subheader("历史记录")
    for item in reversed(st.session_state.history[-5:]):
        with st.expander(item["question"]):
            st.markdown(item["answer"])
