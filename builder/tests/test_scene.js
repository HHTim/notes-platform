// 課文逐步場景的純函式（規格 docs/superpowers/specs/2026-12-02-step-scenes-design.md）
var assert = require('assert');
var S = require('../templates/scene.js');
var seven = ['a','b','c','d','e','f','g'].map(function(id){return {id:id,label:id};});

// 排版：寬就一列（置中），窄就先縮格子、再折成平均的幾排；格子寬 96、最小 76、橫間 24、四邊留 12
var wide = S.layout(seven, 900);
assert.strictEqual(wide.cols, 7); assert.strictEqual(wide.rows, 1);
assert.strictEqual(wide.w, 900);
assert.ok(wide.pos.a.x > 12, '一列放得下就置中');
assert.strictEqual(wide.pos.b.x - wide.pos.a.x, 120);
var fit = S.layout(seven, 700);                       // 課文欄的實際寬度：縮格子到 76 就能一列
assert.strictEqual(fit.cols, 7); assert.strictEqual(fit.pos.a.w, 76);
var two = S.layout(seven, 600);                       // 縮到 76 也放不下：折成 4＋3，不是 6＋1
assert.strictEqual(two.rows, 2); assert.strictEqual(two.cols, 4);
var narrow = S.layout(seven, 390);
assert.strictEqual(narrow.cols, 3); assert.strictEqual(narrow.rows, 3);
assert.ok(narrow.pos.d.y > narrow.pos.c.y); assert.strictEqual(narrow.pos.d.x, narrow.pos.a.x);
assert.strictEqual(S.layout(seven, 10).cols, 1);
assert.ok(wide.h > 0);
// 資料指定 row：照指定排，第二排從左邊開始
var rows = S.layout([{id:'a',row:0},{id:'b',row:0},{id:'cache',row:1},{id:'db',row:1}], 700);
assert.strictEqual(rows.rows, 2); assert.strictEqual(rows.cols, 2);
assert.strictEqual(rows.pos.cache.row, 1); assert.strictEqual(rows.pos.cache.x, rows.pos.a.x);
assert.strictEqual(rows.pos.db.col, 1);

// 線：同一排直線；跨排三段折線
assert.ok(/^M[\d. ]+L[\d. ]+$/.test(S.linkPath(wide.pos, 'a', 'b')));
// 跨排：同一欄走直線、不同欄走斜直線（兩點），四條線才不會疊在同一段
assert.strictEqual(S.linkPath(narrow.pos, 'c', 'd').split('L').length, 2);
var sq = S.layout([{id:'a',row:0},{id:'b',row:0},{id:'cache',row:1},{id:'db',row:1}], 700).pos;
var paths = [['a','cache'],['a','db'],['b','cache'],['b','db']].map(function(l){return S.linkPath(sq, l[0], l[1]);});
assert.strictEqual(new Set(paths).size, 4);
assert.ok(paths.every(function(d){return d.split('L').length === 2;}), '2×2 每條線都是兩點直線');
assert.ok(/^M[\d. ]+L[\d. ]+$/.test(S.linkPath(sq, 'a', 'cache')));

// 狀態：缺的欄位給空值
var sc = {steps: [{title:'一', body:'x', state:{on:['a'], flow:{'a>b':'go'}}}, {title:'二', body:'y'}]};
var m = S.stepModel(sc, 0);
assert.ok(m.on.has('a')); assert.strictEqual(m.flow['a>b'], 'go'); assert.strictEqual(m.tags.right, '');
assert.strictEqual(m.title, '一');
assert.strictEqual(S.stepModel(sc, 1).on.size, 0);
assert.strictEqual(S.stepModel(sc, 1).note, null);

// 估字寬：中文一個字一個字寬、英數約 0.56 個字寬；超過格子就要壓縮
assert.strictEqual(S.textWidth('ab', 10), 11.2);
assert.strictEqual(S.textWidth('中文', 10), 20);
assert.ok(S.textWidth('application_backend', 13) > 96);
assert.ok(S.textWidth('伺服器', 13) < 96);

// 記步的範圍與儲存鍵
assert.strictEqual(S.clampStep(9, 3), 2); assert.strictEqual(S.clampStep(-1, 3), 0); assert.strictEqual(S.clampStep('x', 3), 0);
assert.strictEqual(S.clampStep('2', 3), 2);
assert.strictEqual(S.storageKey('interview', 'flash', 'funnel'), 'scene:interview/flash/funnel');

// 資料指定 col：格子放在指定的欄（畫樹用），欄數＝最大 col＋1，沒指定 col 的照原本從左排
var tree = S.layout([{id:'r',row:0,col:3},{id:'l',row:1,col:1},{id:'rr',row:1,col:5},{id:'x',row:2,col:0},{id:'y',row:2,col:6}], 900);
assert.strictEqual(tree.cols, 7);
var st = tree.pos.l.x - tree.pos.x.x;
assert.strictEqual(tree.pos.r.x - tree.pos.x.x, 3 * st);
assert.strictEqual(tree.pos.y.x - tree.pos.x.x, 6 * st);
assert.strictEqual(tree.pos.rr.col, 5);
// 格子字太長要壓縮時，改成從左邊算好起點（Safari 置中會照壓縮前的寬度算，字會往左跑出框）
var f1 = S.fitAttrs(100, 'DispatcherServlet', 13, 80);
assert.deepStrictEqual(f1, { x: 60, anchor: 'start', textLength: 80 });
var f2 = S.fitAttrs(100, '暫存區', 13, 80);
assert.deepStrictEqual(f2, { x: 100, anchor: 'middle', textLength: null });
console.log('場景純函式測試全部通過');
