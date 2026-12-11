import test from 'node:test';
import assert from 'node:assert/strict';
import { prepareActivityChart, prepareRatingChart, barPercent, lineChartGeometry } from '../../assets/js/charts.js';
test('activity chart ignores malformed rows and retains chronological order',()=>{const chart=prepareActivityChart([{month:'2026-02',count:2},{month:'bad',count:9},{month:'2026-01',count:1}]);assert.deepEqual(chart.labels,['2026-01','2026-02']);assert.deepEqual(chart.values,[1,2]);assert.equal(chart.max,2);});
test('rating distribution is ordered and drops invalid values',()=>{const chart=prepareRatingChart([{rating:4,count:2},{rating:1,count:1},{rating:8,count:4}]);assert.deepEqual(chart.map(item=>item.rating),[1,4]);});
test('bar widths stay within the chart even for zero or invalid maxima',()=>{assert.equal(barPercent(2,4),50);assert.equal(barPercent(10,0),0);assert.equal(barPercent(-1,4),0);});
test('line geometry handles flat and empty data safely',()=>{assert.deepEqual(lineChartGeometry([],100,50),[]);const points=lineChartGeometry([2,2],100,50);assert.equal(points.length,2);assert.ok(points.every(point=>Number.isFinite(point.x)&&Number.isFinite(point.y)));});
