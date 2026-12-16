"""Import watched films, ratings and diary entries from a Letterboxd export."""
from __future__ import annotations

import csv
import io
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import PurePosixPath
from urllib.parse import urlparse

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
    except (TypeError, ValueError):
        return None


def _parse_bool(value: str) -> bool:
    return value.strip().casefold() in {"yes", "true", "1", "y"}


def _rows(archive: zipfile.ZipFile, filename: str, result: ImportResult) -> list[dict[str, str]]:
    try:
        text = archive.read(filename).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV has no header")
        return [
            {(key or "").strip().casefold(): (value or "").strip() for key, value in raw.items() if key}
            for raw in reader
            if raw and any(value and value.strip() for value in raw.values() if isinstance(value, str))
        ]
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        result.warnings.append(f"{filename} could not be read ({type(exc).__name__}); it was skipped")
        return []


def _film_from_row(row: dict[str, str], filename: str, row_number: int, result: ImportResult) -> Film | None:
    title = _first(row, "name", "film", "title")
    uri = _first(row, "letterboxd uri", "letterboxd url", "uri", "url")
    year_text = _first(row, "year", "release year")
    if not title:
        result.warnings.append(f"{filename} row {row_number}: missing film title")
        return None
    try:
        return Film(
            film_id=stable_film_id(uri or f"{title}-{year_text}"),
            title=title,
            release_year=_parse_year(year_text),
            letterboxd_uri=uri or None,
            user_rating=_parse_rating(_first(row, "rating")),
        )
    except ValueError as exc:
        result.warnings.append(f"{filename} row {row_number}: {exc}")
        return None


def parse_export_zip(zip_path: str) -> ImportResult:
    result = ImportResult()
    films: dict[str, Film] = {}
    entries: dict[str, DiaryEntry] = {}
    try:
        archive = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Could not open Letterboxd export ZIP: {exc}") from exc

    with archive:
        members = {}
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Export ZIP contains an unsafe path")
            if not info.is_dir():
                # Letterboxd exports can include deleted/ and orphaned/ CSVs
                # with the same basename as the complete root-level export.
                # Prefer the root file, while retaining the first nested match
                # as a fallback for archives that wrap their CSVs in a folder.
                key = path.name.casefold()
                if len(path.parts) == 1 or key not in members:
                    members[key] = info.filename

        diary_file = members.get("diary.csv")
        watched_file = members.get("watched.csv")
        if not diary_file and not watched_file:
            raise ValueError("Export ZIP does not contain diary.csv or watched.csv")
        # Older or partial exports may only include watched.csv. Its Date column is
        # useful as a diary date when present, matching Letterboxd's own guidance.
        diary_source = diary_file or watched_file

        for filename in ("diary.csv", "watched.csv", "ratings.csv", "reviews.csv", "watchlist.csv"):
            if filename not in members:
                result.warnings.append(f"Optional export file missing: {filename}")
            elif filename in {"reviews.csv", "watchlist.csv"}:
                try:
                    archive.read(members[filename]).decode("utf-8-sig")
                except UnicodeDecodeError:
                    result.warnings.append(f"{filename} is not valid UTF-8; it was skipped")

        watched_ids = set()
        added_dates = {}
        short_ids = {}

        def read_film(row, source, number):
            film = _film_from_row(row, source, number, result)
            if film and urlparse(film.letterboxd_uri or "").hostname == "boxd.it":
                # Short codes are case-sensitive. Preserve legacy IDs where possible.
                code = urlparse(film.letterboxd_uri).path.strip("/")
                if short_ids.setdefault(film.film_id, code) != code:
                    film = replace(film, film_id=f"{film.film_id}-{code}")
            if film:
                added_dates.setdefault(film.film_id, _first(row, "date"))
            return film

        diary_rows = _rows(archive, diary_source, result)
        for row_number, row in enumerate(diary_rows, start=2):
            film = read_film(row, diary_source, row_number)
            watched = _first(row, "watched date", "date", "diary date")
            if not film or not watched:
                if film:
                    result.warnings.append(f"{diary_source} row {row_number}: missing watched date")
                    films[film.film_id] = film
                continue
            films[film.film_id] = film
            try:
                rewatch = _parse_bool(_first(row, "rewatch"))
                entry_id = f"{film.film_id}:{watched}:{int(rewatch)}"
                entries[entry_id] = DiaryEntry(
                    entry_id=entry_id,
                    film_id=film.film_id,
                    watched_date=watched,
                    rating=film.user_rating,
                    review=_first(row, "review") or None,
                    source="letterboxd-export",
                    rewatch=rewatch,
                )
            except ValueError as exc:
                result.warnings.append(f"{diary_source} row {row_number}: {exc}")

        if watched_file and watched_file != diary_source:
            watched_rows = _rows(archive, watched_file, result)
            result.source_counts[watched_file] = 0
            for row_number, row in enumerate(watched_rows, start=2):
                film = read_film(row, watched_file, row_number)
                if not film:
                    continue
                watched_ids.add(film.film_id)
                old = films.get(film.film_id)
                if old:
                    films[film.film_id] = replace(old, user_rating=old.user_rating or film.user_rating)
                else:
                    films[film.film_id] = film
                result.source_counts[watched_file] += 1

        ratings_file = members.get("ratings.csv")
        if ratings_file:
            rating_rows = _rows(archive, ratings_file, result)
            result.source_counts[ratings_file] = 0
            for row_number, row in enumerate(rating_rows, start=2):
                film = read_film(row, ratings_file, row_number)
                if not film:
                    continue
                old = films.get(film.film_id)
                if old:
                    films[film.film_id] = replace(old, user_rating=film.user_rating if film.user_rating is not None else old.user_rating)
                else:
                    films[film.film_id] = film
                result.source_counts[ratings_file] += 1

        result.source_counts[diary_source] = len(diary_rows)

    # Letterboxd exports sometimes use multiple boxd.it short links for the
    # same title in watched.csv and diary.csv. Keep one film row per title/year
    # and point every diary entry at it instead of creating duplicate films.
    short_link_groups: dict[tuple[str, int], list[Film]] = defaultdict(list)
    for film in films.values():
        host = urlparse(film.letterboxd_uri or "").hostname
        if host and host.casefold() == "boxd.it" and film.release_year:
            key = (" ".join(film.title.casefold().split()), film.release_year)
            short_link_groups[key].append(film)

    remap: dict[str, str] = {}
    canonical_films: dict[str, Film] = {film.film_id: film for film in films.values()}
    for group in short_link_groups.values():
        if len(group) < 2:
            continue
        watched_group = [f for f in group if f.film_id in watched_ids]
        if len(watched_group) > 1:
            for alias in group:
                if alias.film_id in watched_ids:
                    continue
                added = added_dates.get(alias.film_id)
                matches = [f for f in watched_group if added and added_dates.get(f.film_id) == added]
                if len(matches) == 1:
                    remap[alias.film_id] = matches[0].film_id
                    canonical_films.pop(alias.film_id)
                else:
                    result.warnings.append(f"Ambiguous diary link for {alias.title}")
            continue
        canonical = group[0]
        for duplicate in group[1:]:
            remap[duplicate.film_id] = canonical.film_id
            if canonical.user_rating is None and duplicate.user_rating is not None:
                canonical = replace(canonical, user_rating=duplicate.user_rating)
            canonical_films.pop(duplicate.film_id, None)
        canonical_films[canonical.film_id] = canonical

    remapped_entries = [
        replace(entry, film_id=remap.get(entry.film_id, entry.film_id))
        for entry in entries.values()
    ]

    result.films = sorted(canonical_films.values(), key=lambda film: film.title.casefold())
    result.diary = sorted(remapped_entries, key=lambda entry: (entry.watched_date, entry.entry_id))
    return result
