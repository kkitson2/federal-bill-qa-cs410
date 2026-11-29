# Answer (Group 3)

Takes a question, retrieves bill sections with Group 2's search, and streams back an answer that
cites those sections as `[1]`, `[2]`, ... Each citation is then checked against the passage it points
to. Every model runs locally in [Ollama](https://ollama.com): `qwen3:8b` writes the answer and
`bespoke-minicheck` checks the citations.

This file is the contract between the server/UI side and the prompt/citation side. Change it
together.

## Sources

Search returns one result per bill version, so the same passage can appear several times. Results
are grouped into **sources**, one per passage, numbered from 1 in search-rank order. `[n]` in an
answer always means `sources[n - 1]`, everywhere: prompt, answer, citation check and UI.

`answer/sources.py` defines `Source` and `Version` (frozen dataclasses). `source.to_dict()` gives the
JSON below (example, text shortened):

```json
{
  "n": 1,
  "bill": "HR 1165",
  "number": "8",
  "heading": "Obligations with respect to access and deletion of nonpublic personal information",
  "citation": "118th Congress, HR 1165, ih, section 8.",
  "text": "Subtitle A of title V of the Gramm-Leach-Bliley Act ... is amended ...",
  "versions": [
    {
      "section_id": "BILLS-118hr1165ih:82f66a171c5acd1f:afb0cc7b6bfb2e83",
      "package_id": "BILLS-118hr1165ih",
      "version_label": "Introduced in House",
      "source_url": "https://www.govinfo.gov/app/details/BILLS-118hr1165ih",
      "rank": 1,
      "score": 0.032787
    }
  ]
}
```

- `text` is the best-ranked version's text with the `[ADDED]...[/ADDED]`, `[DELETED]...[/DELETED]` and
  `[TABLE]...[/TABLE]` markers **kept** (see `docs/data-contract.md`). The prompt side cleans it for
  the model; the UI renders it.
- `text` can be very long (up to ~77k characters). Trim it for prompts, not in `Source`.
- `versions[].section_id` matches `eval/labels.csv`.
- `number` can be empty (document-context records).

## Python interface

| Function | Module | Owner | Does |
| --- | --- | --- | --- |
| `build_prompt(question, sources) -> list[dict]` | `prompt.py` | prompt side | Chat messages (`{"role", "content"}`) for the answer model |
| `parse_citations(answer, n_sources) -> Parsed` | `citations.py` | prompt side | Splits the answer into sentences; finds `[n]` citations; flags numbers outside `1..n_sources` |
| `check_support(sentences, sources) -> list[Verdict]` | `verify.py` | prompt side | One verdict per sentence: `supported`, `unsupported` or `uncited` |
| `stream_answer(messages) -> Iterator[str]` | `llm.py` | server side | Streams answer text from `OLLAMA_MODEL` |
| `generate(prompt, model) -> str` | `llm.py` | server side | One non-streamed completion, e.g. for `CHECK_MODEL` |

`Parsed` and `Verdict` are defined by the prompt side; the server only needs the JSON fields in the
`done` and `support` events below.

## HTTP API

The server listens on `127.0.0.1:8420`. The frontend calls it as `/api/...` through the Vite proxy.

| Route | Returns |
| --- | --- |
| `GET /api/health` | `{"search": {...}, "llm": {...}, "checker": {...}}` with status and model names |
| `POST /api/search {"question", "k", "method"}` | `{"question", "method", "k", "sources": [Source...]}`, no model call |
| `POST /api/answer {"question", "k", "method"}` | NDJSON stream of events, one JSON object per line |

`k` and `method` are the same as Group 2's search (`k` 1-100, `method` default `hybrid`).

Events from `/api/answer`, in order:

```json
{"type": "sources", "sources": [Source...]}
{"type": "token", "text": "Yes, a consumer may "}
{"type": "done", "answer": "Yes, a consumer may ... [1][2].", "cited": [1, 2], "invalid": []}
{"type": "support", "sentences": [{"text": "...", "citations": [1, 2], "verdict": "supported"}], "supported": 4, "total": 5}
```

`token` repeats. If a stage fails, the stream sends
`{"type": "error", "stage": "search" | "llm" | "checker", "message": "..."}` and stops. Events already
sent stay valid: with Ollama down the UI still shows the sources.

Errors before streaming starts (bad input) are `{"error": "..."}` with status 400, like Group 2's
API.

## Settings

In `.env` (see `.env.example`):

| Variable | Default | |
| --- | --- | --- |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | |
| `OLLAMA_MODEL` | `qwen3:8b` | Answer model, called with `"think": false` |
| `CHECK_MODEL` | `bespoke-minicheck` | Citation checker (`ollama pull bespoke-minicheck`) |
| `ANSWER_BACKEND` | `ollama` | `stub` streams a fixed answer with no model, for UI work and tests |
