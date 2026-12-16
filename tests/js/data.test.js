import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeDashboard, filmPosterUrl } from '../../assets/js/data.js';
test('groups multiple diary entries under one film without losing rewatch count',()=>{
 const data=normalizeDashboard({films:[{film_id:'f1',title:'Arrival',poster_path:'/arrival.jpg'}],diary:[{entry_id:'e1',film_id:'f1',watched_date:'2026-01-01',rating:4},{entry_id:'e2',film_id:'f1',watched_date:'2026-03-01',rating:5,rewatch:true}]},{totals:{films_watched:1}});
 assert.equal(data.films.length,1);assert.equal(data.films[0].watchedCount,2);assert.equal(data.films[0].lastWatched,'2026-03-01');assert.equal(data.films[0].latestRating,5);
});
test('malformed or absent source data becomes a valid empty dashboard',()=>{
 const data=normalizeDashboard(null,null);assert.deepEqual(data.films,[]);assert.deepEqual(data.diary,[]);assert.equal(data.analytics.totals.films_watched,0);
});
test('keeps exported current ratings for watched films with no diary date',()=>{
 const data=normalizeDashboard({films:[{film_id:'f1',title:'Arrival',user_rating:4.5}],diary:[]},null);
 assert.equal(data.films[0].latestRating,4.5);assert.equal(data.films[0].watchedCount,0);
});
test('poster paths are converted only from safe TMDB-relative paths',()=>{
 assert.equal(filmPosterUrl('/abc.jpg'),'https://image.tmdb.org/t/p/w342/abc.jpg');assert.equal(filmPosterUrl('https://evil.example/image.jpg'),null);assert.equal(filmPosterUrl('//evil.example/image.jpg'),null);assert.equal(filmPosterUrl(null),null);
});
