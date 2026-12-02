# 課文逐步場景 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 課文裡可以嵌「每一步記一個狀態、圖照狀態重畫」的互動場景；先在面試集系統設計三課各放一到兩塊。

**Architecture:** 每課一個 `scenes.json` 放資料（格子、線、每一步的狀態與講解），`lesson.html` 用 `<div class="scene" data-scene="ID"></div>` 標位置。`build.py` 檢查後把資料嵌進模組頁的 `__DATA__`（`var SCENES`）；新檔 `scene.js` 用一個通用的「節點圖」繪圖器把每個佔位元素建成 SVG、步驟圓點、講解區。純邏輯（排版、狀態正規化、儲存鍵）寫成可被 node 載入的函式，照 `askai.js` 的做法。

**Tech Stack:** Python 3 建置與 unittest、原生 JavaScript、SVG 加 CSS 動畫（`animateMotion` 畫小圓點）、node 跑純函式測試。

**Spec:** `docs/superpowers/specs/2026-12-02-step-scenes-design.md`。先做完 `docs/superpowers/plans/2026-12-02-paper-palette.md` 再做這份。

## Global Constraints

- `content/` 不放樣式與程式；場景資料只有 JSON，`body` 允許的 HTML 只有 `<b>`、`<code>`、`<a class="fixsrc">`、`<br>`，不准 `<script` 與 `style=`。
- 每個場景 3 到 20 步；`steps` 裡提到的格子、線都要存在；佔位元素與資料一一對應。
- 顏色只用現有變數（含配色計畫新增的 `--violet-soft`、`--blue-soft`、`--no-soft`），不新增顏色變數。
- 講解文字照課文慣例：教科書口吻、出處用 `fixsrc` 小連結、不寫「原筆記」、不寫第一人稱、不用「；」串長段；台灣講法、不造字、不發明編號代號。
- 課文裡的數字：有出處的照用；推估的，`legend` 寫「示意用」。
- 新 JS 要過 `node --check`（部署流程對 `dist/*.js` 全跑）。

## Review Focus

- 一頁兩塊場景時，鍵盤左右鍵只能動被點過（有焦點）的那塊，不能同時動兩塊，也不能在沒點過時攔住頁面捲動：Task 5 的手動檢查步驟。
- 課頁一開始是 `hidden`（course.js 路由才顯示），場景在看不見時寬度是 0，要等顯示後再算排版，否則七格擠成一團：Task 4 用 hashchange 與 ResizeObserver 重算，Task 9 的截圖從模組總覽切進課頁驗證。
- 手機 390px 寬，七格要折成三排且字讀得到：Task 3 的 `layout` 測試釘住 3 欄 3 排，Task 9 截 390px。
- localStorage 存的步數超出範圍（場景改短了）：Task 3 的 `clampStep` 測試。
- `body` 裡若出現 `</script>` 之類的字，嵌進 `<script>` 會把頁面截斷：Task 2 沿用 `__DATA__` 的 `</` 轉義，測試驗證嵌入結果含 `<\/`。

---

### Task 1: scenes.json 的檢查器

**Files:**
- Modify: `builder/build.py`（`DrillChecker` 之後加 `scene_errors`，`load_site` 讀檔）
- Test: `builder/tests/test_checks.py`（`fake_site` 加 `scenes` 參數、新類別 `TestSceneChecks`）

**Interfaces:**
- Produces: `scene_errors(scenes: list, html: str) -> list[str]`；`load_site` 之後每課多 `L['scenes']`（list，可能為空）。

- [ ] **Step 1: `fake_site` 加可選參數**

簽名改成 `fake_site(lessons, mod_extra=None, scenes=None)`；`scenes` 是 `{dir: dict}`，有給的課就寫 `scenes.json`。

- [ ] **Step 2: 寫會失敗的測試**

```python
SCENE_OK = {'scenes': [{'id': 'flow', 'title': '流程', 'legend': '示意用',
    'nodes': [{'id': 'a', 'label': '甲'}, {'id': 'b', 'label': '乙'}],
    'links': [['a', 'b']],
    'steps': [{'title': '第一步', 'body': '說明', 'state': {'on': ['a']}},
              {'title': '第二步', 'body': '說明', 'state': {'done': ['a'], 'on': ['b'], 'flow': {'a>b': 'go'}}},
              {'title': '第三步', 'body': '說明<b>強調</b>', 'state': {'done': ['a', 'b']}}]}]}
LESSON_SCENE = LESSON_OK.replace('<p>內文', '<div class="scene" data-scene="flow"></div><p>內文')

class TestSceneChecks(unittest.TestCase):
    def build(self, scene, html=LESSON_SCENE):
        content, out = fake_site([('01-one', 'one', html)], scenes={'01-one': scene})
        builder.build(content_dir=content, out_dir=out)
        return (out / 'demo' / 'index.html').read_text(encoding='utf-8')

    def test_ok_scene_embedded(self):
        html = self.build(SCENE_OK)
        self.assertIn('var SCENES=', html)
        self.assertIn('"id": "flow"', html)

    def test_errors(self):
        import copy
        bad = copy.deepcopy(SCENE_OK); bad['scenes'][0]['steps'] = bad['scenes'][0]['steps'][:2]
        with self.assertRaisesRegex(SystemExit, '3 到 20 步'): self.build(bad)
        bad = copy.deepcopy(SCENE_OK); bad['scenes'][0]['steps'][0]['state']['on'] = ['zzz']
        with self.assertRaisesRegex(SystemExit, 'zzz'): self.build(bad)
        bad = copy.deepcopy(SCENE_OK); bad['scenes'][0]['steps'][1]['state']['flow'] = {'b>c': 'go'}
        with self.assertRaisesRegex(SystemExit, 'b>c'): self.build(bad)
        bad = copy.deepcopy(SCENE_OK); bad['scenes'][0]['steps'][0]['body'] = '<script>1</script>'
        with self.assertRaisesRegex(SystemExit, 'script'): self.build(bad)
        bad = copy.deepcopy(SCENE_OK); bad['scenes'][0]['steps'][0]['body'] = '<b>沒關'
        with self.assertRaisesRegex(SystemExit, '沒有關閉'): self.build(bad)
        with self.assertRaisesRegex(SystemExit, '佔位'): self.build(SCENE_OK, html=LESSON_OK)
        bad = copy.deepcopy(SCENE_OK); bad['scenes'][0]['id'] = 'other'
        with self.assertRaisesRegex(SystemExit, 'flow'): self.build(bad)
```

- [ ] **Step 3: 跑測試確認失敗**

Run: `python3 -m unittest builder.tests.test_checks.TestSceneChecks -v`
Expected: FAIL（`var SCENES=` 不在頁面；`SystemExit` 沒發生）

- [ ] **Step 4: 實作 `scene_errors(scenes, html)` 在 `builder/build.py`**

回傳錯誤字串清單，訊息要含觸發的 id 或關鍵字：
- 場景 `id` 要是 `[a-z0-9-]+` 且課內唯一；`title` 非空。
- 步數不在 3 到 20 → 訊息含「3 到 20 步」。
- 格子 id 唯一；`links` 每端都是格子。
- 每步 `state` 的 `on`、`done`、`off`、`status`、`counts`、`data` 的鍵要是格子 id；`flow`、`drops` 的鍵形如 `a>b`，`[a,b]` 或 `[b,a]` 要在 `links` 裡。錯誤訊息含那個字串。
- `body` 用 `TagBalanceChecker` 檢查（沿用其訊息「沒有關閉」），另外 `<script` 或 `style=` 出現就報「body 不准含 script 或行內樣式」。
- `html` 裡 `<div class="scene" data-scene="X"></div>` 的 X 集合要等於場景 id 集合，少的報「缺佔位元素：X」、多的報「佔位元素沒有資料：X」。

`load_site` 在讀 `quiz.json` 之後：

```python
            sc = ldir / 'scenes.json'
            L['scenes'] = json.loads(sc.read_text(encoding='utf-8'))['scenes'] if sc.exists() else []
            errs = scene_errors(L['scenes'], L['html'])
            if errs:
                raise SystemExit('建置中止：%s/%s 的場景有問題\n  ' % (entry['id'], L['dir']) + '\n  '.join(errs))
```

- [ ] **Step 5: 把 SCENES 嵌進頁面（`render_module_page`）**

`data` 多一行 `var SCENES=%s;`，值是 `{slug: scenes}` 只收 `L['scenes']` 非空的課，`ensure_ascii=False`，一樣走 `.replace('</', '<\\/')`。

- [ ] **Step 6: 跑 `TestSceneChecks` 與整套測試，全綠後 commit**

```bash
git add builder/build.py builder/tests/test_checks.py
git commit -m "feat(build): 讀 scenes.json、檢查場景資料、嵌進模組頁"
```

### Task 2: 模組頁載入 scene.js、建置會複製它

**Files:**
- Modify: `builder/templates/module.html`（`course.js` 那行之後加 `<script src="../scene.js"></script>`）
- Modify: `builder/build.py`（複製到 `dist/` 的檔名清單加 `scene.js`）
- Create: `builder/templates/scene.js`（先只放檔頭註解與 `var NotesScene={};` 與 node 匯出）
- Test: `builder/tests/test_build.py`

- [ ] **Step 1: 測試**

`test_output_files` 的檔名清單加 `'scene.js'`；`test_module_page_k8s` 加 `self.assertIn('<script src="../scene.js"></script>', html)`。

- [ ] **Step 2: 跑測試確認失敗，改三個檔，跑到全綠，commit**

```bash
git commit -am "feat: 模組頁載入 scene.js"
```

### Task 3: scene.js 的純邏輯：排版、狀態、儲存鍵

**Files:**
- Modify: `builder/templates/scene.js`
- Create: `builder/tests/test_scene.js`、`builder/tests/test_scene.py`

**Interfaces:**
- Produces（都掛在 `NotesScene`，node 下 `module.exports = NotesScene`）：
  - `layout(nodes, width)` → `{cols, rows, w, h, pos: {id: {x, y, w, h, row, col}}}`。格子寬 96、高 46、橫間 12、直間 54、四邊留 12；`cols = max(1, min(nodes.length, floor((width - 24 + 12) / 108)))`；第 r 排第 c 欄的 `x = 12 + c*108`、`y = 36 + r*100`（上面留 24 給 `counts` 文字）；`w` 是 `12*2 + cols*108 - 12`，`h` 是 `36 + rows*100 - 54 + 12 + 24`（下面留 24 給 `tags`）。
  - `linkPath(pos, a, b)` → SVG path 字串：同一排是直線；不同排從 a 的右邊出去、往下、進 b 的左邊（三段折線）。
  - `stepModel(scene, i)` → `{on:Set, done:Set, off:Set, status:{}, counts:{}, data:{}, flow:{}, drops:{}, tags:{left:'', right:''}, title, body, note}`，缺的欄位給空值。
  - `clampStep(n, total)` → 0 到 total-1 的整數，不是數字給 0。
  - `storageKey(module, slug, id)` → `'scene:' + module + '/' + slug + '/' + id`。

- [ ] **Step 1: 寫 `builder/tests/test_scene.js`（照 `test_askai.js` 的寫法，最後印「場景純函式測試全部通過」）**

```javascript
var assert = require('assert');
var S = require('../templates/scene.js');
var seven = ['a','b','c','d','e','f','g'].map(function(id){return {id:id,label:id};});
var wide = S.layout(seven, 900);
assert.strictEqual(wide.cols, 7); assert.strictEqual(wide.rows, 1);
assert.strictEqual(wide.pos.a.x, 12); assert.strictEqual(wide.pos.b.x, 120);
var narrow = S.layout(seven, 390);
assert.strictEqual(narrow.cols, 3); assert.strictEqual(narrow.rows, 3);
assert.ok(narrow.pos.d.y > narrow.pos.c.y); assert.strictEqual(narrow.pos.d.x, 12);
assert.strictEqual(S.layout(seven, 10).cols, 1);
assert.ok(/^M[\d. ]+L[\d. ]+$/.test(S.linkPath(wide.pos, 'a', 'b')));
assert.ok(S.linkPath(narrow.pos, 'c', 'd').split('L').length >= 3);
var sc = {steps: [{title:'一', body:'x', state:{on:['a'], flow:{'a>b':'go'}}}, {title:'二', body:'y'}]};
var m = S.stepModel(sc, 0);
assert.ok(m.on.has('a')); assert.strictEqual(m.flow['a>b'], 'go'); assert.strictEqual(m.tags.right, '');
assert.strictEqual(S.stepModel(sc, 1).on.size, 0);
assert.strictEqual(S.clampStep(9, 3), 2); assert.strictEqual(S.clampStep(-1, 3), 0); assert.strictEqual(S.clampStep('x', 3), 0);
assert.strictEqual(S.storageKey('interview', 'flash', 'funnel'), 'scene:interview/flash/funnel');
console.log('場景純函式測試全部通過');
```

- [ ] **Step 2: 寫 `builder/tests/test_scene.py`（複製 `test_askai.py`，改檔名與最後那行字）**

- [ ] **Step 3: 跑確認失敗**

Run: `python3 -m unittest builder.tests.test_scene -v`
Expected: FAIL

- [ ] **Step 4: 在 `scene.js` 實作五個純函式**

檔案頭段只放純邏輯、不碰 `document`；尾端 `if (typeof module !== 'undefined') module.exports = NotesScene;`。

- [ ] **Step 5: 跑到通過，commit**

```bash
git add builder/templates/scene.js builder/tests/test_scene.js builder/tests/test_scene.py
git commit -m "feat(scene): 節點圖排版、步驟狀態、儲存鍵的純函式與測試"
```

### Task 4: scene.js 的畫面：SVG、步驟圓點、講解、記步

**Files:**
- Modify: `builder/templates/scene.js`（純邏輯之後加 DOM 部分，包在 `if (typeof document !== 'undefined')` 裡）
- Modify: `builder/templates/style.css`（加 `.scene` 一組）
- Test: `builder/tests/test_build.py`（`TestSceneStyle`）

**Interfaces:**
- Consumes: Task 3 的五個函式；頁面全域 `MODULE`、`SCENES`。
- Produces: 每個 `.scene[data-scene]` 建成的 DOM：`.sc-stage > svg`、`.sc-ctl`（`[data-prev]`、`.sc-dots > .sc-dot[data-go]`、`[data-next]`）、`.sc-txt`（`.st`、`h4`、`.b`、`.sc-note`）；根元素 `tabindex="0"`、`data-ready="1"`。

- [ ] **Step 1: 樣式測試**

```python
class TestSceneStyle(unittest.TestCase):
    def test_styles_exist(self):
        css = (ROOT / 'builder' / 'templates' / 'style.css').read_text(encoding='utf-8')
        for sel in ('.scene', '.scene .sc-box.on rect', '.scene .sc-box.done rect', '.scene .sc-box.bad rect',
                    '.scene .sc-link.on', '.scene .sc-pkt.die', '.scene .sc-dot.on', '.scene .sc-txt', '.scene .sc-note'):
            self.assertIn(sel + '{', css, sel)
        block = re.search(r'\.scene\{.*?\n\n', css, re.S).group(0)
        self.assertNotRegex(block, r'#[0-9A-Fa-f]{3,8}\b', '場景樣式不寫死色號')
```

- [ ] **Step 2: 跑確認失敗，加樣式**

`.scene` 那組放在 `style.css` 的 `.drill` 區之後、`@media` 之前，整組以空行結尾。顏色對應：`on` 格子底 `--peach-soft` 邊 `--gold-deep`；`done` 底 `--mint-soft` 邊 `--slate`；`off`、未到的底 `--sunk` 邊 `--line`；`status:bad` 底 `--no-soft` 邊 `--no`；`status:ok` 同 done。走過的線 `--slate`，目前的線 `--gold-deep` 虛線流動；掉下去的圓點 `--no`；`counts` 目前格用 `--gold-deep`；`data` 文字舊值 `--no`。講解區、提示框照試作：提示框底 `--mint-soft`。圓角 `--r`，邊 `1px solid var(--line)`，影子 `var(--shadow-card)`。手機（`max-width:640px`）控制列換行、按鈕縮小。

- [ ] **Step 3: 實作建構**

`build(host)`：
- `slug` 從 `host.closest('article').id` 去掉 `pg-`；資料 `SCENES[slug]` 找 `id === host.dataset.scene`，找不到就把 `host` 清空並 `return`。
- 建 DOM 骨架（舞台、控制列、講解區），根 `tabindex=0`。
- `render(i)`：`stepModel` 後 `layout(nodes, host.clientWidth || 720)`，重畫整個 SVG：格子 `<g class="sc-box" data-b>` 含 `rect`、`label` 文字、`data` 文字；每條線 `<path class="sc-link">`；`flow` 的線加四顆 `<circle class="sc-pkt">` 各帶 `<animateMotion dur="1.2s" repeatCount="indefinite" begin="0.28s*k">`，`mixed` 其中兩顆加 `die`（路徑只走到一半再往下 40）；`back` 路徑反向；`counts` 文字在格子上方 12；`drops` 文字在線中點下方 30；`tags.left`、`tags.right` 在底部。圓點、上下步、講解區照 `stepModel`。存 `localStorage[storageKey(MODULE, slug, id)] = i`。
- 事件：上下步、圓點；`host.addEventListener('keydown')` 只處理 `ArrowLeft`、`ArrowRight` 且 `preventDefault`；`host.addEventListener('click', host.focus)`（按鈕本身可聚焦就不搶）。
- 初始步數：`clampStep(localStorage 讀到的值, steps.length)`，讀寫都包 `try`。
- 重算：`window.addEventListener('hashchange', relayout)`；`ResizeObserver` 看 `host`，寬度變且大於 0 就重畫目前步。
- `initScenes()`：對每個 `.scene[data-scene]:not([data-ready])` 跑 `build`，載入時跑一次。

- [ ] **Step 4: `node --check builder/templates/scene.js`，整套測試，commit**

```bash
git commit -am "feat(scene): 節點圖繪圖器、步驟控制、講解區與記步"
```

### Task 5: 用假資料手動檢查互動

**Files:**
- 無修改；用 `builder/tests/test_checks.py` 的 `fake_site` 概念在 scratchpad 造一個兩塊場景的課。

- [ ] **Step 1: 在 scratchpad 造 content（一課、兩個場景：七格一列、四格兩排），建置到 scratchpad 的 dist**

- [ ] **Step 2: browse 開 `dist/demo/index.html#/lesson/one`，依序驗證並截圖**

- 兩塊都畫出來、七格在 1280 寬是一列。
- 點第一塊再按 → 兩次：只有第一塊動；頁面沒捲。
- 沒點任何場景時按 ↓：頁面會捲（場景沒攔鍵）。
- `viewport 390x800` 重載：七格變三排三欄，格子裡的字讀得到。
- 走到第 3 步重載：還在第 3 步（記步）。
- 從 `#/` 切到 `#/lesson/one`：場景寬度正確（不是 0 寬擠成一團）。
- 暗色一張。

- [ ] **Step 3: 有問題回 Task 4 修，全部過了才往下**

### Task 6: 〈秒殺與限流〉兩塊場景

**Files:**
- Create: `content/interview/07-flash-sale-rate-limiting/scenes.json`
- Modify: `content/interview/07-flash-sale-rate-limiting/lesson.html:28-41`（刪掉文字漏斗 `<pre>`，原位放 `<div class="scene" data-scene="funnel"></div>`）；`lesson.html:99`（「為什麼不能拆成 GET 再 DECR」那段之後放 `<div class="scene" data-scene="atomic"></div>`）

**場景 funnel（7 步，legend「數字是每秒請求數，示意用」）**
- 格子：`user 使用者`、`app App／瀏覽器`、`cdn CDN 靜態化`、`gw 閘道限流`、`svc 應用層`、`redis Redis 預扣`、`db 佇列→資料庫`，線依序相連。
- 步：1 開搶（`on: user`，`counts.user: 9 萬`，`tags.right: 庫存 10,000 份`）→ 2 App（`done user`、`on app`、`flow user>app: mixed`、`counts.app 6 萬`、`drops user>app ✗ 擋掉 3 萬`）→ 3 CDN（4 萬）→ 4 閘道（1.5 萬）→ 5 應用層（1.2 萬）→ 6 Redis（1 萬，`tags.right: 庫存 0 份`）→ 7 佇列到資料庫（`flow redis>db: go`，`counts.db 1 萬`）。
- 每步 `body` 從課文「越前面擋越便宜」那段與原文字漏斗的那一行剪；`note` 各一則（答題開場、擋掉的是誰、面試官會追問、參數要會講、為什麼放這裡、追問、收尾一句），內容照試作頁。

**場景 atomic（6 步）**
- 格子兩排：`r1 請求甲`、`r2 請求乙`（第一排），`redis Redis 庫存`（第二排，用 `row`）；線 `r1-redis`、`r2-redis`。
- 步：1 庫存剩 1（`data.redis: 剩 1`）→ 2 甲 GET 看到 1（`flow r1>redis go`）→ 3 乙 GET 也看到 1（`flow r2>redis go`，`status.redis: bad` 不亮，只在 note 提醒）→ 4 兩個都 DECR，庫存 -1（`data.redis: -1`，`status.redis: bad`）→ 5 改成 Lua 腳本：查、判斷、扣一、記名單一次做完（`status.redis: ok`，`data.redis: 剩 1`）→ 6 甲扣到 0，乙被擋（`flow r2>redis mixed`，`data.redis: 0`，`drops r2>redis ✗ 沒庫存`）。
- `body` 從「為什麼不能拆成 GET 再 DECR」與 Lua 腳本那段剪。

- [ ] **Step 1: 寫 `scenes.json`、改 `lesson.html`**
- [ ] **Step 2: `python3 builder/build.py` 過、整套測試過**
- [ ] **Step 3: browse 截兩塊各一張（第 4 步、最後一步）看一眼，commit**

```bash
git add content/interview/07-flash-sale-rate-limiting
git commit -m "feat(interview): 〈秒殺與限流〉加分層擋流量、Redis 原子扣庫存兩塊場景"
```

### Task 7: 〈快取一致性與熱點〉兩塊場景

**Files:**
- Create: `content/interview/10-cache-consistency-hotspots/scenes.json`
- Modify: `lesson.html:48-57`（刪掉文字時間線 `<pre>`，原位放 `<div class="scene" data-scene="order"></div>`，下一段「這兩條時間線用兩個 Map 模擬」改成「這兩種順序用兩個 Map 模擬」）；`lesson.html:73`（一句話定義之後放 `<div class="scene" data-scene="miss"></div>`）

**場景 order（8 步）**
- 格子兩排：`a 寫入端 A`、`b 讀取端 B`（第一排）；`cache 快取 rate:USD`、`db 資料庫`（第二排）。線 `a-cache`、`a-db`、`b-cache`、`b-db`。
- 前四步是錯的順序：1 起點（`data.cache 31.5`、`data.db 31.5`）→ 2 A 刪快取（`flow a>cache go`，`data.cache 空`）→ 3 B 未命中去查資料庫得 31.5（`flow b>cache mixed`、`flow b>db go`）→ 4 A 更新資料庫 31.7、B 回填 31.5（`data.db 31.7`、`data.cache 31.5` 標 `status.cache bad`，`tags.right 快取是舊的，直到 TTL 到期`）。
- 後四步對的順序：5 起點 → 6 A 先更新資料庫 31.7 → 7 B 這時讀快取命中 31.5（`note`：只在 A 兩步之間短暫讀到舊值）→ 8 A 刪快取，下一位未命中查到 31.7 回填（`data.cache 31.7`，`status.cache ok`）。
- `body` 從原時間線與「一句話定義」剪，出處 `fixsrc` 那條 Azure cache-aside 放第 1 步。

**場景 miss（6 步）**
- 格子：`users 大量請求`、`cache 快取`、`db 資料庫`，線依序。
- 1 正常：請求多半在快取接住（`flow users>cache go`，`counts.db 少`）→ 2 雪崩：整批同時過期（`status.cache off`，`flow cache>db go`，`counts.db 爆`）→ 3 防雪崩：TTL 加隨機秒數（`status.cache ok`）→ 4 穿透：查不存在的帳號（`flow users>cache mixed`，`drops users>cache 未命中`，`flow cache>db go`）→ 5 防穿透：Bloom Filter 先擋（`drops users>cache ✗ 確定不存在`）→ 6 擊穿：一把熱門 key 剛過期，`sync=true` 只放一條執行緒去查（`flow cache>db go`，`counts.db 1`）。
- `body` 從那張表剪。

- [ ] **Step 1–3 同 Task 6**

```bash
git commit -m "feat(interview): 〈快取一致性與熱點〉加更新順序、三種快取沒接住兩塊場景"
```

### Task 8: 〈銀行轉帳系統〉兩塊場景

**Files:**
- Create: `content/interview/19-system-design-transfer/scenes.json`
- Modify: `lesson.html:100`（「兩個帳戶要照固定順序鎖」那個 `<ul>` 之後、「以下是示範程式」之前放 `<div class="scene" data-scene="intra"></div>`）；`lesson.html:254`（Saga 的 `</figure>` 之後放 `<div class="scene" data-scene="saga"></div>`）

**場景 intra（6 步）**
- 格子：`req 轉帳請求`、`idem 冪等檢查`、`lock 鎖兩個帳戶`、`check 檢查餘額`、`write 改餘額、寫分錄`、`commit 提交`，一列。
- 1 請求進來（`tags.right: A 餘額 1,000`）→ 2 冪等鍵沒見過，往下（`done idem`）→ 3 照帳號排序先鎖 A 再鎖 B（`data.lock A→B`；`note`：反過來會死結）→ 4 餘額夠（`data.check 1,000 ≥ 300`）→ 5 A −300、B +300，兩筆分錄加總為 0 → 6 提交；同一冪等鍵再送一次，在第 2 格就回頭（`flow req>idem mixed`，`drops req>idem ✗ 已處理過`）。
- `body` 從「一句話定義」、鎖的兩點與實跑輸出前三行剪。

**場景 saga（8 步，狀態圖留著當總覽，這塊逐步走）**
- 格子兩排：`cust 客戶帳戶`、`mid 轉出中間帳戶`、`peer 對方銀行`（第一排）；`orch 協調者`、`outbox Outbox`（第二排）。線 `cust-mid`、`mid-peer`、`orch-outbox`、`outbox-peer`。
- 1 已受理 → 2 扣款進中間帳戶（`flow cust>mid go`，`data.cust −300`、`data.mid +300`；`note`：加總仍為 0，知道錢在哪）→ 3 指令寫進 Outbox，跟本地交易一起提交 → 4 另一個程序送出（`flow outbox>peer go`，`tags.right 已送出`）→ 5 對方成功：中間帳戶結清（`data.mid 0`，`tags.right 完成`）→ 6 另一條路：對方拒絕 → 7 補償：中間帳戶退回客戶（`flow mid>cust back`，`data.cust 0`，`tags.right 已退回`）→ 8 逾時或結果不明：用同一序號查詢，查不出來進人工處理（`status.peer bad`）。
- `body` 從「一句話定義」、Saga 兩段與圖的 `aria-label` 剪，出處兩條 `fixsrc` 放第 1、3 步。

- [ ] **Step 1–3 同 Task 6**

```bash
git commit -m "feat(interview): 〈銀行轉帳系統〉加同行轉帳、跨行 Saga 兩塊場景"
```

### Task 9: 截圖驗收、文件、上線

**Files:**
- Modify: `CLAUDE.md`（「現況」加一條 2026-12-02）
- Modify: `.claude/skills/add-note/SKILL.md`（第 5 步的可用內容類別加一句：講流程的段落可以放場景，格式見規格）

- [ ] **Step 1: 建置、`node --check dist/*.js`、整套測試**

- [ ] **Step 2: 截圖 18 張**：三課各六塊場景裡挑一塊，亮、暗、390px 各一張，再加從模組總覽點進課頁後的那張。路徑列給 Tim。

- [ ] **Step 3: 補文件兩處，commit**

```bash
git commit -am "docs: 現況與收筆記流程補上課文場景"
```

- [ ] **Step 4: push，輪詢部署成功，線上開三課各走一遍**

```bash
git push origin main
```

確認：`curl -s https://hhtim.github.io/notes-platform/interview/ | grep -c 'var SCENES='` 是 1。

- [ ] **Step 5: 請 Tim 在桌機與手機走完三課的場景**，他說好懂才算驗收。他要改的步驟文字或順序，改 `scenes.json` 重推。
