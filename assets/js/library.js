function normal(value) {
  return String(value ?? '').normalize('NFKD').toLocaleLowerCase().trim();
}
export function filterFilms(films, filters = {}) {
  const query = normal(filters.query), genre = normal(filters.genre), decade = normal(filters.decade);
  const minRating = filters.minRating === '' || filters.minRating == null ? null : Number(filters.minRating);
  return (Array.isArray(films) ? films : []).filter(film => {
    const searchable = [film.title, film.release_year, ...(film.genres || []), ...(film.directors || []), ...(film.cast || []), ...(film.countries || [])].map(normal).join(' ');
    if (query && !searchable.includes(query)) return false;
    if (genre && !(film.genres || []).some(value => normal(value) === genre)) return false;
    if (decade) {
      const year = Number(film.release_year);
      if (!Number.isFinite(year) || `${Math.floor(year / 10) * 10}s`.toLowerCase() !== decade) return false;
    }
    const rating = film.latestRating ?? film.user_rating;
    if (minRating !== null && (!Number.isFinite(Number(rating)) || Number(rating) < minRating)) return false;
    return true;
  });
}
export function sortFilms(films, sortBy = 'recent') {
  const source = Array.isArray(films) ? films : [];
  return source.map((film,index)=>({film,index})).sort((a,b)=>{
    const left=a.film,right=b.film; let comparison=0;
    if(sortBy==='title') comparison=String(left.title||'').localeCompare(String(right.title||''),undefined,{sensitivity:'base'});
    else if(sortBy==='rating') comparison=Number(right.latestRating??-1)-Number(left.latestRating??-1);
    else if(sortBy==='watches') comparison=Number(right.watchedCount||0)-Number(left.watchedCount||0);
    else comparison=String(right.lastWatched||'').localeCompare(String(left.lastWatched||''));
    return comparison||a.index-b.index;
  }).map(item=>item.film);
}
