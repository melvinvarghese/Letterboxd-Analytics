# Letterboxd Analytics

**A personal cinema observatory.** Turn your Letterboxd diary into a beautiful, interactive film-history dashboard.

Letterboxd Analytics is a free, self-hosted GitHub template. Each person runs their own copy using GitHub Actions and GitHub Pages. There is no central account, hosted database, Vercel project or Supabase backend.

## What it includes

- One-time historical import from a Letterboxd export ZIP.
- Automatic daily RSS synchronisation for new diary entries.
- TMDB posters and supplementary film metadata.
- Persistent film and diary history in a JSON database in your own repository.
- A cinematic overview, viewing timeline, rating distribution and Cinematic DNA breakdowns.
- Poster-led film library with search, filters and sorting.
- Responsive layout, keyboard-friendly controls and reduced-motion support.

## Before you use it: privacy

The free GitHub Pages option for personal GitHub accounts requires a public repository. Your generated dashboard and committed diary data are public. The initial export ZIP is public while committed, and deleting it later does not erase it from Git history. Read [Privacy and data visibility](docs/PRIVACY.md) before uploading any export. If you need a private dashboard, do not use this public free-hosting setup.

## Get started

1. Select **Use this template** to create your own repository.
2. Follow the [setup guide](docs/SETUP.md) to upload your export, add GitHub Actions secrets, enable Pages and run the initial import.
3. Visit the GitHub Pages URL shown in your repository settings.

After the initial import, you do not need to upload the ZIP again. The daily workflow checks your Letterboxd RSS feed and merges new entries into your persistent archive.

## Technology

- Python standard library for importing, syncing and analytics.
- GitHub Actions for automation.
- GitHub Pages for static hosting.
- HTML, CSS and vanilla JavaScript for the interactive dashboard.
- TMDB API for film metadata and artwork.

## Project status

The initial implementation has been merged into `main`. The project is still in its validation stage: complete a synthetic-data end-to-end test and review the privacy guide before using a real Letterboxd export.

## Credits and trademarks

This is an independent community project and is not affiliated with, endorsed by or sponsored by Letterboxd or TMDB. Letterboxd is a trademark of its respective owner. TMDB data and artwork are subject to [TMDB's terms](https://www.themoviedb.org/documentation/api/terms-of-use).
