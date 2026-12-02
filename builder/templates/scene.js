/* 課文逐步場景（規格 docs/superpowers/specs/2026-12-02-step-scenes-design.md）。
   前段是純邏輯（排版、狀態、儲存鍵），node 測試會載入，所以不碰 document；後段才是畫面。 */
var NotesScene = {
  NODE_W: 96, NODE_MIN: 80, NODE_H: 46, GAP_X: 12, GAP_Y: 54, PAD: 12, TOP: 36,
  /* 格子排法：資料有指定 row 就照指定排；沒有就寬度夠一列、不夠先把格子縮到最小 80、還不夠才折成平均的幾排。
     回傳每個格子的座標與整張圖的大小（viewBox 單位）；一列放得下就置中 */
  layout: function (nodes, width) {
    var S = NotesScene, n = nodes.length, nodeW = S.NODE_W, rowsOf = [];
    var explicit = nodes.some(function (x) { return typeof x.row === 'number'; });
    if (explicit) {
      nodes.forEach(function (x) { var r = x.row || 0; (rowsOf[r] = rowsOf[r] || []).push(x); });
      rowsOf = rowsOf.filter(Boolean);
    } else {
      var maxCols = Math.max(1, Math.min(n, Math.floor((width - S.PAD * 2 + S.GAP_X) / (S.NODE_W + S.GAP_X))));
      if (n > maxCols) {
        var step = Math.floor((width - S.PAD * 2 + S.GAP_X) / n);
        if (step - S.GAP_X >= S.NODE_MIN) { nodeW = step - S.GAP_X; maxCols = n; }
      }
      var rows = Math.ceil(n / maxCols), cols = Math.ceil(n / rows);
      for (var i = 0; i < n; i++) (rowsOf[Math.floor(i / cols)] = rowsOf[Math.floor(i / cols)] || []).push(nodes[i]);
    }
    var cols = Math.max.apply(null, rowsOf.map(function (r) { return r.length; }));
    if (explicit) {
      var stepE = Math.floor((width - S.PAD * 2 + S.GAP_X) / cols);
      if (stepE - S.GAP_X < S.NODE_W) nodeW = Math.max(S.NODE_MIN, stepE - S.GAP_X);
    }
    var stepX = nodeW + S.GAP_X, rowStep = S.NODE_H + S.GAP_Y;
    var natural = S.PAD * 2 + cols * stepX - S.GAP_X, ox = Math.round(Math.max(0, (width - natural) / 2)), pos = {};
    rowsOf.forEach(function (row, r) {
      row.forEach(function (x, c) {
        pos[x.id] = { x: S.PAD + ox + c * stepX, y: S.TOP + r * rowStep, w: nodeW, h: S.NODE_H, row: r, col: c };
      });
    });
    return { cols: cols, rows: rowsOf.length, w: Math.max(width, natural),
             h: S.TOP + rowsOf.length * rowStep - S.GAP_Y + S.PAD + 24, pos: pos };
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

/* ── 畫面：找到課文裡的佔位元素，照資料建 SVG、步驟圓點、講解 ── */
if (typeof document !== 'undefined') (function () {
  var NS = 'http://www.w3.org/2000/svg';
  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  /* 被擋掉的小圓點：直線走到一半就往下掉；折線就照原路走 */
  function diePath(d) {
    var n = d.match(/-?[\d.]+/g);
    if (!n || n.length !== 4) return d;
    var x1 = +n[0], y = +n[1], x2 = +n[2], mx = (x1 + x2) / 2;
    return 'M' + x1 + ' ' + y + ' L' + mx + ' ' + y + ' L' + (mx + (x2 > x1 ? 6 : -6)) + ' ' + (y + 40);
  }
  function build(host) {
    var art = host.closest('article'), slug = art ? art.id.replace(/^pg-/, '') : '';
    var list = (typeof SCENES !== 'undefined' && SCENES[slug]) || [], scene = null;
    list.forEach(function (sc) { if (sc.id === host.getAttribute('data-scene')) scene = sc; });
    if (!scene) { host.innerHTML = ''; return; }
    var total = scene.steps.length;
    var key = NotesScene.storageKey(typeof MODULE !== 'undefined' ? MODULE : '', slug, scene.id);
    host.tabIndex = 0; host.setAttribute('role', 'group'); host.setAttribute('aria-label', scene.title);
    host.innerHTML = '<div class="sc-stage"></div>' + (scene.legend ? '<p class="sc-legend"></p>' : '') +
      '<div class="sc-ctl"><button type="button" class="sc-btn" data-prev>← 上一步</button><div class="sc-dots"></div>' +
      '<button type="button" class="sc-btn primary" data-next>下一步 →</button><span class="sc-kbd"><kbd>←</kbd> <kbd>→</kbd> 換步</span></div>' +
      '<div class="sc-txt"><p class="st"></p><h4></h4><p class="b"></p><div class="sc-note" hidden><b></b><span></span></div></div>';
    if (scene.legend) host.querySelector('.sc-legend').textContent = scene.legend;
    var dots = host.querySelector('.sc-dots');
    scene.steps.forEach(function (_, j) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'sc-dot'; b.setAttribute('data-go', j);
      b.setAttribute('aria-label', '第 ' + (j + 1) + ' 步'); b.textContent = j + 1;
      dots.appendChild(b);
    });
    var cur = 0;
    try { cur = NotesScene.clampStep(localStorage.getItem(key), total); } catch (e) {}
    var stage = host.querySelector('.sc-stage'), lastWidth = 0;

    function draw(m) {
      var width = host.clientWidth ? host.clientWidth - 20 : 720;
      lastWidth = host.clientWidth;
      var L = NotesScene.layout(scene.nodes, width);
      var svg = el('svg', { viewBox: '0 0 ' + L.w + ' ' + L.h, role: 'img', 'aria-label': scene.title + '：' + m.title });
      (scene.links || []).forEach(function (ln) {
        var a = ln[0], b = ln[1], k1 = a + '>' + b, k2 = b + '>' + a;
        var fk = m.flow[k1] ? k1 : (m.flow[k2] ? k2 : null), flow = fk ? m.flow[fk] : null;
        var d = NotesScene.linkPath(L.pos, a, b);
        var cls = 'sc-link' + (flow ? ' on' : (m.done.has(a) && m.done.has(b) ? ' done' : ''));
        svg.appendChild(el('path', { class: cls, d: d }));
        var drop = m.drops[k1] || m.drops[k2];
        if (drop) {
          var A = L.pos[a], B = L.pos[b];
          /* 同一排：線下方；跨排：橫段的正上方（橫段在兩排中間，不會壓到下一排的數字） */
          var mx = (A.x + A.w / 2 + B.x + B.w / 2) / 2;
          var my = A.row === B.row ? A.y + A.h + 20 : Math.min(A.y, B.y) + A.h + NotesScene.GAP_Y / 2 - 5;
          svg.appendChild(el('text', { class: 'sc-drop' + (flow ? '' : ' dim'), x: mx, y: my, 'text-anchor': 'middle' }, drop));
        }
        if (flow) {
          var parts = fk.split('>');
          if (flow === 'back') parts.reverse();
          var pd = NotesScene.linkPath(L.pos, parts[0], parts[1]);
          for (var p = 0; p < 4; p++) {
            var die = flow === 'mixed' && p % 2 === 1;
            /* 動畫開始前圓點會停在 (0,0) 的角落，先藏起來，到它的起跑時間才顯示 */
            var c = el('circle', { class: 'sc-pkt' + (die ? ' die' : ''), r: 5, cx: 0, cy: 0, opacity: 0 });
            c.appendChild(el('set', { attributeName: 'opacity', to: 1, begin: (p * 0.3) + 's', fill: 'freeze' }));
            c.appendChild(el('animateMotion', { dur: '1.3s', repeatCount: 'indefinite', begin: (p * 0.3) + 's', path: die ? diePath(pd) : pd }));
            svg.appendChild(c);
          }
        }
      });
      scene.nodes.forEach(function (n) {
        var P = L.pos[n.id], cls = 'sc-box';
        if (m.on.has(n.id)) cls += ' on'; else if (m.done.has(n.id)) cls += ' done';
        if (m.off.has(n.id)) cls += ' off';
        if (m.status[n.id]) cls += ' ' + m.status[n.id];
        var g = el('g', { class: cls, 'data-b': n.id });
        g.appendChild(el('rect', { x: P.x, y: P.y, width: P.w, height: P.h, rx: 10 }));
        var data = m.data[n.id];
        g.appendChild(el('text', { x: P.x + P.w / 2, y: P.y + P.h / 2 + (data ? -2 : 5), 'text-anchor': 'middle' }, n.label));
        if (data) g.appendChild(el('text', { class: 'sc-data', x: P.x + P.w / 2, y: P.y + P.h - 8, 'text-anchor': 'middle' }, data));
        svg.appendChild(g);
        if (m.counts[n.id]) svg.appendChild(el('text', { class: 'sc-cnt' + (m.on.has(n.id) ? ' on' : ''), x: P.x + P.w / 2, y: P.y - 10, 'text-anchor': 'middle' }, m.counts[n.id]));
      });
      if (m.tags.left) svg.appendChild(el('text', { class: 'sc-tag', x: NotesScene.PAD, y: L.h - 8 }, m.tags.left));
      if (m.tags.right) svg.appendChild(el('text', { class: 'sc-tag', x: L.w - NotesScene.PAD, y: L.h - 8, 'text-anchor': 'end' }, m.tags.right));
      stage.innerHTML = ''; stage.appendChild(svg);
    }

    function render() {
      var m = NotesScene.stepModel(scene, cur);
      draw(m);
      host.querySelectorAll('.sc-dot').forEach(function (d, i) { d.classList.toggle('done', i < cur); d.classList.toggle('on', i === cur); });
      host.querySelector('[data-prev]').disabled = cur === 0;
      host.querySelector('[data-next]').disabled = cur === total - 1;
      var tx = host.querySelector('.sc-txt');
      tx.querySelector('.st').textContent = '第 ' + (cur + 1) + ' 步 / ' + total;
      tx.querySelector('h4').textContent = m.title;
      tx.querySelector('.b').innerHTML = m.body;   // body 只允許少量 HTML，建置時已檢查
      var note = tx.querySelector('.sc-note');
      note.hidden = !m.note;
      if (m.note) { note.querySelector('b').textContent = m.note.label || ''; note.querySelector('span').innerHTML = m.note.text || ''; }   // 提示框的字跟 body 一樣只允許少量 HTML，建置時已檢查
      try { localStorage.setItem(key, String(cur)); } catch (e) {}
      host.dispatchEvent(new CustomEvent('scenestep', { detail: { i: cur, total: total } }));
    }
    function go(i) { cur = NotesScene.clampStep(i, total); render(); }
    host.querySelector('[data-prev]').addEventListener('click', function () { go(cur - 1); });
    host.querySelector('[data-next]').addEventListener('click', function () { go(cur + 1); });
    host.querySelectorAll('.sc-dot').forEach(function (d) { d.addEventListener('click', function () { go(+d.getAttribute('data-go')); }); });
    /* 鍵盤只在這塊場景有焦點時才吃左右鍵；點場景任何地方就取得焦點 */
    host.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
    });
    host.addEventListener('click', function (e) { if (!e.target.closest('button,a')) host.focus({ preventScroll: true }); });
    /* 課頁一開始是 hidden（course.js 路由才顯示），寬度 0；顯示後、視窗改寬後都要重算排版 */
    function relayout() { if (host.clientWidth && host.clientWidth !== lastWidth) draw(NotesScene.stepModel(scene, cur)); }
    window.addEventListener('hashchange', relayout);
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(relayout).observe(host);
    host.go = go;
    render();
  }
  function initScenes() {
    document.querySelectorAll('.scene[data-scene]:not([data-ready])').forEach(function (h) { h.setAttribute('data-ready', '1'); build(h); });
  }
  NotesScene.init = initScenes;
  initScenes();
})();
if (typeof module !== 'undefined') module.exports = NotesScene;
