# Windows desktop app

Letterboxd Analytics is available as a Windows installer and as a portable ZIP. Both versions open in a normal desktop window and keep the film database, analytics and RSS configuration on your computer. RSS feeds are checked each time the app opens and when you choose **Sync now**; no sync runs while the app is closed.

## Install the app

1. Run the latest `LetterboxdAnalytics-Setup-<version>.exe` and follow the setup screens. The installer is per-user and does not ask for administrator access.
2. Choose whether to create an optional desktop shortcut. A Start menu shortcut is created by default.
3. The installer checks whether Microsoft Edge WebView2 Runtime is available. If it is missing, the installer obtains it from Microsoft and installs it for the current Windows user.
4. To remove the program, use **Settings → Apps → Installed apps** or the Start menu uninstaller. Uninstalling removes the program files but keeps the archive under `%LOCALAPPDATA%\LetterboxdAnalytics` and keeps the TMDB key in Windows credential storage.

The Windows installer is not code-signed yet, so Windows SmartScreen may show a reputation warning when it is first run. Code signing requires a publisher certificate.

## Build and run

1. For the maintainer creating a release: install Python 3.12 and Inno Setup 6 on Windows.
2. In PowerShell, run `desktop/build-release.ps1` from the project folder.
3. Share the latest `dist/LetterboxdAnalytics-Setup-<version>.exe` for installed use or `dist/LetterboxdAnalytics-Windows-Portable-latest.zip` for portable use.

To build only the portable application folder, run `desktop/build.ps1` instead. The folder includes its Python runtime, so users do not need to install Python, Ruby, Node.js or other programming tools. A portable user may need Microsoft Edge WebView2 Runtime if it is not already installed.

The build downloads the pinned Python dependencies and bundles them with the app. The output is a portable folder; keep the executable with its adjacent `_internal` support folder rather than moving the `.exe` by itself. The app uses Windows WebView2 for its window. WebView2 is already present on most supported Windows 10/11 devices; a machine without it needs the Microsoft Edge WebView2 Runtime installed. This is the one external Windows runtime dependency in this build.

## First launch

1. Enter your Letterboxd RSS feed URL. Enter one feed per line.
2. Optionally add your TMDB API key or Read Access Token. Save it with **Save key**; it is stored in Windows secure credential storage.
3. Choose **Choose export ZIP**, select your Letterboxd export and wait for the import to finish. The app imports all films in `watched.csv` and ratings in `ratings.csv`, even when those films do not have dated diary entries.

After import, the dashboard opens. If a TMDB credential is saved, the app looks up posters and film details in resumable background batches. You can also open **Settings → Load missing posters & details** later. Large libraries take longer; completed batches are saved so work can resume if the app closes. Subsequent launches check the configured feeds and merge new diary entries into your existing archive. **Sync now** checks them again on demand. The RSS feed may expose only a recent window; older diary history from your export is retained.

The dashboard's taste section ranks genres, directors, actors, production countries, original languages, release years and decades using unique film titles. Rewatches remain in diary activity and do not inflate these rankings. TMDB details are required for the filmmaker, genre, country and language breakdowns; the dashboard shows the current metadata coverage.

## Local data and privacy

Data is stored in `%LOCALAPPDATA%\LetterboxdAnalytics`:

- `library.json` — your local film and diary archive;
- `analytics.json` and `site/` — generated dashboard data and files;
- `settings.json` — RSS feed URLs;
- the TMDB API key or Read Access Token is stored using Windows credential storage when available, never in the dashboard or exported JSON.

The app does not send diary data to a Letterboxd Analytics server. It contacts Letterboxd to fetch RSS feeds and TMDB to look up film metadata when a key is configured. Letterboxd diary data and RSS URLs can be sensitive. Anyone with access to your Windows account and app data may be able to read local archive files. Make regular backups of `library.json`; the app does not currently create cloud backups or password-protect the archive.

TMDB poster images load from TMDB’s image service in the dashboard. The executable uses a WebView2 runtime already present on most supported Windows systems; if Windows asks for it, install the Microsoft Edge WebView2 Runtime.

## Importing again and recovery

Import merges entries by their stable IDs and preserves entries already in your archive. Choose **Settings** from the dashboard to update the API key or feeds. To back up or move your archive, close the app and copy the whole `LetterboxdAnalytics` folder from `%LOCALAPPDATA%`. Restoring that folder on another machine may require entering the API key again if Windows credential storage cannot be transferred.
