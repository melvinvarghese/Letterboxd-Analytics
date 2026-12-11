"""Validated, atomic persistence for the personal film database."""
from __future__ import annotations
import json
import os
from pathlib import Path
from .models import Database, Film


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


def merge_database(existing: Database, incoming: Database) -> Database:
    films = {item.film_id: item for item in existing.films}
    for item in incoming.films:
        old = films.get(item.film_id)
        if old is None:
            films[item.film_id] = item
        else:
            merged = old.__dict__.copy()
            for key, value in item.__dict__.items():
                if value not in (None, "", [], 0):
                    merged[key] = value
            films[item.film_id] = Film(**merged)
    diary = {item.entry_id: item for item in existing.diary}
    for item in incoming.diary:
        diary[item.entry_id] = item
    return Database(schema_version=1, films=sorted(films.values(), key=lambda x: x.title.casefold()), diary=sorted(diary.values(), key=lambda x: (x.watched_date, x.entry_id)))
