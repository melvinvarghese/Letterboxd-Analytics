# Data model

`data/library.json` is the persistent source of truth. It contains a versioned list of films and diary entries. A film has a stable `film_id`; a diary entry has a stable `entry_id`, a `film_id` reference and an ISO `watched_date`. Optional Letterboxd and TMDB fields may be absent or `null`.

`data/analytics.json` is generated from the canonical library and can always be rebuilt. It is a presentation cache, not the source of truth. The importer and RSS synchroniser merge records rather than replacing the complete database with the most recent feed window.
