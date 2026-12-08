# 英文模組混合練習 實作計畫

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 英文模組多一個「混合練習」頁：從文法課的填空型課中練習隨機抽 15 題、限時 8 分鐘，答錯進錯題區。

**Architecture:** 純邏輯（判斷填空題、抽題、錯題區兩種來源）放 `NotesQuiz`，node 測試；`build.py` 只負責讀 `mix` 設定、驗證、加側邊欄入口與頁殼、把設定嵌進頁面；題目在網頁打開時從課文 DOM 讀（趕在 `initDrills` 前）。

**Tech Stack:** Python 3 建置、原生 JavaScript、node 跑 JS 測試、unittest。

**Spec:** `docs/superpowers/specs/2026-12-07-mixed-practice-design.md`

## Global Constraints

- 只有 `module.json` 有 `mix` 的模組出現「混合練習」，網址 `#/mix`；其他模組畫面不變。
- `mix` 形狀：`{"size": 15, "minutes": 8, "groups": [文法五組]}`；`size`、`minutes` 正整數，`groups` 每個都要是這個模組真的有的分組。
- 只收題目文字有連續三個以上 `_` 或 `-` 的課中練習。
- 混合練習的錯題鍵：`slug|d<該課第幾個課中練習，從 0 算>|指紋`；`sync.js` 不改。
- 題目畫面不顯示課名；時間到不強制交卷，顯示紅色「已超過 m:ss」。
- 課中練習在課文裡的行為不變。
- 亮暗兩套顏色都要有（測試會擋）；文字照 Tim 的用詞規則。

## Review Focus

1. 錯題區清單打開時，混合練習來源的錯題要列出來（題庫要在任何頁面都讀好，不只在 `#/mix`）。測試：`active` 收第四個參數。
2. 抽題數大於題庫時不能當掉、不能重複。測試：`pickMix` 題庫只有 3 題、要 15 題 → 回 3 題。
3. 同一課的第 N 題在課文改題後指紋失效，舊紀錄不再列出。測試：`active` 指紋不符不列。
4. 沒有 `mix` 的模組 `MIX` 為 `null`、不讀題、route 遇到 `#/mix` 回總覽。測試：`test_build` 檢查 k8s 頁。
5. 設定的題數比可抽的填空題多，建置要擋。測試：`mix_errors`。

---

### Task 1: 純邏輯（course.js 的 NotesQuiz）

**Files:** Modify `builder/templates/course.js`；Test `builder/tests/test_quiz.js`

**Interfaces — Produces:**
- `NotesQuiz.isBlank(text: string) -> boolean`：`/_{3,}|-{3,}/`
- `NotesQuiz.pickMix(pool: {slug: item[]}, slugs: string[], size: number, rand: () => number) -> item[]`：照 `slugs` 洗牌後的順序每課輪流抽一題（每課內部也洗牌），抽滿 `size` 或題庫抽完為止。
- `NotesQuiz.active(wrong, quiz, slugs, drills?)`：`drills` 是 `{slug: [{qi:'d3', q:{q,opts,exp}}]}`；同一課先列測驗題、再列課中練習題，回傳項目形狀不變（`qi` 可為 `'d3'`）。

- [ ] 寫測試：`isBlank('I ___ it.')` 真、`isBlank('It --- ok')` 真、`isBlank('a__b')` 假；`pickMix` 用固定亂數：3 課各 5 題要 4 題 → 4 題來自至少 3 課且不重複；題庫共 3 題要 15 → 回 3；`active` 帶 drills → 順序 `[測驗題, d 題]`、`key` 是 `slug|d1|指紋`、指紋不符不列；沒給 drills 時結果與現在相同。
- [ ] 跑 `node builder/tests/test_quiz.js`，確認失敗（isBlank 不存在）。
- [ ] 實作。
- [ ] 跑測試通過；`python3 -m unittest discover -s builder/tests` 全綠。
- [ ] commit。

### Task 2: 建置（build.py）

**Files:** Modify `builder/build.py`、`content/english/module.json`、`builder/templates/icons.svg`（加 `ic-mix`）；Test `builder/tests/test_checks.py`、`builder/tests/test_build.py`

**Interfaces — Produces:**
- `mix_errors(mod) -> list[str]`；`load_site` 有錯就 `SystemExit('建置中止：<模組> 的 mix 設定有問題 …')`。
- 頁面資料多一行 `var MIX=<null 或 {"size","minutes","slugs":[收題的課 slug]}>;`
- 側邊欄在錯題區下面：`<a href="#/mix" data-nav="mix" class="mix">…<span>混合練習</span></a>`
- 頁殼 `<article id="pg-mix" hidden>`，內含 `<div id="mixBody"></div>`

- [ ] 寫測試：`mix_errors` 對 size 0、minutes 字串、groups 不存在、可抽題數少於 size 各回一條錯；正確設定回 `[]`；`test_build`：英文頁有 `#/mix`、`pg-mix`、`var MIX={`，k8s 頁有 `var MIX=null` 且沒有 `#/mix`。
- [ ] 跑測試確認失敗。
- [ ] 實作；英文 `module.json` 加 `"mix": {"size": 15, "minutes": 8, "groups": ["句子基礎","時態","動詞的變化","修飾與連接","子句與特殊句型"]}`。
- [ ] 全套測試綠、`python3 builder/build.py` 成功；commit。

### Task 3: 頁面行為與樣式

**Files:** Modify `builder/templates/course.js`（頁面段）、`builder/templates/style.css`

- 讀題 `readDrills()`：`MIX` 不為 null 時，在 `initDrills()` 之前掃 `MIX.slugs` 每課 `#pg-<slug> .drill`，第 i 個記為 `qi:'d'+i`，只留 `isBlank` 的；正解放 `opts[0]`。
- `wrongActive` 改傳 drills；錯題區說明改成「課末測驗和混合練習答錯的題目會收在這裡」。
- `renderQuiz` 多一個 mode `'mix'`：標題「混合練習」、不顯示課名、計時、對答案時 `afterQuiz`、成績卡寫「用時 m:ss（限時 8 分鐘）」、下方「錯在哪些主題」（依課分組、連到 `#/lesson/<slug>`）、按鈕只有「再來一輪」。
- `#/mix` 開始畫面：說明＋「開始（15 題，8 分鐘）」。
- 樣式：計時小標固定在頂欄下方右側（`position:sticky`），超時用 `--no`；主題清單沿用 `.wgroup` 風格。只用既有顏色變數。
- [ ] 本機建置後用瀏覽器實測：側邊欄入口、抽三輪看題目、故意錯兩題看主題清單與錯題區、錯題區連對兩次消失、手機寬度截圖、暗色截圖。
- [ ] 全套測試綠；commit、push、確認部署成功。
