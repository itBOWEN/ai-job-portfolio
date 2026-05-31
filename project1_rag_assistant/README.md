# Academic Paper RAG Assistant

一个面向论文 / 专利 PDF 的 RAG 文档问答系统。项目会先把 PDF 拆成可追溯的文本 chunks，使用本地向量检索找到相关证据，再调用 DeepSeek 生成带页码来源的中文回答。

## Highlights

- 多 PDF 上传、页级文本抽取和 chunk 切分。
- 本地 Chroma 向量库持久化，支持重建索引。
- 本地 HashingVectorizer 字符 n-gram embedding，无需下载 embedding 模型，适合 Windows 环境快速演示。
- DeepSeek API 生成专业回答，未配置 API 时自动回退到检索式摘要。
- 支持指定检索范围，避免多文档场景下混入无关 PDF。
- 支持三种回答深度：专业详解、标准回答、简洁摘要。
- 回答展示引用页码、文件名、相似度和原文片段。

## Architecture

```text
PDF upload
  -> pypdf page text extraction
  -> text cleaning and chunking
  -> local hashing embeddings
  -> Chroma vector database
  -> top-k retrieval
  -> DeepSeek prompt with citations
  -> answer + source snippets
```

## Project Structure

```text
project1_rag_assistant/
├── app.py                  # Streamlit UI
├── config.py               # Paths and defaults
├── ingest.py               # PDF parsing, chunking, vector indexing
├── query.py                # CLI question answering
├── rag_chain.py            # Retrieval, prompt construction, LLM call
├── text_utils.py           # Text cleaning and chunk splitting
├── requirements.txt
├── sample_questions.md
├── .env.example
└── tests/
```

Runtime artifacts are intentionally ignored by Git:

- `.env`
- `data/uploaded/`
- `data/chunks.json`
- `vector_db/`
- `outputs/`

## Setup

```powershell
conda create -n ai_job python=3.10
conda activate ai_job
cd D:\ai-job-portfolio\project1_rag_assistant
pip install -r requirements.txt
```

Create `.env` from `.env.example`:

```powershell
Copy-Item .env.example .env
```

Then fill in:

```text
DEEPSEEK_API_KEY=your_deepseek_key
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

## Run the App

```powershell
conda activate ai_job
cd D:\ai-job-portfolio\project1_rag_assistant
streamlit run app.py
```

Open the local URL shown by Streamlit, upload PDF files, build the index, then ask questions.

## CLI Usage

Index PDFs:

```powershell
python ingest.py "C:\path\to\paper.pdf" --persist-dir vector_db --chunks-json data\chunks.json
```

Ask questions:

```powershell
python query.py "这篇论文的核心方法是什么？实验结果如何？" --top-k 6 --mode 专业详解
```

Restrict retrieval to one PDF:

```powershell
python query.py "这篇文章讲了什么" --source "paper.pdf" --mode 专业详解
```

## Validation

```powershell
python -m unittest discover tests
python -m py_compile app.py ingest.py rag_chain.py text_utils.py query.py config.py
```

## Design Notes

DeepSeek is used as the answer generation model, not as a PDF reader. The RAG pipeline extracts text from PDFs first, retrieves relevant chunks locally, and sends only those text snippets to DeepSeek. This means the system does not require a multimodal model for normal text-based PDF question answering.
