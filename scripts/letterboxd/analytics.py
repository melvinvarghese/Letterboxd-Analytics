"""Deterministic aggregate metrics derived from the canonical diary database."""
from __future__ import annotations
from collections import Counter
from datetime import date
from .models import Database

def calculate_analytics(database: Database, as_of_date: date | None = None) -> dict:
    as_of_date = as_of_date or date.today()
    film_by_id = {film.film_id: film for film in database.films}
    entries = database.diary
    ratings = [entry.rating for entry in entries if entry.rating is not None]
    runtime_minutes = sum((film_by_id.get(entry.film_id).runtime or 0) for entry in entries if film_by_id.get(entry.film_id))
    months = Counter(entry.watched_date[:7] for entry in entries)
    years = Counter(int(entry.watched_date[:4]) for entry in entries)
    rating_counts = Counter(float(rating) for rating in ratings)
    genres, directors, countries, decades, film_counts = Counter(), Counter(), Counter(), Counter(), Counter()
    for entry in entries:
        film = film_by_id.get(entry.film_id)
        if not film: continue
        film_counts[film.film_id] += 1
        genres.update(film.genres); directors.update(film.directors); countries.update(film.countries)
        if film.release_year: decades[f"{film.release_year // 10 * 10}s"] += 1
    top_films = [{"film_id": film_id, "title": film_by_id[film_id].title, "count": count} for film_id, count in film_counts.most_common(10)]
    return {
        "generated_at": as_of_date.isoformat(),
        "totals": {
            "films_watched": len({entry.film_id for entry in entries}),
            "diary_entries": len(entries),
            "hours_watched": round(runtime_minutes / 60, 1),
            "average_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
        },
        "rating_distribution": [{"rating": rating, "count": rating_counts[rating]} for rating in sorted(rating_counts)],
        "activity_by_month": [{"month": month, "count": months[month]} for month in sorted(months)],
        "activity_by_year": [{"year": year, "count": years[year]} for year in sorted(years)],
        "genres": [{"name": name, "count": count} for name, count in genres.most_common()],
        "directors": [{"name": name, "count": count} for name, count in directors.most_common()],
        "countries": [{"name": name, "count": count} for name, count in countries.most_common()],
        "decades": [{"name": name, "count": count} for name, count in sorted(decades.items())],
        "top_films": top_films,
    }
