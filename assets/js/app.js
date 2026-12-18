import { normalizeDashboard, filmPosterUrl, formatNumber, formatHours } from './data.js';
import { filterFilms, sortFilms } from './library.js';
import { renderActivityChart, renderRatingChart, renderBreakdown, barPercent } from './charts.js';
const byId=id=>document.getElementById(id);
let dashboard=normalizeDashboard(null,null);
const filters={query:'',genre:'',decade:'',minRating:''};
let sortBy='recent';
let metadataWasRunning=false,metadataErrorShown=false,metadataPersisted=0,metadataRefreshing=false,tmdbKeySaved=false;
let libraryVisible=48,tasteVisible=36,tasteMatches=[],tasteReturnContext=null;
const expandedBreakdowns=new Set(),breakdownData=new Map();
let activeTaste=null;
let activeBreakdownId=null, rankingLimit=80;
function safeLetterboxdUrl(value){
  try{const url=new URL(value);return url.protocol==='https:'&&(url.hostname==='letterboxd.com'||url.hostname.endsWith('.letterboxd.com'))?url.href:null;}catch{return null;}
}
function makePoster(film,size='w342'){
  const frame=document.createElement('span');frame.className='poster-frame';const url=filmPosterUrl(film.poster_path,size);
  if(url){const image=document.createElement('img');image.src=url;image.alt=`${film.title||'Film'} poster`;image.loading='lazy';image.decoding='async';image.addEventListener('error',()=>{image.remove();frame.append(makePosterFallback(film));},{once:true});frame.append(image);}
  else frame.append(makePosterFallback(film));return frame;
}
function makePosterFallback(film){const fallback=document.createElement('span');fallback.className='poster-fallback';fallback.textContent=film.title||'Film';return fallback;}
function formatDiaryDate(value){
  const dateText=String(value||'');
  if(dateText.length!==10||dateText[4]!=='-'||dateText[7]!=='-')return dateText||'Unknown date';
  const date=new Date(dateText+'T00:00:00');
  return Number.isNaN(date.valueOf())?dateText:new Intl.DateTimeFormat(undefined,{day:'numeric',month:'short',year:'numeric'}).format(date);
}
function displayLanguage(value){
  const label=String(value||'').trim();
  if(!/^[a-z]{2,3}$/i.test(label))return label;
  try{return new Intl.DisplayNames([navigator.language||'en'],{type:'language'}).of(label)||label;}catch{return label;}
}
function makeFilmCard(film){
  const article=document.createElement('article');article.className='film-card';article.dataset.filmId=film.film_id;
  const open=document.createElement('button');open.type='button';open.className='film-card-open';open.setAttribute('aria-label',`Show details for ${film.title||'this film'}`);open.addEventListener('click',()=>openFilmDetails(film));
  const poster=makePoster(film);open.append(poster);
  const title=document.createElement('span');title.className='film-card-title';title.textContent=film.title||'Untitled film';
  const meta=document.createElement('span');meta.className='film-card-meta';const year=document.createElement('span');year.textContent=film.release_year||'—';
  const rating=document.createElement('span');rating.className='film-card-rating';const filmRating=film.latestRating??film.user_rating;rating.textContent=filmRating==null?'':'★ '+Number(filmRating).toFixed(1);
  meta.append(year,rating);open.append(title,meta);
  if(film.lastWatched){const date=document.createElement('span');date.className='film-card-date';date.textContent='Last watched '+formatDiaryDate(film.lastWatched);open.append(date);}
  article.append(open);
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
function openFilmDetails(film){
  const dialog=byId('film-detail-dialog'),content=byId('film-detail-content');content.replaceChildren();
  const layout=document.createElement('div');layout.className='film-detail-layout';
  const artwork=document.createElement('div');artwork.className='film-detail-artwork';artwork.append(makePoster(film,'w500'));
  const copy=document.createElement('div');copy.className='film-detail-copy';
  const eyebrow=document.createElement('p');eyebrow.className='eyebrow';eyebrow.textContent=film.watchedCount?`IN YOUR DIARY · ${formatNumber(film.watchedCount)} ${film.watchedCount===1?'WATCH':'WATCHES'}`:'FROM YOUR FILM LIBRARY';copy.append(eyebrow);
  const title=document.createElement('h2');title.id='film-detail-title';title.textContent=film.title||'Untitled film';copy.append(title);
  const headline=document.createElement('p');headline.className='film-detail-headline';headline.textContent=[film.release_year,film.runtime?`${film.runtime} min`:null,film.latestRating==null?null:`Your rating · ★ ${Number(film.latestRating).toFixed(1)}`].filter(Boolean).join('  ·  ');copy.append(headline);
  if(Array.isArray(film.genres)&&film.genres.length){const tags=document.createElement('div');tags.className='film-detail-tags';film.genres.forEach(value=>{const tag=document.createElement('span');tag.textContent=value;tags.append(tag);});copy.append(tags);}
  const detailGrid=document.createElement('dl');detailGrid.className='film-detail-facts';
  const addFact=(label,value)=>{const clean=Array.isArray(value)?value.filter(Boolean).join(', '):String(value||'').trim();if(!clean)return;const group=document.createElement('div'),term=document.createElement('dt'),description=document.createElement('dd');term.textContent=label;description.textContent=clean;group.append(term,description);detailGrid.append(group);};
  addFact('Director',film.directors);addFact('Cast',(film.cast||[]).slice(0,8));addFact('Country',film.countries);addFact('Original language',film.original_language);addFact('Last watched',film.lastWatched?formatDiaryDate(film.lastWatched):null);
  if(detailGrid.childElementCount)copy.append(detailGrid);
  if(film.overview){const overview=document.createElement('p');overview.className='film-detail-overview';overview.textContent=film.overview;copy.append(overview);}
  else{const pending=document.createElement('p');pending.className='film-detail-pending';pending.textContent=film.tmdb_id?'No synopsis is available for this film.':metadataWasRunning?'Film details are being checked.':tmdbKeySaved?'No film details found yet. Check remaining films in Settings.':'Add a TMDB key in Settings to look up film details.';copy.append(pending);}
  const filmUrl=safeLetterboxdUrl(film.letterboxd_uri);if(filmUrl){const link=document.createElement('a');link.className='film-detail-link';link.href=filmUrl;link.target='_blank';link.rel='noopener noreferrer';link.textContent='Open on Letterboxd ↗';copy.append(link);}
  layout.append(artwork,copy);content.append(layout);
  const entries=Array.isArray(film.diaryEntries)?film.diaryEntries.slice().reverse():[];
  if(entries.length){const diary=document.createElement('section');diary.className='film-detail-diary';const heading=document.createElement('h3');heading.textContent='Your diary';diary.append(heading);const list=document.createElement('ul');list.className='film-detail-diary-list';entries.forEach(entry=>{const item=document.createElement('li'),meta=document.createElement('div');meta.className='diary-entry-meta';const date=document.createElement('span');date.textContent=formatDiaryDate(entry.watched_date);meta.append(date);if(entry.rating!=null){const rating=document.createElement('span');rating.className='diary-entry-rating';rating.textContent=`★ ${Number(entry.rating).toFixed(1)}`;meta.append(rating);}item.append(meta);if(entry.rewatch){const marker=document.createElement('small');marker.className='film-detail-rewatch';marker.textContent='Rewatch';item.append(marker);}if(entry.review){const review=document.createElement('p');review.className='diary-entry-review';review.textContent=entry.review;item.append(review);}list.append(item);});diary.append(list);content.append(diary);}
  if(!dialog.open)dialog.showModal();byId('film-detail-close').focus();
}
function renderFeatured(){
  const film=dashboard.films.slice().filter(item=>item.lastWatched).sort((a,b)=>String(b.lastWatched).localeCompare(String(a.lastWatched)))[0];
  const poster=byId('featured-poster');poster.replaceChildren();
  if(!film){delete poster.dataset.filmId;poster.removeAttribute('role');poster.removeAttribute('aria-label');poster.removeAttribute('tabindex');const placeholder=document.createElement('div');placeholder.className='poster-placeholder';const mark=document.createElement('span');mark.className='placeholder-mark';mark.textContent='L/A';const label=document.createElement('span');label.textContent='YOUR NEXT FRAME';placeholder.append(mark,label);poster.append(placeholder);byId('featured-title').textContent='Your story starts here';byId('featured-meta').textContent='Import your Letterboxd diary to begin.';return;}
  const imageUrl=filmPosterUrl(film.poster_path,'w500');
  if(imageUrl){const image=document.createElement('img');image.src=imageUrl;image.alt=`${film.title} poster`;image.loading='eager';image.addEventListener('error',()=>poster.replaceChildren(makePosterFallback(film)),{once:true});poster.append(image);}else poster.append(makePosterFallback(film));
  poster.dataset.filmId=film.film_id;poster.setAttribute('role','button');poster.tabIndex=0;poster.setAttribute('aria-label',`Show details for ${film.title}`);
  byId('featured-title').textContent=film.title;
  byId('featured-meta').textContent=[film.release_year,film.lastWatched?formatDiaryDate(film.lastWatched):null,film.latestRating==null?null:`★ ${Number(film.latestRating).toFixed(1)}`].filter(Boolean).join(' · ');
}
function renderRecent(){
  const target=byId('recent-films');target.replaceChildren();
  const recent=dashboard.films.filter(film=>film.lastWatched).sort((a,b)=>String(b.lastWatched).localeCompare(String(a.lastWatched))).slice(0,6);
  if(!recent.length){const empty=document.createElement('p');empty.className='empty-inline';empty.textContent='Your recent films will appear here after the first import.';target.append(empty);return;}
  recent.forEach(film=>target.append(makeFilmCard(film)));
}
function renderDecades(rows,expanded=expandedBreakdowns.has('decade-breakdown')){
  const target=byId('decade-breakdown');target.replaceChildren();const values=(Array.isArray(rows)?rows:[]).filter(row=>row?.name&&Number(row.count)>0);
  if(!values.length){const empty=document.createElement('p');empty.className='chart-empty';empty.textContent='Release-decade patterns will appear here.';target.append(empty);return;}
  const max=Math.max(...values.map(row=>Number(row.count)));
  (expanded?values:values.slice(0,6)).forEach(row=>{const item=document.createElement('button');item.className='decade-item';item.type='button';item.setAttribute('aria-label',`Show ${formatNumber(row.count)} films released in the ${row.name}`);item.addEventListener('click',()=>showTasteFilms('decade',row.name));const bar=document.createElement('span');bar.className='decade-bar';const fill=document.createElement('span');fill.style.height=`${Math.max(6,barPercent(row.count,max))}%`;bar.append(fill);const count=document.createElement('strong');count.textContent=formatNumber(row.count);const label=document.createElement('span');label.textContent=row.name;item.append(bar,count,label);target.append(item);});
}
function renderTasteStory(analytics){
  const top=key=>(Array.isArray(analytics[key])?analytics[key][0]:null),genre=top('genres'),director=top('directors'),actor=top('actors'),country=top('countries'),language=top('languages'),releaseYear=top('release_years');
  const coverage=analytics.metadata_coverage||{},total=Number(coverage.total_films||dashboard.films.length),enriched=Number(coverage.with_tmdb||0);
  const story=byId('taste-story-text'),tags=byId('taste-tags'),note=byId('taste-coverage'),partial=total>0&&enriched<total;tags.replaceChildren();
  const highlights=[
    [partial?'Leading genre so far':'Most watched genre',genre, row=>`${formatNumber(row.count)} films`],
    [partial?'Leading director so far':'Most seen director',director, row=>`${formatNumber(row.count)} films`],
    [partial?'Leading actor so far':'Most seen actor',actor, row=>`${formatNumber(row.count)} films`],
    ['Countries explored',country?{name:`${(analytics.countries||[]).length} countries`}:null,row=>country?`Most represented: ${country.name}`:''],
    ['Original languages',language?{name:`${(analytics.languages||[]).length} languages`}:null,row=>language?`Most common: ${displayLanguage(language.name)}`:''],
    ['Top release year',releaseYear,row=>`${formatNumber(row.count)} films`]
  ];
  highlights.forEach(([label,row,detail])=>{if(!row)return;const card=document.createElement('div');card.className='taste-tag';const title=document.createElement('span');title.className='taste-tag-label';title.textContent=label;const name=document.createElement('strong');name.textContent=row.name;const count=document.createElement('small');count.textContent=detail(row);card.append(title,name,count);tags.append(card);});
  const sentences=[];
  if(genre)sentences.push(`${genre.name} is your most-watched genre, appearing in ${formatNumber(genre.count)} films.`);
  if(country&&language)sentences.push(`Your films span ${(analytics.countries||[]).length} countries and ${(analytics.languages||[]).length} original languages, led by ${country.name} and ${displayLanguage(language.name)}.`);
  if(releaseYear)sentences.push(`${releaseYear.name} is your most-watched release year (${formatNumber(releaseYear.count)} films).`);
  if(sentences.length)story.textContent=(partial?`Early read from ${formatNumber(enriched)} TMDB-matched films: `:'')+sentences.slice(0,3).join(' ')+(partial?' Rankings may change as more films are verified.':'');
  else if(total)story.textContent='Your film archive is ready. Load TMDB posters and details in Settings to reveal your genres, filmmakers, countries, languages and release years.';
  else story.textContent='Import your Letterboxd archive to uncover the patterns in your film taste.';
  if(partial){note.textContent=`Incomplete data · only ${formatNumber(enriched)} of ${formatNumber(total)} films have verified TMDB details. Director, actor, genre, country and language rankings are provisional.`;note.classList.add('is-incomplete');}
  else{note.textContent='All TMDB details are loaded. Counts show unique film titles; rewatches stay in your diary activity.';note.classList.remove('is-incomplete');}
  byId('country-count').textContent=`${formatNumber((analytics.countries||[]).length)} countries`;
  byId('language-count').textContent=`${formatNumber((analytics.languages||[]).length)} languages`;
}
function updateTmdbIdleStatus(){
  const status=byId('load-status');if(!status?.classList.contains('is-persistent'))return;
  const coverage=dashboard.analytics.metadata_coverage||{},total=Number(coverage.total_films||dashboard.films.length),matched=Number(coverage.with_tmdb||0);
  status.dataset.state=total>0&&matched>=total?'complete':'idle';status.classList.remove('is-hidden');
  if(total>0&&matched>=total)status.textContent=`TMDB details complete · ${formatNumber(matched)} of ${formatNumber(total)} films matched`;
  else status.textContent=`TMDB details · ${formatNumber(matched)} of ${formatNumber(total)} films matched · ${tmdbKeySaved?'Saved matches stay cached; new films are checked on open':'Save your TMDB key in Settings'}`;
}
function showTasteFilms(field,value,headingPrefix='',returnContext=null){
  activeTaste={field,query:String(value??''),headingPrefix};
  tasteReturnContext=returnContext;
  tasteVisible=36;
  tasteMatches=[];
  updateTasteFilms();
  byId('taste-results').hidden=false;
  const dialog=byId('taste-film-dialog');
  if(!dialog.open)dialog.showModal();
}
function updateTasteFilms(){
  const {field,query,headingPrefix}=activeTaste;
  const matches=dashboard.films.filter(film=>{
    if(field==='release_year')return String(film.release_year||'')===query;
    if(field==='decade')return `${Math.floor(Number(film.release_year)/10)*10}s`===query;
    if(field==='rating')return Number(film.user_rating??film.latestRating).toFixed(1)===query;
    if(field==='original_language')return displayLanguage(film.original_language).toLowerCase()===displayLanguage(query).toLowerCase();
    const values=Array.isArray(film[field])?film[field]:[];
    return values.some(item=>String(item).toLocaleLowerCase()===query.toLocaleLowerCase());
  });
  const heading=byId('taste-results-title');
  heading.textContent=`${matches.length.toLocaleString()} ${matches.length===1?'film':'films'} · ${headingPrefix}${field==='release_year'?'released in ':field==='decade'?'released in ':''}${field==='original_language'?displayLanguage(query):query}`;
  if(matches.length&&JSON.stringify(matches)===JSON.stringify(tasteMatches))return;
  const grid=byId('taste-results-grid');
  const top=grid.scrollTop;
  const focused=document.activeElement.closest('.film-card');
  const filmId=grid.contains(focused)?focused.dataset.filmId:null;
  tasteMatches=matches;
  renderTasteMatches();
  grid.scrollTop=top;
  if(filmId){
    const card=Array.from(grid.children).find(item=>item.dataset.filmId===filmId);
    (card?.querySelector('.film-card-open')||byId('taste-results-back')).focus({preventScroll:true});
  }
}
function appendFilms(target,films,limit,buttonId,countId){
  target.replaceChildren();
  films.slice(0,limit).forEach(film=>target.append(makeFilmCard(film)));
  const button=byId(buttonId),shown=Math.min(limit,films.length);
  button.hidden=films.length<=shown;
  button.textContent=`Show ${formatNumber(Math.min(limit,films.length-shown))} more films`;
  byId(countId).textContent=films.length>shown?`${formatNumber(shown)} of ${formatNumber(films.length)} films shown`:'';
}
function renderTasteMatches(){
  const grid=byId('taste-results-grid');
  if(!tasteMatches.length){grid.replaceChildren();const empty=document.createElement('p');empty.className='chart-empty';empty.textContent='No matching films are in this archive yet. Add more TMDB details and try again.';grid.append(empty);byId('taste-load-more').hidden=true;byId('taste-shown-count').textContent='';return;}
  appendFilms(grid,tasteMatches,tasteVisible,'taste-load-more','taste-shown-count');
}
function goBackFromTasteFilms(){
  const context=tasteReturnContext;
  tasteReturnContext=null;
  byId('taste-film-dialog').close();
  if(context?.dialog==='breakdown-dialog'){
    const parent=byId('breakdown-dialog');
    parent.showModal();
    window.requestAnimationFrame(()=>{
      if(context.focus?.isConnected)context.focus.focus();
      else byId('breakdown-search').focus();
    });
  }
}
function setBreakdownData(id,rows,limit,field,displayName=value=>value){
  const onSelect=row=>showTasteFilms(field,row.name),data={rows:Array.isArray(rows)?rows:[],limit,field,displayName,onSelect};breakdownData.set(id,data);
  const metadataFields=['genres','directors','cast','countries','original_language'];
  const needsMetadata=dashboard.films.length&&metadataFields.includes(field);
  const emptyMessage=needsMetadata
    ? metadataWasRunning?'Waiting for TMDB film details.':tmdbKeySaved?'No TMDB details for this category yet. Check remaining films in Settings.':'Add a TMDB key in Settings to see this breakdown.'
    : undefined;
  renderBreakdown(byId(id),data.rows,expandedBreakdowns.has(id)?data.rows.length:limit,onSelect,displayName,emptyMessage);
  const button=document.querySelector(`[data-breakdown-toggle="${id}"]`);if(button){const count=data.rows.length,label=button.textContent.trim();button.disabled=!count;button.setAttribute('aria-label',`${expandedBreakdowns.has(id)?'Show fewer':'Show all'} ${formatNumber(count)} ${label.toLocaleLowerCase()}`);}
}
function renderTasteBreakdown(id,rows,limit,field){
  setBreakdownData(id,rows,limit,field);
}
function toggleBreakdown(id){
  const button=document.querySelector(`[data-breakdown-toggle="${id}"]`);if(!button||button.disabled)return;
  openBreakdownDialog(id,button);
}
function openBreakdownDialog(id,trigger){
  const decade=id==='decade-breakdown',data=decade?{rows:dashboard.analytics.decades||[],field:'decade',displayName:value=>value}:breakdownData.get(id);if(!data)return;
  activeBreakdownId=id;const dialog=byId('breakdown-dialog'),title=byId('breakdown-dialog-title'),kicker=byId('breakdown-dialog-kicker'),search=byId('breakdown-search'),values=(data.rows||[]).filter(row=>row?.name&&Number(row.count)>0);
  title.textContent=trigger.textContent.trim();kicker.textContent=trigger.closest('.dna-panel')?.querySelector('.panel-kicker')?.textContent.trim().toLocaleUpperCase()||'CINEMATIC DNA';
  byId('breakdown-dialog-summary').textContent=`${formatNumber(values.length)} ${decade?'decades':values.length===1?'entry':'entries'} · Select any row to see the films in your archive.`;
  rankingLimit=80;search.value='';search.placeholder=`Search ${decade?'decades':trigger.closest('.dna-panel')?.querySelector('.panel-kicker')?.textContent.trim().toLocaleLowerCase()||'list'}`;
  renderBreakdownDialogRows(values,data);if(!dialog.open)dialog.showModal();window.setTimeout(()=>search.focus(),0);
}
function renderBreakdownDialogRows(rows,data){
  const target=byId('breakdown-dialog-list');
  const query=byId('breakdown-search').value.trim().toLocaleLowerCase();
  const values=rows.filter(row=>row?.name&&Number(row.count)>0);
  const filtered=values.map((row,index)=>({row,index})).filter(({row})=>data.displayName(row.name).toLocaleLowerCase().includes(query));
  target.replaceChildren();
  byId('breakdown-dialog-summary').textContent=query?formatNumber(filtered.length)+' of '+formatNumber(values.length)+' matches':formatNumber(values.length)+' entries. Select a row to see its films.';
  const more=byId('ranking-more');more.hidden=filtered.length<=rankingLimit;
  if(!filtered.length){target.textContent='No matches. Try a shorter search.';return;}
  const max=values.reduce((highest,row)=>Math.max(highest,Number(row.count)),1);
  filtered.slice(0,rankingLimit).forEach(({row,index})=>{const button=document.createElement('button');button.type='button';button.className='breakdown-dialog-row';button.setAttribute('aria-label',`Show ${formatNumber(row.count)} films for ${data.displayName(row.name)}`);const rank=document.createElement('span');rank.className='breakdown-dialog-rank';rank.textContent=String(index+1).padStart(2,'0');const copy=document.createElement('span');copy.className='breakdown-dialog-copy';const heading=document.createElement('span');heading.className='breakdown-dialog-row-heading';const name=document.createElement('strong');name.textContent=data.displayName(row.name);const count=document.createElement('span');count.textContent=`${formatNumber(row.count)} films`;heading.append(name,count);const track=document.createElement('span');track.className='breakdown-track';const fill=document.createElement('span');fill.style.width=`${Math.max(0,Math.min(100,(Number(row.count)||0)/max*100))}%`;track.append(fill);copy.append(heading,track);const arrow=document.createElement('span');arrow.className='breakdown-dialog-arrow';arrow.setAttribute('aria-hidden','true');arrow.textContent='↗';button.append(rank,copy,arrow);button.addEventListener('click',()=>{const returnContext={dialog:'breakdown-dialog',focus:button};byId('breakdown-dialog').close();showTasteFilms(data.field,row.name,'',returnContext);});target.append(button);});
}
function populateFilter(select,values,firstLabel){const current=select.value;select.replaceChildren(new Option(firstLabel,''));values.forEach(value=>select.add(new Option(value,value)));if([...select.options].some(option=>option.value===current))select.value=current;}
function renderLibrary(keepVisible=false){
  if(!keepVisible)libraryVisible=48;
  const target=byId('film-grid'),selected=sortFilms(filterFilms(dashboard.films,filters),sortBy);target.replaceChildren();
  const hasFilters=Boolean(filters.query||filters.genre||filters.decade||filters.minRating);
  byId('library-count').textContent=`${formatNumber(dashboard.films.length)} films`;byId('library-result').textContent=hasFilters?`${formatNumber(selected.length)} films match your search`:`${formatNumber(selected.length)} films in your archive`;
  if(!selected.length){byId('library-load-more').hidden=true;byId('library-shown-count').textContent='';const empty=document.createElement('div');empty.className='empty-library';const heading=document.createElement('h3');heading.textContent=dashboard.films.length?'No films match those filters.':'Your library is waiting.';const message=document.createElement('p');message.textContent=dashboard.films.length?'Try another search or clear the filters to see your full collection.':'Import your Letterboxd export to see every film, rating and diary entry gathered in one place.';empty.append(heading,message);if(dashboard.films.length){const clear=document.createElement('button');clear.className='clear-filters';clear.type='button';clear.textContent='Clear filters';clear.addEventListener('click',clearFilters);empty.append(clear);}target.append(empty);return;}
  appendFilms(target,selected,libraryVisible,'library-load-more','library-shown-count');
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
  renderRatingChart(byId('rating-chart'),dashboard.analytics.rating_distribution,row=>showTasteFilms('rating',row.rating.toFixed(1),'rated '));
  renderTasteStory(dashboard.analytics);

  renderTasteBreakdown('genre-breakdown',dashboard.analytics.genres,6,'genres');
  renderTasteBreakdown('director-breakdown',dashboard.analytics.directors,6,'directors');
  renderTasteBreakdown('actor-breakdown',dashboard.analytics.actors,8,'cast');
  renderTasteBreakdown('country-breakdown',dashboard.analytics.countries,8,'countries');
  setBreakdownData('language-breakdown',dashboard.analytics.languages,8,'original_language',value=>displayLanguage(value));
  renderTasteBreakdown('release-year-breakdown',dashboard.analytics.release_years,10,'release_year');
  renderDecades(dashboard.analytics.decades);
  const decadeToggle=document.querySelector('[data-breakdown-toggle="decade-breakdown"]');if(decadeToggle){decadeToggle.disabled=(dashboard.analytics.decades||[]).length===0;decadeToggle.setAttribute('aria-label',`${expandedBreakdowns.has('decade-breakdown')?'Show fewer':'Show all'} ${(dashboard.analytics.decades||[]).length} decades`);}
  populateFilter(byId('genre-filter'),[...new Set(dashboard.films.flatMap(film=>film.genres||[]))].sort((a,b)=>a.localeCompare(b)),'All genres');
  populateFilter(byId('decade-filter'),[...new Set(dashboard.films.map(film=>film.release_year).filter(Boolean).map(year=>`${Math.floor(Number(year)/10)*10}s`))].sort(),'All decades');
  renderLibrary(true);
  if(activeTaste&&byId('taste-film-dialog').open)updateTasteFilms();
  if(!metadataWasRunning)updateTmdbIdleStatus();
}
function bindControls(){
  document.querySelectorAll('[data-breakdown-toggle]').forEach(button=>button.addEventListener('click',()=>toggleBreakdown(button.dataset.breakdownToggle)));
  let searchTimer;
  byId('film-search').addEventListener('input',event=>{filters.query=event.target.value;clearTimeout(searchTimer);searchTimer=setTimeout(renderLibrary,120);});
  byId('genre-filter').addEventListener('change',event=>{filters.genre=event.target.value;renderLibrary();});
  byId('decade-filter').addEventListener('change',event=>{filters.decade=event.target.value;renderLibrary();});
  byId('rating-filter').addEventListener('change',event=>{filters.minRating=event.target.value;renderLibrary();});
  byId('sort-films').addEventListener('change',event=>{sortBy=event.target.value;renderLibrary();});
  byId('taste-results-back').addEventListener('click',goBackFromTasteFilms);
  byId('taste-results-close').addEventListener('click',()=>byId('taste-film-dialog').close());
  byId('taste-film-dialog').addEventListener('close',()=>{if(!byId('taste-film-dialog').open){tasteReturnContext=null;activeTaste=null;}});
  byId('taste-film-dialog').addEventListener('click',event=>{if(event.target===byId('taste-film-dialog'))byId('taste-film-dialog').close();});
  byId('library-load-more').addEventListener('click',()=>{libraryVisible+=48;renderLibrary(true);});
  byId('taste-load-more').addEventListener('click',()=>{tasteVisible+=36;renderTasteMatches();});
  byId('film-detail-close').addEventListener('click',()=>byId('film-detail-dialog').close());
  byId('film-detail-dialog').addEventListener('click',event=>{if(event.target===byId('film-detail-dialog'))byId('film-detail-dialog').close();});
  byId('breakdown-dialog-close').addEventListener('click',()=>byId('breakdown-dialog').close());
  byId('breakdown-dialog').addEventListener('click',event=>{if(event.target===byId('breakdown-dialog'))byId('breakdown-dialog').close();});
  byId('ranking-more').addEventListener('click',()=>{rankingLimit+=80;refreshRanking();});
  byId('breakdown-search').addEventListener('input',()=>{rankingLimit=80;refreshRanking();});
  function refreshRanking(){const data=activeBreakdownId==='decade-breakdown'?{rows:dashboard.analytics.decades||[],field:'decade',displayName:value=>value}:breakdownData.get(activeBreakdownId);if(data)renderBreakdownDialogRows(data.rows,data);}
  const featured=byId('featured-poster');featured.addEventListener('click',()=>{const film=dashboard.films.find(item=>item.film_id===featured.dataset.filmId);if(film)openFilmDetails(film);});featured.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();featured.click();}});
  byId('featured-title').addEventListener('click',()=>{const film=dashboard.films.find(item=>item.film_id===featured.dataset.filmId);if(film)openFilmDetails(film);});
}
function bindDesktopControls(){
  if(!window.pywebview?.api)return;
  const settings=byId('desktop-settings'),sync=byId('desktop-sync');settings.hidden=false;sync.hidden=false;
  document.body.classList.add('has-tmdb-status');
  const status=byId('load-status');status.classList.add('is-persistent');status.dataset.state='idle';status.textContent='TMDB details · checking your archive…';
  window.pywebview.api.status().then(info=>{tmdbKeySaved=Boolean(info.has_api_key);if(dashboard.films.length)renderDashboard();updateTmdbIdleStatus();}).catch(error=>console.error('TMDB status check failed:',error));
  byId('footer-privacy').textContent='Your diary and app settings are stored on this computer. TMDB receives film search requests when metadata enrichment is enabled.';
  if(!settings.dataset.bound){settings.dataset.bound='true';settings.addEventListener('click',async()=>{try{await window.pywebview.api.open_settings();}catch(error){console.error('Could not open Settings:',error);const status=byId('load-status');status.classList.remove('is-hidden');status.dataset.state='error';status.textContent=error.message||'Settings could not be opened. Close and reopen the app, then try again.';}});}
  if(!sync.dataset.bound){sync.dataset.bound='true';sync.addEventListener('click',async()=>{const status=byId('sync-status');status.hidden=false;status.dataset.state='loading';status.textContent='Checking your Letterboxd RSS feeds…';sync.disabled=true;try{const result=await window.pywebview.api.sync_now();await loadArchive();status.textContent=`Sync complete · ${result.synced} new entries`;status.dataset.state='complete';}catch(error){status.textContent=error.message||'RSS sync failed. Check Settings and try again.';status.dataset.state='error';}finally{sync.disabled=false;window.setTimeout(()=>{if(!metadataWasRunning)updateTmdbIdleStatus();},6500);}});}
  if(!window.desktopMetadataPolling){window.desktopMetadataPolling=true;window.setInterval(async()=>{try{const job=await window.pywebview.api.metadata_status(),status=byId('load-status');const startup=await window.pywebview.api.launch_status?.();if(startup?.sync&&!window.startupSyncShown){window.startupSyncShown=true;const banner=byId('sync-status');if(banner.hidden){banner.hidden=false;banner.textContent=startup.error||('Startup sync complete · '+startup.synced+' new entries');}}if(job.running){metadataWasRunning=true;status.dataset.state='loading';if(job.persisted>metadataPersisted&&!metadataRefreshing){metadataRefreshing=true;try{await loadArchive();metadataPersisted=job.persisted;}finally{metadataRefreshing=false;}}status.classList.remove('is-hidden');status.textContent=job.phase==='validating'?'TMDB · checking the saved credential…':`TMDB · ${job.current_film||'Starting poster lookup'} · ${formatNumber(job.completed)} of ${formatNumber(job.total)} checked · Diary-dated films first · bulk archive follows by release year`;}else if(metadataWasRunning){metadataWasRunning=false;if(!metadataRefreshing)await loadArchive();metadataPersisted=0;status.classList.remove('is-hidden');if(job.state==='complete'){status.dataset.state='complete';status.textContent=`TMDB lookup complete · ${formatNumber(job.enriched)} films matched${job.warnings?` · ${formatNumber(job.warnings)} need a title check`:''}`;}else{status.dataset.state='error';status.textContent=job.error||'TMDB poster lookup did not finish.';}}else if(job.state==='error'&&!metadataErrorShown){metadataErrorShown=true;status.dataset.state='error';status.classList.remove('is-hidden');status.textContent=job.error||'TMDB poster lookup failed. Check Settings.';}else if(status.dataset.state!=='complete'&&status.dataset.state!=='error')updateTmdbIdleStatus();}catch(error){console.error('TMDB progress check failed:',error);}},1200);}
}
function bindNavigation(){
  if(!('IntersectionObserver' in window))return;const links=[...document.querySelectorAll('.primary-nav a')];const targets=links.map(link=>document.querySelector(link.getAttribute('href'))).filter(Boolean);
  const observer=new IntersectionObserver(entries=>{const visible=entries.filter(entry=>entry.isIntersecting).sort((a,b)=>b.intersectionRatio-a.intersectionRatio)[0];if(!visible)return;links.forEach(link=>{if(link.getAttribute('href')===`#${visible.target.id}`)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});},{rootMargin:'-25% 0px -60% 0px',threshold:[0,.2,.5]});
  targets.forEach(target=>observer.observe(target));
}
async function loadArchive(){
  const status=byId('load-status');
  if(window.pywebview?.api){try{const [library,analytics]=await Promise.all([window.pywebview.api.read_json('library'),window.pywebview.api.read_json('analytics')]);dashboard=normalizeDashboard(library,analytics);renderDashboard();status.textContent=dashboard.films.length?`Archive loaded · ${formatNumber(dashboard.diary.length)} diary entries`:'Archive ready · waiting for your first import';window.setTimeout(()=>status.classList.add('is-hidden'),6500);return;}catch(error){console.error('Local archive load error:',error);}}
  try{
    const [libraryResponse,analyticsResponse]=await Promise.all([fetch('data/library.json',{cache:'no-store'}),fetch('data/analytics.json',{cache:'no-store'})]);
    if(!libraryResponse.ok||!analyticsResponse.ok)throw new Error('The generated archive files could not be loaded.');
    const [library,analytics]=await Promise.all([libraryResponse.json(),analyticsResponse.json()]);
    dashboard=normalizeDashboard(library,analytics);renderDashboard();
    status.textContent=dashboard.films.length?`Archive loaded · ${formatNumber(dashboard.diary.length)} diary entries`:'Archive ready · waiting for your first import';
  }catch(error){dashboard=normalizeDashboard(null,null);renderDashboard();status.textContent='Could not load the archive. Run the GitHub Actions build and refresh this page.';console.error('Letterboxd Analytics load error:',error);}
  window.setTimeout(()=>status.classList.add('is-hidden'),6500);
}
window.loadArchive=loadArchive;
bindControls();bindNavigation();bindDesktopControls();
if(window.pywebview)loadArchive();else window.addEventListener('pywebviewready',()=>{bindDesktopControls();loadArchive();},{once:true});
