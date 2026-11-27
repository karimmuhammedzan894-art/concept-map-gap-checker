"""Fills a TEMPORARY server with demo progress for the documentation screenshots.
Usage: python docs/build/seed_screenshots.py http://127.0.0.1:8001 /tmp/cm-shots/demo/algorithms.md
It imports the demo notes as a new graph and sends 14 attempts through the API
(only the standard library is needed). Never point it at your real data."""
import json
import sys
import urllib.request

BASE = sys.argv[1].rstrip("/")
MD_FILE = sys.argv[2]


def call(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + "/api" + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        text = r.read().decode()
        return json.loads(text) if text else None


imp = call("POST", "/graphs/new/import", {"markdown": open(MD_FILE, encoding="utf-8").read()})
assert imp["saved"], imp
gid = imp["graph_id"]
graph = call("GET", f"/graphs/{gid}")
node = {n["title"]: n["id"] for n in graph["nodes"]}
questions = {}
for q in graph["questions"]:
    questions.setdefault(q["node_id"], []).append(q)

# (node title, how many questions, correct?, confidence).
# Order matters: the two wrong answers come last, so their prerequisites show as "under suspicion".
PLAN = [
    ("Массивы", 3, True, 5),                    # green
    ("Сложность O(n)", 3, True, 5),             # green
    ("Рекурсия", 3, True, 5),                   # green
    ("Сортировки", 1, True, 4),                 # yellow
    ("Стек и очередь", 1, True, 3),             # yellow
    ("Деревья", 1, True, 4),                    # yellow
    ("Хеш-таблицы", 1, False, 5),               # red: sure but wrong
    ("Динамическое программирование", 1, False, 5),  # red: sure but wrong
]
sent = 0
for title, count, ok, conf in PLAN:
    for q in questions[node[title]][:count]:
        body = {"graph_id": gid, "question_id": q["id"], "confidence": conf}
        if q["type"] == "self_check":
            body["known"] = ok
        elif q["type"] == "multiple_choice":
            body["answer"] = q["correct_answer"] if ok else next(o for o in q["options"] if o != q["correct_answer"])
        else:
            body["answer"] = q["correct_answer"] if ok else "не знаю"
        res = call("POST", "/attempts", body)
        assert res["correct"] == ok, (title, q["text"], res)
        sent += 1
status = {m["node_id"]: m["status"] for m in call("GET", f"/graphs/{gid}/mastery")}
by_status = {}
for t, i in node.items():
    by_status.setdefault(status[i], []).append(t)
print("graph:", gid, "attempts sent:", sent)
for s, titles in by_status.items():
    print(f"  {s}: {len(titles)}")
