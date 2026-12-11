# Letterboxd Analytics — Product Design Specification

**Date:** 2026-12-11  
**Status:** Approved by project owner  
**Repository:** https://github.com/melvinvarghese/Letterboxd-Analytics

## Intent

Create a free, reusable, self-hosted personal Letterboxd analytics dashboard. A user creates their own copy of this GitHub template, imports their Letterboxd export, configures their own TMDB API key and Letterboxd RSS feed, and publishes a personal dashboard through GitHub Pages.

The product should feel like a premium film magazine powered by a personal analytics engine: editorial film discovery and poster-led storytelling alongside detailed interactive statistics.

## Goals

- Free hosting and automation using GitHub Pages and GitHub Actions.
- No central accounts, central database, paid backend, Vercel, or Supabase.
- One-time historical import from a Letterboxd export ZIP.
- Incremental daily updates from the user's Letterboxd RSS feed.
- Persistent viewing history and enriched film metadata between workflow runs.
- A polished, responsive, accessible dashboard with interactive charts and filters.
- Beginner-friendly template setup and clear troubleshooting instructions.
- A yearly Cinema Wrapped experience, initially a subsequent release if needed.

## Non-goals

- A hosted multi-tenant SaaS product.
- User accounts or authentication.
- A private hosted dashboard on the free GitHub Pages plan.
- Replacing Letterboxd as a social network or diary.
- Exposing TMDB credentials in browser code or committed files.

## Visual direction

- Premium editorial film-magazine experience combined with an analytics dashboard.
- Deep charcoal / near-black backgrounds, Letterboxd-inspired green accent, warm white typography, muted secondary text.
- Large film posters and backdrops, deliberate whitespace, strong typographic hierarchy, purposeful data visualisations.
- Responsive desktop and mobile layouts, accessible contrast and keyboard interaction, reduced-motion support, loading/empty/error states.
- Independent project identity; take inspiration from Letterboxd's green, but do not copy its logo, name treatment, or interface.

## Main experience

1. **Home / Overview:** films watched, hours, average rating, viewing activity/streak, recent films and highlights.
2. **Cinematic DNA:** genres, directors, actors, countries, decades, rating personality and viewing patterns.
3. **Film Library:** poster-led collection with search, filtering and sorting; film details, diary dates, ratings and reviews where available.
4. **Cinema Wrapped:** annual viewing report and shareable visual highlights. This can follow the first usable release.

## Approved architecture

A hybrid static architecture:
- GitHub Actions performs import, RSS synchronisation, TMDB enrichment, persistence and expensive analytics calculations.
- A persistent JSON database is committed to the user's own repository.
- GitHub Pages serves the generated static dashboard.
- Browser JavaScript handles lightweight interactions, filters, sorting and chart exploration.
- A manual workflow trigger supports initial import and refresh; a scheduled workflow performs daily RSS synchronisation.

## Data sources and credentials

- Letterboxd export ZIP: historical diary, ratings, reviews and related export data.
- Letterboxd RSS: incremental new diary entries; it is not a replacement for the historical database.
- TMDB API: posters and supplementary film metadata.
- Store TMDB credentials in the GitHub Actions secret `TMDB_API_KEY`; never embed them in client-side code.
- Store the RSS feed URL in the GitHub Actions secret `LETTERBOXD_RSS_URL` by default, rather than committing it to public configuration.
- Preserve existing records when RSS only returns a limited recent window; synchronisation must be idempotent.

## Hosting and privacy constraints

The free GitHub Pages option for a personal GitHub account requires a public repository. The generated site and any committed data are therefore public.

A raw export ZIP committed to a public repository is public while present. Deleting it in a later commit does not erase the ZIP from Git history. The setup guide must state this prominently before upload. Do not claim that deleting the ZIP makes the data private. A private dashboard requires a different hosting arrangement or paid GitHub plan.

Only necessary processed data should be retained. Never commit API secrets. Treat the RSS URL as potentially sensitive and keep it in Actions Secrets. Do not include secrets in logs, generated assets or error messages.

## Operational behavior

- Initial import reads the user-provided ZIP, normalises supported export files, enriches records where possible, creates the persistent database and builds the site.
- Daily scheduled sync reads the RSS feed, detects unseen entries, enriches new films, updates the persistent database and rebuilds/deploys the site.
- Reprocessing the same ZIP or RSS items must not duplicate diary entries.
- A failed network request or unavailable TMDB response must not destroy previously stored data.
- GitHub scheduled workflows are best-effort and may start later than the configured time.
- Users can manually trigger a refresh through GitHub Actions.

## Approved implementation direction

Use a static-first hybrid approach: precompute expensive analytics during GitHub Actions builds, then provide interactive exploration in the browser. Prefer a small dependency footprint and clear separation between import/sync logic, data processing, presentation and deployment.

## Acceptance criteria

- A new user can follow the setup guide without needing a central service or paid infrastructure.
- Historical import and RSS sync produce a stable, persistent, deduplicated data set.
- Missing optional export fields, incomplete metadata and transient API failures do not crash or erase the dataset.
- Dashboard content and statistics are derived from the persistent data.
- The site is responsive, accessible and usable with reduced motion.
- The TMDB key and RSS URL are not present in the published frontend.
- Privacy warnings accurately explain public repository, Pages and Git history visibility.
