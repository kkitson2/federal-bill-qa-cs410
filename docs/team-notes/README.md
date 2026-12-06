# Team notes

Internal handoff, ownership, and integration notes. These are not required to run the application; start with the [project README](../../README.md).

## Responsibilities

- **Group 1:** Prepared the bill collection, labelled questions, and search scoring script.
- **Group 2:** Implemented and evaluated keyword, semantic, and hybrid retrieval.
- **Group 3:** Connects retrieval to the web interface, cited answers, and answer verification.

The original [data handoff](group1-notes.md) is preserved here. Group 2 owns retrieval implementation and design.

## Answer-module coordination

The [answer interface](../../answer/README.md) is shared by the server/UI and prompt/citation work. Changes to that interface need to be coordinated between both sides.

Original module ownership:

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

## Integration updates

Alongside connecting Groups 2 and 3’s work, we:

- Select question-relevant passages instead of taking the first 6,000 characters.
- Clarify answer instructions about proposed laws, citations, and missing evidence.
- Fix sentence splitting around abbreviations, lists, and citations.
- Check citations against the same passages used to generate answers and flag invalid citation numbers.
- Show saved answer-evaluation results on the Evaluation page.
