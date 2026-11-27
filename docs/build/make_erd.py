"""Draws docs/erd.png (the ERD) with matplotlib. Same content as docs/erd.mmd.
Run: python docs/build/make_erd.py   (needs matplotlib)"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent.parent / "erd.png"
W, ROW, HEAD = 4.3, 0.42, 0.6

TABLES = {
    "graphs": ("#3b6ea5", [
        ("PK", "id", "VARCHAR(64)"), ("", "title", "VARCHAR(200)"),
        ("", "description", "TEXT"), ("", "created_at", "TIMESTAMPTZ")]),
    "nodes": ("#2e8b57", [
        ("PK", "id", "VARCHAR(64)"), ("FK", "graph_id", "VARCHAR(64)"),
        ("", "title", "VARCHAR(200)"), ("", "description", "TEXT"),
        ("", "importance", "SMALLINT  (1-5)")]),
    "edges": ("#c97b1a", [
        ("PK,FK", "graph_id", "VARCHAR(64)"), ("PK,FK", "source", "VARCHAR(64)"),
        ("PK,FK", "target", "VARCHAR(64)")]),
    "questions": ("#8a4fa3", [
        ("PK", "id", "VARCHAR(64)"), ("FK", "node_id", "VARCHAR(64)"),
        ("", "type", "VARCHAR(20)"), ("", "text", "TEXT"), ("", "options", "JSONB"),
        ("", "correct_answer", "TEXT"), ("", "keywords", "JSONB")]),
    "attempts": ("#b8423a", [
        ("PK", "id", "VARCHAR(64)"), ("FK", "graph_id", "VARCHAR(64)"),
        ("FK", "question_id", "VARCHAR(64)"), ("FK", "node_id", "VARCHAR(64)"),
        ("", "correct", "BOOLEAN"), ("", "confidence", "SMALLINT  (1-5)"),
        ("", "timestamp", "TIMESTAMPTZ")]),
}
# left x, top y of every table
POS = {"graphs": (8.0, 11.6), "nodes": (7.2, 7.9), "edges": (0.7, 7.9),
       "questions": (13.6, 7.9), "attempts": (7.2, 3.4)}

fig, ax = plt.subplots(figsize=(16, 10))
ax.set_xlim(0, 20); ax.set_ylim(-0.6, 12.2); ax.axis("off")


def height(name):
    return HEAD + ROW * len(TABLES[name][1])


def draw_table(name):
    color, rows = TABLES[name]
    x, top = POS[name]
    h = height(name)
    ax.add_patch(Rectangle((x, top - h), W, h, fc="white", ec="#333", lw=1.6, zorder=2))
    ax.add_patch(Rectangle((x, top - HEAD), W, HEAD, fc=color, ec="#333", lw=1.6, zorder=3))
    ax.text(x + W / 2, top - HEAD / 2, name, ha="center", va="center", color="white",
            fontsize=13, fontweight="bold", zorder=4)
    for i, (key, col, typ) in enumerate(rows):
        y = top - HEAD - ROW * (i + 0.5)
        if i:
            ax.plot([x, x + W], [y + ROW / 2] * 2, color="#ddd", lw=0.8, zorder=3)
        ax.text(x + 0.12, y, key, fontsize=8.5, color=color, fontweight="bold", va="center", zorder=4)
        ax.text(x + 0.95, y, col, fontsize=9.5, va="center", zorder=4,
                fontweight="bold" if "PK" in key else "normal")
        ax.text(x + W - 0.12, y, typ, fontsize=8.5, color="#555", va="center", ha="right", zorder=4)


def box(name):
    x, top = POS[name]
    return x, x + W, top - height(name), top   # left, right, bottom, top


def line(points, label=None, label_at=None, ends=("1", "N"), end_pos=None, color="#222"):
    xs, ys = zip(*points)
    ax.plot(xs, ys, color=color, lw=1.6, zorder=1)
    if label and label_at:
        ax.text(*label_at, label, fontsize=9, ha="center", va="center", style="italic", zorder=5,
                bbox=dict(fc="white", ec="none", pad=1.5))
    if end_pos:
        for txt, (px, py) in zip(ends, end_pos):
            ax.text(px, py, txt, fontsize=11, fontweight="bold", ha="center", va="center", zorder=5,
                    bbox=dict(fc="white", ec="none", pad=1))


for t in TABLES:
    draw_table(t)

g, n, e, q, a = (box(k) for k in ("graphs", "nodes", "edges", "questions", "attempts"))
gx = g[0] + W / 2                      # centre x of graphs and nodes (they are aligned)
nx = n[0] + W / 2

# graphs 1 --- N nodes
line([(nx + 0.8, g[2]), (nx + 0.8, n[3])], "contains", (nx + 0.8, (g[2] + n[3]) / 2),
     end_pos=[(nx + 0.8, g[2] - 0.22), (nx + 0.8, n[3] + 0.22)])
# graphs 1 --- N edges (elbow to the left)
ey = e[3]
line([(g[0], g[3] - 1.2), (e[0] + W / 2, g[3] - 1.2), (e[0] + W / 2, ey)],
     "contains", ((g[0] + e[0] + W / 2) / 2 + 0.3, g[3] - 1.2),
     end_pos=[(g[0] - 0.25, g[3] - 1.2), (e[0] + W / 2, ey + 0.25)])
# nodes 1 --- N edges, two lines (source and target)
for dy, lab in ((-0.9, "source"), (-1.7, "target")):
    y = n[3] + dy
    line([(n[0], y), (e[1], y)], lab, ((n[0] + e[1]) / 2, y + 0.2),
         end_pos=[(n[0] - 0.25, y), (e[1] + 0.25, y)])
ax.text(e[0] + W / 2, e[2] - 0.75, "Node to Node is M:N\nthrough the junction table edges.\n"
        "source = prerequisite node,\ntarget = dependent node",
        ha="center", va="center", fontsize=9.5, color="#c97b1a", fontweight="bold")
# nodes 1 --- N questions
y = n[3] - 1.0
line([(n[1], y), (q[0], y)], "has", ((n[1] + q[0]) / 2, y + 0.25),
     end_pos=[(n[1] + 0.25, y), (q[0] - 0.25, y)])
# nodes 1 --- N attempts
line([(nx - 0.8, n[2]), (nx - 0.8, a[3])], "is tested by", (nx - 0.8, (n[2] + a[3]) / 2),
     end_pos=[(nx - 0.8, n[2] - 0.22), (nx - 0.8, a[3] + 0.22)])
# questions 1 --- N attempts (elbow)
qx = q[0] + W / 2
ay = a[2] + 1.25
line([(qx, q[2]), (qx, ay), (a[1], ay)], "is answered in", ((qx + a[1]) / 2, ay),
     end_pos=[(qx, q[2] - 0.25), (a[1] + 0.25, ay)])
# graphs 1 --- N attempts (long elbow around the right side)
ry, ax_r = a[2] + 0.55, 19.4
line([(g[1], g[3] - 0.9), (ax_r, g[3] - 0.9), (ax_r, ry), (a[1], ry)],
     "records", (ax_r, (g[3] + ry) / 2),
     end_pos=[(g[1] + 0.25, g[3] - 0.9), (a[1] + 0.25, ry)])

ax.text(0.7, 11.7, "ERD: Concept Map & Gap Checker", fontsize=16, fontweight="bold", va="top")
ax.text(0.7, 11.05, "1 = one,  N = many.   PK = primary key,  FK = foreign key.\n"
        "Every foreign key uses ON DELETE CASCADE.", fontsize=10, va="top", color="#444")
fig.savefig(OUT, dpi=160, bbox_inches="tight", facecolor="white")
print("saved", OUT)
