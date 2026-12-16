const EMPTY_ANALYTICS = {
  generated_at: null,
  totals: { films_watched: 0, diary_entries: 0, hours_watched: 0, average_rating: null, current_streak_days: 0, longest_streak_days: 0 },
  metadata_coverage: { total_films: 0, with_genres: 0, with_directors: 0, with_actors: 0, with_countries: 0, with_languages: 0, with_tmdb: 0 },
  rating_distribution: [], activity_by_month: [], activity_by_year: [],
  genres: [], directors: [], actors: [], countries: [], languages: [], release_years: [], decades: [], top_films: []
};

export function normalizeDashboard(library, analytics) {
  const sourceFilms = Array.isArray(library?.films) ? library.films : [];
  const diary = Array.isArray(library?.diary) ? library.diary.filter(entry => entry && entry.entry_id && entry.film_id) : [];
  const filmsById = new Map(sourceFilms.filter(film => film?.film_id).map(film => [film.film_id, { ...film }]));
  for (const entry of diary) {
    if (!filmsById.has(entry.film_id)) filmsById.set(entry.film_id, { film_id: entry.film_id, title: 'Unknown film' });
  }
  const entriesByFilm = new Map();
  for (const entry of diary) {
    const list = entriesByFilm.get(entry.film_id) || [];
    list.push(entry);
    entriesByFilm.set(entry.film_id, list);
  }
  const films = [...filmsById.values()].map(film => {
    const diaryEntries = (entriesByFilm.get(film.film_id) || []).slice().sort((a, b) => String(a.watched_date || '').localeCompare(String(b.watched_date || '')));
    const rated = diaryEntries.filter(entry => Number.isFinite(Number(entry.rating)) && entry.rating !== null);
    return { ...film, watchedCount: diaryEntries.length, lastWatched: diaryEntries.at(-1)?.watched_date || null, latestRating: film.user_rating ?? rated.at(-1)?.rating ?? null, diaryEntries };
  });
  const suppliedAnalytics = analytics && typeof analytics === 'object' ? analytics : {};
  const totals = { ...EMPTY_ANALYTICS.totals, ...(suppliedAnalytics.totals || {}) };
  return {
    films,
    diary: diary.slice().sort((a, b) => String(b.watched_date || '').localeCompare(String(a.watched_date || ''))),
    analytics: { ...EMPTY_ANALYTICS, ...suppliedAnalytics, totals }
  };
}

export function filmPosterUrl(path, size = 'w342') {
  const allowedSizes = new Set(['w185', 'w342', 'w500', 'original']);
  if (typeof path !== 'string' || !/^\/[a-zA-Z0-9/_-]+\.(?:jpg|jpeg|png|webp)$/i.test(path) || path.startsWith('//') || path.includes('..')) return null;
  const safeSize = allowedSizes.has(size) ? size : 'w342';
  return `https://image.tmdb.org/t/p/${safeSize}${path}`;
}

export function formatNumber(value) {
  const number = Number(value);
  return Number.isFinite(number) ? new Intl.NumberFormat().format(number) : '—';
}

export function formatHours(value) {
  const hours = Number(value);
  if (!Number.isFinite(hours) || hours <= 0) return '0';
  if (hours >= 100) return `${Math.round(hours).toLocaleString()}h`;
  return `${hours.toLocaleString(undefined, { maximumFractionDigits: 1 })}h`;
}
