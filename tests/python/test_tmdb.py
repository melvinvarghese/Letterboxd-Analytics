import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from scripts.letterboxd.models import Film
from scripts.letterboxd.tmdb import enrich_films, TMDBClient, TMDBError

class FakeClient:
    def __init__(self, results=None, details=None, error=None):
        self.results = results if results is not None else [{'id':27205,'title':'Inception','release_date':'2010-07-16','poster_path':'/poster.jpg','backdrop_path':'/backdrop.jpg'}]
        self.details = details if details is not None else {'id':27205,'runtime':148,'genres':[{'name':'Science Fiction'}],'overview':'A dream within a dream.'}
        self.error = error
    def search_movie(self, title, year, api_key):
        if self.error: raise self.error
        return self.results
    def movie_details(self, tmdb_id, api_key): return self.details

class TMDBTests(unittest.TestCase):
    def test_enriches_exact_title_and_year_match(self):
        film = enrich_films([Film('inception','Inception',2010)], 'secret', FakeClient()).films[0]
        self.assertEqual(film.tmdb_id, 27205); self.assertEqual(film.runtime, 148)
        self.assertEqual(film.poster_path, '/poster.jpg'); self.assertEqual(film.genres, ['Science Fiction'])
    def test_existing_tmdb_id_skips_search_and_fetches_details(self):
        film = enrich_films([Film('inception','Inception',2010,tmdb_id=27205)], 'secret', FakeClient()).films[0]
        self.assertEqual(film.tmdb_id, 27205); self.assertEqual(film.runtime, 148)
    def test_no_exact_match_leaves_film_unchanged(self):
        client = FakeClient(results=[{'id':1,'title':'Interstellar','release_date':'2014-01-01'}])
        result = enrich_films([Film('inception','Inception',2010)], 'secret', client)
        self.assertIsNone(result.films[0].tmdb_id); self.assertTrue(result.warnings)
    def test_missing_key_leaves_film_unchanged(self):
        result = enrich_films([Film('inception','Inception',2010)], '', FakeClient())
        self.assertIsNone(result.films[0].tmdb_id); self.assertTrue(result.warnings)
    def test_timeout_preserves_existing_metadata(self):
        result = enrich_films([Film('inception','Inception',2010,poster_path='/old.jpg')], 'secret', FakeClient(error=TimeoutError('timeout')))
        self.assertEqual(result.films[0].poster_path, '/old.jpg'); self.assertTrue(result.warnings)
    def test_malformed_response_is_reported(self):
        result = enrich_films([Film('inception','Inception',2010)], 'secret', FakeClient(results={'unexpected':'object'}))
        self.assertIsNone(result.films[0].tmdb_id); self.assertTrue(result.warnings)
    def test_rate_limit_retries_a_bounded_number_of_times(self):
        client = TMDBClient(); error = HTTPError('https://api.themoviedb.org/3/search/movie',429,'rate limit',{},None)
        with patch('scripts.letterboxd.tmdb.urlopen', side_effect=error) as request, patch('scripts.letterboxd.tmdb.sleep'):
            with self.assertRaises(TMDBError): client._get_json('https://api.themoviedb.org/3/search/movie?api_key=x')
        self.assertEqual(request.call_count, 3)
if __name__ == '__main__': unittest.main()
