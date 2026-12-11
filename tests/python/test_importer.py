import tempfile, unittest, zipfile
from pathlib import Path
from scripts.letterboxd.importer import parse_export_zip

class ImporterTests(unittest.TestCase):
    def make_zip(self, files):
        tmp = tempfile.NamedTemporaryFile(suffix='.zip', delete=False); tmp.close()
        with zipfile.ZipFile(tmp.name, 'w') as archive:
            for name, content in files.items(): archive.writestr(name, content)
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return tmp.name
    def test_imports_diary_with_reordered_headers_and_bom(self):
        content = '\ufeffWatched Date,Letterboxd URI,Year,Name,Rating,Rewatch,Review\n2026-01-02,https://letterboxd.com/film/inception/,2010,Inception,4.5,No,Great film\n'
        result = parse_export_zip(self.make_zip({'diary.csv': content}))
        self.assertEqual(len(result.diary), 1); self.assertEqual(result.diary[0].watched_date, '2026-01-02')
        self.assertEqual(result.diary[0].rating, 4.5); self.assertEqual(result.diary[0].review, 'Great film')
        self.assertEqual(result.films[0].release_year, 2010)
    def test_missing_optional_files_do_not_block_import(self):
        result = parse_export_zip(self.make_zip({'diary.csv': 'Date,Name,Year,Letterboxd URI\n2026-02-01,Arrival,2016,https://letterboxd.com/film/arrival/\n'}))
        self.assertEqual(len(result.diary), 1); self.assertTrue(result.warnings)
    def test_duplicate_rows_and_blank_rows_are_ignored(self):
        row = '2026-02-01,Arrival,2016,https://letterboxd.com/film/arrival/\n'
        result = parse_export_zip(self.make_zip({'diary.csv': 'Date,Name,Year,Letterboxd URI\n' + row + '\n' + row}))
        self.assertEqual(len(result.diary), 1)
    def test_editing_review_does_not_create_a_second_diary_entry(self):
        first = 'Date,Name,Year,Letterboxd URI,Rating,Review\\n2026-02-01,Arrival,2016,https://letterboxd.com/film/arrival/,4,First review\\n'
        second = first.replace('First review', 'Updated review')
        a = parse_export_zip(self.make_zip({'diary.csv': first}))
        b = parse_export_zip(self.make_zip({'diary.csv': second}))
        self.assertEqual(a.diary[0].entry_id, b.diary[0].entry_id)
    def test_malformed_optional_csv_does_not_discard_valid_diary(self):
        result = parse_export_zip(self.make_zip({'diary.csv': 'Date,Name,Year,Letterboxd URI\n2026-02-01,Arrival,2016,https://letterboxd.com/film/arrival/\n', 'reviews.csv': b'\xff\xfe\x00'}))
        self.assertEqual(len(result.diary), 1); self.assertTrue(any('reviews.csv' in warning for warning in result.warnings))
    def test_zip_path_traversal_is_rejected(self):
        with self.assertRaises(ValueError): parse_export_zip(self.make_zip({'../diary.csv': 'Date,Name\n'}))
    def test_malformed_rows_are_reported_and_valid_rows_survive(self):
        content = 'Date,Name,Year,Letterboxd URI\nnot-a-date,Film,2000,https://letterboxd.com/film/film/\n2026-02-01,Arrival,2016,https://letterboxd.com/film/arrival/\n'
        result = parse_export_zip(self.make_zip({'diary.csv': content}))
        self.assertEqual(len(result.diary), 1); self.assertTrue(result.warnings)
if __name__ == '__main__': unittest.main()
