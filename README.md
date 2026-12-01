# Federal Bill Q&A — CS410

Ask questions about 20 federal bills and inspect answers, ranked sections, bill versions, and citations. The collection contains 39 versions and 408 records from the 118th Congress. Bill proposals are not necessarily current law.

## Run locally

Requires Python 3.11–3.13, uv, PostgreSQL 17+, Node 22.14+, and Ollama. No cloud account or government API key is needed to use the prepared data.

1. Start PostgreSQL and restore the included data: `python3 scripts/restore_database.py`. See [Group 1 notes](group1-notes.md) for connection options.
2. Run `uv sync --no-editable --group search`. Copy `.env.example` to `.env` and set `SEARCH_DATABASE_URL` to your restored `billbridge_shared` database, including your local PostgreSQL user and port.
3. Start Ollama and download `qwen3:8b` and `bespoke-minicheck`: `ollama pull qwen3:8b` and `ollama pull bespoke-minicheck`. These use roughly 10 GB of disk together.
4. From the project root: `uv run --no-editable --group search python -m answer serve`.
5. In another terminal: `cd frontend`, `npm ci`, then `npm run dev`. Open the local URL shown.

Search loads its small embedding model and builds a local cache on the first run. Answers and citation checks also run locally and can take about a minute or more per question.

## Evaluate and test

- `uv run --no-editable --group search python -m answer.eval` runs the existing 30 questions sequentially with hybrid search and five sources. It saves answers/evidence and automated scores under `results/`. See [answer evaluation](results/answer_eval.md).
- `uv run --no-editable --group search pytest -q` runs Python tests; optional PostgreSQL integration checks are described in [the answer guide](answer/README.md).
- Frontend tests and the two real-model browser checks are in [frontend/README.md](frontend/README.md).

## How the work fits together

- **Group 1:** Prepared the bill collection, labelled questions, and search scoring script.
- **Group 2:** Implemented and evaluated keyword, semantic, and hybrid retrieval.
- **Group 3:** Connects retrieval to the web interface, cited answers, and answer verification.

The app preserves the original sections and source links. Long sections supply question-relevant excerpts to both the answer model and checker. Automated support labels can be wrong; inspect the cited text. The 30 questions are a small development set, not evidence of general legal accuracy.

## Integration updates

Alongside connecting Groups 2 and 3’s work, we:

- Select question-relevant passages instead of taking the first 6,000 characters.
- Clarify answer instructions about proposed laws, citations, and missing evidence.
- Fix sentence splitting around abbreviations, lists, and citations.
- Check citations against the same passages used to generate answers and flag invalid citation numbers.
- Show saved answer-evaluation results on the Evaluation page.
- Organize Group 1’s preparation code under `pipeline/`.
