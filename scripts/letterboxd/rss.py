"""Letterboxd RSS reader and non-destructive incremental diary merge."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from hashlib import sha256
from urllib.error import URLError
from urllib.request import Request, urlopen
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
from .models import Database, DiaryEntry, Film, stable_film_id
from .store import merge_database

class RSSSyncError(RuntimeError): pass

class FeedClient:
    def fetch_feed(self, url: str) -> bytes:
        request = Request(url, headers={"Accept":"application/rss+xml, application/xml, text/xml","User-Agent":"Letterboxd-Analytics/1.0"})
        with urlopen(request, timeout=20) as response: return response.read()

@dataclass
class RSSItem:
    film: Film
    entry: DiaryEntry

@dataclass
class SyncResult:
    database: Database
    new_entry_ids: list[str]
    new_film_ids: list[str]

class _TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]
    def handle_data(self, data: str) -> None:
        if data.strip(): self.parts.append(data.strip())
    def text(self) -> str: return " ".join(self.parts)

def _local_name(tag: str) -> str: return tag.rsplit("}",1)[-1].split(":")[-1].casefold()
def _children(item: ET.Element) -> dict[str,str]: return {_local_name(child.tag):(child.text or "").strip() for child in item}

def _date(value: str) -> str:
    if not value: raise ValueError("missing watched date")
    try: return datetime.fromisoformat(value.replace("Z","+00:00")).date().isoformat()
    except ValueError:
        try: return parsedate_to_datetime(value).astimezone(timezone.utc).date().isoformat()
        except (TypeError,ValueError,OverflowError): raise ValueError("invalid watched date") from None

def _rating(value: str) -> float | None:
    if not value: return None
    try:
        result=float(value); return result if 0 <= result <= 5 else None
    except ValueError: return None

def fetch_rss_entries(feed_url: str, client=None) -> list[RSSItem]:
    client=client or FeedClient()
    try:
        payload=client.fetch_feed(feed_url)
        if isinstance(payload,str): payload=payload.encode("utf-8")
        root=ET.fromstring(payload)
    except (URLError,TimeoutError,OSError) as exc:
        raise RSSSyncError(f"Could not fetch Letterboxd RSS feed: {type(exc).__name__}") from None
    except (ET.ParseError,ValueError,TypeError) as exc:
        raise RSSSyncError(f"Could not parse Letterboxd RSS feed: {type(exc).__name__}") from None
    items={}
    for node in root.iter():
        if _local_name(node.tag)!="item": continue
        values=_children(node); title=values.get("filmtitle") or values.get("title",""); year_text=values.get("filmyear","")
        if not values.get("filmtitle"):
            import re
            match=re.match(r"^(.*?),\\s*((?:18|19|20|21)\\d{2})(?:\\s+-.*)?$",title)
            if match: title,year_text=match.group(1).strip(),year_text or match.group(2)
        year=int(year_text) if year_text.isdigit() else None
        film_uri=values.get("filmlbxuri","")
        if film_uri.startswith("/"): film_uri=urljoin("https://letterboxd.com",film_uri)
        link=values.get("link",""); identity=film_uri or (link if "/film/" in link else f"{title}-{year or ''}")
        try: film_id=stable_film_id(identity); watched=_date(values.get("watcheddate") or values.get("pubdate",""))
        except ValueError: continue
        if not title: continue
        film=Film(film_id=film_id,title=title,release_year=year,letterboxd_uri=film_uri or None)
        rating=_rating(values.get("memberrating","")); parser=_TextOnly(); parser.feed(values.get("description","")); review=parser.text() or None
        rewatch=values.get("rewatch","").casefold() in {"yes","true","1"}
        source_id=values.get("guid") or sha256("|".join((film_id,watched,link,str(rating),review or "")).encode()).hexdigest()
        entry=DiaryEntry(entry_id=source_id,film_id=film_id,watched_date=watched,rating=rating,review=review,source="letterboxd-rss",rewatch=rewatch)
        items[entry.entry_id]=RSSItem(film,entry)
    return list(items.values())

def sync_rss(existing: Database, feed_entries: list[RSSItem]) -> SyncResult:
    incoming=Database(films=[item.film for item in feed_entries],diary=[item.entry for item in feed_entries])
    old_entries={item.entry_id for item in existing.diary}; old_films={item.film_id for item in existing.films}
    merged=merge_database(existing,incoming)
    return SyncResult(merged,[item.entry.entry_id for item in feed_entries if item.entry.entry_id not in old_entries],[item.film.film_id for item in feed_entries if item.film.film_id not in old_films])
