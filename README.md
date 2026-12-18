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

## Technology

- Python standard library for importing, syncing and analytics.
- GitHub Actions for automation.
- GitHub Pages for static hosting.
- HTML, CSS and vanilla JavaScript for the interactive dashboard.
- TMDB API for film metadata and artwork.


## Credits and trademarks

This is an independent community project and is not affiliated with, endorsed by or sponsored by Letterboxd or TMDB. Letterboxd is a trademark of its respective owner. TMDB data and artwork are subject to [TMDB's terms](https://www.themoviedb.org/documentation/api/terms-of-use).

<a href='https://ko-fi.com/J3J3489LP' target='_blank'><img height='36' style='border:0px;height:36px;' src='https://storage.ko-fi.com/cdn/kofi5.png?v=6' border='0' alt='Buy Me a Coffee at ko-fi.com' /></a>
