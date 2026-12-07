# Concept Map & Gap Checker

A web app that turns a topic into a graph of concepts and prerequisites, asks quiz questions, and shows what you know and where your gaps are. After a wrong answer it checks the prerequisites to find the root cause. The graph algorithms are written from scratch, without graph libraries.

![Concept map](docs/screenshots/04_concept_map.png)

Green = mastered, yellow = medium, red = gap, grey = unchecked, dashed orange ring = suspected.

## Run

Python 3.11+ is required.

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: py -3 -m venv .venv, then .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app
```

Open <http://127.0.0.1:8000>. API docs: <http://127.0.0.1:8000/docs>.

Shortcut: `sh scripts/run.sh` (macOS, Linux) or `scripts\run.bat` (Windows). Two demo graphs are created on the first start; reset them with `python scripts/reset_demo.py`. The map libraries load from a CDN, so the page needs internet.

## Notes format

```markdown
# Topic
## Concept
Description.
requires: Other concept, Another one
importance: 4
Q: Short-answer question?
A: Answer
Q(mc): Multiple choice?
- wrong
- *right
```

## Explain

The **Explain** tab explains the whole note or one concept: what it is, why it matters, what to learn first, what it unlocks, the questions you missed and a next step. It works offline (`basic mode`).

Optional AI rewrite in plain words: `pip install -r requirements-llm.txt`, then in `.env` set `EXPLAINER=llm` and `ANTHROPIC_API_KEY=...`. Only concept titles and descriptions are sent, never your answers. Without a key or on any error the built-in text is shown.

## Where things are

| What | Where |
|---|---|
| Assignment document | `docs/Assignment_11.2B.docx` |
| ERD and PostgreSQL schema (design only) | `docs/erd.png`, `db/schema.sql` |
| Graph algorithms | `app/algorithms/` |
| Tests | `tests/` (`python -m pytest`) |
| Russian README and defence notes | `README.ru.md`, `docs/DEFENSE.md` |

## Hosted demo

`render.yaml` describes a free hosting plan. Data may reset on restart, and the demo graphs are copied again when the data folder is empty. There are no accounts, so anyone with the link can edit the hosted copy.

## Links

- Repository: https://github.com/karimmuhammedzan894-art/concept-map-gap-checker
- Live demo: https://concept-map-gap-checker.onrender.com
