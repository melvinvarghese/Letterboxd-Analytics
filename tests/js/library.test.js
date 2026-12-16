import test from 'node:test';
import assert from 'node:assert/strict';
import { filterFilms, sortFilms } from '../../assets/js/library.js';
const films=[
{film_id:'a',title:'Arrival',release_year:2016,genres:['Drama','Science Fiction'],directors:['Denis Villeneuve'],latestRating:4.5,lastWatched:'2026-02-01',watchedCount:1},
{film_id:'b',title:'Moonlight',release_year:2016,genres:['Drama'],directors:['Barry Jenkins'],latestRating:5,lastWatched:'2025-12-01',watchedCount:2},
{film_id:'c',title:'Spirited Away',release_year:2001,genres:['Animation'],directors:['Hayao Miyazaki'],latestRating:null,lastWatched:'2026-03-01',watchedCount:1}];
test('search matches title, director and genre without case sensitivity',()=>{assert.deepEqual(filterFilms(films,{query:'villeneuve'}).map(f=>f.film_id),['a']);assert.deepEqual(filterFilms(films,{query:'DRAMA'}).map(f=>f.film_id),['a','b']);});
test('filters combine decade, genre and minimum rating',()=>{const result=filterFilms(films,{decade:'2010s',genre:'Drama',minRating:4.5});assert.deepEqual(result.map(f=>f.film_id),['a','b']);});
test('rating filter includes an exported rating without a diary entry',()=>{assert.deepEqual(filterFilms([{film_id:'d',title:'Watched only',user_rating:4.5}],{minRating:4}),[{film_id:'d',title:'Watched only',user_rating:4.5}]);});
test('sorting is stable and puts unrated films last for rating sort',()=>{assert.deepEqual(sortFilms(films,'rating').map(f=>f.film_id),['b','a','c']);assert.deepEqual(sortFilms(films,'recent').map(f=>f.film_id),['c','a','b']);assert.deepEqual(sortFilms(films,'title').map(f=>f.film_id),['a','b','c']);});
