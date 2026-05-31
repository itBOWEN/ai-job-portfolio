# AI Job Portfolio

个人 AI 工程作品集仓库，围绕 LLM 应用、RAG 文档问答和工程化实践进行整理。

## Projects

- [`project1_rag_assistant`](project1_rag_assistant/): Academic Paper RAG Assistant，面向论文 / 专利 PDF 的 DeepSeek + Chroma 文档问答系统。
- [`notes`](notes/): 学习记录、面试准备和项目复盘。

## Current Project: Academic Paper RAG Assistant

这个项目实现了一条完整的本地 RAG 流程：

```text
PDF 上传 -> 文本抽取 -> chunk 切分 -> 本地向量化 -> Chroma 检索 -> DeepSeek 生成回答 -> 页码来源展示
```

核心能力：

- 支持多 PDF 上传和重建索引。
- 支持指定检索范围，减少多文档混检。
- 支持专业详解、标准回答、简洁摘要三种回答模式。
- 回答包含文件名、页码、相似度和原文片段。
- `.env` 管理 DeepSeek API key，敏感信息不会进入 Git。

进入项目目录查看详细说明：

```powershell
cd project1_rag_assistant
```

## Validation

```powershell
cd project1_rag_assistant
python -m unittest discover tests
python -m py_compile app.py ingest.py rag_chain.py text_utils.py query.py config.py
```
