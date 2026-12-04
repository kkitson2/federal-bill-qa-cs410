# Frontend

React, TypeScript, Vite and Material UI. Requests to `/api` are proxied to the Python answer service
at port 8420. Set `ANSWER_API` when using a different backend port.

```sh
npm ci
npm run dev
npm run build
npm run lint
npm test
```

The Evaluation page reads the saved search comparison and `results/answer_eval.json`. Rerun the
answer evaluation to refresh those results; a production build needs rebuilding afterward.

## Code map

| File | What it does |
| --- | --- |
| `src/main.tsx` | Mounts the app with the MUI theme |
| `src/theme.ts` | Colours and type; success/error are also the citation verdict colours |
| `src/App.tsx` | App bar, tabs and health dots; the URL path picks the page |
| `src/AskPage.tsx` | The question form; the question, method and number of sources live in the URL |
| `src/AnswerPage.tsx` | Streams one answer: status, checked sentences, citation chips and source cards |
| `src/answer.ts` | The answer reducer and pure helpers: sentence segments, citations, added/struck text |
| `src/api.ts` | Types for the answer service's JSON, and the streaming client |
| `src/EvaluationPage.tsx` | Search comparison and per-question results, plus the grounding section |
| `src/evaluation.ts` | Parses `results/comparison.md` and `eval/labels.csv`, read at build time |

## Browser tests

```sh
npx playwright install chromium   # once, or use an installed Chrome as below
npm run e2e
```

The normal tests use mocked API replies for the answer/error interactions and read the saved
30-question evaluation. They do not require Ollama or a database. They are included in Git.

To test the bank-deletion and TikTok questions with the actual models, start the Python answer
service first, then run:

```sh
BILLBRIDGE_LIVE=1 npm run e2e
```

On a machine with Chrome installed, `PLAYWRIGHT_CHANNEL=chrome` avoids downloading a test browser.
Tests start their own frontend on port 5175. Screenshots and model responses from live tests are
saved under git-ignored `test-results/`.
