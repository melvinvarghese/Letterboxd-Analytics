export function prepareActivityChart(rows) {
  const clean=(Array.isArray(rows)?rows:[]).filter(row=>/^\d{4}-\d{2}$/.test(String(row?.month||''))&&Number.isFinite(Number(row.count))&&Number(row.count)>=0).map(row=>({month:String(row.month),count:Number(row.count)})).sort((a,b)=>a.month.localeCompare(b.month));
  return {labels:clean.map(row=>row.month),values:clean.map(row=>row.count),max:Math.max(0,...clean.map(row=>row.count))};
}
export function prepareRatingChart(rows) {
  return (Array.isArray(rows)?rows:[]).filter(row=>Number.isFinite(Number(row?.rating))&&Number(row.rating)>=0&&Number(row.rating)<=5&&Number.isFinite(Number(row.count))&&Number(row.count)>0).map(row=>({rating:Number(row.rating),count:Number(row.count)})).sort((a,b)=>a.rating-b.rating);
}
export function barPercent(value,max) {
  const numeric=Number(value),maximum=Number(max);
  if(!Number.isFinite(numeric)||!Number.isFinite(maximum)||numeric<=0||maximum<=0)return 0;
  return Math.max(0,Math.min(100,numeric/maximum*100));
}
export function activityAxisLabels(labels,maxLabels=6) {
  if(!Array.isArray(labels)||labels.length<=maxLabels)return Array.isArray(labels)?labels.slice():[];
  const count=Math.max(2,maxLabels);
  return Array.from({length:count},(_,index)=>labels[Math.round(index*(labels.length-1)/(count-1))]);
}
export function lineChartGeometry(values,width=720,height=180,padding=16) {
  if(!Array.isArray(values)||values.length===0||width<=padding*2||height<=padding*2)return [];
  const clean=values.map(value=>Number.isFinite(Number(value))?Math.max(0,Number(value)):0);
  const maximum=Math.max(...clean),minimum=Math.min(...clean),flat=maximum===minimum;
  const range=maximum-Math.min(0,minimum)||1;
  const innerWidth=width-padding*2,innerHeight=height-padding*2;
  return clean.map((value,index)=>({x:clean.length===1?width/2:padding+index*innerWidth/(clean.length-1),y:flat?height/2:height-padding-((value-Math.min(0,minimum))/range)*innerHeight}));
}
export function renderActivityChart(container,rows) {
  if(!container)return; const chart=prepareActivityChart(rows);
  if(!chart.values.length){container.innerHTML='<p class="chart-empty">Your viewing timeline will appear here after your diary is imported.</p>';return;}
  const points=lineChartGeometry(chart.values);
  const line=points.map((point,index)=>`${index?'L':'M'} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`).join(' ');
  const area=`${line} L ${points.at(-1).x.toFixed(1)} 164 L ${points[0].x.toFixed(1)} 164 Z`;
  const labels=activityAxisLabels(chart.labels).map(label=>`<span>${label}</span>`).join('');
  container.innerHTML=`<svg class="activity-svg" viewBox="0 0 720 180" role="img" aria-label="Monthly films watched: ${chart.labels.map((label,i)=>`${label}: ${chart.values[i]}`).join(', ')}" preserveAspectRatio="none"><path class="chart-area" d="${area}"></path><path class="chart-line" d="${line}"></path>${points.map(point=>`<circle cx="${point.x}" cy="${point.y}" r="3.5"></circle>`).join('')}</svg><div class="chart-axis">${labels}</div>`;
}
export function renderRatingChart(container,rows) {
  if(!container)return; const chart=prepareRatingChart(rows);
  if(!chart.length){container.innerHTML='<p class="chart-empty">Ratings will appear here when your diary includes them.</p>';return;}
  const max=Math.max(...chart.map(row=>row.count));
  container.innerHTML=chart.map(row=>`<div class="rating-row"><span>${row.rating.toFixed(1)}</span><span class="rating-track"><span style="width:${barPercent(row.count,max)}%"></span></span><strong>${row.count}</strong></div>`).join('');
}
export function renderBreakdown(container,rows,limit=6) {
  if(!container)return; const data=(Array.isArray(rows)?rows:[]).filter(row=>row&&row.name&&Number(row.count)>0).slice(0,limit);
  if(!data.length){container.innerHTML='<p class="chart-empty">More viewing history is needed to show this breakdown.</p>';return;}
  const max=Math.max(...data.map(row=>Number(row.count)));
  container.innerHTML=data.map(row=>`<div class="breakdown-row"><div><span>${escapeText(row.name)}</span><strong>${Number(row.count)}</strong></div><span class="breakdown-track"><span style="width:${barPercent(row.count,max)}%"></span></span></div>`).join('');
}
function escapeText(value){return String(value).replace(/[&<>"']/g,character=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[character]);}
