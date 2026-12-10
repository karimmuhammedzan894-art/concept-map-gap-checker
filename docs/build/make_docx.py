"""Builds docs/Assignment_11.2B.docx.
Run: python docs/build/make_docx.py   (needs python-docx; run make_erd.py first for docs/erd.png)
The data dictionary and the validation tables are generated from the same COLUMNS data,
so they cannot disagree with each other. db/schema.sql is written to match them."""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

DOCS = Path(__file__).resolve().parent.parent
TEST_COUNT = 139     # number of pytest tests, update when it changes
DIAG = DOCS / "diagrams"
LEARNER = "Karim Mukhammedjan"
README_TEXT = (DOCS.parent / "README.md").read_text(encoding="utf-8")


def readme_link(name):
    """URL from the line '- Live demo: ...' of README.md, or None while it is still TODO."""
    m = re.search(rf"^- {name}:\s*(\S+)", README_TEXT, re.M)
    return m.group(1) if m and m.group(1).startswith("http") else None


LIVE_URL, REPO_URL = readme_link("Live demo"), readme_link("Repository")
OUT = DOCS / "Karim Mukhammedjan - 11.2B.docx"

doc = Document()

# ---------------------------------------------------------------- styles
base = doc.styles["Normal"]
base.font.name = "Calibri"
base.font.size = Pt(11)
base.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
base.paragraph_format.space_after = Pt(6)
for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.color.rgb = RGBColor(0x7A, 0x2E, 0x24)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")

sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(0.9)
sec.top_margin = sec.bottom_margin = Inches(0.8)


# ---------------------------------------------------------------- helpers
def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def H(text, level):
    return doc.add_heading(text, level=level)


def P(text="", bold=False, italic=False, size=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    return p


def RP(*parts):
    """Paragraph from (text, bold) pairs."""
    p = doc.add_paragraph()
    for text, bold in parts:
        p.add_run(text).bold = bold
    return p


def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)
        p.paragraph_format.space_after = Pt(2)


SHOTS = DOCS / "screenshots"
FIG = [0]


def figure(path, caption, width_cm=16, height_cm=None):
    """Picture (about 16 cm wide) with a numbered caption. The picture stays on the same page as its caption."""
    FIG[0] += 1
    doc.paragraphs[-1].paragraph_format.keep_with_next = True      # the text before a figure stays with it
    if height_cm:
        doc.add_picture(str(path), height=Cm(height_cm))
    else:
        doc.add_picture(str(path), width=Cm(width_cm))
    pic = doc.paragraphs[-1]
    pic.alignment = 1
    pic.paragraph_format.keep_with_next = True
    pic.paragraph_format.space_before = Pt(6)
    cap = doc.add_paragraph()
    cap.alignment = 1
    run = cap.add_run(f"Figure {FIG[0]}. {caption}")
    run.italic = True
    run.font.size = Pt(9.5)
    cap.paragraph_format.space_after = Pt(12)


def table(headers, rows, widths, font=9.5, header_fill="EADFCB"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = Inches(widths[i])
        shade(c, header_fill)
        c.text = ""
        run = c.paragraphs[0].add_run(h)
        run.bold = True
        run.font.size = Pt(font)
        run.font.color.rgb = RGBColor(0x2B, 0x22, 0x1C)
    for row in rows:
        cells = t.add_row().cells
        no_split(t.rows[-1])
        for i, val in enumerate(row):
            cells[i].width = Inches(widths[i])
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            bold = False
            if isinstance(val, tuple):
                val, bold = val
            run = para.add_run(str(val))
            run.font.size = Pt(font)
            run.bold = bold
    # Fixed layout, explicit grid widths and explicit borders, so Word, Pages and Quick Look agree.
    for i, w in enumerate(widths):
        t.columns[i].width = Inches(w)
    tblPr = t._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 1440)))
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "9C8F7E")
        borders.append(el)
    tblPr.append(borders)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def new_section(landscape, tb=None):
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    w, h = s.page_width, s.page_height
    if landscape and w < h or (not landscape and w > h):
        s.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        s.page_width, s.page_height = h, w
    s.left_margin = s.right_margin = Inches(0.7 if landscape else 0.9)
    s.top_margin = s.bottom_margin = Inches(tb if tb else (0.7 if landscape else 0.8))
    return s


def hyperlink(paragraph, url, text):
    """Clickable link (blue, underlined)."""
    rid = doc.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rid)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color"); color.set(qn("w:val"), "0563C1"); rpr.append(color)
    underline = OxmlElement("w:u"); underline.set(qn("w:val"), "single"); rpr.append(underline)
    run.append(rpr)
    t = OxmlElement("w:t"); t.text = text; run.append(t)
    link.append(run)
    paragraph._p.append(link)


def placeholder_run(paragraph, text):
    r = paragraph.add_run(text)
    r.bold = True
    r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return r


def code_block(lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Cm(0.5)
        r = p.add_run(line)
        r.font.name = "Courier New"
        r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_field(paragraph, instr):
    run = paragraph.add_run()
    for kind, text in (("begin", None), (None, instr), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        run._r.append(el)
    return run


def setup_header_footer():
    section = doc.sections[0]
    hp = section.header.paragraphs[0]
    hr = hp.add_run(f"{LEARNER}  |  11.2B New system implementation  |  Concept Map & Gap Checker")
    hr.font.size = Pt(9); hr.font.color.rgb = RGBColor(0x6B, 0x60, 0x55)
    fp = section.footer.paragraphs[0]
    fp.alignment = 1
    fr = fp.add_run(f"{LEARNER}  |  Page ")
    fr.font.size = Pt(9)
    pr = add_field(fp, "PAGE"); pr.font.size = Pt(9)
    nr = fp.add_run(" of "); nr.font.size = Pt(9)
    tr = add_field(fp, "NUMPAGES"); tr.font.size = Pt(9)


setup_header_footer()


# ================================================================ DATA
# One entry per column. validations = (validation type, rule, where it is enforced)
APP = "App (Pydantic)"
SVC = "App (service)"
REPO = "App (JSON repository)"
DB = "DB constraint"

ID_VALS = lambda what: [
    ("Presence check", "Cannot be empty.", "DB (PRIMARY KEY, NOT NULL); the app generates it"),
    ("Type check", "Text string.", "App (Pydantic); DB (VARCHAR)"),
    ("Length check", "1 to 64 characters.", f"{REPO}; DB CHECK"),
    ("Format check", "Only letters, digits, _ and - (regex ^[A-Za-z0-9_-]{1,64}$).", f"{REPO}; DB CHECK"),
    ("Uniqueness check", f"No two {what} have the same id.", "DB (PRIMARY KEY)"),
]

COLUMNS = {
    "graphs": [
        dict(name="id", type="VARCHAR(64)", size="PK, NOT NULL, 1-64 chars", key="PK", req="Yes",
             desc="Unique id of the graph. The app makes 8 hex characters; the demo graphs use names like demo-algorithms.",
             rule="Format check, uniqueness check", ex="a1b2c3d4", vals=ID_VALS("graphs")),
        dict(name="title", type="VARCHAR(200)", size="NOT NULL, 1-200 chars", key="", req="Yes",
             desc="Name of the graph, shown in the list of graphs.",
             rule="Presence check, length check 1-200", ex="Algorithm Basics",
             vals=[("Presence check", "Must be given and not empty (the service also strips spaces).", f"{APP}; {SVC}; DB NOT NULL"),
                   ("Type check", "Text string.", "App (Pydantic); DB (VARCHAR)"),
                   ("Length check", "1 to 200 characters.", f"{APP} (min_length, max_length); DB CHECK")]),
        dict(name="description", type="TEXT", size="NOT NULL, default ''", key="", req="No",
             desc="Free text about the graph. Empty by default.",
             rule="Type check", ex="Core data structures and algorithms, from arrays to shortest paths.",
             vals=[("Type check", "Text string.", "App (Pydantic); DB (TEXT)"),
                   ("Presence check", "Not required. An empty string is used when nothing is given.", "App default; DB DEFAULT ''")]),
        dict(name="created_at", type="TIMESTAMPTZ", size="NOT NULL, default now()", key="", req="Auto",
             desc="Date and time (UTC) when the graph was created. Set by the server.",
             rule="Type check", ex="2026-01-01 00:00:00+00",
             vals=[("Type check", "Date and time with time zone.", "App (Pydantic datetime); DB (TIMESTAMPTZ)"),
                   ("Presence check", "Always filled by the server; the user cannot leave it empty.", "App default; DB DEFAULT now()")]),
    ],
    "nodes": [
        dict(name="id", type="VARCHAR(64)", size="PK, NOT NULL, 1-64 chars", key="PK", req="Yes",
             desc="Unique id of the concept.", rule="Format check, uniqueness check", ex="5f3a9c21",
             vals=ID_VALS("nodes")),
        dict(name="graph_id", type="VARCHAR(64)", size="FK -> graphs.id, NOT NULL", key="FK", req="Yes",
             desc="The graph this concept belongs to.", rule="Presence check, referential integrity", ex="a1b2c3d4",
             vals=[("Presence check", "Every node belongs to a graph.", "DB NOT NULL"),
                   ("Referential integrity check", "Must be the id of an existing graph. Deleting the graph deletes its nodes.", "App (service looks the graph up first); DB FOREIGN KEY, ON DELETE CASCADE")]),
        dict(name="title", type="VARCHAR(200)", size="NOT NULL, 1-200 chars, unique per graph", key="", req="Yes",
             desc="Name of the concept, shown on the map.", rule="Presence, length 1-200, uniqueness in the graph",
             ex="Recursion",
             vals=[("Presence check", "Must be given and not empty (the service strips spaces).", f"{APP}; {SVC}; DB NOT NULL"),
                   ("Type check", "Text string.", "App (Pydantic); DB (VARCHAR)"),
                   ("Length check", "1 to 200 characters.", f"{APP}; DB CHECK"),
                   ("Uniqueness check", "No two nodes in the same graph have the same title, ignoring upper and lower case.", f"{SVC} (answers 409); DB UNIQUE INDEX on (graph_id, lower(title))")]),
        dict(name="description", type="TEXT", size="NOT NULL, default ''", key="", req="No",
             desc="Short explanation of the concept, shown in the side panel.", rule="Type check",
             ex="A function that calls itself on a smaller version of the problem.",
             vals=[("Type check", "Text string.", "App (Pydantic); DB (TEXT)"),
                   ("Presence check", "Not required. An empty string is used when nothing is given.", "App default; DB DEFAULT ''")]),
        dict(name="importance", type="SMALLINT", size="NOT NULL, 1-5, default 3", key="", req="No (default 3)",
             desc="How important the concept is. It sets the node size and raises its priority for the next question.",
             rule="Range check 1-5", ex="4",
             vals=[("Type check", "Whole number.", "App (Pydantic int); DB (SMALLINT)"),
                   ("Range check", "From 1 to 5.", "App (Pydantic ge=1, le=5); DB CHECK"),
                   ("Presence check", "Not required. 3 is used when nothing is given.", "App default; DB DEFAULT 3")]),
    ],
    "edges": [
        dict(name="graph_id", type="VARCHAR(64)", size="PK (part), FK -> nodes(graph_id, id), NOT NULL", key="PK, FK", req="Yes",
             desc="The graph the link belongs to. Added so both ends can be checked to be in the same graph.",
             rule="Presence check, referential integrity", ex="a1b2c3d4",
             vals=[("Presence check", "Every edge belongs to a graph.", "DB NOT NULL"),
                   ("Referential integrity check", "Must match the graph of both end nodes (composite foreign key).", "App (service finds both nodes in the graph); DB FOREIGN KEY")]),
        dict(name="source", type="VARCHAR(64)", size="PK (part), FK -> nodes(graph_id, id), NOT NULL", key="PK, FK", req="Yes",
             desc="The prerequisite concept: what must be understood first.",
             rule="Presence, referential integrity, not equal to target", ex="5f3a9c21",
             vals=[("Presence check", "Must be given.", "App (Pydantic); DB NOT NULL"),
                   ("Referential integrity check", "Must be the id of a node in this graph. Deleting the node deletes the edge.", "App (404 if the node is missing); DB FOREIGN KEY, ON DELETE CASCADE"),
                   ("Consistency check", "source must not equal target (a concept cannot need itself).", "App (Pydantic validator); DB CHECK"),
                   ("Uniqueness check", "The pair (graph_id, source, target) can exist only once.", "App (409); DB PRIMARY KEY")]),
        dict(name="target", type="VARCHAR(64)", size="PK (part), FK -> nodes(graph_id, id), NOT NULL", key="PK, FK", req="Yes",
             desc="The dependent concept: it can be understood only after the source.",
             rule="Presence, referential integrity, not equal to source", ex="8c1d77e0",
             vals=[("Presence check", "Must be given.", "App (Pydantic); DB NOT NULL"),
                   ("Referential integrity check", "Must be the id of a node in this graph. Deleting the node deletes the edge.", "App (404 if the node is missing); DB FOREIGN KEY, ON DELETE CASCADE"),
                   ("Consistency check", "target must not equal source.", "App (Pydantic validator); DB CHECK"),
                   ("Cycle check", "The new edge must not create a cycle. This cannot be a CHECK, so the application runs a depth-first search before saving.", "App (service, DFS); not possible in the DB")]),
    ],
    "questions": [
        dict(name="id", type="VARCHAR(64)", size="PK, NOT NULL, 1-64 chars", key="PK", req="Yes",
             desc="Unique id of the question.", rule="Format check, uniqueness check", ex="3df16c67",
             vals=ID_VALS("questions")),
        dict(name="node_id", type="VARCHAR(64)", size="FK -> nodes.id, NOT NULL", key="FK", req="Yes",
             desc="The concept this question checks.", rule="Presence check, referential integrity", ex="5f3a9c21",
             vals=[("Presence check", "Every question belongs to a node.", "App (Pydantic); DB NOT NULL"),
                   ("Referential integrity check", "Must be the id of an existing node of the graph. Deleting the node deletes its questions.", "App (service, 404); DB FOREIGN KEY, ON DELETE CASCADE")]),
        dict(name="type", type="VARCHAR(20)", size="NOT NULL, one of 3 values", key="", req="Yes",
             desc="Kind of question: multiple choice, short text answer, or self check.",
             rule="Lookup check: multiple_choice, short_answer, self_check", ex="short_answer",
             vals=[("Presence check", "Must be given.", "App (Pydantic); DB NOT NULL"),
                   ("Lookup (list) check", "Only multiple_choice, short_answer or self_check.", "App (Pydantic Enum); DB CHECK ... IN (...)")]),
        dict(name="text", type="TEXT", size="NOT NULL, at least 1 char", key="", req="Yes",
             desc="The question shown to the student.", rule="Presence check, length check (min 1)",
             ex="How long does it take to read an array element by index?",
             vals=[("Presence check", "Must be given and not empty.", "App (Pydantic); DB NOT NULL"),
                   ("Length check", "At least 1 character (no upper limit in the app).", "App (min_length=1); DB CHECK")]),
        dict(name="options", type="JSONB", size="NOT NULL, default '[]', JSON array of strings", key="", req="Only for multiple_choice",
             desc="The answer choices. Used only by multiple_choice questions; otherwise an empty list.",
             rule="Type check (array); at least 2 items for multiple_choice", ex='["O(n)", "O(log n)", "O(1)"]',
             vals=[("Type check", "A JSON array of strings.", "App (Pydantic list[str]); DB CHECK jsonb_typeof = 'array'"),
                   ("Consistency check", "For multiple_choice there must be at least 2 options.", "App (Pydantic validator); DB CHECK")]),
        dict(name="correct_answer", type="TEXT", size="NOT NULL, default ''", key="", req="Yes for every type",
             desc="The right option (multiple_choice) or the reference answer (short_answer, self_check).",
             rule="Presence check; lookup check against options for multiple_choice", ex="O(1)",
             vals=[("Presence check", "For short_answer and self_check it must not be blank.", "App (Pydantic validator); DB CHECK"),
                   ("Lookup (list) check", "For multiple_choice it must be exactly one of the options.", "App (Pydantic validator); DB CHECK jsonb_exists(options, correct_answer)")]),
        dict(name="keywords", type="JSONB", size="NOT NULL, default '[]', JSON array of strings", key="", req="No",
             desc="Words that must appear in a short_answer. Used only by short_answer; otherwise an empty list.",
             rule="Type check (array)", ex='["constant", "o1"]',
             vals=[("Type check", "A JSON array of strings.", "App (Pydantic list[str]); DB CHECK jsonb_typeof = 'array'"),
                   ("Presence check", "Optional. An empty list is used when nothing is given.", "App default; DB DEFAULT '[]'")]),
    ],
    "attempts": [
        dict(name="id", type="VARCHAR(64)", size="PK, NOT NULL, 1-64 chars", key="PK", req="Yes",
             desc="Unique id of the attempt.", rule="Format check, uniqueness check", ex="7df73dea",
             vals=ID_VALS("attempts")),
        dict(name="graph_id", type="VARCHAR(64)", size="FK -> graphs.id, NOT NULL", key="FK", req="Yes",
             desc="The graph the answer belongs to. It makes it fast to load all attempts of a graph.",
             rule="Presence check, referential integrity", ex="demo-algorithms",
             vals=[("Presence check", "Must be given.", "App (Pydantic); DB NOT NULL"),
                   ("Referential integrity check", "Must be an existing graph, and the node must be in that graph. Deleting the graph deletes its attempts.", "App (service, 404); DB FOREIGN KEY, ON DELETE CASCADE")]),
        dict(name="question_id", type="VARCHAR(64)", size="FK -> questions(id, node_id), NOT NULL", key="FK", req="Yes",
             desc="The question that was answered.", rule="Presence check, referential integrity", ex="3df16c67",
             vals=[("Presence check", "Must be given.", "App (Pydantic); DB NOT NULL"),
                   ("Referential integrity check", "Must be an existing question, and it must belong to node_id. Deleting the question deletes its attempts.", "App (service finds the question in the graph, 404); DB composite FOREIGN KEY, ON DELETE CASCADE")]),
        dict(name="node_id", type="VARCHAR(64)", size="FK -> questions(id, node_id) and nodes(graph_id, id), NOT NULL", key="FK", req="Yes",
             desc="The concept the question belongs to. The server copies it from the question.",
             rule="Presence check, referential integrity", ex="411c20c4",
             vals=[("Presence check", "Must be given.", "App (set by the service); DB NOT NULL"),
                   ("Referential integrity check", "Must be an existing node of graph_id. Deleting the node deletes its attempts.", "DB composite FOREIGN KEY, ON DELETE CASCADE")]),
        dict(name="correct", type="BOOLEAN", size="NOT NULL", key="", req="Yes",
             desc="Whether the answer was right. The server decides it; for self_check it is the student's own mark.",
             rule="Presence check, type check", ex="false",
             vals=[("Presence check", "Must be given.", "App (set by the service); DB NOT NULL"),
                   ("Type check", "true or false.", "App (Pydantic bool); DB (BOOLEAN)")]),
        dict(name="confidence", type="SMALLINT", size="NOT NULL, 1-5", key="", req="Yes",
             desc="How sure the student was, from 1 (guessing) to 5 (sure).",
             rule="Range check 1-5", ex="5",
             vals=[("Presence check", "The student must choose it before answering.", "App (API schema, Pydantic); DB NOT NULL"),
                   ("Type check", "Whole number.", "App (Pydantic int); DB (SMALLINT)"),
                   ("Range check", "From 1 to 5.", "App (Pydantic ge=1, le=5); DB CHECK")]),
        dict(name="timestamp", type="TIMESTAMPTZ", size="NOT NULL, default now()", key="", req="Auto",
             desc="When the answer was given (UTC). Old attempts count less because of time decay.",
             rule="Type check", ex="2026-11-26 05:04:29+00",
             vals=[("Type check", "Date and time with time zone.", "App (Pydantic datetime); DB (TIMESTAMPTZ)"),
                   ("Presence check", "Always filled by the server.", "App default; DB DEFAULT now()")]),
    ],
}

ENTITY_INFO = {
    "graphs": ("Graph", "One concept map: a topic with its concepts, links and questions."),
    "nodes": ("Node", "One concept (a vertex of the graph)."),
    "edges": ("Edge", "A prerequisite link between two nodes. This is the junction table."),
    "questions": ("Question", "A check question attached to one node."),
    "attempts": ("Attempt", "One answer given by the student."),
}

# ================================================================ FIRST PAGE
t = doc.add_paragraph()
r = t.add_run("11.2B New system implementation")
r.bold = True
r.font.size = Pt(24)
r.font.color.rgb = RGBColor(0x7A, 0x2E, 0x24)
RP(("Learner's name: ", True), (LEARNER, False))
RP(("Project: ", True), ("Concept Map & Gap Checker", False))
P("Concept Map & Gap Checker is a web app. It turns a topic or a set of notes into a graph of concepts and prerequisites, "
  "asks quiz questions, and shows on the graph which concepts the student knows and where the gaps are.")

H("Open the app", 2)
p = doc.add_paragraph()
p.add_run("Live demo: ").bold = True
if LIVE_URL:
    hyperlink(p, LIVE_URL, LIVE_URL)
else:
    placeholder_run(p, "[Insert live demo link]")
p = doc.add_paragraph()
p.add_run("Repository: ").bold = True
if REPO_URL:
    hyperlink(p, REPO_URL, REPO_URL)
else:
    placeholder_run(p, "[Insert repository link]")
P("The free host can take about a minute to wake up on the first visit.", italic=True, size=10)
if LIVE_URL:
    try:
        import qrcode
        qr_path = DIAG / "qr_live_demo.png"
        qrcode.make(LIVE_URL).save(qr_path)
        doc.add_picture(str(qr_path), width=Cm(3.2))
        P("Scan to open the live demo.", italic=True, size=9)
    except ImportError:
        pass

H("Run locally", 2)
P("Python 3.11 or newer is needed. In the project folder:")
code_block(["python3 -m venv .venv && source .venv/bin/activate",
            "pip install -r requirements.txt",
            "uvicorn app.main:app"])
P("Then open http://127.0.0.1:8000 (Windows: use py -3 -m venv .venv and .venv\\Scripts\\activate).")

H("Try it in 2 minutes", 2)
for step in [
    "Open the app. On the page \"Graphs\" press \"Open\" on the demo graph \"Algorithm Basics\". All nodes are grey: nothing is checked yet.",
    "Open the \"Quiz\" tab. Answer 2 or 3 questions. Choose a confidence level (for example 4) before pressing \"Answer\".",
    "Answer one question wrongly with confidence 5 (pick a wrong option). The result box says \"Wrong\" and \"Sure but wrong\".",
    "Open the \"Map\" tab. The nodes are coloured; the node you missed is red and its prerequisites have a dashed orange ring. Click the red node.",
    "Open the \"Report\" tab: see \"Start here\" (root gaps) and \"Review order\".",
    "Open the \"Explain\" tab, choose the red concept and read \"Next step\".",
]:
    doc.add_paragraph(step, style="List Number").paragraph_format.space_after = Pt(2)

doc.add_page_break()
H("Where to find each marking point", 2)
table(["Marking point (descriptor)", "Where in this document"], [
    ("Target users of the system", "0.1 Target users"),
    ("Inputs and outputs of the system", "0.2 Inputs and outputs"),
    ("Draw DFD and flowchart of the future system", "Design diagrams (DFD and flowcharts), D1 to D4"),
    ("Task 1: develops input form", "1.1 Input form"),
    ("Task 1: develops output form", "1.2 Output form"),
    ("Task 1: develops prototype of main page", "1.3 Prototype of the main page"),
    ("Task 2: creates an ERD", "2.1 ERD"),
    ("Task 2: creates relationships between entities", "2.2 Relationships between entities"),
    ("Task 2: indicates the attributes", "2.3 Attributes"),
    ("Task 2: creates a Data Dictionary", "2.4 Data Dictionary"),
    ("Task 2: uses suitable data types in each column", "2.5 Data types (and the Data type column in 2.4)"),
    ("Task 2: defines the validation types for each column", "2.6 Validation types"),
    ("Task 2: explains the relationships between tables", "2.7 Explanation of the relationships"),
    ("Task 3-4: writes down benefits of the future system", "Task 3-4, Benefits of the future system"),
    ("Task 3-4: writes down limits of the future system", "Task 3-4, Limits of the future system"),
    ("Task 5: defines software requirements", "Task 5, Software requirements"),
    ("Task 5: defines hardware requirements", "Task 5, Main hardware components and Hardware requirements"),
], [3.6, 3.1])

# ================================================================ OVERVIEW: USERS, INPUTS, OUTPUTS
doc.add_page_break()
H("0. Who the system is for and what it does with data", 1)
H("0.1 Target users", 2)
P("The system is designed for both students and teachers, but the main user is the student. "
  "Both use the same web page; there are no separate accounts or log-ins, the difference is only in what each person does with the app.")
table(["User", "Who exactly", "What they do in the system", "Main screens"], [
    (("Student (main user)", True), "Secondary school and first-year university students (about 14 to 19 years old) "
     "who revise a topic for a test or an exam, for example Computer Science.",
     "Answers quiz questions and chooses a confidence level, looks at the coloured map, reads the gap report and the Explain tab, "
     "and can also import their own notes to make a graph.", "Quiz, Map, Report, Explain"),
    (("Teacher / tutor", True), "A subject teacher or tutor who prepares material for a class or for one student.",
     "Writes the notes in Markdown (concepts, prerequisites, questions), imports or builds the graph, checks it for cycles, "
     "exports it as .md or .json and gives the file to the students. Can open a student's report on the student's computer to plan a lesson.",
     "Graphs, Map (edit mode), Report"),
], [1.3, 1.7, 2.6, 1.1])
P("Not target users: primary school pupils (the topics and the notes format are too complex) and large schools that need "
  "a class register with many students in one place; for that, accounts and a shared database must be added first (see Task 3-4, Limits).", italic=True, size=10)

H("0.2 Inputs and outputs", 2)
P("Inputs are the data the user types or chooses. Outputs are the results the system calculates and shows. "
  "The same split is used in the DFDs and flowcharts (input = brick red, output = olive green).")
P("Inputs (data entered by the user)", bold=True)
table(["#", "Input", "Entered by", "Format and check", "Where"], [
    ("I1", "Graph title and description", "Teacher or student", "Text; title required, 1-200 characters", "Graphs: New graph"),
    ("I2", "Markdown notes", "Teacher or student", "Text or a .md / .markdown / .txt file; ## heading = concept, requires: = prerequisites, Q: / A: = questions; at least one concept, no cycles", "Graphs: Import Markdown"),
    ("I3", "Concept", "Teacher", "Title (required, 1-200 characters, unique in the graph), description, importance 1 to 5", "Map: + Node"),
    ("I4", "Prerequisite link", "Teacher", "Two concepts chosen by clicking; must not be the same concept and must not create a cycle", "Map: → Link"),
    ("I5", "Question", "Teacher", "Type (multiple choice, short answer, self-check), question text, options, correct answer, keywords", "Map: question dialog"),
    ("I6", "Answer to a question", "Student", "Chosen option, typed text, or \"Knew it\" / \"Missed\"", "Quiz"),
    ("I7", "Confidence level", "Student", "One button from 1 (guess) to 5 (certain); required before \"Answer\"", "Quiz"),
    ("I8", "Requests and choices", "Both", "Open a graph, choose a concept, Explain, Reset progress (asks to confirm), export", "All tabs"),
], [0.35, 1.35, 1.05, 2.75, 1.2], font=9)
P("Outputs (results produced by the system)", bold=True)
table(["#", "Output", "Shown to", "What it contains", "Where"], [
    ("O1", "Coloured concept map", "Both", "Every concept as a node: green = mastered (80%+), yellow = medium, red = gap (below 60%), grey = unchecked, orange dashed border = suspected root cause", "Map"),
    ("O2", "Next question and its reason", "Student", "The question chosen by priority, with a sentence explaining why it was chosen", "Quiz"),
    ("O3", "Result of an answer", "Student", "Correct or Wrong, the right answer, a \"sure but wrong\" note, the new mastery % of the concept", "Quiz"),
    ("O4", "Gap report", "Both", "Progress % (\"3 of 15 mastered\"), root gaps (\"Start here\"), review order, weak and unchecked concepts", "Report"),
    ("O5", "Explanation", "Both", "Whole note: start concepts, key concepts, longest chain, study order, warnings. One concept: next step, learn first, unlocks, weak spots", "Explain"),
    ("O6", "Export file", "Teacher", "The graph as a Markdown (.md) or JSON (.json) file, used to share or back up", "Graphs"),
    ("O7", "Messages and warnings", "Both", "Errors such as an empty title, a cycle (shown in red) or missing concepts after an import", "All forms"),
], [0.35, 1.35, 0.8, 3.1, 1.1], font=9)

# ================================================================ DESIGN DIAGRAMS
new_section(landscape=True)
H("Design diagrams (DFD and flowcharts)", 1)
P("The diagrams follow the real code: app/services, app/algorithms and app/parsers. "
  "Colours show where data is entered (input, brick red), processed (grey), stored (ochre) and shown (output, olive green).")
H("D1 DFD level 0 (context diagram)", 2)
P("The whole app is one process. The user (a student or a teacher, see section 0.1) sends notes and graph edits, answers with confidence, and requests (red arrows). "
  "The app returns the map with status colours, the next question with its reason and result, the gap report and explanations (olive green arrows). "
  "The optional LLM service only gets concept titles and descriptions and returns plain text; it never sees the answers.")
figure(DIAG / "dfd_level0.png", "DFD level 0 (Gane-Sarson notation).", width_cm=22)
doc.add_page_break()
H("D2 DFD level 1", 2)
P("There are four processes: 1.0 import and manage graphs, 2.0 quiz and check answers, 3.0 calculate mastery, suspicion and gaps, 4.0 explain. "
  "Ochre arrows show stored data: D1 Graphs (nodes, links, questions), D2 Attempts (every answer with confidence and time), "
  "D3 Explanation cache (AI texts). Mastery, suspicion and gaps are not stored; process 3.0 calculates them from D1 and D2 each time.")
figure(DIAG / "dfd_level1.png", "DFD level 1 (Gane-Sarson notation), same symbols as level 0.", width_cm=20.5)

new_section(landscape=False, tb=0.6)
H("D3 Flowchart: answering a quiz question", 2)
P("One loop of the quiz. Input: the answer and the confidence. Processing: choosing the question, checking the answer, recomputing mastery, "
  "partial credit or suspicion on prerequisites. Storage: the saved attempt. Output: the question with its reason and the result with the recoloured map. "
  "The decision \"Continue?\" returns to the choice of the next question.")
figure(DIAG / "flow_answer.png", "Flowchart: answering a quiz question (input, processing, storage, output).", height_cm=19.2)
doc.add_page_break()
H("D4 Flowchart: importing Markdown notes", 2)
P("The notes are entered, parsed, checked and saved. Three decisions can stop the import with an output instead of saving: "
  "no concepts, a cycle in requires:, or missing concepts when the policy is \"ask\". Only a clean import reaches storage.")
figure(DIAG / "flow_import.png", "Flowchart: importing Markdown notes.", height_cm=19.2)

new_section(landscape=False)

# ================================================================ TASK 1
H("Task 1. Prototype", 1)
P("The prototype is the working app. All screens are in one page with five tabs: Graphs, Map, Quiz, Report, Explain. "
  "The names below are the labels shown in the app, and the screenshots were taken from it with demo data.")

# ---- 1.1
H("1.1 Input form", 2)
P("The user enters data in three places: the create graph form, the Markdown import form and the answer form with the confidence selector. "
  "Each input is checked: the title is required, the notes must contain at least one concept, and the confidence is a button from 1 to 5. "
  "The tables list every field and button and what it sends to the server.")

H("A. Create graph form", 3)
table(["Field / button", "Type", "Required", "What it does"], [
    ("Title", "Text box", "Yes", "Name of the new graph. An empty title shows an error message."),
    ("Description (optional)", "Text box", "No", "Short description shown on the graph card."),
    ("Create", "Button", "-", "Creates an empty graph and opens the Map tab, where the user adds nodes."),
], [1.9, 0.9, 0.8, 3.1])
figure(SHOTS / "01_create_graph.png", "Input form: create an empty graph (the title field holds an example text; nothing is submitted).")

H("B. Markdown import form", 3)
table(["Field / button", "Type", "Required", "What it does"], [
    ("Notes", "Large text area", "Yes", "The Markdown notes. ## Heading = one node, requires: = prerequisites, Q: / A: = questions."),
    ("Choose file", "File picker", "No", "Loads a .md, .markdown or .txt file into the text area."),
    ("Title", "Text box", "No", "Name of the graph. By default the first # heading of the notes is used."),
    ("Import", "Button", "-", "Sends the notes to the server and creates a new graph."),
    ("Example", "Button", "-", "Fills the text area with a small example in the correct format."),
    ("Create nodes / Skip links / Cancel", "Buttons in a warning box", "-",
     "Shown under \"Missing concepts:\" when requires: names a concept that is not in the notes. The graph is not saved until the user chooses."),
], [1.9, 1.0, 0.8, 3.0])
P("After a successful import the form shows a green box (\"Imported.\") with warnings, if any, and the button \"Open\". "
  "If the notes contain a cycle, a red box shows the cycle.")
figure(SHOTS / "02_import.png", "Input form: Markdown import with the example notes inserted.")

H("C. Answer form with confidence selector (Quiz tab)", 3)
table(["Element", "Type", "What it does"], [
    ("Why this question", "Text box (read only)", "Explains why the system chose this node, for example: \"You missed 'Dynamic programming', so we check its prerequisite 'Hash tables'.\""),
    ("Question text, node name, question type", "Text and tags", "The question, the concept it checks and its type."),
    ("Answer, multiple choice", "Radio buttons", "The student picks one option. Compared exactly with the correct option."),
    ("Your answer", "Text box", "Free text for a short-answer question. The server ignores case, ё/е and punctuation, allows small typos (Levenshtein distance 1 for short words, 2 for long words) and accepts the answer if all keywords are present. Enter sends the answer."),
    ("Show answer, Knew it, Missed", "Buttons", "Self-check question: \"Show answer\" shows the reference answer, then the student marks \"Knew it\" or \"Missed\"."),
    ("How sure are you?", "5 buttons, 1 to 5", "Confidence selector: 1 guess, 2 unsure, 3 likely, 4 sure, 5 certain. The student must choose it."),
    ("Answer", "Button", "Sends the answer. Disabled until an answer and a confidence level are given."),
    ("Result box", "Text", "Shows Correct or Wrong, the correct answer, a note if the student was sure (4 or 5) but wrong, and the node status and mastery."),
    ("Next, Report", "Buttons", "Load the next question or open the gap report."),
], [2.3, 1.3, 3.1])
P("Confidence is chosen with buttons, so only the values 1 to 5 are possible. "
  "On the Map tab the user can also add concepts and questions in the edit mode. "
  "These two dialogs are input forms too:")
table(["Dialog", "Fields"], [
    ("Node (New node / Edit node)", "Title (required, 1-200 characters), Description, Importance (list 1 to 5, default 3)."),
    ("Question (New question / Edit question)", "Type (Short answer, Multiple choice, Self-check), Question (required), Options (one per line, the right one starts with *; multiple choice only), Answer (correct or reference answer; not for multiple choice), Keywords (comma separated; short answer only)."),
], [2.3, 4.4])
figure(SHOTS / "03_answer_form.png", "Input form: a quiz question before the answer, with the options and the confidence selector (1 to 5). The reason for the question is shown above it.")
figure(SHOTS / "08_quiz_result.png", "The same form after the answer: the result box shows Correct or Wrong, the right answer and the new mastery, and the map has been recoloured.")

# ---- 1.2
H("1.2 Output form", 2)
P("The app shows results in four places: the concept map, the gap report, the Explain screen and the API documentation page. "
  "Every output is calculated from the saved attempts, so it changes after each answer. "
  "The tables explain each element and the data it shows.")

H("A. Concept map (Map tab)", 3)
P("The graph is drawn from top to bottom. A prerequisite is above the concept that needs it. "
  "The colour shows the knowledge level of each node. The size shows its importance.")
table(["Visual element", "Meaning"], [
    ("Green node", "Mastered: mastery 80% or more."),
    ("Yellow node", "Medium: mastery from 60% to 80%."),
    ("Red node", "Gap: mastery below 60%."),
    ("Grey node", "Unchecked: no attempts yet."),
    ("Dashed orange border", "Suspected: the student made a mistake in a concept that depends on this one, so this node may be the root cause."),
    ("Teal border", "Selected node, or the node of the current question."),
    ("Node size", "Bigger node = higher importance (1 to 5)."),
    ("Arrow A -> B", "A is a prerequisite of B."),
], [2.0, 4.7])
table(["Control", "What it does"], [
    ("Edit", "Turns editing on (the button then reads \"Editing\"). The buttons below appear and nodes, links and questions can be changed or deleted."),
    ("+ Node", "Opens the node dialog to add a concept."),
    ("→ Link", "Click the prerequisite node first, then the dependent node. A link that would create a cycle is refused and the cycle is shown in red."),
    ("№ Order", "Numbers the nodes in the order they should be learned (topological sort)."),
    ("⤢ Fit", "Zooms the map to fit the screen."),
    ("Side panel, no node selected", "Graph title, tiles with the number of nodes, links and questions, a progress bar by status with counts, and the buttons \"Start quiz\" and \"Explain note\"."),
    ("Side panel, node selected", "Name, status tag, \"Suspected\" tag, importance stars, description, tiles with mastery, attempts and questions, a mastery bar, the lists \"Learn first\" (prerequisites) and \"Unlocks\" (dependents), the buttons \"Quiz this\" and \"Explain\", and the list of questions."),
], [2.3, 4.4])
figure(SHOTS / "04_concept_map.png", "Output form: the concept map. Green = mastered, yellow = medium, red = gap, grey = unchecked, orange dashed border = suspected. The side panel shows the selected node: status, mastery, prerequisites, dependents and questions.")

H("B. Gap report (Report tab)", 3)
table(["Part", "What it shows"], [
    ("Progress", "A big percentage with a bar and \"3 of 15 mastered\": how many nodes are mastered out of all nodes."),
    ("Start here", "Root gaps: weak nodes whose prerequisites are all solid. The student should start with them."),
    ("Review order", "Weak nodes in topological order: basics first, then the concepts that depend on them."),
    ("Weak nodes", "Checked nodes with mastery below 60%, with the mastery value."),
    ("Unchecked", "Nodes that have no attempts yet."),
    ("Continue quiz, Reset progress", "Go back to the questions, or delete all attempts of this graph."),
], [2.7, 4.0])
figure(SHOTS / "05_gap_report.png", "Output form: the gap report with progress, root gaps and review order.")

H("C. Explain screen (Explain tab)", 3)
P("The Explain tab explains the whole note or one concept in short sections. Concepts are shown as chips with a status colour "
  "(the same colours as on the map) and their mastery. A click on a chip opens that concept.")
table(["Part", "What it shows"], [
    ("This note / Concept switch and concept list", "Chooses between the whole note and one concept."),
    ("This note: Start with", "Root concepts (no prerequisites)."),
    ("This note: Key concepts", "The concepts that most other concepts depend on, with the number of dependents."),
    ("This note: Longest chain", "The longest chain of dependencies, as a row of chips."),
    ("This note: Study order", "A numbered list of all concepts with one line each, for example \"Needs Arrays. Unlocks 3.\""),
    ("This note: Warnings", "Concepts without a description, without questions, or not linked to anything."),
    ("Concept: Next step", "One sentence of advice for the current state, for example \"Fix 'Arrays' first: it is a weak prerequisite.\""),
    ("Concept: What it is, Why it matters", "The description, and how important the concept is and how many others build on it."),
    ("Concept: Learn first, Unlocks", "Direct prerequisites and direct dependents, with status and mastery."),
    ("Concept: Your weak spots", "Questions of this concept that the student last answered wrongly, with the correct answer."),
    ("basic mode", "A small tag shown when the text comes from the built-in rules and not from the optional AI rewrite (\"In plain words\" card)."),
], [2.7, 4.0])
figure(SHOTS / "07_explain.png", "Output form: the Explain tab for one concept, with next step, prerequisites, dependents and missed questions.")
figure(SHOTS / "09_explain_note.png", "Output form: the Explain tab for the whole note, with root concepts, key concepts, the longest chain and the study order.")

H("D. API documentation page (/docs)", 3)
P("The server also shows its own documentation at /docs. It lists every endpoint (graphs, nodes, links, questions, attempts, mastery, gaps, explain), "
  "so a teacher can try the data layer without the web page.")
figure(SHOTS / "10_api_docs.png", "Output form: the API documentation page (/docs) generated by FastAPI.")

# ---- 1.3
H("1.3 Prototype of the main page", 2)
P("The main page is the tab \"Graphs\". It opens first and is the start of every task: it lists the saved graphs and holds the two forms that create new ones. "
  "From here the user creates, opens, exports, renames or deletes a graph.")
table(["Area (top to bottom)", "Content"], [
    ("Top bar", "Logo and name of the app, five tabs (Graphs, Map, Quiz, Report, Explain) and the name of the open graph (\"Graph: ...\")."),
    ("List of graphs", "One card per graph: title, description and tags such as \"15 nodes\", \"22 links\", \"45 questions\"."),
    ("Buttons on each card", "\"Open\", \"Quiz\", \"Report\", \".md\" and \".json\" (export), \"Rename\", \"Delete\" (asks for confirmation)."),
    ("Lower left", "\"New graph\" form (see 1.1 A)."),
    ("Lower right", "\"Import Markdown\" form (see 1.1 B)."),
], [2.0, 4.7])
P("Two demo graphs are created on the first run: \"Algorithm Basics\" (15 nodes) and \"How a Website Works\" (10 nodes).")
figure(SHOTS / "06_main_page.png", "Main page (Graphs): the list of graphs with the create and import forms.")

# ================================================================ TASK 2
new_section(landscape=True)
H("Task 2. Database design", 1)
P("The planned database is PostgreSQL. It has five tables: graphs, nodes, edges, questions, attempts. "
  "The tables follow the Pydantic models of the app (app/models/domain.py). "
  "The SQL is in db/schema.sql. It is a design only and is not connected to the app yet.")

H("2.1 ERD", 2)
P("Entities: Graph, Node, Edge, Question, Attempt. Edge is a junction table with two links to Node "
  "(source and target), so Node to Node is many-to-many through Edge. "
  "PK = primary key, FK = foreign key, 1 = one, N = many. The diagram source is docs/erd.mmd (Mermaid).")
figure(DOCS / "erd.png", "ERD of Concept Map & Gap Checker.", width_cm=21)

H("2.2 Relationships between entities", 2)
table(["#", "Relationship", "Cardinality", "Foreign key", "On delete"], [
    ("1", "Graph - Node", "1:N", "nodes.graph_id -> graphs.id", "CASCADE"),
    ("2", "Graph - Edge", "1:N", "edges.graph_id (with source / target) -> nodes(graph_id, id)", "CASCADE"),
    ("3", "Node - Edge (as source)", "1:N", "edges(graph_id, source) -> nodes(graph_id, id)", "CASCADE"),
    ("4", "Node - Edge (as target)", "1:N", "edges(graph_id, target) -> nodes(graph_id, id)", "CASCADE"),
    ("5", "Node - Node (through Edge)", "M:N", "Both foreign keys of edges. One node can have many prerequisites and be a prerequisite of many nodes.", "CASCADE"),
    ("6", "Node - Question", "1:N", "questions.node_id -> nodes.id", "CASCADE"),
    ("7", "Question - Attempt", "1:N", "attempts(question_id, node_id) -> questions(id, node_id)", "CASCADE"),
    ("8", "Node - Attempt", "1:N", "attempts(graph_id, node_id) -> nodes(graph_id, id)", "CASCADE"),
    ("9", "Graph - Attempt", "1:N", "attempts.graph_id -> graphs.id", "CASCADE"),
], [0.4, 2.3, 1.1, 4.7, 1.0])
P("On the \"many\" side a row is optional: a graph can have no nodes, a node can have no questions, "
  "a question can have no attempts. On the \"one\" side a row is required: every node has exactly one graph.")

H("2.3 Attributes", 2)
table(["Entity (table)", "What it stores", "Attributes", "Primary key", "Foreign keys"], [
    ("Graph (graphs)", ENTITY_INFO["graphs"][1], "id, title, description, created_at", "id", "-"),
    ("Node (nodes)", ENTITY_INFO["nodes"][1], "id, graph_id, title, description, importance", "id", "graph_id"),
    ("Edge (edges)", ENTITY_INFO["edges"][1], "graph_id, source, target", "(graph_id, source, target)", "graph_id + source, graph_id + target"),
    ("Question (questions)", ENTITY_INFO["questions"][1], "id, node_id, type, text, options, correct_answer, keywords", "id", "node_id"),
    ("Attempt (attempts)", ENTITY_INFO["attempts"][1], "id, graph_id, question_id, node_id, correct, confidence, timestamp", "id", "graph_id, question_id, node_id"),
], [1.4, 2.4, 3.0, 1.4, 1.4])
P("The JSON files of the current app keep nodes, edges and questions inside the graph file, so they have no graph_id of their own. "
  "In the database, edges get a graph_id so that both ends of a link must be in the same graph. "
  "Attempts already have a graph_id in the app.")

H("2.4 Data Dictionary", 2)
P("One table per entity. The column \"Data type\" gives the PostgreSQL type of each column. "
  "\"Required\": Yes = the user or the app must give a value; Auto = the server fills it; No = it has a default.")
W_DD = [1.0, 1.0, 1.6, 0.55, 0.85, 2.0, 1.6, 1.0]
for tname in ("graphs", "nodes", "edges", "questions", "attempts"):
    ent, info = ENTITY_INFO[tname]
    H(f"Table {tname} ({ent})", 3)
    P(info, italic=True, size=10)
    rows = [((c["name"], True), c["type"], c["size"], c["key"] or "-", c["req"], c["desc"], c["rule"], c["ex"])
            for c in COLUMNS[tname]]
    table(["Field name", "Data type", "Size / constraint", "Key", "Required", "Description", "Validation rule", "Example"],
          rows, W_DD, font=8.5)

H("2.5 Data types", 2)
P("Every column has a data type in section 2.4. This table explains why each type was chosen.")
table(["PostgreSQL type", "Used for", "Why this type"], [
    ("VARCHAR(64)", "All ids and foreign keys", "The app makes ids of 8 hex characters and the demo graphs use names such as demo-algorithms. The JSON repository allows up to 64 characters. UUID would not fit these values. The type could be changed to UUID in a later version."),
    ("VARCHAR(200)", "graphs.title, nodes.title", "The Pydantic models limit titles to 200 characters, so the database gets the same limit."),
    ("VARCHAR(20)", "questions.type", "Holds the longest value (multiple_choice, 15 characters). A CHECK limits it to three values. This is easier to extend than an ENUM type."),
    ("TEXT", "description, text, correct_answer", "These texts have no length limit in the app. TEXT has no fixed size."),
    ("SMALLINT", "importance, confidence", "Both are whole numbers from 1 to 5. A small integer is enough, and a CHECK keeps the range."),
    ("BOOLEAN", "attempts.correct", "The answer is either right or wrong."),
    ("TIMESTAMPTZ", "created_at, timestamp", "The app saves UTC time with a time zone. The type keeps the zone and sorts correctly."),
    ("JSONB", "options, keywords", "Both are short lists of strings that are always read together with the question. A separate table for them would be more work with no benefit. JSONB allows CHECK rules on the list."),
], [1.5, 2.4, 5.7])

H("2.6 Validation types", 2)
P("Each row names the validation type for one column. \"Enforced by\" says where the rule is checked: "
  "in the app today (Pydantic models, services, JSON repository) and/or in the database (db/schema.sql).")
P("Validation types used:", bold=True)
bullets([
    ("Presence check: ", "a value must be given."),
    ("Type check: ", "the value has the right data type."),
    ("Range check: ", "a number is inside limits (1 to 5)."),
    ("Length check: ", "the text length is inside limits."),
    ("Format check: ", "the text matches a pattern."),
    ("Lookup (list) check: ", "the value is one of an allowed list."),
    ("Uniqueness check: ", "no duplicates."),
    ("Referential integrity check: ", "a foreign key points to an existing row."),
    ("Consistency check: ", "two values must fit each other (source is not target; the correct answer is one of the options)."),
    ("Cycle check: ", "the graph stays acyclic (application only)."),
])
for tname in ("graphs", "nodes", "edges", "questions", "attempts"):
    H(f"Validation of table {tname}", 3)
    rows = []
    for c in COLUMNS[tname]:
        for i, (vt, rule, where) in enumerate(c["vals"]):
            rows.append(((c["name"] if i == 0 else "", True), vt, rule, where))
    table(["Column", "Validation type", "Rule", "Enforced by"], rows, [1.3, 1.9, 3.9, 2.5], font=8.5)

# ---- back to portrait
new_section(landscape=False)
H("2.7 Explanation of the relationships", 2)
RP(("Graph and Node (1:N). ", True),
   ("One graph has many nodes, and each node belongs to exactly one graph. "
    "The column nodes.graph_id points to graphs.id. If a graph is deleted, all its nodes are deleted too (ON DELETE CASCADE).", False))
RP(("Graph and Edge (1:N). ", True),
   ("One graph has many edges. The edge keeps the graph_id, and the database checks that both nodes of the edge are in this same graph. "
    "A link between two different graphs is impossible. Deleting the graph deletes its edges.", False))
RP(("Node and Node through Edge (M:N). ", True),
   ("A concept can have many prerequisites, and it can be a prerequisite of many other concepts. "
    "This many-to-many relationship is stored in the junction table edges. One row (source, target) means \"source must be understood before target\". "
    "The two columns source and target are both foreign keys to nodes, so Node has two 1:N relationships with Edge. "
    "The primary key (graph_id, source, target) stops duplicate links, and the CHECK source <> target stops a concept from needing itself. "
    "If a node is deleted, all edges that start or end at it are deleted. "
    "A database constraint cannot stop cycles (A needs B, B needs A). The application does this with a depth-first search and shows the cycle to the user.", False))
RP(("Node and Question (1:N). ", True),
   ("One node has many questions, and each question checks exactly one node. "
    "The column questions.node_id points to nodes.id. If a node is deleted, its questions are deleted too.", False))
RP(("Question and Attempt (1:N). ", True),
   ("A question can be answered many times, and an attempt belongs to exactly one question. "
    "The foreign key (question_id, node_id) also checks that the node saved in the attempt is the node of the question. "
    "If a question is deleted, its attempts are deleted.", False))
RP(("Node and Attempt (1:N). ", True),
   ("An attempt belongs to exactly one node, and a node has many attempts. Mastery of a node is calculated from these attempts. "
    "The foreign key (graph_id, node_id) checks that the node is in the graph of the attempt.", False))
RP(("Graph and Attempt (1:N). ", True),
   ("An attempt belongs to exactly one graph. The graph_id makes it quick to load all attempts of a graph. "
    "If a graph is deleted, its attempts are deleted. The app does the same today: deleting a graph also deletes its attempt file.", False))
RP(("Difference from the JSON version. ", True),
   ("In the JSON version, deleting a node removes its edges and questions, but the old attempts stay in the file and the algorithms ignore them. "
    "With the foreign keys above, the database deletes those attempts as well. This keeps the data clean. "
    "Importing Markdown into an existing graph also clears its attempts, because the node ids change.", False))

H("2.8 Calculated values that are not stored", 2)
P("Some values the user sees are not columns. They are calculated from the tables above every time they are needed:")
table(["Value", "How it is calculated", "Why it is not stored"], [
    ("mastery of a node", "alpha = 1 + sum of the weights of correct attempts, beta = 1 + sum of the weights of wrong attempts, mastery = alpha / (alpha + beta). "
     "The weight of an attempt depends on confidence (correct: 0.4 + 0.15 x confidence; wrong: 0.6 + 0.2 x confidence) and is halved every 14 days. "
     "Correct answers on a dependent node also give a small credit (30% of the weight) to its direct prerequisites.",
     "It changes with time even when nothing new is saved, because old attempts weigh less each day. It also changes when a link is added or removed. A stored value would be wrong the next day."),
    ("status (not checked, weak, medium, strong)", "No attempts = not checked. Below 0.6 = weak, 0.6 to 0.8 = medium, 0.8 or more = strong.", "It follows from mastery."),
    ("suspicion", "A wrong answer in node B gives its prerequisites up to 2 steps back an extra priority (0.5 at distance 1, 0.25 at distance 2). It disappears after a later correct answer.", "It depends on the graph links and on the order of attempts."),
    ("priority of the next question", "(1 - mastery) x importance score + uncertainty bonus + suspicion bonus. The importance score uses the importance of the node and the number of nodes that depend on it.", "It changes after every answer."),
    ("study order and review order", "Topological sort (Kahn algorithm) of the graph or of the weak nodes.", "It follows from the edges."),
    ("gap report and progress", "Weak nodes, not checked nodes, root gaps, number of mastered nodes.", "It follows from mastery."),
], [1.5, 3.1, 2.1], font=9)
P("The attempts are the only source of truth. Because a graph has tens of nodes and some hundreds of attempts, "
  "the calculation is fast, so there is no need to store the results. "
  "An index on attempts (graph_id, timestamp) and (node_id, timestamp) keeps loading them quick.")

# ================================================================ TASK 3-4
H("Task 3-4. Benefits and limits", 1)
H("Benefits of the future system", 2)
bullets([
    ("It finds the root cause of a gap. ", "After a mistake in a concept, the system checks its prerequisites up to two steps back and raises their priority. The student learns which basic concept to repair, not only that an answer was wrong."),
    ("A confident mistake counts more. ", "A wrong answer with confidence 5 weighs 1.6, with confidence 1 it weighs 0.8. A correct guess (confidence 1) weighs 0.55 and a sure correct answer 1.15. False beliefs show up quickly."),
    ("Old results fade. ", "The weight of an attempt is halved every 14 days, so the map shows what the student knows now, not a month ago."),
    ("It tells where to start. ", "The report lists root gaps (weak concepts whose prerequisites are solid) and a review order, so the student does not have to guess."),
    ("It explains the notes. ", "The Explain tab shows the root concepts, the key concepts, the longest chain of dependencies and a study order with one line per concept. For one concept it shows what to learn first, what it unlocks, the questions the student missed and one next step. It works without internet; an optional AI mode only rewrites the text in plain words."),
    ("Notes become a graph fast. ", "A Markdown file with ## headings, requires: lines and Q:/A: lines becomes a graph with questions. The same format can be exported back, which also works as a backup."),
    ("The graph cannot contradict itself. ", "A link that would create a cycle is refused and the cycle is shown in red, so a study order always exists."),
    ("Clear English interface, data on the student's computer. ", "Labels are one or two words, and the same status colours are used on the map, in the report and in Explain. Data is saved in local files, there is no account, and writes are atomic. The database can be changed later in one place (dependencies.py)."),
])
H("Limits of the future system", 2)
bullets([
    ("Questions must be written by hand. ", "There is no AI generation of graphs or questions yet. The student or teacher writes the notes or imports them. The GraphGenerator interface is only a placeholder."),
    ("JSON storage does not scale. ", "Each save rewrites a whole graph file, and every mastery request reads all attempts of the graph. This is fine for one student, not for many users or very large graphs."),
    ("There are no accounts. ", "Anyone who can open the web address can read and change the graphs. A hosted demo is therefore only for showing the app, and its data may be reset."),
    ("The mastery formula is a heuristic. ", "The weights, the 14-day half-life and the thresholds 0.6 and 0.8 were chosen by the author and have not been tested on real students."),
    ("Answer checking is shallow. ", "A short answer is compared by words and typos, not by meaning. A correct answer in other words can be marked wrong. Self-check depends on the honesty of the student."),
    ("A graph must have no cycles. ", "Concepts that need each other cannot be modelled; the user must break such a loop."),
    ("Some parts need internet. ", "The map libraries and the Source Sans 3 font load from the web. The optional AI explanation needs a key and sends concept titles and descriptions (never answers) to an outside service; without it the app shows the built-in text (basic mode)."),
    ("English only and tested on one system. ", "The interface is English only. The app was run and tested only on macOS with Chrome, and the " + f"{TEST_COUNT} automatic tests cover the server, not the web page."),
])

# ================================================================ TASK 5
H("Task 5. Software and hardware requirements", 1)
P("The numbers for hardware are estimates. They are based on one measurement on a Mac: the server process used about 56 MB of RAM "
  "after the first request with the two demo graphs. The data is small: the demo graph files are 15 KB and 23 KB, "
  "one attempt takes about 0.2 KB in a JSON file, and the project with its virtual environment is about 37 MB.", italic=True)

H("Software requirements", 2)
table(["Item", "Minimum", "Recommended"], [
    ("Operating system", "64-bit Windows 10, macOS 12 or Ubuntu 22.04. Only macOS was tested.", "Current Windows 11, macOS or Ubuntu LTS"),
    ("Python", "3.11", "3.12 (tested)"),
    ("fastapi, uvicorn[standard]", "fastapi 0.110, uvicorn 0.29", "Tested: fastapi 0.165.0, uvicorn 0.54.0"),
    ("pydantic, python-dotenv", "pydantic 2.6, python-dotenv 1.0", "Tested: pydantic 2.14.4, python-dotenv 1.2.4"),
    ("pytest, httpx (to run the tests)", "pytest 8.0, httpx 0.27", "Tested: pytest 9.2.0, httpx 0.28.1"),
    ("Web browser", "Current Chrome, Edge, Firefox or Safari with JavaScript modules", "Latest Chrome (tested)"),
    ("Front-end libraries and font", "Loaded from the internet on the first visit: Cytoscape.js 3.30.2, dagre 0.8.5, cytoscape-dagre 2.5.0, Source Sans 3 font (a system font is used without internet)", "Same"),
    ("Optional AI explanation", "Not needed. Without it the app uses built-in rules.", "anthropic package (requirements-llm.txt) and an API key in .env"),
    ("Future database", "PostgreSQL 14", "PostgreSQL 16 with SQLAlchemy 2 and psycopg 3"),
    ("Tools", "pip (or uv) to install the libraries", "git for version control"),
], [1.9, 2.9, 1.9])


H("Main hardware components", 2)
P("These are the parts of a computer that the system uses, grouped as input, output, processing, storage and communication. "
  "One laptop or desktop is enough for one student or teacher.")
table(["Component", "Type", "What it is used for in this system", "Minimum"], [
    ("Keyboard", "Input", "Typing notes, titles, questions and short answers (Enter sends the answer).", "Any standard keyboard"),
    ("Mouse or touchpad", "Input", "Clicking buttons and confidence levels, choosing nodes, drawing links, moving and zooming the map.", "Any mouse or touchpad"),
    ("Monitor (screen)", "Output", "Shows the coloured map, the quiz, the gap report and the Explain tab.", "1366 x 768"),
    ("Printer (optional)", "Output", "Printing the gap report or the exported notes from the browser. Not needed to use the app.", "Any printer"),
    ("Processor (CPU)", "Processing", "Runs the Python server: checks answers, calculates mastery and suspicion, checks for cycles, sorts the study order.", "64-bit dual-core, about 1.5 GHz"),
    ("Memory (RAM)", "Processing", "Holds the running server (about 60 to 100 MB), the web browser and the operating system.", "4 GB"),
    ("Storage (SSD or HDD)", "Storage", "Keeps Python, the libraries, the project and the data files (graphs and attempts).", "300 MB free"),
    ("Network adapter (Wi-Fi or Ethernet)", "Communication", "Loads the map libraries on the first visit, opens the hosted demo, and sends text to the optional AI service.", "Any broadband connection"),
], [1.5, 1.0, 3.0, 1.2], font=9)

H("Hardware requirements", 2)
P("A. Student laptop, running the app locally (one user)", bold=True)
table(["Part", "Minimum", "Recommended"], [
    ("CPU", "Any 64-bit dual-core, about 1.5 GHz", "4 cores, 2.5 GHz or faster"),
    ("RAM", "4 GB (the app uses about 60 to 100 MB, the browser and the system use the rest)", "8 GB or more"),
    ("Disk", "About 300 MB free (Python, libraries, project, data)", "1 GB free on an SSD"),
    ("Screen", "1366 x 768", "1920 x 1080 or larger, so the map and the side panel fit"),
    ("Network", "Not needed to run the server. Needed once per page load for the map libraries (under 1 MB).", "Any broadband connection"),
], [1.1, 3.0, 2.6])
P("B. Modest server for a future shared version (about 50 students, PostgreSQL)", bold=True)
table(["Part", "Minimum", "Recommended"], [
    ("CPU", "1 virtual CPU", "2 virtual CPUs"),
    ("RAM", "1 GB (2 app workers about 200 MB, PostgreSQL about 250 MB, system the rest)", "2 to 4 GB"),
    ("Disk", "10 GB SSD", "20 GB SSD plus space for daily backups"),
    ("Network", "10 Mbit/s, public address, HTTPS", "100 Mbit/s with a reverse proxy (for example nginx) for HTTPS"),
    ("Other", "A login system must be added first, because the app has no accounts yet.", "Automatic backups of the database"),
], [1.1, 3.0, 2.6])

doc.save(OUT)
print("saved", OUT)
