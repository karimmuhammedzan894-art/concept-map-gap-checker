"""Draws the design diagrams for the assignment (matplotlib only):
  docs/diagrams/dfd_level0.png     DFD level 0 (context diagram), Gane-Sarson notation
  docs/diagrams/dfd_level1.png     DFD level 1, Gane-Sarson notation
  docs/diagrams/flow_answer.png    flowchart: answering a quiz question
  docs/diagrams/flow_import.png    flowchart: importing Markdown notes
Run: python docs/build/make_diagrams.py   (needs matplotlib)
Everything is placed by hand in inches, 1 unit = 1 inch.
The steps follow app/services/study_service.py, graph_service.py, app/parsers/markdown_parser.py
and app/algorithms/*.py."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

OUT = Path(__file__).resolve().parent.parent / "diagrams"
OUT.mkdir(exist_ok=True)
matplotlib.rcParams["font.family"] = ["Arial", "Helvetica", "DejaVu Sans"]
# Muted "printed textbook" colours: brick red = input, olive green = output, ochre = storage.
INK = "#222222"
IN_C, OUT_C, STORE_C, GREY = "#9a3324", "#4f6f2a", "#a8701c", "#666666"
FILL = {"input": "#f5e4df", "output": "#e8eedc", "process": "#f1f1ef", "storage": "#f6ead2",
        "decision": "#faf3d9", "term": "#ffffff", "entity": "#f5e4df", "store": "#f6ead2"}


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.set_aspect("equal"); ax.axis("off")
    return fig, ax


def label(ax, x, y, text, size=9, ha="center", va="center", color=INK, weight="normal", style="normal", bg=None):
    ax.text(x, y, text, ha=ha, va=va, fontsize=size, color=color, fontweight=weight, fontstyle=style, linespacing=1.25,
            bbox=dict(fc=bg, ec="none", pad=1.2) if bg else None, zorder=6)


def arrow(ax, pts, color=INK, text=None, tpos=None, tsize=8.2, lw=1.5, dashed=False, tha="center", head=True):
    xs, ys = zip(*pts)
    ls = (0, (4, 3)) if dashed else "-"
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, zorder=2, solid_capstyle="butt")
    last = pts[-2:]
    if head:
        ax.annotate("", xy=last[1], xytext=last[0], arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0,
                                                                      mutation_scale=13), zorder=3)
    else:
        ax.plot([last[0][0], last[1][0]], [last[0][1], last[1][1]], color=color, lw=lw, ls=ls, zorder=2)
    if text:
        tx, ty = tpos if tpos else ((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2)
        label(ax, tx, ty, text, size=tsize, color=color, ha=tha, bg="white")


# ------------------------------------------------------------------ Gane-Sarson shapes
def entity(ax, cx, cy, w, h, text, dashed=False):
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc=FILL["entity"], ec=INK, lw=1.6, ls="--" if dashed else "-", zorder=4))
    label(ax, cx, cy, text, size=9.5, weight="bold")


def process(ax, cx, cy, w, h, pid, text):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.14", fc=FILL["process"], ec=INK, lw=1.7, zorder=4))
    top = cy + h / 2 - 0.3
    ax.plot([cx - w / 2, cx + w / 2], [top, top], color=INK, lw=1.2, zorder=5)
    label(ax, cx, top + 0.15, pid, size=8.5, weight="bold", color=GREY)
    label(ax, cx, (cy - h / 2 + top) / 2, text, size=9.5, weight="bold")


def store(ax, cx, cy, w, h, sid, text):
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    ax.add_patch(Rectangle((x0, y0), w, h, fc=FILL["store"], ec="none", zorder=3))
    ax.plot([x0, x1], [y1, y1], color=INK, lw=1.7, zorder=5); ax.plot([x0, x1], [y0, y0], color=INK, lw=1.7, zorder=5)
    ax.plot([x0, x0], [y0, y1], color=INK, lw=1.7, zorder=5); ax.plot([x0 + 0.55, x0 + 0.55], [y0, y1], color=INK, lw=1.2, zorder=5)
    label(ax, x0 + 0.275, cy, sid, size=8.5, weight="bold", color=GREY)
    label(ax, (x0 + 0.55 + x1) / 2, cy, text, size=9.5, weight="bold")


def legend_dfd(ax, x, y):
    items = [("Input flow (data entered by the user)", IN_C), ("Output flow (data shown to the user)", OUT_C),
             ("Storage flow (data read from or written to files)", STORE_C), ("Internal flow between processes", GREY)]
    for i, (t, c) in enumerate(items):
        yy = y - i * 0.26
        ax.plot([x, x + 0.45], [yy, yy], color=c, lw=2.2)
        label(ax, x + 0.55, yy, t, size=8, ha="left")


# ================================================================== DFD level 0
def dfd0():
    W, H = 10.6, 5.6
    fig, ax = canvas(W, H)
    label(ax, 0.3, H - 0.3, "DFD level 0 (context diagram), Gane-Sarson notation", size=12, ha="left", weight="bold")
    entity(ax, 1.3, 3.1, 1.8, 2.6, "Student /\nteacher")
    process(ax, 5.4, 3.1, 3.0, 2.6, "0", "Concept Map &\nGap Checker")
    entity(ax, 9.35, 3.1, 2.0, 1.3, "LLM service\n(optional)", dashed=True)
    # student -> system (input)
    arrow(ax, [(2.2, 3.95), (3.9, 3.95)], IN_C, "notes, graph edits", (3.05, 4.13))
    arrow(ax, [(2.2, 3.5), (3.9, 3.5)], IN_C, "answers + confidence", (3.05, 3.68))
    arrow(ax, [(2.2, 3.05), (3.9, 3.05)], IN_C, "requests: question,\nreport, explain", (3.05, 3.31))
    # system -> student (output)
    arrow(ax, [(3.9, 2.6), (2.2, 2.6)], OUT_C, "map with status colours", (3.05, 2.78))
    arrow(ax, [(3.9, 2.2), (2.2, 2.2)], OUT_C, "question, reason, result", (3.05, 2.38))
    arrow(ax, [(3.9, 1.8), (2.2, 1.8)], OUT_C, "gap report, explanations", (3.05, 1.98))
    # system <-> LLM (optional)
    arrow(ax, [(6.9, 3.4), (8.35, 3.4)], GREY, "concept titles +\ndescriptions", (7.62, 3.85), dashed=True)
    arrow(ax, [(8.35, 2.8), (6.9, 2.8)], GREY, "plain-language\ntext", (7.62, 2.4), dashed=True)
    label(ax, 9.35, 2.0, "only titles and descriptions\nare sent, never answers", size=7.8, style="italic", color=GREY)
    legend_dfd(ax, 0.4, 0.95)
    fig.savefig(OUT / "dfd_level0.png", dpi=200, facecolor="white")
    plt.close(fig)


# ================================================================== DFD level 1
def dfd1():
    W, H = 14.8, 9.6
    fig, ax = canvas(W, H)
    label(ax, 0.3, H - 0.3, "DFD level 1, Gane-Sarson notation", size=12, ha="left", weight="bold")
    entity(ax, 1.2, 5.0, 1.5, 7.4, "Student /\nteacher")
    process(ax, 5.0, 8.0, 3.0, 1.3, "1.0", "Import and\nmanage graphs")
    process(ax, 5.0, 5.8, 3.0, 1.3, "2.0", "Quiz and\ncheck answers")
    process(ax, 5.0, 3.6, 3.0, 1.3, "3.0", "Calculate mastery,\nsuspicion and gaps")
    process(ax, 5.0, 1.5, 3.0, 1.6, "4.0", "Explain notes\nand concepts")
    store(ax, 10.8, 8.0, 3.2, 0.8, "D1", "Graphs")
    store(ax, 11.4, 4.7, 2.6, 0.8, "D2", "Attempts")
    store(ax, 9.3, 0.95, 2.8, 0.8, "D3", "Explanation cache")
    entity(ax, 13.3, 1.8, 2.0, 1.1, "LLM service\n(optional)", dashed=True)

    # student <-> processes: one pair of horizontal arrows per process
    arrow(ax, [(1.95, 8.35), (3.5, 8.35)], IN_C, "notes,\ngraph edits", (2.72, 8.78))
    arrow(ax, [(3.5, 7.75), (1.95, 7.75)], OUT_C, "import result,\nwarnings", (2.72, 7.32))
    arrow(ax, [(1.95, 6.15), (3.5, 6.15)], IN_C, "answer,\nconfidence", (2.72, 6.58))
    arrow(ax, [(3.5, 5.55), (1.95, 5.55)], OUT_C, "question, reason,\nresult", (2.72, 5.1))
    arrow(ax, [(1.95, 3.95), (3.5, 3.95)], IN_C, "map / report\nrequest", (2.72, 4.38))
    arrow(ax, [(3.5, 3.35), (1.95, 3.35)], OUT_C, "statuses, mastery,\ngap report", (2.72, 2.92))
    arrow(ax, [(1.95, 1.95), (3.5, 1.95)], IN_C, "explain\nrequest", (2.72, 2.38))
    arrow(ax, [(3.5, 1.2), (1.95, 1.2)], OUT_C, "explanation", (2.72, 0.95))
    # 1.0 <-> D1
    arrow(ax, [(6.5, 8.2), (9.2, 8.2)], STORE_C, "save graph", (7.85, 8.42))
    arrow(ax, [(9.2, 7.8), (6.5, 7.8)], STORE_C, "load graph", (7.85, 7.58))
    # 2.0 -> D1 (questions), 2.0 -> D2 (new attempt)
    arrow(ax, [(6.5, 6.2), (9.5, 6.2), (9.5, 7.6)], STORE_C, "read questions", (8.0, 6.42))
    arrow(ax, [(6.5, 5.4), (11.0, 5.4), (11.0, 5.1)], STORE_C, "save new attempt", (8.4, 5.62))
    # 3.0 reads D2 and D1, and feeds 2.0 and 4.0
    arrow(ax, [(10.1, 4.3), (8.5, 4.3), (8.5, 3.9), (6.5, 3.9)], STORE_C, "read attempts", (9.3, 4.55))
    arrow(ax, [(12.4, 8.0), (13.5, 8.0), (13.5, 3.25), (6.5, 3.25)], STORE_C, "read graph", (10.7, 3.43))
    arrow(ax, [(5.0, 4.25), (5.0, 5.15)], GREY, "priorities,\nstatuses", (5.95, 4.7))
    arrow(ax, [(5.0, 2.95), (5.0, 2.3)], GREY, "statuses, weak spots", (6.55, 2.62))
    # 4.0 <-> D3, LLM
    arrow(ax, [(6.5, 1.15), (7.9, 1.15)], STORE_C, None)
    arrow(ax, [(7.9, 0.85), (6.5, 0.85)], STORE_C, None)
    label(ax, 7.2, 0.5, "save / load\ncached text", size=7.8, color=STORE_C, bg="white")
    arrow(ax, [(6.5, 1.95), (12.3, 1.95)], GREY, "concept titles + descriptions", (9.9, 2.17), dashed=True)
    arrow(ax, [(12.3, 1.65), (6.5, 1.65)], GREY, "plain-language text", (11.3, 1.43), dashed=True)
    label(ax, 14.0, 9.0, "Deleting a graph, or importing over it, also clears its attempts (flow 1.0 to D2 not drawn).",
          size=7.6, style="italic", color=GREY, ha="right")
    legend_dfd(ax, 10.95, 0.9)
    fig.savefig(OUT / "dfd_level1.png", dpi=200, facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ flowchart shapes
def box(ax, cx, cy, w, h, text, kind, size=9.5):
    f = FILL[kind]
    if kind == "term":
        ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h / 2}", fc=f, ec=INK, lw=1.6, zorder=4))
    elif kind in ("input", "output"):
        d = 0.32
        ax.add_patch(Polygon([(cx - w / 2 + d, cy + h / 2), (cx + w / 2 + d, cy + h / 2), (cx + w / 2 - d, cy - h / 2), (cx - w / 2 - d, cy - h / 2)],
                             closed=True, fc=f, ec=INK, lw=1.6, zorder=4))
    elif kind == "decision":
        ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)], closed=True, fc=f, ec=INK, lw=1.6, zorder=4))
    elif kind == "storage":                        # cylinder = stored data
        e = 0.11
        ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + e), w, h - 2 * e, fc=f, ec="none", zorder=3))
        ax.add_patch(Ellipse((cx, cy - h / 2 + e), w, 2 * e, fc=f, ec=INK, lw=1.6, zorder=3))
        ax.add_patch(Ellipse((cx, cy + h / 2 - e), w, 2 * e, fc=f, ec=INK, lw=1.6, zorder=4))
        ax.plot([cx - w / 2, cx - w / 2], [cy - h / 2 + e, cy + h / 2 - e], color=INK, lw=1.6, zorder=4)
        ax.plot([cx + w / 2, cx + w / 2], [cy - h / 2 + e, cy + h / 2 - e], color=INK, lw=1.6, zorder=4)
    else:
        ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc=f, ec=INK, lw=1.6, zorder=4))
    label(ax, cx, cy, text, size=size)


def legend_flow_row(ax, x, y):
    kinds = [("input", "Input"), ("process", "Processing"), ("storage", "Storage"), ("output", "Output"), ("decision", "Decision")]
    for i, (k, t) in enumerate(kinds):
        xx = x + i * 1.55
        ax.add_patch(Rectangle((xx, y - 0.13), 0.42, 0.26, fc=FILL[k], ec=INK, lw=1.2))
        label(ax, xx + 0.52, y, t, size=8.5, ha="left")


def role(ax, x, y, text, color):
    label(ax, x, y, text, size=7.8, color=color, weight="bold", ha="left")


# ================================================================== flowchart: answer a question
def flow_answer():
    W, H = 8.8, 13.6
    fig, ax = canvas(W, H)
    label(ax, 0.3, H - 0.3, "Flowchart: answering a quiz question", size=12, ha="left", weight="bold")
    legend_flow_row(ax, 0.3, H - 0.8)
    X = 3.6
    W1, H1 = 4.8, 0.78
    ys = {"start": 12.35, "pick": 11.3, "show": 10.2, "enter": 9.1, "check": 8.0, "save": 6.85, "mast": 5.65, "dec": 4.4,
          "yes": 3.15, "no": 3.15, "res": 1.95, "cont": 0.9}
    box(ax, X, ys["start"], 1.5, 0.5, "Start", "term")
    box(ax, X, ys["pick"], W1, H1, "Pick the next question: mastery, suspicion and\npriority of every node; take the top node;\nnever the same question twice in a row", "process", 8.8)
    box(ax, X, ys["show"], 3.9, 0.62, "Show the question and\nwhy it was chosen", "output")
    box(ax, X, ys["enter"], 3.9, 0.62, "Enter the answer and\nconfidence (1 to 5)", "input")
    box(ax, X, ys["check"], W1, H1, "Check the answer: exact option, text with\ntypo tolerance and keywords, or self-mark", "process", 8.8)
    box(ax, X, ys["save"], W1, 1.0, "Save the attempt (correct, confidence, time)\nin the attempts file", "storage", 8.8)
    box(ax, X, ys["mast"], W1, H1, "Recompute mastery: weight by correctness and\nconfidence, older attempts count less", "process", 8.8)
    box(ax, X, ys["dec"], 2.7, 1.1, "Answer\ncorrect?", "decision")
    box(ax, 1.5, ys["yes"], 2.5, 0.85, "Give partial credit to\ndirect prerequisites", "process", 8.3)
    box(ax, 5.9, ys["no"], 2.8, 0.85, "Raise suspicion on prerequisites\nup to 2 steps back (BFS)", "process", 8.3)
    box(ax, X, ys["res"], 3.9, 0.62, "Show the result and recolour\nthe map and the report", "output")
    box(ax, X, ys["cont"], 1.9, 0.6, "Continue?", "decision")
    seq = ["start", "pick", "show", "enter", "check", "save", "mast", "dec"]
    half = {"start": 0.25, "pick": H1 / 2, "show": 0.31, "enter": 0.31, "check": H1 / 2, "save": 0.5, "mast": H1 / 2, "dec": 0.55}
    for a, b in zip(seq[:-1], seq[1:]):
        arrow(ax, [(X, ys[a] - half[a]), (X, ys[b] + half[b])], INK)
    arrow(ax, [(X - 1.35, ys["dec"]), (1.5, ys["dec"]), (1.5, ys["yes"] + 0.43)], INK, "Yes", (2.2, ys["dec"] + 0.2))
    arrow(ax, [(X + 1.35, ys["dec"]), (5.9, ys["dec"]), (5.9, ys["no"] + 0.43)], INK, "No", (5.0, ys["dec"] + 0.2))
    arrow(ax, [(1.5, ys["yes"] - 0.43), (1.5, 2.5), (X - 0.9, 2.5), (X - 0.9, ys["res"] + 0.31)], INK)
    arrow(ax, [(5.9, ys["no"] - 0.43), (5.9, 2.5), (X + 0.9, 2.5), (X + 0.9, ys["res"] + 0.31)], INK)
    arrow(ax, [(X, ys["res"] - 0.31), (X, ys["cont"] + 0.3)], INK)
    arrow(ax, [(X + 0.95, ys["cont"]), (8.3, ys["cont"]), (8.3, ys["pick"]), (X + W1 / 2, ys["pick"])], INK, "Yes", (7.4, ys["cont"] + 0.2))
    box(ax, 1.2, ys["cont"], 1.3, 0.45, "End", "term")
    arrow(ax, [(X - 0.95, ys["cont"]), (1.2 + 0.65, ys["cont"])], INK, "No", (2.6, ys["cont"] + 0.2))
    for k, t, c in (("show", "OUTPUT", OUT_C), ("enter", "INPUT", IN_C), ("check", "PROCESSING", GREY), ("save", "STORAGE", STORE_C),
                    ("mast", "PROCESSING", GREY)):
        role(ax, 6.45, ys[k], t, c)
    role(ax, 6.45, ys["res"] + 0.0, "OUTPUT", OUT_C)
    fig.savefig(OUT / "flow_answer.png", dpi=200, facecolor="white")
    plt.close(fig)


# ================================================================== flowchart: import notes
def flow_import():
    W, H = 10.2, 13.8
    fig, ax = canvas(W, H)
    label(ax, 0.3, H - 0.3, "Flowchart: importing Markdown notes", size=12, ha="left", weight="bold")
    legend_flow_row(ax, 0.3, H - 0.8)
    X, RX = 3.7, 7.35
    w1, h1 = 4.6, 0.78
    ys = {"start": 12.55, "inp": 11.5, "parse": 10.4, "d1": 9.2, "req": 7.9, "d2": 6.7, "d3": 5.3, "save": 3.8, "out": 2.55, "end": 1.3}
    box(ax, X, ys["start"], 1.5, 0.5, "Start", "term")
    box(ax, X, ys["inp"], 4.0, 0.7, "Enter the Markdown notes (and an optional\ntitle and a policy for missing concepts)", "input", 8.8)
    box(ax, X, ys["parse"], w1, h1 + 0.1, "Parse the notes: ## headings become nodes,\nrequires: lines become links, Q: / A: lines\nbecome questions", "process", 8.8)
    box(ax, X, ys["d1"], 2.6, 1.0, "Any concepts\nfound?", "decision", 9)
    box(ax, X, ys["req"], w1, h1, "Check the requires: names. Unknown names\nare listed and skipped or created as empty nodes", "process", 8.8)
    box(ax, X, ys["d2"], 2.6, 1.0, "Cycle in\nrequires?", "decision", 9)
    box(ax, X, ys["d3"], 3.4, 1.2, "Missing concepts and\npolicy is \"ask\"?", "decision", 9)
    box(ax, X, ys["save"], w1, 1.15, "Save the graph (new graph, or replace the nodes,\nlinks and questions of an existing one and\nclear its attempts)", "storage", 8.6)
    box(ax, X, ys["out"], 4.0, 0.62, "Show \"Imported\" with the warnings;\nopen the map", "output")
    box(ax, X, ys["end"], 1.5, 0.5, "End", "term")
    box(ax, RX, ys["d1"], 2.6, 0.62, "Error: no concepts found", "output", 8.6)
    box(ax, RX, ys["d2"], 2.6, 0.62, "Error: show the cycle", "output", 8.6)
    box(ax, RX, ys["d3"], 2.6, 0.62, "Show the missing concepts;\nnothing is saved", "output", 8.3)
    arrow(ax, [(X, ys["start"] - 0.25), (X, ys["inp"] + 0.35)], INK)
    arrow(ax, [(X, ys["inp"] - 0.35), (X, ys["parse"] + 0.43)], INK)
    arrow(ax, [(X, ys["parse"] - 0.43), (X, ys["d1"] + 0.5)], INK)
    arrow(ax, [(X, ys["d1"] - 0.5), (X, ys["req"] + 0.39)], INK, "Yes", (X + 0.35, ys["d1"] - 0.72), tha="left")
    arrow(ax, [(X, ys["req"] - 0.39), (X, ys["d2"] + 0.5)], INK)
    arrow(ax, [(X, ys["d2"] - 0.5), (X, ys["d3"] + 0.6)], INK, "No", (X + 0.35, ys["d2"] - 0.72), tha="left")
    arrow(ax, [(X, ys["d3"] - 0.6), (X, ys["save"] + 0.575)], INK, "No", (X + 0.35, ys["d3"] - 0.82), tha="left")
    arrow(ax, [(X, ys["save"] - 0.575), (X, ys["out"] + 0.31)], INK)
    arrow(ax, [(X, ys["out"] - 0.31), (X, ys["end"] + 0.25)], INK)
    left = RX - 1.3 - 0.32 + 0.0                    # left edge of the error outputs (parallelogram corner)
    arrow(ax, [(X + 1.3, ys["d1"]), (left + 0.25, ys["d1"])], INK, "No", (X + 1.75, ys["d1"] + 0.2))
    arrow(ax, [(X + 1.3, ys["d2"]), (left + 0.25, ys["d2"])], INK, "Yes", (X + 1.75, ys["d2"] + 0.2))
    arrow(ax, [(X + 1.7, ys["d3"]), (left + 0.25, ys["d3"])], INK, "Yes", (X + 2.1, ys["d3"] + 0.2))
    xr = 9.7                                         # the three right-hand outputs all end in "End"
    for k in ("d1", "d2", "d3"):
        ax.plot([RX + 1.3 + 0.32, xr], [ys[k], ys[k]], color=INK, lw=1.5, zorder=2)
    ax.plot([xr, xr], [ys["d3"], ys["d1"]], color=INK, lw=1.5, zorder=2)
    arrow(ax, [(xr, ys["d3"]), (xr, ys["end"]), (X + 0.75, ys["end"])], INK)
    for k, t, c in (("inp", "INPUT", IN_C), ("parse", "PROCESSING", GREY), ("req", "PROCESSING", GREY), ("save", "STORAGE", STORE_C),
                    ("out", "OUTPUT", OUT_C)):
        role(ax, 0.2, ys[k] + (0.0), t, c)
    fig.savefig(OUT / "flow_import.png", dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    dfd0(); dfd1(); flow_answer(); flow_import()
    print("saved to", OUT)
