# Frontend (Group 3)

React + TypeScript + Vite, with Material UI. It calls the answer service (`answer/`, port 8420)
through the Vite proxy at `/api`; see [answer/README.md](../answer/README.md) for the API. Set
`ANSWER_API` to proxy to another address.

```sh
npm install
npm run dev          # http://localhost:5173
npm run build        # type-check and build to dist/
npm run lint
```

Start the answer service first (`ANSWER_BACKEND=stub` needs no model). Without it the pages still
load, and the header's health dot says the API is unreachable.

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
