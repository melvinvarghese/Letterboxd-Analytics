import test from 'node:test';
import assert from 'node:assert/strict';
import { prepareActivityChart, prepareRatingChart, activityAxisLabels, barPercent, lineChartGeometry, renderBreakdown, renderRatingChart } from '../../assets/js/charts.js';
test('activity chart ignores malformed rows and retains chronological order',()=>{const chart=prepareActivityChart([{month:'2026-02',count:2},{month:'bad',count:9},{month:'2026-01',count:1}]);assert.deepEqual(chart.labels,['2026-01','2026-02']);assert.deepEqual(chart.values,[1,2]);assert.equal(chart.max,2);});
test('rating distribution is ordered and drops invalid values',()=>{const chart=prepareRatingChart([{rating:4,count:2},{rating:1,count:1},{rating:8,count:4}]);assert.deepEqual(chart.map(item=>item.rating),[1,4]);});
test('bar widths stay within the chart even for zero or invalid maxima',()=>{assert.equal(barPercent(2,4),50);assert.equal(barPercent(10,0),0);assert.equal(barPercent(-1,4),0);});
test('line geometry handles flat and empty data safely',()=>{assert.deepEqual(lineChartGeometry([],100,50),[]);const points=lineChartGeometry([2,2],100,50);assert.equal(points.length,2);assert.ok(points.every(point=>Number.isFinite(point.x)&&Number.isFinite(point.y)));});

test('activity axis keeps a readable maximum of six evenly spaced labels',()=>{
  const labels=Array.from({length:12},(_,i)=>'2026-'+String(i+1).padStart(2,'0'));
  const shown=activityAxisLabels(labels);
  assert.equal(shown.length,6); assert.equal(shown[0],labels[0]); assert.equal(shown.at(-1),labels.at(-1));
});

test('taste breakdowns render selectable names and invoke the film filter callback',()=>{
  const children=[];const container={replaceChildren(){children.length=0;},append(item){children.push(item);}};
  globalThis.document={createElement(tag){return {tag,children:[],style:{},append(...items){this.children.push(...items);},addEventListener(type,callback){this[type]=callback;},setAttribute(name,value){this[name]=value;}};}};
  let selected=null;renderBreakdown(container,[{name:'Al Pacino',count:2}],8,row=>selected=row.name);
  assert.equal(children[0].tag,'button');assert.equal(children[0].children[0].children[0].textContent,'Al Pacino');children[0].click();assert.equal(selected,'Al Pacino');
  delete globalThis.document;
});

test('rating rows are selectable and report the selected star score',()=>{
  const children=[];const container={replaceChildren(){children.length=0;},append(item){children.push(item);}};
  globalThis.document={createElement(tag){return {tag,children:[],style:{},append(...items){this.children.push(...items);},addEventListener(type,callback){this[type]=callback;},setAttribute(name,value){this[name]=value;}};}};
  let selected=null;renderRatingChart(container,[{rating:4,count:3}],row=>selected=row.rating);
  assert.equal(children[0].tag,'button');assert.match(children[0]['aria-label'],/3 films rated 4\.0 stars/);children[0].click();assert.equal(selected,4);
  delete globalThis.document;
});
