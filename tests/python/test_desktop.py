import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.letterboxd.models import Database, DiaryEntry, Film
from scripts.letterboxd.store import save_database
from scripts.letterboxd.tmdb import EnrichmentResult


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patcher = patch.dict(os.environ, {"LOCALAPPDATA": str(self.root)})
        self.patcher.start()
        import desktop.app as desktop_app
        desktop_app.app_data_dir.cache_clear() if hasattr(desktop_app.app_data_dir, "cache_clear") else None
        self.module = desktop_app
        self.api = desktop_app.DesktopAPI()

    def tearDown(self):
        self.patcher.stop()
        self.temp.cleanup()

    def test_settings_validate_letterboxd_https_urls_and_save_rss_only(self):
        with self.assertRaises(ValueError):
            self.api.save_settings("", ["https://example.com/feed"])
        self.api.save_settings("", ["https://letterboxd.com/member/rss/"])
        raw = json.loads(self.api._settings_path.read_text(encoding="utf-8"))
        self.assertNotIn("tmdb_api_key", raw)
        self.assertEqual(self.api.settings()["rss_urls"], ["https://letterboxd.com/member/rss/"])

    def test_settings_file_is_created_only_after_validation(self):
        with self.assertRaises(ValueError):
            self.api.save_settings("", ["http://letterboxd.com/member/rss/"])
        self.assertFalse(self.api._settings_path.exists())

    def test_tmdb_key_can_be_saved_independently_without_dropping_rss_urls(self):
        self.api._settings_path.write_text(json.dumps({"rss_urls": ["https://letterboxd.com/member/rss/"]}), encoding="utf-8")
        with patch.object(self.api, "_save_settings") as save:
            result = self.api.save_tmdb_key("test-key")
        self.assertTrue(result["has_api_key"])
        save.assert_called_once_with({"rss_urls": ["https://letterboxd.com/member/rss/"], "tmdb_api_key": "test-key"})

    def test_metadata_lookup_saves_results_in_the_background(self):
        save_database(Database(films=[Film("arrival", "Arrival", 2016)]), self.api._paths.library)
        with patch.object(self.api, "_settings", return_value={"tmdb_api_key": "test-key"}), \
             patch("desktop.app.TMDBClient") as client, \
             patch("desktop.app.enrich_films", return_value=EnrichmentResult([Film("arrival", "Arrival", 2016, poster_path="/arrival.jpg")], [], 1)), \
             patch("desktop.app.run_build"):
            client.return_value.validate_api_key.return_value = None
            result = self.api.start_metadata_enrichment()
            self.assertTrue(result["started"])
            deadline = time.monotonic() + 2
            while self.api.metadata_status()["running"] and time.monotonic() < deadline:
                time.sleep(.01)
        self.assertEqual(self.api.metadata_status()["state"], "complete")
        self.assertEqual(self.api.metadata_status()["enriched"], 1)
        self.assertEqual(self.api.metadata_status()["persisted"], 1)
        self.assertTrue(self.api._paths.analytics.is_file())

    def test_metadata_lookup_prioritizes_most_recent_diary_films(self):
        database = Database(
            films=[Film("older", "Older"), Film("newest", "Newest"), Film("no-diary", "No diary")],
            diary=[DiaryEntry("old-entry", "older", "2020-01-01"),
                   DiaryEntry("new-entry", "newest", "2026-05-02")],
        )
        save_database(database, self.api._paths.library)
        with patch.object(self.api, "_settings", return_value={"tmdb_api_key": "test-key"}), \
             patch("desktop.app.threading.Thread") as thread:
            self.api.start_metadata_enrichment()
        pending = thread.call_args.kwargs["args"][1]
        self.assertEqual([film.film_id for film in pending], ["newest", "older", "no-diary"])

    def test_opening_archive_can_start_metadata_enrichment_from_saved_key(self):
        save_database(Database(films=[Film("f1", "Film One")]), self.api._paths.library)
        with patch.object(self.api, "_settings", return_value={"tmdb_api_key": "stored"}), \
             patch.object(self.api, "start_metadata_enrichment", return_value={"started": True}) as start:
            self.api._start_metadata_if_needed()
        start.assert_called_once_with()

    def test_opening_archive_without_saved_key_skips_background_enrichment(self):
        save_database(Database(films=[Film("f1", "Film One")]), self.api._paths.library)
        with patch.object(self.api, "_settings", return_value={}), \
             patch.object(self.api, "start_metadata_enrichment") as start:
            self.api._start_metadata_if_needed()
        start.assert_not_called()

    def test_local_json_bridge_only_exposes_archive_files(self):
        save_database(Database(), self.api._paths.library)
        self.assertEqual(self.api.read_json("library")["schema_version"], 1)
        with self.assertRaises(ValueError):
            self.api.read_json("settings")


if __name__ == "__main__":
    unittest.main()
