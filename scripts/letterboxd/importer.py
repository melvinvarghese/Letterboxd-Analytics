"""Import the useful diary history from a Letterboxd export ZIP."""
from __future__ import annotations
import csv
import io
import zipfile
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from .models import DiaryEntry, Film, stable_film_id


@dataclass
class ImportResult:
    films: list[Film] = field(default_factory=list)
    diary: list[DiaryEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    source_counts: dict[str, int] = field(default_factory=dict)


def _first(row: dict[str, str], *names: str) -> str:
    for name in names:
        value = row.get(name.casefold())
        if value and value.strip():
            return value.strip()
    return ""


def _parse_year(value: str) -> int | None:
    try:
        year = int(value)
        return year if 1870 <= year <= 2200 else None
    except (TypeError, ValueError):
        return None


def _parse_rating(value: str) -> float | None:
    if not value:
        return None
    try:
        rating = float(value)
        return rating if 0 <= rating <= 5 else None
    except ValueError:
        return None


def _parse_bool(value: str) -> bool:
    return value.strip().casefold() in {"yes", "true", "1", "y"}


def parse_export_zip(zip_path: str) -> ImportResult:
    result = ImportResult()
    films: dict[str, Film] = {}
    entries: dict[str, DiaryEntry] = {}
    try:
        archive = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Could not open Letterboxd export ZIP: {exc}") from exc

    with archive:
        members: dict[str, str] = {}
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Export ZIP contains an unsafe path")
            if not info.is_dir():
                members[path.name.casefold()] = info.filename

        diary_name = members.get("diary.csv") or members.get("watched.csv")
        if not diary_name:
            raise ValueError("Export ZIP does not contain diary.csv or watched.csv")
        if "diary.csv" not in members:
            result.warnings.append("diary.csv was not found; watched.csv was used as a fallback")

        for filename in ("diary.csv", "watched.csv", "reviews.csv", "ratings.csv", "watchlist.csv"):
            if filename not in members:
                result.warnings.append(f"Optional export file missing: {filename}")
            elif filename != diary_name:
                try:
                    archive.read(members[filename]).decode("utf-8-sig")
                except UnicodeDecodeError:
                    result.warnings.append(f"{filename} is not valid UTF-8; it was skipped")

        try:
            text = archive.read(diary_name).decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError(f"{diary_name} is not valid UTF-8 CSV") from None

        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError(f"{diary_name} has no CSV header")
        for row_number, raw_row in enumerate(reader, start=2):
            if not raw_row or not any(value and value.strip() for value in raw_row.values() if isinstance(value, str)):
                continue
            row = {(key or "").strip().casefold(): (value or "").strip() for key, value in raw_row.items() if key}
            title = _first(row, "name", "film", "title")
            uri = _first(row, "letterboxd uri", "letterboxd url", "uri")
            year_text = _first(row, "year", "release year")
            watched = _first(row, "watched date", "date", "diary date")
            if not title or not watched:
                result.warnings.append(f"{diary_name} row {row_number}: missing film title or watched date")
                continue
            try:
                film_id = stable_film_id(uri or f"{title}-{year_text}")
                year = _parse_year(year_text)
                film = Film(film_id=film_id, title=title, release_year=year, letterboxd_uri=uri or None)
                old = films.get(film_id)
                if old and (old.title != title or old.release_year != year):
                    result.warnings.append(f"{diary_name} row {row_number}: conflicting film metadata for {film_id}")
                else:
                    films[film_id] = film
                rating = _parse_rating(_first(row, "rating"))
                rewatch = _parse_bool(_first(row, "rewatch"))
                review = _first(row, "review") or None
                entry_id = f"{film_id}:{watched}:{rating if rating is not None else 'unrated'}:{int(rewatch)}:{review or ''}"
                entries[entry_id] = DiaryEntry(entry_id=entry_id, film_id=film_id, watched_date=watched, rating=rating, review=review, source="letterboxd-export", rewatch=rewatch)
            except ValueError as exc:
                result.warnings.append(f"{diary_name} row {row_number}: {exc}")

    result.films = sorted(films.values(), key=lambda film: film.title.casefold())
    result.diary = sorted(entries.values(), key=lambda entry: (entry.watched_date, entry.entry_id))
    result.source_counts[diary_name] = len(result.diary)
    return result
