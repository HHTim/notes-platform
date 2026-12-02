// 課文逐步場景的純函式（規格 docs/superpowers/specs/2026-12-02-step-scenes-design.md）
var assert = require('assert');
var S = require('../templates/scene.js');
var seven = ['a','b','c','d','e','f','g'].map(function(id){return {id:id,label:id};});

// 排版：寬就一列，窄就折排；格子寬 96、橫間 12、四邊留 12
var wide = S.layout(seven, 900);
assert.strictEqual(wide.cols, 7); assert.strictEqual(wide.rows, 1);
assert.strictEqual(wide.pos.a.x, 12); assert.strictEqual(wide.pos.b.x, 120);
var narrow = S.layout(seven, 390);
assert.strictEqual(narrow.cols, 3); assert.strictEqual(narrow.rows, 3);
assert.ok(narrow.pos.d.y > narrow.pos.c.y); assert.strictEqual(narrow.pos.d.x, 12);
assert.strictEqual(S.layout(seven, 10).cols, 1);
assert.ok(wide.w >= 7 * 108 + 12 && wide.h > 0);

// 線：同一排直線；跨排三段折線
assert.ok(/^M[\d. ]+L[\d. ]+$/.test(S.linkPath(wide.pos, 'a', 'b')));
assert.ok(S.linkPath(narrow.pos, 'c', 'd').split('L').length >= 3);

// 狀態：缺的欄位給空值
var sc = {steps: [{title:'一', body:'x', state:{on:['a'], flow:{'a>b':'go'}}}, {title:'二', body:'y'}]};
var m = S.stepModel(sc, 0);
assert.ok(m.on.has('a')); assert.strictEqual(m.flow['a>b'], 'go'); assert.strictEqual(m.tags.right, '');
assert.strictEqual(m.title, '一');
assert.strictEqual(S.stepModel(sc, 1).on.size, 0);
assert.strictEqual(S.stepModel(sc, 1).note, null);

// 記步的範圍與儲存鍵
assert.strictEqual(S.clampStep(9, 3), 2); assert.strictEqual(S.clampStep(-1, 3), 0); assert.strictEqual(S.clampStep('x', 3), 0);
assert.strictEqual(S.clampStep('2', 3), 2);
assert.strictEqual(S.storageKey('interview', 'flash', 'funnel'), 'scene:interview/flash/funnel');
console.log('場景純函式測試全部通過');
