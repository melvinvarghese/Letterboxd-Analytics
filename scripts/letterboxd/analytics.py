"""Deterministic aggregate metrics derived from a personal film archive."""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from .models import Database


def _add_unique(counter: Counter, values: list[str]) -> None:
    seen = set()
    for raw_value in values:
        value = str(raw_value or "").strip()
        normalized = value.casefold()
        if value and normalized not in seen:
            counter[value] += 1
            seen.add(normalized)


def _rows(counter: Counter) -> list[dict]:
    return [{"name": name, "count": count} for name, count in counter.most_common()]


def calculate_analytics(database: Database, as_of_date: date | None = None) -> dict:
    as_of_date = as_of_date or date.today()
    film_by_id = {film.film_id: film for film in database.films}
    films = list(film_by_id.values())
    entries = database.diary

    film_ratings = {film.film_id: film.user_rating for film in films if film.user_rating is not None}
    if film_ratings:
        # Exported ratings represent each film's current rating. Older archives
        # without that field fall back to the latest dated diary rating.
        diary_latest = {}
        for entry in sorted(entries, key=lambda item: (item.watched_date, item.entry_id)):
            if entry.rating is not None:
                diary_latest[entry.film_id] = entry.rating
        ratings = [film_ratings.get(film.film_id, diary_latest.get(film.film_id)) for film in films]
        ratings = [rating for rating in ratings if rating is not None]
    else:
        ratings = [entry.rating for entry in entries if entry.rating is not None]

    runtime_minutes = sum(
        film_by_id[entry.film_id].runtime or 0
        for entry in entries
        if entry.film_id in film_by_id
    )
    months = Counter(entry.watched_date[:7] for entry in entries)
    years = Counter(int(entry.watched_date[:4]) for entry in entries)
    rating_counts = Counter(float(rating) for rating in ratings)

    watch_days = sorted({date.fromisoformat(entry.watched_date) for entry in entries})
    longest_streak = current_run = 0
    previous_day = None
    for watch_day in watch_days:
        current_run = current_run + 1 if previous_day and watch_day == previous_day + timedelta(days=1) else 1
        longest_streak = max(longest_streak, current_run)
        previous_day = watch_day
    current_streak = 0
    if watch_days and watch_days[-1] >= as_of_date - timedelta(days=1):
        current_streak = 1
        for index in range(len(watch_days) - 1, 0, -1):
            if watch_days[index] - watch_days[index - 1] != timedelta(days=1):
                break
            current_streak += 1

    genres, directors, actors, countries, languages = (Counter() for _ in range(5))
    release_years, decades, film_counts = Counter(), Counter(), Counter()
    for film in films:
        _add_unique(genres, film.genres)
        _add_unique(directors, film.directors)
        _add_unique(actors, film.cast)
        _add_unique(countries, film.countries)
        _add_unique(languages, [film.original_language] if film.original_language else [])
        if film.release_year:
            release_years[film.release_year] += 1
            decades[f"{film.release_year // 10 * 10}s"] += 1

    for entry in entries:
        if entry.film_id in film_by_id:
            film_counts[entry.film_id] += 1
    top_films = [
        {"film_id": film_id, "title": film_by_id[film_id].title, "count": count}
        for film_id, count in film_counts.most_common(10)
    ]

    coverage = {
        "total_films": len(films),
        "with_genres": sum(bool(film.genres) for film in films),
        "with_directors": sum(bool(film.directors) for film in films),
        "with_actors": sum(bool(film.cast) for film in films),
        "with_countries": sum(bool(film.countries) for film in films),
        "with_languages": sum(bool(film.original_language) for film in films),
        "with_tmdb": sum(film.tmdb_id is not None for film in films),
    }

    return {
        "generated_at": as_of_date.isoformat(),
        "totals": {
            "films_watched": len(films),
            "diary_entries": len(entries),
            "hours_watched": round(runtime_minutes / 60, 1),
            "average_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
            "current_streak_days": current_streak,
            "longest_streak_days": longest_streak,
        },
        "metadata_coverage": coverage,
        "rating_distribution": [{"rating": rating, "count": rating_counts[rating]} for rating in sorted(rating_counts)],
        "activity_by_month": [{"month": month, "count": months[month]} for month in sorted(months)],
        "activity_by_year": [{"year": year, "count": years[year]} for year in sorted(years)],
        "genres": _rows(genres),
        "directors": _rows(directors),
        "actors": _rows(actors),
        "countries": _rows(countries),
        "languages": _rows(languages),
        "release_years": [
            {"name": str(year), "count": count}
            for year, count in sorted(release_years.items(), key=lambda pair: (-pair[1], -pair[0]))
        ],
        "decades": _rows(Counter(dict(sorted(decades.items())))),
        "top_films": top_films,
    }
