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

Grouping, in `group_sources(results, limit)`:

- **Key: bill + heading** (case-insensitive, whitespace collapsed). Not the section number: sections
  are renumbered between versions (HR 1165 "Obligations ... deletion ..." is §8 introduced, §7
  reported), and the same number can be a different section in another version.
- **A record with an empty heading is its own source** (keyed by `section_id`), so a bill's
  document-context records do not collapse together.
- **`text`, `number`, `heading` and `citation` come from the latest version that is not entirely
  struck**, and `text_version` names it. Answers describe the selected proposal version: 57 of the 70
  passages found in several versions were reworded between them, some almost completely.
  - *Latest* means the furthest legislative stage, read from the `package_id` suffix: `ih`/`is` <
    `rh`/`rs` < `eh`/`es` < `rfs`/`rfh` < `eah`/`eas` < `enr`. An unknown code counts as earliest.
    At the same stage, the better-ranked version wins.
  - *Entirely struck* means the text starts with `[DELETED]` and ends with `[/DELETED]`: 48 records,
    the old text a committee replaced in a reported version. If every version is struck, the latest
    one is used.
  - A passage that was dropped from later versions keeps its last surviving text, so the source can
    be an introduced version while the bill has moved on. `text_version` makes that visible.
  - Every version, struck or not, stays in `versions` in search-rank order. `[n]` order still
    follows the best search rank.
- **`k` counts sources, not search results.** `find_sources` asks search for `min(3 * k, 100)`
  results, groups them and keeps the first `k`, so there can be fewer than `k` sources but no
  duplicates. Use it wherever a question needs sources (server, eval), so they all match.

Deleted markers can be **nested** (`[DELETED] ... [DELETED] ... [/DELETED] ... [/DELETED]`), so a
non-greedy regex does not remove them cleanly. Match pairs with a depth counter instead.

`answer/sources.py` defines `Source` and `Version` (frozen dataclasses). `source.to_dict()` gives the
JSON below (example, text shortened):

```json
{
  "n": 1,
  "bill": "HR 1165",
  "number": "8.",
  "heading": "Obligations with respect to access and deletion of nonpublic personal information",
  "citation": "118th Congress, HR 1165, ih, section 8.",
  "text": "Subtitle A of title V of the Gramm-Leach-Bliley Act ... is amended ...",
  "text_version": "Introduced in House",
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

- `text_version` is the `version_label` the text came from. Show it in prompts ("[2] HR 1165 §7,
  Reported in House") so the answer can say which draft it describes.
- `text` **keeps** the `[ADDED]...[/ADDED]`, `[DELETED]...[/DELETED]` and `[TABLE]...[/TABLE]`
  markers (see `docs/data-contract.md`). The prompt side cleans it for
  the model; the UI renders it.
- `text` can be very long (up to ~77k characters). It stays complete in `Source`; prompts and verification share selected excerpts.
- `versions[].section_id` matches `eval/labels.csv`.
- `number` can be empty (document-context records).

## Python interface

| Function | Module | Owner | Does |
| --- | --- | --- | --- |
| `find_sources(searcher, question, k, method) -> list[Source]` | `sources.py` | server side | Search, then group into at most `k` numbered sources; `ValueError` on bad input |
| `build_prompt(question, sources, evidence=None) -> list[dict]` | `prompt.py` | prompt side | Chat messages (`{"role", "content"}`) for the answer model |
| `parse_citations(answer, n_sources) -> Parsed` | `citations.py` | prompt side | Splits the answer into sentences; finds `[n]` citations; flags numbers outside `1..n_sources` |
| `check_support(sentences, sources, evidence=...) -> list[Verdict]` | `verify.py` | prompt side | One verdict per sentence: `supported`, `unsupported` or `uncited` |
| `stream_answer(messages, client=None) -> Iterator[str]` | `llm.py` | server side | Streams answer text from `OLLAMA_MODEL` |
| `generate(prompt, model, client=None) -> str` | `llm.py` | server side | One non-streamed completion at temperature 0, e.g. for `check_model()` |
| `model_status(model, client=None) -> str` | `llm.py` | server side | `ok`, `not pulled` or `unreachable`, for `/api/health`; never raises. A name without a tag means `:latest`, as in Ollama |
| `answer_events(question, sources) -> Iterator[dict]` | `stub.py` | server side | The `token`, `done` and `support` events for a fixed sample answer, with no model |
| `answer_events(question, sources) -> Iterator[dict]` | `pipeline.py` | server side | The real answer stage: prompt, answer model, citations, checker |

Everything after search is one **answer stage**: a function `answer_events(question, sources)` that
yields the events after `sources`. The server picks the real one (prompt, model, citations, checker)
or `stub.answer_events` with `ANSWER_BACKEND`. The stub builds its sample answer from the real
sources, labels it as a sample, and gives one sentence of each verdict, so the UI and its tests can
run without a model.

The server sends the `sources` event itself, before the answer stage runs, so sources show even when
the model is down. The stage is called even with no sources and decides what to say: the real one
should not ask the model, which would answer from memory with nothing to cite. The stage can yield
its own `error` event; if it raises instead, the server logs it and sends a `server` error. When the
browser goes away, the server closes the stage's generator, which closes the request to Ollama.

`Parsed` and `Verdict` are defined by the prompt side. `answer/pipeline.py` turns them into the
`done` and `support` events below, so it reads only these fields; anything else is free to change:

- `parsed.sentences`: in answer order, each with `.text` (a substring of the answer) and
  `.citations` (`list[int]`)
- `parsed.cited`, `parsed.invalid`: `list[int]`, the valid and out-of-range citation numbers
- `Verdict`: the string `"supported"`, `"unsupported"` or `"uncited"`

`check_support` returns one verdict per sentence and raises `llm.LLMError` when the checker model
can't answer.

`stream_answer` and `generate` raise `llm.LLMError` when Ollama is not running, is too slow (5 s to
connect, 120 s between chunks) or returns an error, such as a model that is not pulled. Its message
is written for the person using the app. `stream_answer` connects lazily, so the error comes from
the loop, not the call:

```python
try:
    for text in stream_answer(messages):
        ...
except LLMError as err:
    ...
```

`client` is an optional `httpx.Client`, so tests can stand in for Ollama with `httpx.MockTransport`.
The settings below are read on every call through `ollama_url()`, `answer_model()`, `check_model()`
and `num_ctx()`.

## HTTP API

The server listens on `127.0.0.1:8420`. The frontend calls it as `/api/...` through the Vite proxy.

| Route | Returns |
| --- | --- |
| `GET /api/health` | `{"search": {"status", "sections", "methods", "default_method", "default_k"}, "llm": {"status", "model"}, "checker": {"status", "model"}}` |
| `POST /api/search {"question", "k", "method"}` | `{"question", "method", "k", "sources": [Source...]}`, no model call |
| `POST /api/answer {"question", "k", "method"}` | NDJSON stream of events, one JSON object per line |

`k` and `method` are the same as Group 2's search (`k` 1-100, `method` default `hybrid`), and both
are optional. A missing `k` means `DEFAULT_K` (5 sources per answer). Health lists the methods and
both defaults, as Group 2's `/health` does, so the UI's method menu and sources slider come from
Python and can't drift from it.

Health `status` is `ok`, `stub` (no model is used), `not pulled` (Ollama is running but the model
is missing: `ollama pull <model>`) or `unreachable` (Ollama is not running). Health always answers
200, so the UI can show what is missing.

Events from `/api/answer`, in order:

```json
{"type": "sources", "sources": [Source...]}
{"type": "token", "text": "Yes, a consumer may "}
{"type": "done", "answer": "Yes, a consumer may ... [1][2].", "cited": [1, 2], "invalid": []}
{"type": "support", "sentences": [{"text": "...", "citations": [1, 2], "verdict": "supported"}], "supported": 4, "total": 5}
```

`token` repeats; joined, the `text` values equal `done.answer`. Each `support` sentence's `text` is a
substring of the answer. `total` counts every sentence, cited or not, and `supported` counts those
with verdict `supported`, so an answer that cites nothing does not score well.

Search runs before the stream starts, because the status code is sent first and cannot change
afterwards. Bad input is `{"error": "..."}` with status 400, like Group 2's API, and an unexpected
search failure is a 500.

Once streaming, if a stage fails, the stream sends
`{"type": "error", "stage": "llm" | "checker" | "server", "message": "..."}` and stops. `server` means
a bug, with details in the server log only. Events already sent stay valid: with Ollama down the UI
still shows the sources.

A stream that ends with neither `support` nor `error` was cut off (network, server restart): the UI
should say the answer was interrupted.

The stream is HTTP/1.0 with no `Content-Length`: the server closes the connection after the last
event. The frontend reaches the server through the Vite proxy (same origin), so there are no CORS
headers.

## Settings

In `.env` (see `.env.example`):

| Variable | Default | |
| --- | --- | --- |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | |
| `OLLAMA_MODEL` | `qwen3:8b` | Answer model, called with `"think": false` |
| `CHECK_MODEL` | `bespoke-minicheck` | Citation checker (`ollama pull bespoke-minicheck`) |
| `OLLAMA_NUM_CTX` | `16384` | Context window in tokens, for both models. Ollama silently drops the start of a longer prompt |
| `ANSWER_BACKEND` | `ollama` | `stub` streams a fixed answer with no model, for UI work and tests. With `ollama`, the server stops at startup if the prompt side's modules are missing |

## Evidence and evaluation

Short cleaned sections are used in full. Above 6,000 characters, the existing BGE embedding model
ranks overlapping 200-word windows (50-word overlap); the best three are merged and shown in source
order. This is a context budget, not a restriction on topics or types of questions. The same excerpts
reach the answer model and checker, while the UI retains the complete section. Excerpt selection can
still miss qualifications, and the checker can accept incorrect or incomplete answers.

`uv run --no-editable --group search python -m answer.eval` runs all 30 questions sequentially with
hybrid search and five sources. `results/answer_details.jsonl` contains the exact answers, full sources,
selected evidence, verdicts and errors. The CSV/JSON/Markdown `answer_eval` files report citation
coverage, valid-citation rate and checker-rated sentence support. These are proxy measures, not
human accuracy or citation precision/recall. The frontend displays the saved summary.

Run Python tests with `uv run --no-editable --group search pytest -q`. For all database checks, also set:

- `SEARCH_DATABASE_URL` to the restored collection;
- `BILLBRIDGE_TEST_DATABASE_URL` to a local PostgreSQL database whose user can create disposable test databases;
- `BILLBRIDGE_TEST_LOCAL_RESTORE=1`, with PostgreSQL command-line tools on PATH.

The test suite uses mocked models. Run the evaluation and opt-in browser tests to exercise real models.
