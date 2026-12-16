"""Validated, atomic persistence for the personal film database."""
from __future__ import annotations
import json
import os
from pathlib import Path
from urllib.parse import urlparse
from .models import Database, DiaryEntry, Film


def load_database(path: str | Path) -> Database:
    target = Path(path)
    if not target.exists():
        return Database()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        return Database.from_dict(raw)
    except (json.JSONDecodeError, TypeError, KeyError, ValueError) as exc:
        raise ValueError(f"Could not read database at {target}: {exc}") from exc


def save_database(database: Database, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    try:
        temporary.write_text(json.dumps(database.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()


def _merge_film_fields(canonical: Film, alias: Film) -> Film:
    merged = canonical.__dict__.copy()
    for key, value in alias.__dict__.items():
        if key == "film_id":
            continue
        if merged.get(key) in (None, "", [], 0) and value not in (None, "", [], 0):
            merged[key] = value
    return Film(**merged)


def _normalize_rss_film_aliases(database: Database) -> Database:
    """Collapse RSS title/year IDs into matching export boxd.it film IDs."""
    films = {film.film_id: film for film in database.films}
    rss_film_ids = {entry.film_id for entry in database.diary if entry.source == "letterboxd-rss"}
    export_by_identity: dict[tuple[str, int], list[Film]] = {}
    for film in database.films:
        host = urlparse(film.letterboxd_uri or "").hostname
        if host and host.casefold() == "boxd.it" and film.release_year:
            identity = (" ".join(film.title.casefold().split()), film.release_year)
            export_by_identity.setdefault(identity, []).append(film)

    aliases: dict[str, str] = {}
    for film in database.films:
        host = urlparse(film.letterboxd_uri or "").hostname
        if film.film_id not in rss_film_ids or (host and host.casefold() == "boxd.it") or not film.release_year:
            continue
        identity = (" ".join(film.title.casefold().split()), film.release_year)
        export_matches = export_by_identity.get(identity, [])
        if len(export_matches) == 1:
            canonical = export_matches[0]
            aliases[film.film_id] = canonical.film_id
            films[canonical.film_id] = _merge_film_fields(films[canonical.film_id], film)

    remapped: list[DiaryEntry] = []
    cross_source_index: dict[tuple[str, str, bool], int] = {}
    for entry in database.diary:
        film_id = aliases.get(entry.film_id, entry.film_id)
        item = entry if film_id == entry.film_id else DiaryEntry(**{**entry.__dict__, "film_id": film_id})
        key = (film_id, item.watched_date, item.rewatch)
        previous_index = cross_source_index.get(key)
        if previous_index is not None and remapped[previous_index].source != item.source:
            previous = remapped[previous_index]
            if item.source == "letterboxd-export":
                if previous.review and not previous.review.startswith("Watched on ") and not item.review:
                    item = DiaryEntry(**{**item.__dict__, "review": previous.review})
                remapped[previous_index] = item
            elif previous.source != "letterboxd-export":
                remapped[previous_index] = item
            continue
        if previous_index is None:
            cross_source_index[key] = len(remapped)
        remapped.append(item)

    remaining_ids = set(aliases)
    return Database(schema_version=database.schema_version,
                    films=sorted((film for film in films.values() if film.film_id not in remaining_ids), key=lambda item: item.title.casefold()),
                    diary=sorted(remapped, key=lambda item: (item.watched_date, item.entry_id)))


def merge_database(existing: Database, incoming: Database) -> Database:
    existing = _normalize_rss_film_aliases(existing)
    films = {item.film_id: item for item in existing.films}
    by_title_year: dict[tuple[str, int], list[Film]] = {}
    for item in existing.films:
        if item.release_year:
            identity = (" ".join(item.title.casefold().split()), item.release_year)
            by_title_year.setdefault(identity, []).append(item)
    from collections import Counter
    incoming_counts = Counter((" ".join(f.title.casefold().split()), f.release_year) for f in incoming.films)
    film_id_map: dict[str, str] = {}
    for item in incoming.films:
        short_link = urlparse(item.letterboxd_uri or "").hostname
        identity = (" ".join(item.title.casefold().split()), item.release_year)
        target_id = item.film_id
        candidates = by_title_year.get(identity, []) if item.release_year else []
        if incoming_counts[identity] == 1 and len(candidates) == 1 and candidates[0].film_id != item.film_id:
            existing_is_export = urlparse(candidates[0].letterboxd_uri or "").hostname
            incoming_is_export = short_link and short_link.casefold() == "boxd.it"
            incoming_is_rss = any(entry.film_id == item.film_id and entry.source == "letterboxd-rss"
                                  for entry in incoming.diary)
            if incoming_is_export or (incoming_is_rss and existing_is_export and existing_is_export.casefold() == "boxd.it"):
                target_id = candidates[0].film_id
        film_id_map[item.film_id] = target_id
        old = films.get(target_id)
        if old is None:
            films[target_id] = item if target_id == item.film_id else Film(**{**item.__dict__, "film_id": target_id})
            if item.release_year:
                by_title_year.setdefault(identity, []).append(films[target_id])
        else:
            merged = old.__dict__.copy()
            for key, value in item.__dict__.items():
                if key == "film_id":
                    continue
                if value not in (None, "", [], 0):
                    merged[key] = value
            films[target_id] = Film(**merged)
    diary = {item.entry_id: item for item in existing.diary}
    for item in incoming.diary:
        film_id = film_id_map.get(item.film_id, item.film_id)
        if film_id != item.film_id:
            item = DiaryEntry(**{**item.__dict__, "film_id": film_id})
        diary[item.entry_id] = item
    merged = Database(schema_version=1, films=sorted(films.values(), key=lambda x: x.title.casefold()), diary=sorted(diary.values(), key=lambda x: (x.watched_date, x.entry_id)))
    return _normalize_rss_film_aliases(merged)
