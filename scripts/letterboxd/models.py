"""Canonical data structures for a personal Letterboxd archive."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any
from urllib.parse import urlparse
import re


def stable_film_id(identity: str) -> str:
    """Return a deterministic film key from a Letterboxd URL, slug or title."""
    value = (identity or "").strip()
    if not value:
        raise ValueError("Film identity is required")
    parsed = urlparse(value if "://" in value else "")
    if parsed.netloc.lower().endswith("letterboxd.com"):
        match = re.search(r"/film/([^/]+)", parsed.path)
        if match:
            return match.group(1).lower()
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "unknown-film"


def stable_entry_id(film_id: str, watched_date: str, source_id: str | None = None) -> str:
    if source_id and source_id.strip():
        return source_id.strip()
    return f"{film_id}:{watched_date}"


def _validate_date(value: str, field_name: str) -> None:
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be an ISO 8601 date (YYYY-MM-DD)") from None


@dataclass
class Film:
    film_id: str
    title: str
    release_year: int | None = None
    letterboxd_uri: str | None = None
    tmdb_id: int | None = None
    poster_path: str | None = None
    backdrop_path: str | None = None
    runtime: int | None = None
    genres: list[str] = field(default_factory=list)
    directors: list[str] = field(default_factory=list)
    cast: list[str] = field(default_factory=list)
    countries: list[str] = field(default_factory=list)
    overview: str | None = None
    user_rating: float | None = None
    original_language: str | None = None

    def __post_init__(self) -> None:
        if not self.film_id.strip() or not self.title.strip():
            raise ValueError("Film film_id and title are required")
        if self.release_year is not None and not 1870 <= int(self.release_year) <= 2200:
            raise ValueError("release_year is outside the supported range")
        if self.user_rating is not None and not 0 <= float(self.user_rating) <= 5:
            raise ValueError("user_rating must be between 0 and 5")


@dataclass
class DiaryEntry:
    entry_id: str
    film_id: str
    watched_date: str
    rating: float | None = None
    review: str | None = None
    review_id: str | None = None
    source: str = "letterboxd-export"
    rewatch: bool = False

    def __post_init__(self) -> None:
        if not self.entry_id.strip() or not self.film_id.strip():
            raise ValueError("Diary entry entry_id and film_id are required")
        _validate_date(self.watched_date, "watched_date")
        if self.rating is not None and not 0 <= float(self.rating) <= 5:
            raise ValueError("rating must be between 0 and 5")


@dataclass
class Database:
    schema_version: int = 1
    films: list[Film] = field(default_factory=list)
    diary: list[DiaryEntry] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "films": [asdict(item) for item in self.films],
            "diary": [asdict(item) for item in self.diary],
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Database":
        if not isinstance(value, dict):
            raise ValueError("Database root must be an object")
        version = value.get("schema_version", 1)
        if version != 1:
            raise ValueError(f"Unsupported database schema version: {version}")
        films = [Film(**item) for item in value.get("films", [])]
        diary = [DiaryEntry(**item) for item in value.get("diary", [])]
        return cls(schema_version=version, films=films, diary=diary)
