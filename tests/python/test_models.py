import unittest
from scripts.letterboxd.models import Film, DiaryEntry, Database, stable_film_id, stable_entry_id

class ModelTests(unittest.TestCase):
    def test_film_id_is_stable_for_same_letterboxd_identity(self):
        self.assertEqual(stable_film_id('https://letterboxd.com/film/inception/'), stable_film_id('https://letterboxd.com/film/inception/'))
    def test_diary_entry_id_uses_film_and_date_when_source_id_missing(self):
        self.assertEqual(stable_entry_id('inception', '2026-01-02'), 'inception:2026-01-02')
    def test_optional_fields_round_trip_as_null(self):
        film = Film(film_id='inception', title='Inception')
        entry = DiaryEntry(entry_id='e1', film_id='inception', watched_date='2026-01-02')
        restored = Database.from_dict(Database(films=[film], diary=[entry]).to_dict())
        self.assertIsNone(restored.films[0].tmdb_id)
        self.assertIsNone(restored.diary[0].rating)
    def test_invalid_diary_entry_is_rejected(self):
        with self.assertRaises(ValueError):
            DiaryEntry(entry_id='', film_id='inception', watched_date='not-a-date')

if __name__ == '__main__': unittest.main()
