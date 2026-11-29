# Frontend (Group 3)

React + TypeScript + Vite, with Material UI and MUI X Charts. It calls the answer service
(`answer/`, port 8420) through the Vite proxy at `/api`; see [answer/README.md](../answer/README.md)
for the API.

```sh
npm install
npm run dev          # http://127.0.0.1:5173
npm run build        # type-check and build to dist/
npm run lint
```

## End-to-end tests (local only)

```sh
npx playwright install chromium   # once
npm run e2e                        # starts the dev server if needed
npx playwright show-report         # HTML report, git-ignored
```

The answer service must be running for tests that ask questions. A summary of each run goes in
[results/e2e.md](../results/e2e.md).

## Code map

| File | What it does |
| --- | --- |
| `src/main.tsx` | Mounts the app with the MUI theme |
| `src/theme.ts` | Colours and type; success/error are also the citation verdict colours |
| `src/App.tsx` | App bar and tabs; the URL path picks the page |
| `src/AskPage.tsx` | Ask a question, see the answer, citations and sources |
| `src/EvaluationPage.tsx` | Search and grounding results |
| `src/api.ts` | Types for the answer service's JSON |
| `e2e/` | Playwright specs |
