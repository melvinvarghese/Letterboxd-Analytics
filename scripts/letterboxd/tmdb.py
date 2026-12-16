"""Small, secret-safe TMDB v3 client and conservative film enrichment."""
from __future__ import annotations
from dataclasses import dataclass, replace
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from time import sleep
import json
import unicodedata

class TMDBError(RuntimeError): pass

def _is_bearer_token(value: str) -> bool:
    # TMDB's Read Access Token is a long JWT-like value; v3 API keys are short.
    return len((value or "").strip()) > 64

class TMDBClient:
    base_url = "https://api.themoviedb.org/3"
    def _get_json(self, url: str, bearer_token: str = "", timeout: int = 20, attempts: int = 3) -> dict:
        last_error = None
        for attempt in range(attempts):
            try:
                headers = {"Accept":"application/json","User-Agent":"Letterboxd-Analytics/1.0"}
                if bearer_token:
                    headers["Authorization"] = f"Bearer {bearer_token}"
                request = Request(url, headers=headers)
                with urlopen(request, timeout=timeout) as response: payload = json.loads(response.read().decode("utf-8"))
                if not isinstance(payload, dict): raise TMDBError("TMDB returned an unexpected response")
                return payload
            except HTTPError as exc:
                last_error = exc
                if exc.code != 429 and exc.code < 500: raise TMDBError(f"TMDB request rejected (HTTP {exc.code})") from None
                if attempt == attempts - 1: break
                sleep(1.5 * (attempt + 1))
            except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt == attempts - 1: break
                sleep(1.5 * (attempt + 1))
        raise TMDBError(f"TMDB request failed after retries: {type(last_error).__name__ if last_error else 'unknown error'}")
    def search_movie(self, title: str, year: int | None, api_key: str) -> list[dict]:
        bearer = api_key if _is_bearer_token(api_key) else ""
        params = {"query":title,"include_adult":"false"}
        if not bearer: params["api_key"] = api_key
        if year: params["year"] = str(year)
        results = self._get_json(f"{self.base_url}/search/movie?{urlencode(params)}", bearer).get("results")
        if not isinstance(results, list): raise TMDBError("TMDB search response did not contain a results list")
        return results
    def movie_details(self, tmdb_id: int, api_key: str) -> dict:
        bearer = api_key if _is_bearer_token(api_key) else ""
        params = {"append_to_response":"credits"}
        if not bearer: params["api_key"] = api_key
        return self._get_json(f"{self.base_url}/movie/{tmdb_id}?{urlencode(params)}", bearer)

    def validate_api_key(self, api_key: str) -> None:
        bearer = api_key if _is_bearer_token(api_key) else ""
        params = {} if bearer else {"api_key":api_key}
        # Validate quickly so an offline or blocked connection is reported before
        # a large archive starts thousands of lookup attempts.
        self._get_json(f"{self.base_url}/configuration?{urlencode(params)}", bearer, timeout=10, attempts=2)

@dataclass
class EnrichmentResult:
    films: list
    warnings: list[str]
    enriched_count: int

def _norm(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value or "").casefold()
    return "".join(character for character in folded if character.isalnum())

def _same_film(film, details: dict) -> bool:
    expected = _norm(film.title)
    titles = {_norm(details.get(key, "")) for key in ("title", "original_title")}
    if not expected or expected not in titles:
        return False
    if film.release_year:
        release_date = details.get("release_date")
        if not isinstance(release_date, str) or release_date[:4] != str(film.release_year):
            return False
    return True

def _exact_candidates(film, results: list[dict]) -> list[dict]:
    expected = _norm(film.title)
    matches = []
    for item in results:
        if not isinstance(item, dict) or not isinstance(item.get("id"), int):
            continue
        titles = {_norm(item.get(key, "")) for key in ("title", "original_title")}
        if expected not in titles:
            continue
        release_date = item.get("release_date")
        if film.release_year and (not isinstance(release_date, str) or release_date[:4] != str(film.release_year)):
            continue
        matches.append(item)
    return matches

def _clear_unverified_tmdb(film):
    return replace(film, tmdb_id=None, poster_path=None, backdrop_path=None, runtime=None,
                   genres=[], directors=[], cast=[], countries=[], overview=None, original_language=None)

def _director_names(details: dict) -> list[str]:
    credits = details.get("credits") or {}
    return [person["name"] for person in credits.get("crew",[]) if person.get("job")=="Director" and person.get("name")]

def enrich_films(films, api_key: str, client=None, progress_callback=None) -> EnrichmentResult:
    client = client or TMDBClient(); output=[]; warnings=[]; enriched=0
    if not api_key: return EnrichmentResult(list(films), ["TMDB_API_KEY is not configured; film enrichment was skipped"], 0)
    total = len(films)
    def report_progress(completed):
        if progress_callback:
            try: progress_callback(completed, total)
            except Exception: pass
    for index, film in enumerate(films, start=1):
        try:
            candidate = None
            details = None
            old_metadata_unverified = False
            if film.tmdb_id:
                existing_details = client.movie_details(film.tmdb_id, api_key)
                if isinstance(existing_details, dict) and existing_details.get("id") == film.tmdb_id and _same_film(film, existing_details):
                    details = existing_details
                    tmdb_id = film.tmdb_id
                else:
                    old_metadata_unverified = True
            if details is None:
                results = client.search_movie(film.title, film.release_year, api_key)
                if not isinstance(results,list): raise TMDBError("TMDB search returned malformed results")
                exact = _exact_candidates(film, results)
                candidate = exact[0] if exact else None
                if not candidate:
                    if film.tmdb_id:
                        warnings.append(f"Removed unverified TMDB match for {film.title}")
                        output.append(_clear_unverified_tmdb(film))
                    else:
                        warnings.append(f"No exact TMDB match found for {film.title}"); output.append(film)
                    report_progress(index); continue
                tmdb_id=candidate["id"]
                details=client.movie_details(tmdb_id,api_key)
            if not isinstance(details,dict) or details.get("id")!=tmdb_id: raise TMDBError("TMDB returned malformed movie details")
            if not _same_film(film, details):
                warnings.append(f"TMDB title or year did not verify for {film.title}")
                output.append(_clear_unverified_tmdb(film) if film.tmdb_id else film)
                report_progress(index); continue
            release_date=details.get("release_date") or (candidate or {}).get("release_date")
            year=int(release_date[:4]) if isinstance(release_date,str) and len(release_date)>=4 and release_date[:4].isdigit() else film.release_year
            genres=[item["name"] for item in details.get("genres",[]) if isinstance(item,dict) and item.get("name")]
            cast=[item["name"] for item in (details.get("credits") or {}).get("cast",[])[:12] if item.get("name")]
            countries=[item["name"] for item in details.get("production_countries",[]) if item.get("name")]
            language_code=details.get("original_language")
            spoken=details.get("spoken_languages") or []
            language=next((item.get("english_name") or item.get("name") for item in spoken
                           if isinstance(item,dict) and item.get("iso_639_1")==language_code
                           and (item.get("english_name") or item.get("name"))),None)
            output.append(replace(film,tmdb_id=tmdb_id,release_year=year,poster_path=details.get("poster_path") or (candidate or {}).get("poster_path"),backdrop_path=details.get("backdrop_path") or (candidate or {}).get("backdrop_path"),runtime=details.get("runtime"),genres=genres,directors=_director_names(details),cast=cast,countries=countries,overview=details.get("overview"),original_language=language or language_code))
            enriched += 1
        except (TMDBError,TimeoutError,URLError,OSError,ValueError,TypeError,KeyError) as exc:
            warnings.append(f"Could not enrich {film.title}: {type(exc).__name__}")
            output.append(_clear_unverified_tmdb(film) if old_metadata_unverified else film)
        report_progress(index)
    return EnrichmentResult(output,warnings,enriched)
