import tempfile, unittest
from pathlib import Path
from scripts.letterboxd.models import Database, Film, DiaryEntry
from scripts.letterboxd.store import load_database, save_database, merge_database

class StoreTests(unittest.TestCase):
    def test_missing_database_returns_empty_database(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(load_database(Path(d) / 'missing.json'), Database())
    def test_malformed_database_raises_clear_value_error(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'bad.json'; p.write_text('{broken')
            with self.assertRaises(ValueError): load_database(p)
    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'library.json'
            db = Database(films=[Film(film_id='f1', title='Film')], diary=[DiaryEntry(entry_id='e1', film_id='f1', watched_date='2026-01-01')])
            save_database(db, p)
            self.assertEqual(load_database(p).to_dict(), db.to_dict())
    def test_merge_is_idempotent_and_preserves_existing_records(self):
        old = Database(films=[Film(film_id='f1', title='Film')], diary=[DiaryEntry(entry_id='e1', film_id='f1', watched_date='2026-01-01')])
        incoming = Database(films=[Film(film_id='f2', title='New')], diary=[DiaryEntry(entry_id='e1', film_id='f1', watched_date='2026-01-01'), DiaryEntry(entry_id='e2', film_id='f2', watched_date='2026-01-02')])
        merged = merge_database(old, incoming)
        self.assertEqual(len(merged.diary), 2)
        self.assertEqual(len(merge_database(merged, incoming).diary), 2)
        self.assertEqual({f.film_id for f in merged.films}, {'f1', 'f2'})
    def test_boxd_short_link_alias_merges_into_existing_film_and_remaps_diary(self):
        old = Database(films=[Film(film_id='known-film', title='Arrival', release_year=2016,
                                   letterboxd_uri='https://boxd.it/old')])
        incoming = Database(films=[Film(film_id='new-alias', title='Arrival', release_year=2016,
                                        letterboxd_uri='https://boxd.it/new', user_rating=4)],
                            diary=[DiaryEntry(entry_id='new-alias:2026-02-01:0', film_id='new-alias',
                                              watched_date='2026-02-01', rating=4)])
        merged = merge_database(old, incoming)
        self.assertEqual(len(merged.films), 1)
        self.assertEqual(merged.diary[0].film_id, 'known-film')
        self.assertEqual(merged.films[0].user_rating, 4)

if __name__ == '__main__': unittest.main()
