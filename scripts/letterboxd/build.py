"""CLI orchestration for initial import, RSS sync and static site generation."""
from __future__ import annotations
import argparse,json,os,shutil
from dataclasses import dataclass,field
from datetime import date
from pathlib import Path
from .analytics import calculate_analytics
from .importer import parse_export_zip
from .models import Database
from .rss import fetch_rss_entries,sync_rss
from .store import load_database,merge_database,save_database
from .tmdb import enrich_films

@dataclass(frozen=True)
class BuildPaths:
    root: Path
    archive: Path
    library: Path
    analytics: Path
    site: Path
    @classmethod
    def from_root(cls,root: str|Path) -> "BuildPaths":
        root=Path(root).resolve()
        return cls(root,root/"imports"/"letterboxd-export.zip",root/"data"/"library.json",root/"data"/"analytics.json",root/"_site")

@dataclass
class BuildResult:
    database: Database
    analytics: dict
    warnings: list[str]=field(default_factory=list)
    imported_count: int=0
    synced_count: int=0

def _stage_site(paths: BuildPaths) -> None:
    if not (paths.root/"index.html").is_file(): raise FileNotFoundError("index.html is required to build the dashboard")
    if paths.site.exists(): shutil.rmtree(paths.site)
    paths.site.mkdir(parents=True,exist_ok=True)
    shutil.copy2(paths.root/"index.html",paths.site/"index.html")
    source=paths.root/"assets"
    if source.is_dir(): shutil.copytree(source,paths.site/"assets")
    if (paths.root/"favicon.svg").is_file(): shutil.copy2(paths.root/"favicon.svg",paths.site/"favicon.svg")
    site_data=paths.site/"data"; site_data.mkdir(parents=True,exist_ok=True)
    if paths.library.is_file(): shutil.copy2(paths.library,site_data/"library.json")
    if paths.analytics.is_file(): shutil.copy2(paths.analytics,site_data/"analytics.json")
    public_docs=[name for name in ("SETUP.md","PRIVACY.md") if (paths.root/"docs"/name).is_file()]
    if public_docs:
        (paths.site/"docs").mkdir(parents=True,exist_ok=True)
        for name in public_docs: shutil.copy2(paths.root/"docs"/name,paths.site/"docs"/name)

def run_build(mode: str,paths: BuildPaths|None=None,env: dict|None=None,tmdb_client=None,rss_client=None,export_path: str|Path|None=None) -> BuildResult:
    if mode not in {"import","sync","build"}: raise ValueError("mode must be import, sync or build")
    paths=paths or BuildPaths.from_root(Path.cwd()); env=os.environ if env is None else env
    database=load_database(paths.library); warnings=[]; imported_count=synced_count=0
    if mode=="import":
        archive=Path(export_path) if export_path is not None else paths.archive
        if not archive.is_file(): raise FileNotFoundError("Select a Letterboxd export ZIP before running import")
        imported=parse_export_zip(str(archive)); database=merge_database(database,Database(films=imported.films,diary=imported.diary))
        warnings.extend(imported.warnings); imported_count=len(imported.diary)
        enriched=enrich_films(database.films,env.get("TMDB_API_KEY",""),tmdb_client)
        database=Database(films=enriched.films,diary=database.diary); warnings.extend(enriched.warnings)
    elif mode=="sync":
        feed_url=env.get("LETTERBOXD_RSS_URL","").strip()
        if not feed_url: raise ValueError("LETTERBOXD_RSS_URL GitHub Actions secret is required for RSS sync")
        items=fetch_rss_entries(feed_url,rss_client); synced=sync_rss(database,items); database=synced.database; synced_count=len(synced.new_entry_ids)
        if env.get("TMDB_API_KEY") and synced.new_film_ids:
            new_films=[film for film in database.films if film.film_id in set(synced.new_film_ids)]
            enriched=enrich_films(new_films,env["TMDB_API_KEY"],tmdb_client)
            database=merge_database(database,Database(films=enriched.films)); warnings.extend(enriched.warnings)
        elif not env.get("TMDB_API_KEY"): warnings.append("TMDB_API_KEY is not configured; new films were saved without TMDB enrichment")
    save_database(database,paths.library)
    analytics=calculate_analytics(database,date.today())
    paths.analytics.parent.mkdir(parents=True,exist_ok=True)
    paths.analytics.write_text(json.dumps(analytics,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    _stage_site(paths)
    return BuildResult(database,analytics,warnings,imported_count,synced_count)

def main(argv: list[str]|None=None) -> int:
    parser=argparse.ArgumentParser(description="Build a personal Letterboxd analytics dashboard")
    parser.add_argument("--mode",choices=("import","sync","build"),required=True); parser.add_argument("--root",default=".")
    args=parser.parse_args(argv); result=run_build(args.mode,BuildPaths.from_root(args.root))
    print(json.dumps({"mode":args.mode,"films":len(result.database.films),"diary_entries":len(result.database.diary),"warnings":result.warnings},ensure_ascii=False))
    return 0
if __name__=="__main__": raise SystemExit(main())
