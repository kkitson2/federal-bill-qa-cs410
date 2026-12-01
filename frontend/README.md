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
