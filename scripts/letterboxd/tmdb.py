"""Small, secret-safe TMDB v3 client and conservative film enrichment."""
from __future__ import annotations
from dataclasses import dataclass, replace
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from time import sleep
import json

class TMDBError(RuntimeError): pass

class TMDBClient:
    base_url = "https://api.themoviedb.org/3"
    def _get_json(self, url: str) -> dict:
        last_error = None
        for attempt in range(3):
            try:
                request = Request(url, headers={"Accept":"application/json","User-Agent":"Letterboxd-Analytics/1.0"})
                with urlopen(request, timeout=20) as response: payload = json.loads(response.read().decode("utf-8"))
                if not isinstance(payload, dict): raise TMDBError("TMDB returned an unexpected response")
                return payload
            except HTTPError as exc:
                last_error = exc
                if exc.code != 429 and exc.code < 500: raise TMDBError(f"TMDB request rejected (HTTP {exc.code})") from None
                if attempt == 2: break
                sleep(1.5 * (attempt + 1))
            except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt == 2: break
                sleep(1.5 * (attempt + 1))
        raise TMDBError(f"TMDB request failed after retries: {type(last_error).__name__ if last_error else 'unknown error'}")
    def search_movie(self, title: str, year: int | None, api_key: str) -> list[dict]:
        params = {"api_key":api_key,"query":title,"include_adult":"false"}
        if year: params["year"] = str(year)
        results = self._get_json(f"{self.base_url}/search/movie?{urlencode(params)}").get("results")
        if not isinstance(results, list): raise TMDBError("TMDB search response did not contain a results list")
        return results
    def movie_details(self, tmdb_id: int, api_key: str) -> dict:
        params = {"api_key":api_key,"append_to_response":"credits"}
        return self._get_json(f"{self.base_url}/movie/{tmdb_id}?{urlencode(params)}")

@dataclass
class EnrichmentResult:
    films: list
    warnings: list[str]
    enriched_count: int

def _norm(value: str) -> str: return " ".join((value or "").casefold().split())

def _director_names(details: dict) -> list[str]:
    credits = details.get("credits") or {}
    return [person["name"] for person in credits.get("crew",[]) if person.get("job")=="Director" and person.get("name")]

def enrich_films(films, api_key: str, client=None) -> EnrichmentResult:
    client = client or TMDBClient(); output=[]; warnings=[]; enriched=0
    if not api_key: return EnrichmentResult(list(films), ["TMDB_API_KEY is not configured; film enrichment was skipped"], 0)
    for film in films:
        try:
            candidate = None
            if film.tmdb_id: tmdb_id = film.tmdb_id
            else:
                results = client.search_movie(film.title, film.release_year, api_key)
                if not isinstance(results,list): raise TMDBError("TMDB search returned malformed results")
                exact = [item for item in results if isinstance(item,dict) and _norm(item.get("title",""))==_norm(film.title)]
                if film.release_year: exact=[item for item in exact if not item.get("release_date") or str(item.get("release_date"))[:4]==str(film.release_year)]
                candidate = exact[0] if exact else None
                if not candidate or not isinstance(candidate.get("id"),int):
                    warnings.append(f"No exact TMDB match found for {film.title}"); output.append(film); continue
                tmdb_id=candidate["id"]
            details=client.movie_details(tmdb_id,api_key)
            if not isinstance(details,dict) or details.get("id")!=tmdb_id: raise TMDBError("TMDB returned malformed movie details")
            release_date=details.get("release_date") or (candidate or {}).get("release_date")
            year=int(release_date[:4]) if isinstance(release_date,str) and len(release_date)>=4 and release_date[:4].isdigit() else film.release_year
            genres=[item["name"] for item in details.get("genres",[]) if isinstance(item,dict) and item.get("name")]
            cast=[item["name"] for item in (details.get("credits") or {}).get("cast",[])[:12] if item.get("name")]
            countries=[item["name"] for item in details.get("production_countries",[]) if item.get("name")]
            output.append(replace(film,tmdb_id=tmdb_id,release_year=year,poster_path=details.get("poster_path") or (candidate or {}).get("poster_path") or film.poster_path,backdrop_path=details.get("backdrop_path") or (candidate or {}).get("backdrop_path") or film.backdrop_path,runtime=details.get("runtime") or film.runtime,genres=genres or film.genres,directors=_director_names(details) or film.directors,cast=cast or film.cast,countries=countries or film.countries,overview=details.get("overview") or film.overview))
            enriched += 1
        except (TMDBError,TimeoutError,URLError,OSError,ValueError,TypeError,KeyError) as exc:
            warnings.append(f"Could not enrich {film.title}: {type(exc).__name__}"); output.append(film)
    return EnrichmentResult(output,warnings,enriched)
