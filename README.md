# Letterboxd Analytics

**A personal cinema observatory.** Turn your Letterboxd diary into a beautiful, interactive film-history dashboard.

## Desktop app (Windows)

The Windows desktop version imports your full watched-film list and current ratings alongside dated diary entries. Add a TMDB credential to explore your most-watched genres, directors, actors, countries, original languages and release years. It keeps your archive and settings on your computer. Open the app to check your configured Letterboxd RSS feeds, or press **Sync now** from the dashboard. RSS syncing does not run while the app is closed. Poster and film metadata lookups go to TMDB when you provide an API key.

The Windows release includes both a per-user installer and a portable ZIP. Users do not need Python, Ruby, Node.js or other programming tools. The installer adds a Start menu shortcut, offers an optional desktop shortcut, and checks for Microsoft WebView2, installing it if needed. It does not require administrator access. Uninstalling the app leaves the local archive and saved TMDB credential in place. The portable ZIP remains available for users who prefer not to install the app. The project maintainer needs Python 3.12 and Inno Setup 6 on Windows and runs `desktop/build-release.ps1`. User data is stored under `%LOCALAPPDATA%\LetterboxdAnalytics`. Read [the desktop guide](docs/DESKTOP.md) for setup, privacy and recovery details.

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

The web dashboard and local Windows desktop app share the same importer, RSS sync, archive and analytics pipeline. Desktop RSS syncing runs at app launch and on request, not while closed. Automated tests cover the synthetic-data import, sync and site-build pipeline; before using a real Letterboxd export, read the privacy guides and keep a backup of the local archive.

## Credits and trademarks

This is an independent community project and is not affiliated with, endorsed by or sponsored by Letterboxd or TMDB. Letterboxd is a trademark of its respective owner. TMDB data and artwork are subject to [TMDB's terms](https://www.themoviedb.org/documentation/api/terms-of-use).

<a href='https://ko-fi.com/J3J3489LP' target='_blank'><img height='36' style='border:0px;height:36px;' src='https://storage.ko-fi.com/cdn/kofi5.png?v=6' border='0' alt='Buy Me a Coffee at ko-fi.com' /></a>
