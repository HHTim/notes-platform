/* 課文逐步場景（規格 docs/superpowers/specs/2026-12-02-step-scenes-design.md）。
   前段是純邏輯（排版、狀態、儲存鍵），node 測試會載入，所以不碰 document；後段才是畫面。 */
var NotesScene = {
  NODE_W: 96, NODE_H: 46, GAP_X: 12, GAP_Y: 54, PAD: 12, TOP: 36,
  /* 格子排法：寬度夠就一列，不夠就折成幾排。回傳每個格子的座標與整張圖的大小（viewBox 單位） */
  layout: function (nodes, width) {
    var S = NotesScene, step = S.NODE_W + S.GAP_X, rowStep = S.NODE_H + S.GAP_Y;
    var cols = Math.max(1, Math.min(nodes.length, Math.floor((width - S.PAD * 2 + S.GAP_X) / step)));
    var rows = Math.ceil(nodes.length / cols), pos = {};
    nodes.forEach(function (n, i) {
      var r = Math.floor(i / cols), c = i % cols;
      pos[n.id] = { x: S.PAD + c * step, y: S.TOP + r * rowStep, w: S.NODE_W, h: S.NODE_H, row: r, col: c };
    });
    return { cols: cols, rows: rows, w: S.PAD * 2 + cols * step - S.GAP_X,
             h: S.TOP + rows * rowStep - S.GAP_Y + S.PAD + 24, pos: pos };
  },
  /* 兩格之間的線：同一排走直線，跨排從 a 的右邊出去、往下、進 b 的左邊 */
  linkPath: function (pos, a, b) {
    var A = pos[a], B = pos[b];
    if (!A || !B) return '';
    var ay = A.y + A.h / 2, by = B.y + B.h / 2;
    if (A.row === B.row) {
      var x1 = A.x < B.x ? A.x + A.w : A.x, x2 = A.x < B.x ? B.x : B.x + B.w;
      return 'M' + x1 + ' ' + ay + ' L' + x2 + ' ' + by;
    }
    var gap = NotesScene.GAP_Y / 2, midY = A.y + A.h + gap;
    if (B.row < A.row) midY = B.y + B.h + gap;
    return 'M' + (A.x + A.w / 2) + ' ' + (A.row < B.row ? A.y + A.h : A.y) +
           ' L' + (A.x + A.w / 2) + ' ' + midY + ' L' + (B.x + B.w / 2) + ' ' + midY +
           ' L' + (B.x + B.w / 2) + ' ' + (A.row < B.row ? B.y : B.y + B.h);
  },
  /* 第 i 步的狀態，缺的欄位補空值，格子集合用 Set */
  stepModel: function (scene, i) {
    var st = (scene.steps || [])[i] || {}, s = st.state || {};
    var tags = s.tags || {};
    return {
      title: st.title || '', body: st.body || '', note: st.note || null,
      on: new Set(s.on || []), done: new Set(s.done || []), off: new Set(s.off || []),
      status: s.status || {}, counts: s.counts || {}, data: s.data || {},
      flow: s.flow || {}, drops: s.drops || {},
      tags: { left: tags.left || '', right: tags.right || '' }
    };
  },
  clampStep: function (n, total) {
    var v = parseInt(n, 10);
    if (isNaN(v) || v < 0) return 0;
    return Math.min(v, Math.max(0, total - 1));
  },
  storageKey: function (module, slug, id) { return 'scene:' + module + '/' + slug + '/' + id; }
};
if (typeof module !== 'undefined') module.exports = NotesScene;
