import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from scripts.letterboxd.models import Film
from scripts.letterboxd.tmdb import enrich_films, TMDBClient, TMDBError

class FakeClient:
    def __init__(self, results=None, details=None, error=None):
        self.results = results if results is not None else [{'id':27205,'title':'Inception','release_date':'2010-07-16','poster_path':'/poster.jpg','backdrop_path':'/backdrop.jpg'}]
        self.details = details if details is not None else {'id':27205,'title':'Inception','original_title':'Inception','release_date':'2010-07-16','runtime':148,'genres':[{'name':'Science Fiction'}],'overview':'A dream within a dream.'}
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
    def test_imports_primary_language_name_from_tmdb(self):
        details={'id':27205,'title':'Inception','original_title':'Inception','release_date':'2010-07-16','runtime':148,'genres':[],'overview':'Story','original_language':'ja',
                 'spoken_languages':[{'iso_639_1':'ja','english_name':'Japanese','name':'日本語'}]}
        film=enrich_films([Film('inception','Inception',2010)],'secret',FakeClient(details=details)).films[0]
        self.assertEqual(film.original_language,'Japanese')
    def test_existing_tmdb_id_skips_search_and_fetches_details(self):
        film = enrich_films([Film('inception','Inception',2010,tmdb_id=27205)], 'secret', FakeClient()).films[0]
        self.assertEqual(film.tmdb_id, 27205); self.assertEqual(film.runtime, 148)
    def test_existing_tmdb_id_is_replaced_when_details_are_for_another_film(self):
        class TrackingClient(FakeClient):
            def __init__(self): super().__init__(); self.searches=0
            def movie_details(self, tmdb_id, api_key):
                if tmdb_id == 27205: return self.details
                return {**self.details,'id':tmdb_id,'title':'Interstellar','original_title':'Interstellar','release_date':'2014-11-07'}
            def search_movie(self, title, year, api_key): self.searches+=1; return super().search_movie(title,year,api_key)
        client=TrackingClient()
        film=enrich_films([Film('inception','Inception',2010,tmdb_id=123)],'secret',client).films[0]
        self.assertEqual(film.tmdb_id,27205); self.assertEqual(client.searches,1)
    def test_title_and_year_must_both_match_before_metadata_is_applied(self):
        wrong_title=FakeClient(details={'id':27205,'title':'Interstellar','original_title':'Interstellar','release_date':'2010-07-16','genres':[{'name':'Drama'}]})
        result=enrich_films([Film('inception','Inception',2010)],'secret',wrong_title)
        self.assertIsNone(result.films[0].tmdb_id); self.assertEqual(result.films[0].genres,[])
        wrong_year=FakeClient(details={'id':27205,'title':'Inception','original_title':'Inception','release_date':'2011-07-16','genres':[{'name':'Drama'}]})
        result=enrich_films([Film('inception','Inception',2010)],'secret',wrong_year)
        self.assertIsNone(result.films[0].tmdb_id); self.assertEqual(result.films[0].genres,[])
    def test_unverified_old_tmdb_data_is_removed_instead_of_kept(self):
        wrong=FakeClient(details={'id':123,'title':'Interstellar','original_title':'Interstellar','release_date':'2014-11-07','genres':[{'name':'Drama'}]})
        result=enrich_films([Film('inception','Inception',2010,tmdb_id=123,poster_path='/wrong.jpg',directors=['Wrong Director'],cast=['Wrong Actor'])],'secret',wrong)
        film=result.films[0]
        self.assertIsNone(film.tmdb_id); self.assertIsNone(film.poster_path); self.assertEqual(film.directors,[]); self.assertEqual(film.cast,[])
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
    def test_read_access_token_uses_bearer_auth_for_v3_search(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_args): return False
            def read(self): return b'{"results": []}'
        token = 'x' * 100
        client = TMDBClient()
        with patch('scripts.letterboxd.tmdb.urlopen', return_value=Response()) as request:
            self.assertEqual(client.search_movie('Arrival', 2016, token), [])
        sent = request.call_args.args[0]
        self.assertEqual(sent.get_header('Authorization'), f'Bearer {token}')
        self.assertNotIn('api_key=', sent.full_url)
    def test_enrichment_reports_progress_after_each_film(self):
        progress=[]
        films=[Film('one','Inception',2010),Film('two','Inception',2010)]
        enrich_films(films,'secret',FakeClient(),progress_callback=lambda done,total: progress.append((done,total)))
        self.assertEqual(progress,[(1,2),(2,2)])
if __name__ == '__main__': unittest.main()
