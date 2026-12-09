# mybudget/vendor

Third-party files, committed so the app works without a CDN.

- **Chart.js** (`chart.umd.min.js`), added by hand in an interactive session; the coding agent has no network access and must not download files. Load it with a classic `<script src="vendor/chart.umd.min.js">` before the app's modules; it defines the global `Chart`. MIT licence (header in the file).

| File | Version | Source |
|------|---------|--------|
| `chart.umd.min.js` | Chart.js 4.6.3 | npm package `chart.js@4.6.3`, file `dist/chart.umd.min.js`; tarball checked against the npm registry's sha512 integrity. SHA-256 of the file: `aa7281a46b2bee72d57d87f710ff7d4e085b6c44681b0eb79556dd2513c96ea8` |
