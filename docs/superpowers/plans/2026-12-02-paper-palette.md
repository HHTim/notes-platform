# 紙感配色 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 整站從「白底配色塊」換成米色紙感配色，只改 `style.css` 的變數、卡片的邊與影子、短字串的字型，版型不動。

**Architecture:** 顏色全部集中在 `builder/templates/style.css` 開頭的 `:root`（亮）與 `:root[data-theme="dark"]`（暗）兩段變數；規則本身只引用變數。換值就是換整站，74 課課文 SVG 用舊色名對到同一批變數，一起換。新加的變數亮暗兩段都要有，現有測試會擋。

**Tech Stack:** 純 CSS（無預處理器）、Python 3 unittest、gstack browse 截圖。

**Spec:** `docs/superpowers/specs/2026-12-02-step-scenes-design.md` 的「全站配色換成紙感」一節。

## Global Constraints

- 不加函式庫、不加建置步驟；`dist/` 不進 git；push `main` 即上線。
- 中文正文字型維持 Noto Sans TC；等寬字只用在數字、編號、標籤這類短字串。
- 亮色定義的每個 `--x:#…` 變數，暗色段都要重新定義（`test_dark_theme_overrides_every_color`）。
- 規則裡不准寫死 `color:#FFFFFF`，深色底上的字用 `--on-ink`。
- `figure svg [fill="#…"]` 那組對應規則不動（`test_figures_hardcoded_old_colors_are_remapped`）。
- 寫給 Tim 的回報與 commit 訊息照 `~/.claude/tim-style/RULES.md`。

## Review Focus

- 暗色模式的「目前課、按鈕」（珊瑚）與「答錯、擋掉」（錯誤紅）在暗底上要分得出來：Task 1 的測試釘住兩個值不同。
- 答錯選項的字母圓點（`.l`）底色換成深紅之後，字要用 `--on-ink`，亮色下是白字、暗色下是深字：Task 2 的測試釘住規則字串。
- 課文裡 74 課的 SVG 用 `--gold`、`--slate` 上色，換完不能有圖變成看不見的色：Task 4 截圖包含一張有圖的課（〈銀行轉帳系統〉跨行 Saga 的狀態圖）。
- 程式碼區換成暖炭底之後，`code` 行內程式碼的底色 `--code` 在米色紙上要看得出是一塊：Task 1 釘值。
- 首頁「繼續上次」那塊用 `--peach-soft`，換成淡珊瑚後字仍要可讀：Task 4 的首頁截圖看。

---

### Task 1: 換變數值、加三個新變數

**Files:**
- Modify: `builder/templates/style.css:4-35`（`:root` 與 `:root[data-theme="dark"]` 兩段）
- Test: `builder/tests/test_build.py`（`TestBuild` 裡加一個測試）

**Interfaces:**
- Produces: 新變數 `--violet-soft`、`--blue-soft`、`--no-soft`、`--shadow-card`，後面的任務與場景計畫都用。

- [ ] **Step 1: 寫會失敗的測試**

在 `TestBuild` 加：

```python
    def test_paper_palette(self):
        """2026-12-02 紙感配色：底、字、強調色、錯誤色換值，新變數亮暗都有"""
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        light = re.search(r':root\{(.*?)\}', css, re.S).group(1)
        dark = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', css, re.S).group(1)
        for var, val in (('--paper', '#F4EEE4'), ('--surface', '#FAF6EF'), ('--sunk', '#ECE5D9'),
                         ('--line', '#DDD5C7'), ('--ink', '#1F1D1A'), ('--ink2', '#4A4640'), ('--mut', '#857D72'),
                         ('--peach', '#DF6E52'), ('--gold', '#DF6E52'), ('--gold-deep', '#B5452B'),
                         ('--no', '#B8322A'), ('--danger', '#B8322A'), ('--no-soft', '#F3D3CD'),
                         ('--mint-soft', '#E3EFD8'), ('--peach-soft', '#FBDDC2'),
                         ('--violet-soft', '#E9E0F3'), ('--blue-soft', '#DCE7F3'),
                         ('--code', '#EAE3D8'), ('--code-ink', '#2D2B28'), ('--code-text', '#ECE7DF')):
            self.assertIn('%s:%s;' % (var, val), light, var)
        for var in ('--violet-soft', '--blue-soft', '--no-soft', '--shadow-card'):
            self.assertIn(var + ':', dark, var)
        # 暗色下強調色與錯誤色要不同
        d = dict(re.findall(r'(--[a-z0-9-]+):(#[0-9A-Fa-f]{6})', dark))
        self.assertNotEqual(d['--peach'], d['--no'])
```

- [ ] **Step 2: 跑測試確認失敗**

Run: `python3 -m unittest builder.tests.test_build.TestBuild.test_paper_palette -v`
Expected: FAIL（`--paper:#F4EEE4;` 不在亮色段）

- [ ] **Step 3: 改 `:root` 亮色段**

把 `style.css:4-20` 的值換成下面這組（其他變數保留）：

```css
  --paper:#F4EEE4; --surface:#FAF6EF; --sunk:#ECE5D9;
  --ink:#1F1D1A; --ink2:#4A4640; --mut:#857D72; --line:#DDD5C7;
  --mint:#A9D9C7; --mint-soft:#E3EFD8;
  --peach:#DF6E52; --peach-soft:#FBDDC2;
  --violet-soft:#E9E0F3; --blue-soft:#DCE7F3;
  --amber:#FBC580;
  --ok:#1F8A5B; --no:#B8322A; --no-soft:#F3D3CD;
  --code:#EAE3D8; --code-ink:#2D2B28; --code-text:#ECE7DF;
  --r:14px; --r-sm:10px;
  --shadow-card:0 1px 0 #FFFFFFBF inset,0 1px 2px #4A3A280A,0 6px 14px -8px #4A3A281F;
  --gold:#DF6E52; --gold-deep:#B5452B; --gold-soft:#FBDDC2;
  --slate:#5FA58B; --slate-deep:#2F6B57; --slate-soft:#E3EFD8;
  --danger:#B8322A; --ok-soft:#E3EFD8; --mut-deep:#4A4640;
```

- [ ] **Step 4: 改暗色段**

`style.css:22-35`，維持暖炭底，加同名新變數：

```css
  --paper:#1E1C19; --surface:#272420; --sunk:#2F2B27;
  --ink:#ECE7DF; --ink2:#B5AEA4; --mut:#8A847B; --line:#3E3933;
  --mint-soft:#2F433B; --peach:#EE7A55; --peach-soft:#4E3328;
  --violet-soft:#3A3245; --blue-soft:#2C3744;
  --no:#E8606A; --no-soft:#4A2A2A;
  --code:#36322E; --code-ink:#171513; --code-text:#ECE7DF;
  --shadow-card:0 1px 0 #FFFFFF10 inset,0 6px 14px -8px #00000066;
  --gold:#EE7A55; --gold-deep:#F5A585; --gold-soft:#4E3328;
  --danger:#E8606A;
```

其餘（`--mint`、`--amber`、`--ok`、`--slate*`、`--ok-soft`、`--mut-deep`、`--on-ink`）照舊。

- [ ] **Step 5: 跑整套測試**

Run: `python3 -m unittest discover -s builder/tests`
Expected: 全綠（含 `test_dark_theme_overrides_every_color`、`test_paper_palette`）

- [ ] **Step 6: Commit**

```bash
git add builder/templates/style.css builder/tests/test_build.py
git commit -m "style: 整站配色換成米色紙感，強調色改珊瑚、錯誤色改深紅，新增淡紫淡藍與卡片影子變數"
```

### Task 2: 答錯選項改用錯誤色，不再借桃橘

**Files:**
- Modify: `builder/templates/style.css:244-245`（`.opt.wrongpick,.dopts li.wrongpick` 兩條）
- Test: `builder/tests/test_build.py`

- [ ] **Step 1: 寫會失敗的測試**

在 `test_paper_palette` 末尾加兩行：

```python
        self.assertIn('.opt.wrongpick,.dopts li.wrongpick{background:var(--no-soft);border-color:var(--no)}', css)
        self.assertIn('.opt.wrongpick .l,.dopts li.wrongpick .l{background:var(--no);color:var(--on-ink)}', css)
```

- [ ] **Step 2: 跑測試確認失敗**

Run: `python3 -m unittest builder.tests.test_build.TestBuild.test_paper_palette -v`
Expected: FAIL

- [ ] **Step 3: 改那兩條規則成測試裡的字串**

- [ ] **Step 4: 跑測試確認通過，commit**

```bash
git commit -am "style: 測驗答錯改用錯誤色，跟「目前所在」的珊瑚分開"
```

### Task 3: 卡片影子、頂欄線、短字串等寬

**Files:**
- Modify: `builder/templates/style.css`（`.learn`、`.keys`、`.card`、`.box`、`.term`、`.mod-card`、`.quiz`、`.lesson-list`、`.topbar`、`.crumb`、`.era`、`.sideprog`、`.learn .lbl,.keys .lbl`、`.pager a .dir`）
- Test: `builder/tests/test_build.py`

- [ ] **Step 1: 寫會失敗的測試**

```python
    def test_paper_cards_and_mono_labels(self):
        css = (self.out / 'style.css').read_text(encoding='utf-8')
        self.assertGreaterEqual(css.count('box-shadow:var(--shadow-card)'), 8)
        self.assertIn('.topbar{', css)
        self.assertIn('border-bottom:1px solid var(--line)', re.search(r'\.topbar\{[^}]*\}', css).group(0))
        for sel in (r'\.crumb', r'\.era', r'\.sideprog', r'\.learn \.lbl,\.keys \.lbl', r'\.pager a \.dir'):
            rule = re.search(sel + r'\{[^}]*\}', css)
            self.assertIsNotNone(rule, sel)
            self.assertIn('var(--mono)', rule.group(0), sel)
```

- [ ] **Step 2: 跑測試確認失敗**

- [ ] **Step 3: 改樣式**

- 八個卡片類選擇器各加 `box-shadow:var(--shadow-card)`，邊線維持 `1.5px solid var(--line)`。
- `.topbar` 的 `border-bottom:3px solid var(--mint)` 改成 `1px solid var(--line)`。
- 五個短字串選擇器加 `font-family:var(--mono)`（已經有的不重複）。選擇器在檔案裡若是合併寫法（例如 `.learn .lbl,.keys .lbl{`），照原樣改，測試的正規表示式就是對這個寫法。

- [ ] **Step 4: 跑整套測試，commit**

```bash
git commit -am "style: 卡片加極淡影子、頂欄改細線、編號與標籤用等寬字"
```

### Task 4: 建置、截圖給 Tim、上線

**Files:**
- 無程式修改；截圖存 scratchpad。

- [ ] **Step 1: 建置並檢查 JS**

Run: `python3 builder/build.py && for f in dist/*.js; do node --check "$f"; done`
Expected: `built → …/dist`，沒有錯誤

- [ ] **Step 2: 截圖八張**

用 `~/.claude/skills/gstack/browse/dist/browse`：每個網址 `goto` → `js "location.reload();''"` → `viewport 1280x860` → `screenshot --viewport <路徑>`；暗色用 `js "document.documentElement.setAttribute('data-theme','dark');''"` 再截一張。

| 頁 | 網址（file:// 開 dist） | 要看的 |
|---|---|---|
| 首頁 | `dist/index.html` | 模組卡、「繼續上次」 |
| 模組總覽 | `dist/interview/index.html#/` | 側欄、課表 |
| 一課課文 | `dist/interview/index.html#/lesson/system-design-transfer`，捲到跨行 Saga 的圖 | SVG 圖的顏色、程式碼區 |
| 測驗 | `dist/interview/index.html#/lesson/flash-sale-rate-limiting`，捲到底、答一題錯的 | 答錯的紅、答對的綠 |

- [ ] **Step 3: 給 Tim 看，等他說「不傷眼」**

回報只放八張路徑和一句「哪裡跟規格不一樣」。他要改色就改值、重跑 Task 1 的測試、再截。

- [ ] **Step 4: push 上線並確認**

```bash
git push origin main
```

輪詢 `https://api.github.com/repos/HHTim/notes-platform/actions/runs?per_page=3`，比對剛推的完整 sha，`completed`/`success` 後 `curl -s https://hhtim.github.io/notes-platform/style.css | grep -c 'F4EEE4'` 要是 1。
