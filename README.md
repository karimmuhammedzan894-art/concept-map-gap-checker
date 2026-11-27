# Concept Map & Gap Checker

A web app that turns a topic into a graph of concepts and prerequisites, asks check questions, and shows on the graph what the student knows and where the gaps are. After a wrong answer it also checks the prerequisites of that concept, to find the root cause of the gap. Questions can be written by hand or imported from a Markdown outline. All graph algorithms (cycle check, topological sort, breadth-first search, priority queue, Levenshtein distance) are written from scratch, without graph libraries.

![Concept map with coloured nodes](docs/screenshots/04_concept_map.png)

Green = mastered, yellow = medium, red = gap, grey = not checked, dashed orange border = under suspicion (a concept that depends on it was answered wrongly).

## Run it

You need Python 3.11 or newer.

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: py -3 -m venv .venv  then  .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app
```

Open <http://127.0.0.1:8000> in a browser. API docs are at <http://127.0.0.1:8000/docs>.

On the first run two demo graphs are created ("Основы алгоритмов" and "Как устроен веб-сайт"). The interface is in Russian.

One-command alternative: `sh scripts/run.sh` (macOS, Linux) or `scripts\run.bat` (Windows). It creates `.venv`, installs the libraries, creates the demo data on first start and runs the server. Reset the demo data any time with `python scripts/reset_demo.py`. The map libraries (Cytoscape.js, dagre) load from a CDN, so the page needs internet.

## Where things are

| What | Where |
|---|---|
| Assignment document (prototype, ERD, data dictionary, benefits and limits, requirements) | `docs/Assignment_11.2B.docx` |
| ERD (picture and Mermaid source) | `docs/erd.png`, `docs/erd.mmd` |
| Database schema for the future PostgreSQL version (design only, not connected) | `db/schema.sql` |
| Graph algorithms | `app/algorithms/` |
| Tests (112) | `tests/`, run with `python -m pytest` |
| Notes for the project defence (Russian) | `docs/DEFENSE.md` |
| Full description in Russian | [README.ru.md](README.ru.md) |

## Hosted demo

A free hosting plan is described in `render.yaml` (command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`). On such a plan the data may be reset when the service restarts or sleeps. The demo graphs are copied again on start if the data folder is empty. This is fine for a demo. The app has no accounts, so anyone with the link can change the graphs of the hosted copy.

## Links

- Repository: TODO
- Live demo: TODO
