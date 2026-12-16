"""Local-first Windows desktop shell for Letterboxd Analytics."""
from __future__ import annotations

import json
import os
import sys
import threading
import webbrowser
from functools import lru_cache
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from pathlib import Path
from datetime import date
from urllib.parse import urlparse

try:
    import webview
except ImportError:  # Keep the local data API importable for tests without GUI dependencies.
    webview = None

from scripts.letterboxd.build import BuildPaths, run_build
from scripts.letterboxd.analytics import calculate_analytics
from scripts.letterboxd.models import Database
from scripts.letterboxd.store import load_database, save_database
from scripts.letterboxd.tmdb import TMDBClient, TMDBError, enrich_films


APP_NAME = "Letterboxd Analytics"


@lru_cache(maxsize=1)
def app_data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    target = base / "LetterboxdAnalytics"
    target.mkdir(parents=True, exist_ok=True)
    return target


def resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parents[1]


def paths() -> BuildPaths:
    root = resource_dir()
    data = app_data_dir()
    return BuildPaths(root, data / "letterboxd-export.zip", data / "library.json", data / "analytics.json", data / "site")


class DesktopAPI:
    def __init__(self):
        self._paths = paths()
        self._settings_path = app_data_dir() / "settings.json"
        self._lock = threading.Lock()
        self._busy = False
        self._launch_result = {"sync": False, "synced": 0, "error": None}
        self._metadata_job = {"running": False, "state": "idle", "completed": 0, "total": 0,
                              "persisted": 0, "archive_total": 0, "initially_matched": 0, "matched": 0,
                              "current_film": None, "enriched": 0, "warnings": 0, "error": None}
        self._server = None

    def _settings(self) -> dict:
        try:
            value = json.loads(self._settings_path.read_text(encoding="utf-8"))
            if not isinstance(value, dict):
                return {}
            try:
                import keyring
                value["tmdb_api_key"] = keyring.get_password(APP_NAME, "tmdb_api_key") or ""
            except Exception:
                pass
            return value
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_settings(self, settings: dict) -> None:
        self._settings_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            import keyring
            if settings.get("tmdb_api_key"):
                keyring.set_password(APP_NAME, "tmdb_api_key", settings["tmdb_api_key"])
            else:
                try:
                    keyring.delete_password(APP_NAME, "tmdb_api_key")
                except keyring.errors.PasswordDeleteError:
                    pass
        except Exception:
            if settings.get("tmdb_api_key"):
                raise RuntimeError("Windows secure credential storage is unavailable. Your API key was not saved.")
        temporary = self._settings_path.with_suffix(".tmp")
        value = {key: item for key, item in settings.items() if key != "tmdb_api_key"}
        temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
        os.replace(temporary, self._settings_path)

    def _start_metadata_if_needed(self) -> None:
        settings = self._settings()
        if not settings.get("tmdb_api_key") or not self._paths.library.is_file():
            return
        try:
            self.start_metadata_enrichment()
        except Exception as exc:
            print(f"TMDB background enrichment was not started: {type(exc).__name__}: {exc}", file=sys.stderr)

    def status(self) -> dict:
        settings = self._settings()
        try:
            database = load_database(self._paths.library)
            entry_count = len(database.diary)
            film_count = len(database.films)
            enriched_count = sum(1 for film in database.films if film.tmdb_id)
            missing_count = film_count - enriched_count
        except ValueError:
            entry_count = film_count = enriched_count = missing_count = 0
        return {"configured": bool(settings.get("rss_urls")), "has_api_key": bool(settings.get("tmdb_api_key")),
                "has_archive": bool(entry_count or film_count), "diary_entries": entry_count, "films": film_count,
                "tmdb_matched": enriched_count, "tmdb_missing": missing_count,
                "data_directory": str(app_data_dir())}

    def settings(self) -> dict:
        saved = self._settings()
        return {"tmdb_api_key": saved.get("tmdb_api_key", ""), "rss_urls": saved.get("rss_urls", [])}

    def save_settings(self, tmdb_api_key: str, rss_urls: list[str]) -> dict:
        urls = [str(value).strip() for value in rss_urls if str(value).strip()]
        for url in urls:
            if not (url.startswith("https://") and "letterboxd.com" in url.split("/", 3)[2]):
                raise ValueError("Each RSS URL must be an HTTPS Letterboxd feed URL.")
        settings = {"tmdb_api_key": str(tmdb_api_key).strip(), "rss_urls": urls}
        self._save_settings(settings)
        return {"saved": True}

    def save_tmdb_key(self, tmdb_api_key: str) -> dict:
        settings = self._settings()
        settings["tmdb_api_key"] = str(tmdb_api_key).strip()
        self._save_settings(settings)
        return {"saved": True, "has_api_key": bool(settings["tmdb_api_key"])}

    def metadata_status(self) -> dict:
        return dict(self._metadata_job)

    def start_metadata_enrichment(self) -> dict:
        api_key = self._settings().get("tmdb_api_key", "")
        if not api_key:
            raise ValueError("Save a TMDB API key first.")
        database = load_database(self._paths.library)
        # A verified TMDB ID is the checkpoint: re-query only films that have
        # not matched yet. Partial metadata is still useful, and re-fetching its
        # full credits on every launch wastes thousands of requests.
        pending = [film for film in database.films if not film.tmdb_id]
        latest_diary_date = {}
        for entry in database.diary:
            latest_diary_date[entry.film_id] = max(
                entry.watched_date, latest_diary_date.get(entry.film_id, "")
            )
        # Diary entries carry a watch date, so those films always lead the queue
        # newest-first. The bulk watched.csv list has no chronology; keep it in
        # a documented stable order without presenting it as recent history.
        diary_pending = [film for film in pending if film.film_id in latest_diary_date]
        other_pending = [film for film in pending if film.film_id not in latest_diary_date]
        diary_pending.sort(key=lambda film: latest_diary_date[film.film_id], reverse=True)
        # Films without a diary date have no reliable recency signal in the
        # Letterboxd export. Interleave them by release year so progress does
        # not misleadingly look like an alphabetical recency queue.
        other_pending.sort(key=lambda film: (
            -(film.release_year or 0),
            film.title.casefold(),
        ))
        pending = diary_pending + other_pending
        matched_before = len(database.films) - len(pending)
        if not pending:
            self._metadata_job = {"running": False, "state": "complete", "phase": "complete",
                                  "completed": 0, "persisted": 0, "total": 0,
                                  "archive_total": len(database.films),
                                  "initially_matched": len(database.films), "matched": len(database.films),
                                  "current_film": None, "enriched": 0, "warnings": 0, "error": None}
            return {"started": False, "missing": 0}
        with self._lock:
            if self._busy:
                raise RuntimeError("An import, RSS sync, or metadata lookup is already running.")
            self._busy = True
            self._metadata_job = {"running": True, "state": "running", "phase": "validating", "completed": 0,
                                  "persisted": 0, "total": len(pending), "current_film": None,
                                  "archive_total": len(database.films), "initially_matched": matched_before,
                                  "matched": matched_before, "enriched": 0, "warnings": 0, "error": None}
        threading.Thread(target=self._run_metadata_enrichment, args=(api_key, pending, matched_before),
                         name="letterboxd-tmdb-enrichment", daemon=True).start()
        return {"started": True, "total": len(pending)}

    def _run_metadata_enrichment(self, api_key: str, pending: list, matched_before: int) -> None:
        job = self._metadata_job
        warnings = 0
        enriched = 0
        try:
            client = TMDBClient()
            self._metadata_job = {**job, "phase": "validating"}
            client.validate_api_key(api_key)
            self._metadata_job = {**self._metadata_job, "phase": "looking_up"}
            database = load_database(self._paths.library)
            films_by_id = {film.film_id: film for film in database.films}
            batch_size = 25
            for start in range(0, len(pending), batch_size):
                batch = pending[start:start + batch_size]
                def report_progress(completed, _batch_total, offset=start):
                    film = pending[offset + completed - 1]
                    self._metadata_job = {**self._metadata_job, "phase": "looking_up",
                                          "completed": offset + completed, "current_film": film.title}
                result = enrich_films(batch, api_key, client, progress_callback=report_progress)
                warnings += len(result.warnings)
                enriched += result.enriched_count
                for film in result.films:
                    films_by_id[film.film_id] = film
                database = Database(films=sorted(films_by_id.values(), key=lambda film: film.title.casefold()),
                                    diary=database.diary)
                save_database(database, self._paths.library)
                self._paths.analytics.parent.mkdir(parents=True, exist_ok=True)
                self._paths.analytics.write_text(
                    json.dumps(calculate_analytics(database, date.today()), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                job = {"running": True, "state": "running", "phase": "looking_up", "completed": min(start + len(batch), len(pending)),
                       "persisted": min(start + len(batch), len(pending)), "total": len(pending),
                       "archive_total": len(database.films), "initially_matched": matched_before,
                       "matched": sum(1 for film in database.films if film.tmdb_id),
                       "current_film": batch[-1].title, "enriched": enriched, "warnings": warnings, "error": None}
                self._metadata_job = job
            run_build("build", self._paths, env={})
            self._metadata_job = {**job, "running": False, "state": "complete", "enriched": enriched,
                                  "warnings": warnings, "error": None,
                                  "matched": sum(1 for film in database.films if film.tmdb_id)}
        except TMDBError as exc:
            message = str(exc)
            if "401" in message:
                message = "TMDB rejected this credential. Check that it is a current API key or Read Access Token, then save it again in Settings."
            elif "request failed after retries" in message:
                message = "Couldn’t reach TMDB. Check your internet connection and try again. Your saved film details are safe."
            self._metadata_job = {**job, "running": False, "state": "error", "error": message}
        except Exception as exc:
            self._metadata_job = {**job, "running": False, "state": "error",
                                  "error": f"{type(exc).__name__}: {exc}"}
        finally:
            with self._lock:
                self._busy = False

    def choose_export(self) -> dict | None:
        window = webview.windows[0]
        selected = window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False,
                                               file_types=("Letterboxd export (*.zip)",))
        return {"path": selected[0]} if selected else None

    def import_export(self, archive_path: str) -> dict:
        archive = Path(archive_path).resolve()
        if not archive.is_file() or archive.suffix.casefold() != ".zip":
            raise ValueError("Choose a valid Letterboxd export ZIP.")
        with self._lock:
            if self._busy:
                raise RuntimeError("An import or RSS sync is already running.")
            self._busy = True
        try:
            # Keep importing a large history quick. Existing-film metadata runs in
            # resumable background batches after the archive has been saved.
            result = run_build("import", self._paths, env={}, export_path=archive)
            return {"imported": result.imported_count, "films": len(result.database.films), "warnings": result.warnings}
        finally:
            with self._lock:
                self._busy = False

    def _sync(self) -> dict:
        settings = self._settings()
        urls = settings.get("rss_urls", [])
        if not urls:
            raise ValueError("Add at least one Letterboxd RSS URL in Settings first.")
        library = load_database(self._paths.library)
        combined = Database(films=library.films, diary=library.diary)
        synced_count = 0
        warnings = []
        with self._lock:
            if self._busy:
                raise RuntimeError("An import or RSS sync is already running.")
            self._busy = True
        try:
            for url in urls:
                result = run_build("sync", self._paths, env={"LETTERBOXD_RSS_URL": url,
                                    "TMDB_API_KEY": settings.get("tmdb_api_key", "")})
                combined = result.database
                synced_count += result.synced_count
                warnings.extend(result.warnings)
            return {"synced": synced_count, "entries": len(combined.diary), "warnings": warnings}
        finally:
            with self._lock:
                self._busy = False

    def sync_on_open(self) -> dict:
        if not self._paths.library.is_file():
            return {"skipped": True, "reason": "Import your Letterboxd export to start your archive."}
        return self._sync()

    def sync_now(self) -> dict:
        return self._sync()

    def dashboard_url(self) -> str:
        if self._server is None:
            raise RuntimeError("The local dashboard server has not started.")
        return f"http://127.0.0.1:{self._server.server_port}/index.html"

    def start_dashboard_server(self) -> None:
        if self._server is not None:
            return
        # Serve packaged UI assets from the app bundle and per-user archive data
        # from AppData. In --onedir builds, _MEIPASS is a fresh temporary folder
        # on every launch and must never be treated as persistent user storage.
        static_root = self._paths.root
        user_paths = self._paths

        class DashboardHandler(SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(static_root), **kwargs)

            def translate_path(self, path):
                relative = super().translate_path(path)
                relative_path = Path(relative).relative_to(static_root)
                if relative_path.parts[:1] == ("data",) and len(relative_path.parts) == 2:
                    filename = relative_path.parts[1]
                    if filename == "library.json":
                        return str(user_paths.library)
                    if filename == "analytics.json":
                        return str(user_paths.analytics)
                return str(static_root / relative_path)

        handler = DashboardHandler
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, name="letterboxd-dashboard", daemon=True).start()

    def read_json(self, name: str) -> dict:
        if name not in {"library", "analytics"}:
            raise ValueError("Unknown archive file.")
        target = self._paths.library if name == "library" else self._paths.analytics
        if not target.is_file():
            return {}
        return json.loads(target.read_text(encoding="utf-8"))

    def open_settings(self) -> None:
        self.start_dashboard_server()
        window = webview.windows[0]
        window.load_url(f"http://127.0.0.1:{self._server.server_port}/desktop/setup.html")

    def open_external_url(self, url: str) -> dict:
        parsed = urlparse(str(url))
        if parsed.scheme != "https" or parsed.hostname != "letterboxd.com" or parsed.path != "/user/exportdata":
            raise ValueError("Only the official Letterboxd export page can be opened here.")
        webbrowser.open("https://letterboxd.com/user/exportdata", new=2)
        return {"opened": True}

    def show_dashboard(self) -> None:
        run_build("build", self._paths, env={})
        self.start_dashboard_server()
        webview.windows[0].load_url(self.dashboard_url())

    def launch_status(self) -> dict:
        return self._launch_result

    def _sync_on_launch(self) -> None:
        try:
            result = self.sync_on_open()
            self._launch_result = {"sync": True, "synced": result.get("synced", 0), "error": None}
        except Exception as exc:
            self._launch_result = {"sync": True, "synced": 0, "error": f"{type(exc).__name__}: {exc}"}
            # Keep processing the archive already on disk when RSS is unavailable.
        try:
            run_build("build", self._paths, env={})
            webview.windows[0].evaluate_js("window.loadArchive && window.loadArchive()")
            self._start_metadata_if_needed()
        except Exception as exc:
            print(f"Dashboard refresh failed: {type(exc).__name__}", file=sys.stderr)

    def startup_error(self, message: str) -> None:
        try:
            webview.windows[0].evaluate_js("document.body.innerHTML = '<main style=\"font:16px Segoe UI,sans-serif;background:#0a0d0b;color:#f1f5f1;min-height:100vh;padding:48px;box-sizing:border-box\"><h1>Could not start the dashboard</h1><p id=\"startup-error\"></p><button onclick=\"window.pywebview.api.show_dashboard()\">Try again</button><button onclick=\"window.pywebview.api.open_settings()\">Settings</button></main>';document.getElementById('startup-error').textContent = " + json.dumps(message) + ";")
        except Exception:
            pass

    def desktop_log(self, message: str) -> None:
        print(f"Desktop UI: {str(message)[:1000]}", file=sys.stderr)


def main() -> None:
    api = DesktopAPI()
    # Start in Windows' native maximized state so the frame respects the
    # work area above the taskbar. Keep the restored size within a common
    # laptop work area too; the old 1440x900 client size overflowed 768p screens.
    window = webview.create_window(APP_NAME, str(resource_dir() / "desktop" / "setup.html"),
                                   js_api=api, width=1200, height=660, min_size=(920, 600),
                                   maximized=True, background_color="#0a0d0b")

    def on_loaded(*_args) -> None:
        try:
            window.evaluate_js("window.pywebview.api.desktop_log('Window loaded: '+location.href)")
        except Exception:
            pass

    window.events.loaded += on_loaded
    def initialize() -> None:
        try:
            api._paths.site.mkdir(parents=True, exist_ok=True)
            api._paths.library.parent.mkdir(parents=True, exist_ok=True)
            # An empty archive gives the dashboard a useful first-run state.
            if not api._paths.library.is_file():
                save_database(Database(), api._paths.library)
            database = load_database(api._paths.library)
            if not api._settings_path.exists() or not database.films:
                window.load_url((resource_dir() / "desktop" / "setup.html").as_uri())
                return
            run_build("build", api._paths, env={})
            api.start_dashboard_server()
            window.load_url(api.dashboard_url())
            if api._settings().get("rss_urls") and (database.diary or database.films):
                threading.Thread(target=api._sync_on_launch, daemon=True).start()
            else:
                api._launch_result = {"sync": False, "synced": 0, "error": None}
                if api._settings().get("tmdb_api_key") and database.films:
                    threading.Thread(target=api._start_metadata_if_needed, daemon=True).start()
        except Exception as exc:
            print(f"Desktop startup failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            api.startup_error(f"{type(exc).__name__}: {exc}")

    webview.start(initialize, debug=False)


if __name__ == "__main__":
    main()
