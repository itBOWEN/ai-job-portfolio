from __future__ import annotations

from pathlib import Path
import textwrap
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "rag_code_guide_cn.pdf"
FONT_REGULAR = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"


class ArrowFlow(Flowable):
    def __init__(self, labels: list[str], width: float):
        super().__init__()
        self.labels = labels
        self.width = width
        self.height = 34 * mm

    def draw(self):
        box_w = self.width / len(self.labels) - 3
        y = 12 * mm
        for i, label in enumerate(self.labels):
            x = i * (box_w + 3)
            self.canv.setFillColor(colors.HexColor("#EAF2FF"))
            self.canv.setStrokeColor(colors.HexColor("#4F81BD"))
            self.canv.roundRect(x, y, box_w, 13 * mm, 3, fill=1, stroke=1)
            self.canv.setFillColor(colors.HexColor("#12365A"))
            self.canv.setFont("MSYH", 8)
            lines = label.split("\n")
            for j, line in enumerate(lines):
                self.canv.drawCentredString(x + box_w / 2, y + 8 * mm - j * 4 * mm, line)
            if i < len(self.labels) - 1:
                ax = x + box_w + 0.8
                ay = y + 6.5 * mm
                self.canv.setStrokeColor(colors.HexColor("#4F81BD"))
                self.canv.line(ax, ay, ax + 4, ay)
                self.canv.line(ax + 4, ay, ax + 1.2, ay + 2)
                self.canv.line(ax + 4, ay, ax + 1.2, ay - 2)


def register_fonts() -> None:
    pdfmetrics.registerFont(TTFont("MSYH", FONT_REGULAR))
    pdfmetrics.registerFont(TTFont("MSYHB", FONT_BOLD))


def styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName="MSYHB",
            fontSize=24,
            leading=32,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#16324F"),
            spaceAfter=8 * mm,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            fontName="MSYH",
            fontSize=11,
            leading=17,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#52616B"),
            spaceAfter=8 * mm,
        ),
        "h1": ParagraphStyle(
            "h1",
            fontName="MSYHB",
            fontSize=16,
            leading=22,
            textColor=colors.HexColor("#16324F"),
            spaceBefore=6 * mm,
            spaceAfter=3 * mm,
        ),
        "h2": ParagraphStyle(
            "h2",
            fontName="MSYHB",
            fontSize=12.5,
            leading=18,
            textColor=colors.HexColor("#275D8C"),
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
        ),
        "body": ParagraphStyle(
            "body",
            fontName="MSYH",
            fontSize=9.5,
            leading=15,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#1F2933"),
            spaceAfter=2 * mm,
        ),
        "small": ParagraphStyle(
            "small",
            fontName="MSYH",
            fontSize=8.5,
            leading=13,
            textColor=colors.HexColor("#475569"),
        ),
        "code": ParagraphStyle(
            "code",
            fontName="Courier",
            fontSize=7.2,
            leading=9.2,
            textColor=colors.HexColor("#111827"),
        ),
        "code_cn": ParagraphStyle(
            "code_cn",
            fontName="MSYH",
            fontSize=7.2,
            leading=9.6,
            textColor=colors.HexColor("#111827"),
        ),
        "callout": ParagraphStyle(
            "callout",
            fontName="MSYH",
            fontSize=9.3,
            leading=14,
            textColor=colors.HexColor("#12365A"),
            backColor=colors.HexColor("#F2F7FF"),
            borderColor=colors.HexColor("#B8D4F2"),
            borderWidth=0.7,
            borderPadding=7,
            spaceBefore=3 * mm,
            spaceAfter=4 * mm,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text.replace("\n", "<br/>"), style)


def bullets(items: list[str], s: dict[str, ParagraphStyle]) -> ListFlowable:
    return ListFlowable(
        [ListItem(p(item, s["body"]), leftIndent=8) for item in items],
        bulletType="bullet",
        leftIndent=12,
        bulletFontName="MSYH",
        bulletFontSize=8,
    )


def wrap_code(code: str, width: int = 72) -> str:
    wrapped: list[str] = []
    for line in code.splitlines():
        if len(line) <= width:
            wrapped.append(line)
            continue
        indent = " " * (len(line) - len(line.lstrip(" ")))
        wrapped.extend(
            textwrap.wrap(
                line,
                width=width,
                subsequent_indent=indent + "    ",
                break_long_words=False,
                break_on_hyphens=False,
            )
        )
    return "\n".join(wrapped)


def code_para(code: str, s: dict[str, ParagraphStyle]) -> Preformatted:
    return Preformatted(wrap_code(code), s["code"])


def code_table(title: str, code: str, explanation: str, syntax: str, s: dict[str, ParagraphStyle]) -> KeepTogether:
    data = [
        [p(f"<b>{escape(title)}</b>", s["body"]), p("<b>中文解释 / 学习点</b>", s["body"])],
        [
            code_para(code, s),
            [
                p(explanation, s["small"]),
                Spacer(1, 1.5 * mm),
                p(f"<b>Python 语法点：</b>{syntax}", s["small"]),
            ],
        ],
    ]
    table = Table(data, colWidths=[88 * mm, 86 * mm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEBFA")),
                ("BACKGROUND", (0, 1), (0, 1), colors.HexColor("#F8FAFC")),
                ("BACKGROUND", (1, 1), (1, 1), colors.HexColor("#FFFFFF")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#B6C6D8")),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#D6DEE8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return KeepTogether([p(title, s["h2"]), table, Spacer(1, 4 * mm)])


def file_summary_table(s: dict[str, ParagraphStyle]) -> Table:
    rows = [
        ["文件", "角色", "你学习时重点看什么"],
        ["app.py", "网页界面层", "按钮点击后调用谁；session_state 怎么保存历史"],
        ["ingest.py", "文档入库层", "PDF -> page text -> chunk -> Chroma 的完整链路"],
        ["rag_chain.py", "检索问答层", "retrieve、build_prompt、answer_question 的调用顺序"],
        ["config.py", "配置层", "路径和默认参数为什么要集中管理"],
        ["text_utils.py", "文本工具层", "字符串清洗、滑动窗口切分"],
        ["query.py", "命令行入口", "argparse 如何接收命令行参数"],
        ["tests/test_text_utils.py", "测试", "怎样用最小测试保护核心函数"],
    ]
    table = Table(
        [[p(str(cell), s["small"]) for cell in row] for row in rows],
        colWidths=[36 * mm, 42 * mm, 96 * mm],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16324F")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "MSYHB"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FBFCFE")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def build_story() -> list:
    s = styles()
    story: list = []
    story.append(p("Academic Paper RAG Assistant", s["title"]))
    story.append(p("代码逐段讲解与 Python 学习讲义", s["subtitle"]))
    story.append(
        p(
            "这份 PDF 不是为了让你背代码，而是帮你看懂：一个问题从网页输入后，如何经过检索、prompt 构造，最后变成带引用的回答。",
            s["callout"],
        )
    )
    story.append(p("1. RAG 先看成一条流水线", s["h1"]))
    story.append(ArrowFlow(["PDF\n上传", "解析\n文本", "切成\nchunks", "Embedding\n向量化", "Chroma\n存储", "问题\n检索", "Prompt\n生成", "答案\n引用"], 174 * mm))
    story.append(
        p(
            "RAG 的核心思想：不要让大模型凭记忆乱答，而是先从你的文档中找证据，再让模型基于证据回答。这个项目里，Chroma 负责找证据，OpenAI 模型负责组织语言；没有 API key 时，系统会直接显示最相关片段。",
            s["body"],
        )
    )
    story.append(p("2. 文件分工", s["h1"]))
    story.append(file_summary_table(s))
    story.append(PageBreak())

    story.append(p("3. 配置层：config.py", s["h1"]))
    story.append(
        code_table(
            "统一路径和参数",
            """ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploaded"
CHUNKS_JSON = DATA_DIR / "chunks.json"
VECTOR_DIR = ROOT_DIR / "vector_db"

COLLECTION_NAME = "academic_papers"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_CHUNK_SIZE = 900
DEFAULT_CHUNK_OVERLAP = 160
DEFAULT_TOP_K = 4""",
            "这个文件像项目的“地图”。其他文件不需要自己拼路径，直接 import 这里的变量即可。以后想换 embedding 模型、改默认 top-k 或换数据库目录，都优先改这里。",
            "`Path(__file__).resolve().parent` 表示当前 Python 文件所在目录；`/` 是 pathlib 提供的路径拼接写法，比字符串拼接更稳。",
            s,
        )
    )

    story.append(p("4. 文本工具层：text_utils.py", s["h1"]))
    story.append(
        code_table(
            "清洗 PDF 文本",
            """def clean_text(text: str) -> str:
    return " ".join(text.replace("\\x00", " ").split())""",
            "PDF 抽出来的文本常常有换行、制表符、空字符。这里先把空字符替换为空格，再用 split 打散，最后用单个空格 join 回来，让文本更适合切分和检索。",
            "`def` 定义函数；`text: str` 是类型提示；链式调用是 Python 常见写法，表示上一步结果继续调用下一个方法。",
            s,
        )
    )
    story.append(
        code_table(
            "滑动窗口切 chunk",
            """def split_text(text: str, chunk_size: int = 900, overlap: int = 160) -> list[str]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - overlap
    return chunks""",
            "这段是 RAG 很核心的逻辑。长文档不能整篇塞给模型，所以切成片段。overlap 让相邻片段有重叠，避免一句重要信息刚好被切断。",
            "`while` 循环反复推进 start；`text[start:end]` 是切片；`append` 往列表加元素；`raise ValueError` 用于主动报错。",
            s,
        )
    )
    story.append(PageBreak())

    story.append(p("5. 文档入库层：ingest.py", s["h1"]))
    story.append(
        code_table(
            "用 dataclass 表示一个 chunk",
            """@dataclass
class Chunk:
    id: str
    text: str
    file_name: str
    page_number: int
    chunk_index: int
    source_hash: str""",
            "每个 chunk 不只是文本，还要带来源信息。这样回答时才能显示文件名、页码和原文片段。RAG 项目能不能“可追溯”，关键就在这些 metadata。",
            "`class` 定义一种数据结构；`@dataclass` 自动生成初始化方法；这些字段会变成 Chunk 对象的属性。",
            s,
        )
    )
    story.append(
        code_table(
            "读取 PDF 每页文本",
            """def extract_pdf_pages(pdf_path: Path) -> list[tuple[int, str]]:
    reader = PdfReader(str(pdf_path))
    pages: list[tuple[int, str]] = []
    for index, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            pages.append((index, text))
    return pages""",
            "这里把 PDF 拆成“页码 + 文本”。页码从 1 开始，后面引用时直接显示给用户。`page.extract_text()` 可能返回 None，所以用 `or \"\"` 兜底。",
            "`enumerate(..., start=1)` 同时拿序号和元素；`tuple[int, str]` 表示返回值里每项是页码和文本。",
            s,
        )
    )
    story.append(
        code_table(
            "构造所有 chunks",
            """def build_chunks(pdf_paths: Iterable[Path], chunk_size: int = 900, overlap: int = 160) -> list[Chunk]:
    all_chunks: list[Chunk] = []
    for pdf_path in pdf_paths:
        doc_id = file_hash(pdf_path)
        chunk_counter = 0
        for page_number, page_text in extract_pdf_pages(pdf_path):
            for text in split_text(page_text, chunk_size=chunk_size, overlap=overlap):
                chunk_id = f"{doc_id}-p{page_number}-c{chunk_counter}"
                all_chunks.append(Chunk(...))
                chunk_counter += 1
    return all_chunks""",
            "这是入库前最关键的组装过程：多篇 PDF -> 每篇多页 -> 每页多个 chunk。每个 chunk 都有唯一 id，例如 文件hash-p3-c10。",
            "这是三层 for 循环；`f\"...\"` 是 f-string，用变量拼接字符串；`+= 1` 表示计数器加一。",
            s,
        )
    )
    story.append(
        code_table(
            "写入 Chroma 向量库",
            """collection.add(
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
)""",
            "Chroma 会把 documents 通过 embedding function 转成向量并存起来。metadatas 不参与语义计算，但会在检索结果里带回来，用于显示引用来源。",
            "`[chunk.id for chunk in batch]` 是列表推导式；字典 `{...}` 用来保存 key-value 元数据。",
            s,
        )
    )
    story.append(PageBreak())

    story.append(p("6. 检索问答层：rag_chain.py", s["h1"]))
    story.append(
        code_table(
            "检索相关 chunks",
            """def retrieve(question: str, persist_dir: Path = VECTOR_DIR, top_k: int = DEFAULT_TOP_K) -> list[RetrievedChunk]:
    if not question.strip():
        return []

    collection = open_collection(Path(persist_dir))
    if collection.count() == 0:
        return []

    result = collection.query(query_texts=[question], n_results=top_k)""",
            "用户问题进入系统后，第一步不是问大模型，而是问向量库：和这个问题最相似的片段有哪些？这就是 retrieval。",
            "`strip()` 去掉首尾空格；提前 return 是防御式编程；函数默认参数来自 config.py。",
            s,
        )
    )
    story.append(
        code_table(
            "把 Chroma 结果变成 Python 对象",
            """for text, metadata, distance in zip(documents, metadatas, distances):
    score = max(0.0, min(1.0, 1.0 - float(distance)))
    chunks.append(
        RetrievedChunk(
            text=text,
            file_name=str(metadata.get("file_name", "")),
            page_number=int(metadata.get("page_number", 0)),
            score=score,
        )
    )""",
            "Chroma 返回的是 documents、metadata、distance。这里把它们合并成 RetrievedChunk，后面生成回答和展示引用时更容易用。",
            "`zip` 把多个列表按位置配对；`metadata.get(key, default)` 安全取值；`float/int/str` 做类型转换。",
            s,
        )
    )
    story.append(
        code_table(
            "构造 prompt",
            """return f'''You are an academic paper and patent reading assistant.

Answer the question only from the retrieved context.
If the context does not contain enough information, say:
不确定，原文中没有明确说明。

Question:
{question}

Retrieved context:
{context}
'''""",
            "prompt 是给大模型看的任务说明。RAG 的关键约束是：只能根据检索到的 context 回答；没有依据就说不确定。这能降低胡编乱造。",
            "三引号字符串适合写多行文本；`{question}` 和 `{context}` 会被 f-string 替换成真实变量。",
            s,
        )
    )
    story.append(
        code_table(
            "总入口：answer_question",
            """def answer_question(question: str, persist_dir: Path = VECTOR_DIR, top_k: int = DEFAULT_TOP_K):
    chunks = retrieve(question, persist_dir=persist_dir, top_k=top_k)
    answer = answer_with_llm(question, chunks) or answer_extractively(question, chunks)
    return answer, chunks""",
            "这是问答链路的总入口：先检索，再生成。如果没有 API key，`answer_with_llm` 返回 None，Python 的 `or` 会继续执行检索式摘要兜底。",
            "`or` 不只是布尔运算，也常用于“前一个没有结果就用后一个”；函数返回两个值，本质上返回的是 tuple。",
            s,
        )
    )
    story.append(PageBreak())

    story.append(p("7. 界面层：app.py", s["h1"]))
    story.append(
        code_table(
            "Streamlit 页面状态",
            """if "last_report" not in st.session_state:
    st.session_state.last_report = None
if "history" not in st.session_state:
    st.session_state.history = []""",
            "Streamlit 每次点击按钮都会重新运行脚本。session_state 用来保存“上一次建库报告”和“问答历史”，否则页面一刷新就丢。",
            "`in` 用于判断 key 是否存在；`st.session_state.xxx` 像字典一样保存页面状态。",
            s,
        )
    )
    story.append(
        code_table(
            "上传 PDF 后建索引",
            """if st.button("Build / Rebuild Index", type="primary"):
    if not uploaded_files:
        st.warning("Please upload at least one PDF.")
    else:
        ...
        report = index_pdfs(
            pdf_paths,
            persist_dir=VECTOR_DIR,
            chunks_json=CHUNKS_JSON,
            chunk_size=chunk_size,
            overlap=overlap,
        )""",
            "按钮点击后，app.py 不自己做解析和入库，而是调用 ingest.py 里的 index_pdfs。这就是模块分工：界面负责交互，后端函数负责逻辑。",
            "`if/else` 是分支；函数调用时用命名参数，让每个参数含义更清楚。",
            s,
        )
    )
    story.append(
        code_table(
            "提问后展示答案和来源",
            """answer, chunks = answer_question(question, persist_dir=VECTOR_DIR, top_k=top_k)

st.subheader("Answer")
st.markdown(answer)

st.subheader("Sources")
for index, chunk in enumerate(chunks, start=1):
    with st.expander(...):
        st.write(chunk.text)""",
            "这段就是用户最直观看到的功能。answer 是回答；chunks 是证据。RAG 项目一定要展示 sources，否则面试时很难证明答案不是模型瞎编。",
            "`answer, chunks = ...` 是解包；`with st.expander()` 创建可折叠区域；`for` 循环逐条展示引用。",
            s,
        )
    )
    story.append(PageBreak())

    story.append(p("8. 命令行与测试", s["h1"]))
    story.append(
        code_table(
            "query.py：不用网页也能问",
            """parser = argparse.ArgumentParser(description="Ask a question against the local RAG index.")
parser.add_argument("question", help="Question to ask")
parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
args = parser.parse_args()

answer, chunks = answer_question(args.question, top_k=args.top_k)""",
            "命令行入口适合测试后端逻辑。如果网页出问题，你可以先跑 query.py，判断是 RAG 后端问题还是 Streamlit 界面问题。",
            "`argparse` 是 Python 标准库；位置参数 question 必填；`--top-k` 是可选参数。",
            s,
        )
    )
    story.append(
        code_table(
            "测试切分逻辑",
            """class TextUtilsTest(unittest.TestCase):
    def test_split_text_uses_overlap(self):
        chunks = split_text("abcdefghijklmnopqrstuvwxyz", chunk_size=10, overlap=2)
        self.assertEqual(chunks, ["abcdefghij", "ijklmnopqr", "qrstuvwxyz"])""",
            "测试的意义是：以后你改 split_text 时，能立刻知道有没有把 overlap 逻辑改坏。初学者不用一开始写很多测试，先保护最核心函数。",
            "`unittest.TestCase` 是标准库测试类；测试函数通常以 `test_` 开头；`assertEqual` 判断实际结果是否等于预期。",
            s,
        )
    )

    story.append(p("9. 你应该怎么边做项目边学 Python", s["h1"]))
    story.append(
        bullets(
            [
                "第一阶段：先只看 config.py、text_utils.py。目标是理解变量、函数、列表、字符串切片。",
                "第二阶段：看 ingest.py。目标是理解 for 循环、dataclass、文件路径、函数之间的调用。",
                "第三阶段：看 rag_chain.py。目标是理解“检索结果如何进入 prompt”。",
                "第四阶段：看 app.py。目标是理解按钮点击后如何调用后端函数。",
                "每次不要整文件硬读。先找一个入口函数，比如 answer_question，再顺着它调用了谁往下追。",
            ],
            s,
        )
    )
    story.append(
        p(
            "推荐练习：把 chunk_size 从 900 改成 500，重新建索引，观察 chunks 数量和回答变化；再把 top-k 从 4 改成 2，观察引用变少后答案是否更不完整。这样你会真正理解参数对 RAG 的影响。",
            s["callout"],
        )
    )
    return story


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("MSYH", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"第 {doc.page} 页")
    canvas.restoreState()


def main() -> None:
    register_fonts()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="RAG code guide",
        author="Codex",
    )
    doc.build(build_story(), onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(OUTPUT)


if __name__ == "__main__":
    main()
