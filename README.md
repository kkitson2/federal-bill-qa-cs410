# Federal Bill Q&A — CS410

Ask questions about 20 federal bills and inspect answers, ranked sections, bill versions, and citations. The collection contains 39 versions and 408 records from the 118th Congress. Bill proposals are not necessarily current law.

## Run locally

Requires Python 3.11–3.13, uv, PostgreSQL 17+ (local or Docker), Node 22.14+, and Ollama. No cloud account or government API key is needed to use the prepared data.

1. Start PostgreSQL and restore the included data: `python3 scripts/restore_database.py`. See [database setup](database/README.md) for connection options, or use the [Docker alternative](search/README.md#docker-alternative). Choose one database setup.
2. Run `uv sync --no-editable --group search`. Copy `.env.example` to `.env` and set `SEARCH_DATABASE_URL` to your restored `billbridge_shared` database, including your local PostgreSQL user and port. With the Docker database, use `postgresql://billbridge:billbridge-local-only@127.0.0.1:55433/billbridge_shared`.
3. Start Ollama and download `qwen3:8b` and `bespoke-minicheck`: `ollama pull qwen3:8b` and `ollama pull bespoke-minicheck`. These use roughly 10 GB of disk together.
4. From the project root: `uv run --no-editable --group search python -m answer serve`.
5. In another terminal: `cd frontend`, `npm ci`, then `npm run dev`. Open the local URL shown.

Search loads its small embedding model and builds a local cache on the first run. Answers and citation checks also run locally and can take about a minute or more per question.

## Evaluate and test

- `uv run --no-editable --group search python -m answer.eval` runs the existing 30 questions sequentially with hybrid search and five sources. It saves answers/evidence and automated scores under `results/`. See [answer evaluation](results/answer_eval.md).
- `uv run --no-editable --group search pytest -q` runs Python tests; optional PostgreSQL integration checks are described in [the answer guide](answer/README.md).
- Frontend tests and the two real-model browser checks are in [frontend/README.md](frontend/README.md).

## How it works

- **Data preparation:** `pipeline/` collects and parses bills into the prepared PostgreSQL tables. See the [data contract](docs/data-contract.md).
- **Search:** `search/` ranks sections using keyword, semantic, or hybrid retrieval. See the [search guide](search/README.md).
- **Answers:** `answer/` selects evidence, generates cited answers, and checks citation support. See the [answer guide](answer/README.md).
- **Interface:** `frontend/` displays questions, answers, sources, and saved evaluation results. See the [frontend guide](frontend/README.md).

The app preserves the original sections and source links. Long sections supply question-relevant excerpts to both the answer model and checker. Automated support labels can be wrong; inspect the cited text. The 30 questions are a small development set, not evidence of general legal accuracy.

Internal handoff and integration history is kept in [team notes](docs/team-notes/README.md).
