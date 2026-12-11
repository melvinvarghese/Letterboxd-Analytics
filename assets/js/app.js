import { normalizeDashboard, filmPosterUrl, formatNumber, formatHours } from './data.js';
import { filterFilms, sortFilms } from './library.js';
import { renderActivityChart, renderRatingChart, renderBreakdown, barPercent } from './charts.js';
const byId=id=>document.getElementById(id);
let dashboard=normalizeDashboard(null,null);
const filters={query:'',genre:'',decade:'',minRating:''};
let sortBy='recent';
function safeLetterboxdUrl(value){
  try{const url=new URL(value);return url.protocol==='https:'&&(url.hostname==='letterboxd.com'||url.hostname.endsWith('.letterboxd.com'))?url.href:null;}catch{return null;}
}
function makePoster(film,size='w342'){
  const frame=document.createElement('div');frame.className='poster-frame';const url=filmPosterUrl(film.poster_path,size);
  if(url){const image=document.createElement('img');image.src=url;image.alt=`${film.title||'Film'} poster`;image.loading='lazy';image.decoding='async';image.addEventListener('error',()=>{image.remove();frame.append(makePosterFallback(film));},{once:true});frame.append(image);}
  else frame.append(makePosterFallback(film));return frame;
}
function makePosterFallback(film){const fallback=document.createElement('div');fallback.className='poster-fallback';fallback.textContent=film.title||'Film';return fallback;}
function formatDiaryDate(value){
  const dateText=String(value||'');
  if(dateText.length!==10||dateText[4]!=='-'||dateText[7]!=='-')return dateText||'Unknown date';
  const date=new Date(dateText+'T00:00:00');
  return Number.isNaN(date.valueOf())?dateText:new Intl.DateTimeFormat(undefined,{day:'numeric',month:'short',year:'numeric'}).format(date);
}
function makeFilmCard(film){
  const article=document.createElement('article');article.className='film-card';
  const filmUrl=safeLetterboxdUrl(film.letterboxd_uri),poster=makePoster(film);
  if(filmUrl){const link=document.createElement('a');link.className='film-card-link';link.href=filmUrl;link.target='_blank';link.rel='noopener noreferrer';link.setAttribute('aria-label','Open '+film.title+' on Letterboxd');link.append(poster);article.append(link);}else article.append(poster);
  const title=document.createElement('span');title.className='film-card-title';title.textContent=film.title||'Untitled film';article.append(title);
  const meta=document.createElement('div');meta.className='film-card-meta';const year=document.createElement('span');year.textContent=film.release_year||'—';
  const rating=document.createElement('span');rating.className='film-card-rating';rating.textContent=film.latestRating==null?'':'★ '+Number(film.latestRating).toFixed(1);
  meta.append(year,rating);article.append(meta);
  if(film.lastWatched){const date=document.createElement('p');date.className='film-card-date';date.textContent='Last watched '+formatDiaryDate(film.lastWatched);article.append(date);}
  const diaryEntries=Array.isArray(film.diaryEntries)?film.diaryEntries.slice().reverse():[];
  if(diaryEntries.length){
    const details=document.createElement('details');details.className='film-card-details';
    const summary=document.createElement('summary');summary.textContent='Diary · '+diaryEntries.length;
    const list=document.createElement('ul');list.className='diary-list';
    diaryEntries.forEach(entry=>{
      const item=document.createElement('li');const entryMeta=document.createElement('div');entryMeta.className='diary-entry-meta';
      const watched=document.createElement('span');watched.textContent=formatDiaryDate(entry.watched_date);entryMeta.append(watched);
      if(entry.rating!=null){const entryRating=document.createElement('span');entryRating.className='diary-entry-rating';entryRating.textContent='★ '+Number(entry.rating).toFixed(1);entryMeta.append(entryRating);}
      item.append(entryMeta);
      if(entry.review){const review=document.createElement('p');review.className='diary-entry-review';review.textContent=entry.review;item.append(review);}
      list.append(item);
    });
    details.append(summary,list);article.append(details);
  }
  return article;
}
function renderFeatured(){
  const film=dashboard.films.slice().filter(item=>item.lastWatched).sort((a,b)=>String(b.lastWatched).localeCompare(String(a.lastWatched)))[0];
  const poster=byId('featured-poster');poster.replaceChildren();
  if(!film){const placeholder=document.createElement('div');placeholder.className='poster-placeholder';const mark=document.createElement('span');mark.className='placeholder-mark';mark.textContent='L/A';const label=document.createElement('span');label.textContent='YOUR NEXT FRAME';placeholder.append(mark,label);poster.append(placeholder);byId('featured-title').textContent='Your story starts here';byId('featured-meta').textContent='Import your Letterboxd diary to begin.';return;}
  const imageUrl=filmPosterUrl(film.poster_path,'w500');
  if(imageUrl){const image=document.createElement('img');image.src=imageUrl;image.alt=`${film.title} poster`;image.loading='eager';image.addEventListener('error',()=>poster.replaceChildren(makePosterFallback(film)),{once:true});poster.append(image);}else poster.append(makePosterFallback(film));
  byId('featured-title').textContent=film.title;
  byId('featured-meta').textContent=[film.release_year,film.lastWatched,film.latestRating==null?null:`★ ${Number(film.latestRating).toFixed(1)}`].filter(Boolean).join(' · ');
}
function renderRecent(){
  const target=byId('recent-films');target.replaceChildren();
  const recent=dashboard.films.filter(film=>film.lastWatched).sort((a,b)=>String(b.lastWatched).localeCompare(String(a.lastWatched))).slice(0,6);
  if(!recent.length){const empty=document.createElement('p');empty.className='empty-inline';empty.textContent='Your recent films will appear here after the first import.';target.append(empty);return;}
  recent.forEach(film=>target.append(makeFilmCard(film)));
}
function renderDecades(rows){
  const target=byId('decade-breakdown');target.replaceChildren();const values=(Array.isArray(rows)?rows:[]).filter(row=>row?.name&&Number(row.count)>0);
  if(!values.length){const empty=document.createElement('p');empty.className='chart-empty';empty.textContent='Release-decade patterns will appear here.';target.append(empty);return;}
  const max=Math.max(...values.map(row=>Number(row.count)));
  values.forEach(row=>{const item=document.createElement('div');item.className='decade-item';const bar=document.createElement('div');bar.className='decade-bar';const fill=document.createElement('span');fill.style.height=`${Math.max(6,barPercent(row.count,max))}%`;bar.append(fill);const count=document.createElement('strong');count.textContent=row.count;const label=document.createElement('span');label.textContent=row.name;item.append(bar,count,label);target.append(item);});
}
function populateFilter(select,values,firstLabel){const current=select.value;select.replaceChildren(new Option(firstLabel,''));values.forEach(value=>select.add(new Option(value,value)));if([...select.options].some(option=>option.value===current))select.value=current;}
function renderLibrary(){
  const target=byId('film-grid'),selected=sortFilms(filterFilms(dashboard.films,filters),sortBy);target.replaceChildren();
  byId('library-count').textContent=`${formatNumber(dashboard.films.length)} films`;byId('library-result').textContent=`Showing ${formatNumber(selected.length)} of ${formatNumber(dashboard.films.length)} films`;
  if(!selected.length){const empty=document.createElement('div');empty.className='empty-library';const heading=document.createElement('h3');heading.textContent=dashboard.films.length?'No films match those filters.':'Your library is waiting.';const message=document.createElement('p');message.textContent=dashboard.films.length?'Try another search or clear the filters to see your full collection.':'Import your Letterboxd export to see every film, rating and diary entry gathered in one place.';empty.append(heading,message);if(dashboard.films.length){const clear=document.createElement('button');clear.className='clear-filters';clear.type='button';clear.textContent='Clear filters';clear.addEventListener('click',clearFilters);empty.append(clear);}target.append(empty);return;}
  selected.forEach(film=>target.append(makeFilmCard(film)));
}
function clearFilters(){filters.query=filters.genre=filters.decade=filters.minRating='';byId('film-search').value='';byId('genre-filter').value='';byId('decade-filter').value='';byId('rating-filter').value='';renderLibrary();}
function renderDashboard(){
  const totals=dashboard.analytics.totals;
  byId('stat-films').textContent=formatNumber(totals.films_watched??dashboard.films.filter(film=>film.watchedCount).length);
  byId('stat-hours').textContent=formatHours(totals.hours_watched);
  byId('stat-rating').textContent=totals.average_rating==null?'—':Number(totals.average_rating).toFixed(2);
  byId('stat-entries').textContent=formatNumber(totals.diary_entries??dashboard.diary.length);
  byId('stat-streak').textContent=`${formatNumber(totals.current_streak_days||0)} days`;
  byId('stat-longest-streak').textContent=`${formatNumber(totals.longest_streak_days||0)} days`;
  byId('empty-state').hidden=dashboard.films.length>0;renderFeatured();renderRecent();
  renderActivityChart(byId('activity-chart'),dashboard.analytics.activity_by_month);
  renderRatingChart(byId('rating-chart'),dashboard.analytics.rating_distribution);
  renderBreakdown(byId('genre-breakdown'),dashboard.analytics.genres,6);
  renderBreakdown(byId('director-breakdown'),dashboard.analytics.directors,6);
  renderBreakdown(byId('country-breakdown'),dashboard.analytics.countries,8);renderDecades(dashboard.analytics.decades);
  populateFilter(byId('genre-filter'),[...new Set(dashboard.films.flatMap(film=>film.genres||[]))].sort((a,b)=>a.localeCompare(b)),'All genres');
  populateFilter(byId('decade-filter'),[...new Set(dashboard.films.map(film=>film.release_year).filter(Boolean).map(year=>`${Math.floor(Number(year)/10)*10}s`))].sort(),'All decades');
  renderLibrary();
}
function bindControls(){
  byId('film-search').addEventListener('input',event=>{filters.query=event.target.value;renderLibrary();});
  byId('genre-filter').addEventListener('change',event=>{filters.genre=event.target.value;renderLibrary();});
  byId('decade-filter').addEventListener('change',event=>{filters.decade=event.target.value;renderLibrary();});
  byId('rating-filter').addEventListener('change',event=>{filters.minRating=event.target.value;renderLibrary();});
  byId('sort-films').addEventListener('change',event=>{sortBy=event.target.value;renderLibrary();});
}
function bindNavigation(){
  if(!('IntersectionObserver' in window))return;const links=[...document.querySelectorAll('.primary-nav a')];const targets=links.map(link=>document.querySelector(link.getAttribute('href'))).filter(Boolean);
  const observer=new IntersectionObserver(entries=>{const visible=entries.filter(entry=>entry.isIntersecting).sort((a,b)=>b.intersectionRatio-a.intersectionRatio)[0];if(!visible)return;links.forEach(link=>{if(link.getAttribute('href')===`#${visible.target.id}`)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});},{rootMargin:'-25% 0px -60% 0px',threshold:[0,.2,.5]});
  targets.forEach(target=>observer.observe(target));
}
async function loadArchive(){
  const status=byId('load-status');
  try{
    const [libraryResponse,analyticsResponse]=await Promise.all([fetch('data/library.json',{cache:'no-store'}),fetch('data/analytics.json',{cache:'no-store'})]);
    if(!libraryResponse.ok||!analyticsResponse.ok)throw new Error('The generated archive files could not be loaded.');
    const [library,analytics]=await Promise.all([libraryResponse.json(),analyticsResponse.json()]);
    dashboard=normalizeDashboard(library,analytics);renderDashboard();
    status.textContent=dashboard.films.length?`Archive loaded · ${formatNumber(dashboard.diary.length)} diary entries`:'Archive ready · waiting for your first import';
  }catch(error){dashboard=normalizeDashboard(null,null);renderDashboard();status.textContent='Could not load the archive. Run the GitHub Actions build and refresh this page.';console.error('Letterboxd Analytics load error:',error);}
  window.setTimeout(()=>status.classList.add('is-hidden'),6500);
}
bindControls();bindNavigation();loadArchive();
