import unittest
from scripts.letterboxd.models import Database, DiaryEntry, Film
from scripts.letterboxd.rss import fetch_rss_entries, sync_rss, RSSSyncError

FEED = b'''<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Arrival, 2016 - ★★★★</title><link>https://letterboxd.com/melvin/film/arrival/</link><guid>entry-1</guid><pubDate>Mon, 02 Feb 2026 00:00:00 +0000</pubDate><description>Thought-provoking.</description><letterboxd:filmTitle xmlns:letterboxd="https://letterboxd.com" >Arrival</letterboxd:filmTitle><letterboxd:filmYear xmlns:letterboxd="https://letterboxd.com">2016</letterboxd:filmYear><letterboxd:watchedDate xmlns:letterboxd="https://letterboxd.com">2026-02-01</letterboxd:watchedDate><letterboxd:memberRating xmlns:letterboxd="https://letterboxd.com">4</letterboxd:memberRating></item>
</channel></rss>'''

class FeedClient:
    def __init__(self, payload=FEED, error=None): self.payload=payload; self.error=error
    def fetch_feed(self, url):
        if self.error: raise self.error
        return self.payload

class RSSTests(unittest.TestCase):
    def test_parses_letterboxd_namespace_and_diary_fields(self):
        items = fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient())
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].film.title, 'Arrival')
        self.assertEqual(items[0].film.release_year, 2016)
        self.assertEqual(items[0].entry.watched_date, '2026-02-01')
        self.assertEqual(items[0].entry.rating, 4.0)
        self.assertEqual(items[0].entry.review, 'Thought-provoking.')
    def test_missing_guid_uses_deterministic_entry_id(self):
        feed = FEED.replace(b'<guid>entry-1</guid>', b'')
        first = fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient(feed))
        second = fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient(feed))
        self.assertEqual(first[0].entry.entry_id, second[0].entry.entry_id)
    def test_duplicate_items_are_deduplicated(self):
        feed = FEED.replace(b'</channel>', FEED[FEED.index(b'<item>'):FEED.index(b'</channel>')] + b'</channel>')
        items = fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient(feed))
        self.assertEqual(len(items), 1)
    def test_short_feed_does_not_delete_older_history(self):
        old = DiaryEntry('old-entry','old-film','2020-01-01')
        old_film = Film('old-film','Old Film',2000)
        merged = sync_rss(Database(films=[old_film], diary=[old]), fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient()))
        self.assertEqual({e.entry_id for e in merged.database.diary}, {'old-entry','entry-1'})
        self.assertIn('old-film', {f.film_id for f in merged.database.films})
    def test_malformed_xml_is_reported(self):
        with self.assertRaises(RSSSyncError):
            fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient(b'<rss><item>'))
    def test_network_error_is_reported(self):
        with self.assertRaises(RSSSyncError):
            fetch_rss_entries('https://letterboxd.com/melvin/rss/', FeedClient(error=TimeoutError('timeout')))

if __name__ == '__main__': unittest.main()
