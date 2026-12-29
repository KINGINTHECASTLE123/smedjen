# MyBudget

A simple personal budget tool: HTML, CSS and vanilla JavaScript, data in the browser's LocalStorage, charts with Chart.js (local copy in `vendor/`). No backend, database, login, external APIs, build step or npm dependencies. It is the product Smedjen builds, one small GitHub issue at a time.

## Structure

```
mybudget/
  index.html     the page; loads css/style.css and js/app.js (ES module)
  css/           styles
  js/            app.js (entry point, DOM) and one module per piece of budget logic
  tests/         *.test.js, run with Node's built-in test runner
  vendor/        third-party files (Chart.js), see vendor/README.md
  package.json   only "type": "module"; no dependencies
```

The page works on one month at a time. The month chosen in the month picker applies to Dashboard, Indtægter and Udgifter and is saved in LocalStorage (`js/month.js`), so a refresh keeps it.

Budget logic lives in plain ES modules under `js/` that do not touch `document` or `localStorage` directly, so `node --test` can import them. Code that needs storage gets it as a parameter (anything with `getItem`/`setItem`), and tests pass a small in-memory object.

## Tests

From the repository root:

```
node --test 'mybudget/tests/**/*.test.js'
```

Node 22 or newer (the quoted glob is expanded by Node). Test files use `node:test` and `node:assert/strict`.

## Run in a browser

ES modules do not load from `file://`, so serve the folder over HTTP, for example:

```
python3 -m http.server --directory mybudget 8000
```

and open http://localhost:8000. Manual browser checks in a spec are done this way.
