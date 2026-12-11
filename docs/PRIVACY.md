# Privacy and data visibility

## This free GitHub Pages deployment is public

GitHub Pages on the free plan for personal GitHub accounts requires a public repository. The published dashboard, generated JSON data, source code and every committed file are therefore publicly accessible.

## Export ZIP and Git history

The initial Letterboxd export ZIP is uploaded to `imports/letterboxd-export.zip` and is processed by GitHub Actions. The workflow removes the ZIP from the latest working tree after a successful import. That does **not** remove the ZIP from earlier Git commits. Anyone with repository access can inspect the history and retrieve an earlier committed version.

If exposing the export or your viewing history is unacceptable, do not upload the ZIP to this public repository. Use a private hosting solution instead. A private GitHub repository with GitHub Pages on a personal account requires a paid GitHub plan.

## Secrets

- `TMDB_API_KEY` is read by GitHub Actions and must never be placed in frontend JavaScript, committed JSON or HTML.
- `LETTERBOXD_RSS_URL` is stored as a GitHub Actions secret, not in the public source tree.
- Workflow output should never print secret values.

Repository administrators and people with sufficient repository permissions may be able to change workflows or settings. Only grant access to people you trust.

## What is published

The persistent film database contains the imported diary history and film metadata required by the dashboard. The generated analytics file contains aggregate statistics. Both are committed to the repository so the site can be built without a central backend.

The project does not send your viewing history to a central Letterboxd Analytics service. TMDB requests are made by GitHub Actions using the API key you provide, and the resulting public metadata is stored in your repository.
