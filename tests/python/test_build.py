import tempfile, unittest, zipfile
from pathlib import Path
from scripts.letterboxd.build import BuildPaths, run_build

class FakeRSS:
    def fetch_feed(self,url):
        return b'''<rss><channel><item><title>New Film, 2020</title><link>https://letterboxd.com/user/film/new-film/</link><guid>new-entry</guid><pubDate>Mon, 02 Feb 2026 00:00:00 +0000</pubDate><letterboxd:filmTitle xmlns:letterboxd="https://letterboxd.com">New Film</letterboxd:filmTitle><letterboxd:filmYear xmlns:letterboxd="https://letterboxd.com">2020</letterboxd:filmYear><letterboxd:watchedDate xmlns:letterboxd="https://letterboxd.com">2026-02-01</letterboxd:watchedDate></item></channel></rss>'''
class FakeTMDB:
    def search_movie(self,title,year,api_key): return []
    def movie_details(self,tmdb_id,api_key): return {}

class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        (self.root/'index.html').write_text('<main>Dashboard</main>')
        (self.root/'assets').mkdir(); (self.root/'assets'/'app.css').write_text('body{}')
        (self.root/'imports').mkdir(); (self.root/'data').mkdir()
        with zipfile.ZipFile(self.root/'imports'/'letterboxd-export.zip','w') as z:
            z.writestr('diary.csv','Date,Name,Year,Letterboxd URI,Rating\n2026-01-01,Old Film,2000,https://letterboxd.com/film/old-film/,4\n')
        self.paths=BuildPaths.from_root(self.root)
    def tearDown(self): self.temp.cleanup()
    def test_import_mode_persists_data_and_stages_site(self):
        result=run_build('import',self.paths,env={},tmdb_client=FakeTMDB())
        self.assertEqual(len(result.database.diary),1); self.assertTrue((self.root/'_site'/'index.html').exists()); self.assertTrue((self.root/'_site'/'data'/'library.json').exists())
    def test_sync_mode_adds_rss_entries_without_erasing_history(self):
        run_build('import',self.paths,env={})
        result=run_build('sync',self.paths,env={'LETTERBOXD_RSS_URL':'https://letterboxd.com/user/rss/'},rss_client=FakeRSS())
        self.assertEqual({e.entry_id for e in result.database.diary},{'old-film:2026-01-01:0','new-entry'})
    def test_sync_without_feed_secret_fails_safely(self):
        with self.assertRaises(ValueError): run_build('sync',self.paths,env={})
    def test_build_mode_rebuilds_analytics_without_network(self):
        run_build('import',self.paths,env={}); result=run_build('build',self.paths,env={})
        self.assertEqual(result.analytics['totals']['films_watched'],1)
    def test_synthetic_archive_runs_import_sync_and_build_end_to_end(self):
        imported=run_build('import',self.paths,env={},tmdb_client=FakeTMDB())
        self.assertEqual(imported.imported_count,1)
        self.assertEqual(imported.database.diary[0].film_id,'old-film')

        synced=run_build('sync',self.paths,env={'LETTERBOXD_RSS_URL':'https://letterboxd.com/user/rss/'},rss_client=FakeRSS())
        self.assertEqual(synced.synced_count,1)
        self.assertEqual({entry.film_id for entry in synced.database.diary},{'old-film','new-film'})

        rebuilt=run_build('build',self.paths,env={})
        self.assertEqual(len(rebuilt.database.diary),2)
        self.assertEqual(rebuilt.analytics['totals']['films_watched'],2)
        self.assertTrue((self.root/'_site'/'index.html').is_file())
        self.assertTrue((self.root/'_site'/'data'/'library.json').is_file())
        self.assertTrue((self.root/'_site'/'data'/'analytics.json').is_file())
        self.assertFalse(any(path.name=='letterboxd-export.zip' for path in (self.root/'_site').rglob('*')))
    def test_secrets_are_not_written_to_generated_site(self):
        run_build('import',self.paths,env={'TMDB_API_KEY':'never-publish-this'},tmdb_client=FakeTMDB())
        for file in (self.root/'_site').rglob('*'):
            if file.is_file(): self.assertNotIn('never-publish-this',file.read_text(errors='ignore'))
    def test_import_accepts_user_selected_zip_without_staging_it_as_public_data(self):
        external=self.root/'user-selected-export.zip'
        with zipfile.ZipFile(external,'w') as z:
            z.writestr('diary.csv','Date,Name,Year,Letterboxd URI\n2026-03-01,Private Film,2021,https://letterboxd.com/film/private-film/\n')
        result=run_build('import',self.paths,env={},tmdb_client=FakeTMDB(),export_path=external)
        self.assertEqual(result.imported_count,1)
        self.assertFalse((self.root/'_site'/'imports').exists())
    def test_desktop_external_data_paths_build_without_repository_data_folder(self):
        external=self.root/'local-app-data'; external.mkdir()
        paths=BuildPaths(self.root,external/'archive.zip',external/'library.json',external/'analytics.json',external/'site')
        run_build('import',paths,env={},tmdb_client=FakeTMDB(),export_path=self.root/'imports'/'letterboxd-export.zip')
        self.assertTrue((external/'site'/'data'/'library.json').is_file())
        self.assertTrue((external/'site'/'data'/'analytics.json').is_file())
if __name__=='__main__': unittest.main()
