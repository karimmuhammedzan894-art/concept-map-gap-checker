"""Builds docs/Assignment_11.2B.docx.
Run: python docs/build/make_docx.py   (needs python-docx; run make_erd.py first for docs/erd.png)
The data dictionary and the validation tables are generated from the same COLUMNS data,
so they cannot disagree with each other. db/schema.sql is written to match them."""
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
OUT = DOCS / "Assignment_11.2B.docx"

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
    st.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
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


def figure(path, caption, width_cm=16):
    """Picture (about 16 cm wide) with a numbered caption. The picture stays on the same page as its caption."""
    FIG[0] += 1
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


def table(headers, rows, widths, font=9.5, header_fill="1F3A5F"):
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
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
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
        el.set(qn("w:color"), "8A94A6")
        borders.append(el)
    tblPr.append(borders)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def new_section(landscape):
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    w, h = s.page_width, s.page_height
    if landscape and w < h or (not landscape and w > h):
        s.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        s.page_width, s.page_height = h, w
    s.left_margin = s.right_margin = Inches(0.7 if landscape else 0.9)
    s.top_margin = s.bottom_margin = Inches(0.7 if landscape else 0.8)
    return s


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

# ================================================================ TITLE
t = doc.add_paragraph()
r = t.add_run("Assignment 11.2B")
r.bold = True
r.font.size = Pt(24)
r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
t2 = doc.add_paragraph()
r = t2.add_run("Concept Map & Gap Checker")
r.font.size = Pt(16)
P("Prototype, database design, benefits and limits, and requirements", italic=True)
P("Name: ______________________    Class: ____________    Date: ______________")
P("Concept Map & Gap Checker is a web app. It turns a topic into a graph of concepts and prerequisites, "
  "asks check questions, and shows which concepts the student knows and where the gaps are. "
  "The app already runs and stores its data in JSON files. A PostgreSQL database will be connected later. "
  "This document describes the real screens of the app and the planned database.")

H("Where to find each marking point", 2)
table(["Rubric line", "Section"], [
    ("Task 1: develops input form", "1.1 Input form"),
    ("Task 1: develops output form", "1.2 Output form"),
    ("Task 1: develops prototype of main page", "1.3 Main page prototype"),
    ("Task 2: creates an ERD", "2.1 ERD"),
    ("Task 2: creates relationships between entities", "2.2 Relationships between entities"),
    ("Task 2: indicates the attributes", "2.3 Attributes"),
    ("Task 2: creates a Data Dictionary", "2.4 Data Dictionary"),
    ("Task 2: uses suitable data types in each column", "2.5 Data types (and the Data type column in 2.4)"),
    ("Task 2: defines the validation types for each column", "2.6 Validation types"),
    ("Task 2: explains the relationships between tables", "2.7 Explanation of the relationships"),
    ("Task 3-4: writes down benefits", "Task 3-4, Benefits of the future system"),
    ("Task 3-4: writes down limits", "Task 3-4, Limits of the future system"),
    ("Task 5: defines software requirements", "Task 5, Software requirements"),
    ("Task 5: defines hardware requirements", "Task 5, Hardware requirements"),
], [3.6, 3.1])

# ================================================================ TASK 1
H("Task 1. Prototype", 1)
P("The prototype is the working app. All screens are in one page with five tabs: Graphs, Map, Quiz, Report, Explain. "
  "The names below are the labels shown in the app.")

# ---- 1.1
H("1.1 Input form", 2)
P("The app has three places where the user enters data. Two are on the main page, one is in the Quiz tab.")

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
figure(SHOTS / "03_answer_form.png", "Input form: a check question with answer options and the confidence selector (1 to 5). The reason for the question is shown above it.")

# ---- 1.2
H("1.2 Output form", 2)
P("The app shows results in three places: the concept map, the gap report and the Explain screen.")

H("A. Concept map (Map tab)", 3)
P("The graph is drawn from top to bottom. A prerequisite is above the concept that needs it. "
  "The colour shows the knowledge level of each node. The size shows its importance.")
table(["Visual element", "Meaning"], [
    ("Green node", "Mastered: mastery 80% or more."),
    ("Yellow node", "Medium: mastery from 60% to 80%."),
    ("Red node", "Gap: mastery below 60%."),
    ("Grey node", "Unchecked: no attempts yet."),
    ("Dashed orange border", "Suspected: the student made a mistake in a concept that depends on this one, so this node may be the root cause."),
    ("Blue border", "Selected node, or the node of the current question."),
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

# ---- 1.3
H("1.3 Main page prototype", 2)
P("The main page is the tab \"Graphs\". It opens first. From here the user creates, opens, exports or deletes a graph.")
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
    ("A confident mistake counts more. ", "A wrong answer with confidence 5 weighs 1.6, with confidence 1 it weighs 0.8. A correct guess (confidence 1) weighs 0.55 and a sure correct answer 1.15. Dangerous false beliefs show up quickly."),
    ("Old results fade. ", "The weight of an attempt is halved every 14 days, so the map shows what the student knows now, not what they knew a month ago."),
    ("It tells where to start. ", "The gap report lists root gaps (weak concepts whose prerequisites are mastered) and a review order, so the student does not have to guess."),
    ("A graph can be made fast from notes. ", "A Markdown file with ## headings, requires: lines and Q:/A: lines becomes a graph with questions. The same format can be exported back, which also works as a backup."),
    ("It protects the graph from logical errors. ", "A link that would create a cycle is refused and the cycle is shown in red. A study order (topological sort) always exists."),
    ("Short answers are checked fairly. ", "Case, ё/е and punctuation are ignored, and small typos are accepted (Levenshtein distance 1 or 2). Keywords allow different correct wordings."),
    ("The data stays on the student's computer. ", "The data is saved in local JSON files. There is no account, no database server to install, and nothing is sent to other people. Writes are atomic, so a crash does not damage a file."),
    ("The database can be changed later. ", "Services use only the repository interfaces, so PostgreSQL can replace JSON in one place (dependencies.py) without changing the algorithms or the API."),
    ("It explains the notes. ", "The Explain tab lists the root concepts, the key concepts, the longest chain of dependencies and a study order with one line per concept. For one concept it shows what to learn first, what it unlocks, the questions the student missed and one next step. It works without internet; an optional AI mode only rewrites the text in plain words."),
    ("It is tested. ", f"{TEST_COUNT} automated tests cover the algorithms, the Markdown parser, the Explain logic and the API."),
])
H("Limits of the future system", 2)
bullets([
    ("Questions must be written by hand. ", "There is no AI generation yet. The student or teacher must write the questions or the notes. The GraphGenerator interface is only a placeholder."),
    ("JSON storage does not scale. ", "Each save rewrites a whole graph file, and every mastery request reads all attempts of the graph. This is fine for one student, but not for many users or for very large graphs. Only one server process should use the data folder at a time."),
    ("There are no accounts. ", "There is no login, so all data belongs to one user. Anyone who can open the web address can read and delete the graphs. The server should only listen on 127.0.0.1."),
    ("The mastery formula is a heuristic. ", "The weights, the 14-day half-life and the thresholds 0.6 and 0.8 were chosen by the author. They have not been tested on real students."),
    ("Answer checking is shallow. ", "A short answer is compared by words and typos, not by meaning. A correct answer in different words can be marked wrong, and an answer with all keywords in a wrong sentence can be marked right. Self check depends on the honesty of the student."),
    ("A graph must have no cycles. ", "Concepts that need each other cannot be modelled. Real topics sometimes have such loops, and the user must break them."),
    ("It needs internet for the map. ", "Cytoscape.js and dagre are loaded from a CDN. Without internet the map does not draw."),
    ("English only, tested on one system. ", "The interface is in English only. The layout is made for a laptop screen and shrinks to a phone width. The app was run and tested only on macOS with Chrome."),
    ("History is lost on some actions. ", "Importing Markdown into an existing graph replaces its content and clears its attempts. In the JSON version, deleting a node leaves orphan attempts that are ignored."),
    ("No automatic tests for the web page. ", f"The {TEST_COUNT} tests cover the server only. The screens were checked by hand."),
    ("The AI explanation is optional and sends data out. ", "The AI rewrite needs an API key and internet. It sends only concept titles and descriptions to an outside service, never the answer history. Without a key the app shows the built-in text (basic mode)."),
])

# ================================================================ TASK 5
H("Task 5. Software and hardware requirements", 1)
P("The numbers for hardware are estimates. They are based on one measurement on a Mac: the server process used about 56 MB of RAM "
  "after the first request with the two demo graphs. The data is small: the demo graph files are 15 KB and 23 KB, "
  "one attempt takes about 0.2 KB in a JSON file, and the project with its virtual environment is about 37 MB.", italic=True)

H("Software requirements", 2)
table(["Item", "Requirement"], [
    ("Operating system", "Windows 10 or 11, macOS 12 or newer, or a current Linux (for example Ubuntu 22.04). It was developed and run on macOS (Darwin 25.6). Windows and Linux were not tested."),
    ("Python", "Python 3.11 or newer. Tested with Python 3.12."),
    ("fastapi", "requirements.txt: >=0.110. Installed in testing: 0.165.0. Web framework and API."),
    ("uvicorn[standard]", "requirements.txt: >=0.29. Installed in testing: 0.54.0. Web server."),
    ("pydantic", "requirements.txt: >=2.6. Installed in testing: 2.14.4. Data models and validation."),
    ("python-dotenv", "requirements.txt: >=1.0. Installed in testing: 1.2.4. Reads the .env settings file."),
    ("pytest", "requirements.txt: >=8.0. Installed in testing: 9.2.0. Runs the automatic tests."),
    ("httpx", "requirements.txt: >=0.27. Installed in testing: 0.28.1. Needed by the FastAPI test client."),
    ("Browser", "A current Chrome, Edge, Firefox or Safari with JavaScript modules. Tested in Chrome."),
    ("Front-end libraries (CDN)", "Cytoscape.js 3.30.2, dagre 0.8.5, cytoscape-dagre 2.5.0. They are loaded from cdn.jsdelivr.net, so the first page load needs internet."),
    ("Tools", "pip (or uv) to install the libraries. Git is optional."),
    ("Future database", "PostgreSQL 14 or newer (15 or 16 recommended). It will also need SQLAlchemy 2.x and a driver such as psycopg 3. These are not in requirements.txt yet."),
], [1.8, 4.9])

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
