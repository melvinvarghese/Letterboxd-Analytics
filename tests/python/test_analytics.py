import unittest
from datetime import date
from scripts.letterboxd.models import Database, Film, DiaryEntry
from scripts.letterboxd.analytics import calculate_analytics
class AnalyticsTests(unittest.TestCase):
    def test_empty_library_returns_zero_totals(self):
        result=calculate_analytics(Database(),date(2026,12,11))
        self.assertEqual(result['totals']['films_watched'],0); self.assertEqual(result['totals']['diary_entries'],0); self.assertIsNone(result['totals']['average_rating'])
    def test_counts_rewatches_and_uses_runtime_when_available(self):
        db=Database(films=[Film('f1','Film One',2000,runtime=120,genres=['Drama'],directors=['A Director'])],diary=[DiaryEntry('e1','f1','2026-01-01',4),DiaryEntry('e2','f1','2026-01-03',5,rewatch=True)])
        totals=calculate_analytics(db,date(2026,12,11))['totals']
        self.assertEqual(totals['films_watched'],1); self.assertEqual(totals['diary_entries'],2); self.assertEqual(totals['hours_watched'],4.0); self.assertEqual(totals['average_rating'],4.5)
    def test_unrated_entries_and_missing_runtime_are_not_fabricated(self):
        db=Database(films=[Film('f1','Unknown')],diary=[DiaryEntry('e1','f1','2026-01-01')])
        totals=calculate_analytics(db,date(2026,12,11))['totals']
        self.assertEqual(totals['hours_watched'],0); self.assertIsNone(totals['average_rating'])
    def test_watched_only_films_count_and_ratings_are_included_without_diary_dates(self):
        db=Database(films=[Film('f1','Logged',user_rating=4.0),Film('f2','Watched',user_rating=5.0)])
        result=calculate_analytics(db,date(2026,12,11))
        self.assertEqual(result['totals']['films_watched'],2)
        self.assertEqual(result['totals']['diary_entries'],0)
        self.assertEqual(result['totals']['average_rating'],4.5)
        self.assertEqual(result['rating_distribution'],[{'rating':4.0,'count':1},{'rating':5.0,'count':1}])
    def test_taste_breakdowns_count_unique_films_and_include_actors_languages_and_release_years(self):
        films=[
            Film('f1','One',2000,genres=['Drama','Action'],directors=['Director A'],cast=['Actor A'],countries=['Japan','US'],original_language='Japanese'),
            Film('f2','Two',2000,genres=['Drama'],directors=['Director A'],cast=['Actor A'],countries=['Japan'],original_language='Japanese'),
            Film('f3','Three',2010,genres=['Comedy'],directors=['Director B'],cast=['Actor B'],countries=['France'],original_language='French'),
        ]
        db=Database(films=films,diary=[DiaryEntry('e1','f1','2026-01-01'),DiaryEntry('e2','f1','2026-01-02',rewatch=True)])
        result=calculate_analytics(db,date(2026,12,11))
        self.assertEqual(result['genres'][0],{'name':'Drama','count':2})
        self.assertEqual(result['directors'][0],{'name':'Director A','count':2})
        self.assertEqual(result['actors'][0],{'name':'Actor A','count':2})
        self.assertEqual(result['countries'][0],{'name':'Japan','count':2})
        self.assertEqual(result['languages'][0],{'name':'Japanese','count':2})
        self.assertEqual(result['release_years'][0],{'name':'2000','count':2})
        self.assertEqual(result['decades'][0],{'name':'2000s','count':2})
        self.assertEqual(result['metadata_coverage']['with_tmdb'],0)
    def test_current_and_longest_viewing_streaks_use_unique_watch_days(self):
        db=Database(films=[Film('f1','One'),Film('f2','Two')],diary=[DiaryEntry('e1','f1','2026-12-08'),DiaryEntry('e2','f2','2026-12-08'),DiaryEntry('e3','f1','2026-12-09'),DiaryEntry('e4','f2','2026-12-11')])
        totals=calculate_analytics(db,date(2026,12,11))['totals']
        self.assertEqual(totals['current_streak_days'],1); self.assertEqual(totals['longest_streak_days'],2)
    def test_activity_uses_calendar_year_and_month_boundaries(self):
        db=Database(films=[Film('f1','One'),Film('f2','Two')],diary=[DiaryEntry('e1','f1','2025-12-31'),DiaryEntry('e2','f2','2026-01-01')])
        result=calculate_analytics(db,date(2026,12,11))
        self.assertEqual([x['month'] for x in result['activity_by_month']],['2025-12','2026-01'])
        self.assertEqual(result['activity_by_year'],[{'year':2025,'count':1},{'year':2026,'count':1}])
if __name__=='__main__': unittest.main()
