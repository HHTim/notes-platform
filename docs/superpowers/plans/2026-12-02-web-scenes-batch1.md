# 網頁與網路基礎 場景第一批 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用已上線的場景機制，替〈網頁與網路基礎〉講流程的五課各放一到兩塊逐步場景，共十塊。

**Architecture:** 不改程式。每課一個 `scenes.json` 加佔位元素，`build.py` 檢查、`scene.js` 畫。講解從課文剪，數字與實跑照課文。課文裡用文字畫的流程（`<pre>` 箭頭圖）由場景取代，真的 SVG 留著當總覽、場景放它下面。

**Tech Stack:** 同 `docs/superpowers/plans/2026-12-02-step-scenes.md`。

**Spec:** `docs/superpowers/specs/2026-12-02-step-scenes-design.md`。清單 2026-12-02 Tim 看過說「照你的排」。

## Global Constraints

同 2026-12-02-step-scenes 計畫：講解教科書口吻、不寫第一人稱、不用「；」串句、出處用 `fixsrc`、推估的數字標示意用、`body` 只放少量 HTML、3 到 20 步、佔位元素與資料一一對應。

## Review Focus

- 兩格之間一條線只能動一個方向：握手類場景（三向交握、TLS、WebSocket、即時通訊）每一步只畫一個方向的訊息，講解裡要講清楚誰送的。
- 同一排不相鄰的格子不能連線（線會穿過中間的格子）：要連就分兩排。
- 課文已有 SVG 的段落（握手六張、即時通訊六張、快取流程、SSRF），場景放圖下面且講解不重複圖上的字。
- 八格的場景（Enter 鍵）桌機會折成兩排，順序由左到右、再下一排；步驟文字要跟格子的順序一致。
- 場景的 `legend` 要說明數字來源（RFC 9293 圖 6 的 100、300；課文實測的 max-age=600）。

---

### Task 1: 〈網路是怎麼運作的〉DNS、〈從輸入網址到看到網頁〉Enter 鍵
- `content/web/01-how-internet-works/scenes.json`：場景 `dns`（7 步）。格子兩排：瀏覽器快取、作業系統快取、遞迴解析器（第一排）；根、.com 的 TLD、權威伺服器（第二排）。放在「DNS 如何把名稱解析成位址」那段講 referral 的段落之後。
- `content/web/03-url-to-page/scenes.json`：場景 `enter`（9 步）。八格：解析 URL、快取與 HSTS、DNS、TCP／TLS、送請求、伺服器處理、收回應、邊收邊畫。取代第一段的 `<pre>` 文字流程。
- 建置、測試、截圖、commit。

### Task 2: 〈Web Hosting 與 Nginx〉
- 場景 `nginx`（6 步）：瀏覽器、Nginx（第一排）；靜態檔、上游 application_backend（第二排）。放在第一個 upstream 設定 `<pre>` 之後。

### Task 3: 〈TCP、UDP 與 TLS 握手〉
- 場景 `handshake`（7 步，含舊 SYN 被擋）放在三向交握第一張圖之後；場景 `tls`（8 步）放在 TLS 1.3 握手那張圖之後。兩格：用戶端、伺服器，`data` 顯示狀態與序號。

### Task 4: 〈HTTP 進階〉
- 場景 `hol`（7 步）：瀏覽器、連線、伺服器；放在連線比較圖之後。場景 `etag`（6 步）：瀏覽器、瀏覽器快取、伺服器；放在快取流程圖之後。

### Task 5: 〈OWASP〉SSRF、〈即時通訊〉兩塊
- `ssrf`（6 步）：攻擊者、應用伺服器（第一排）；中繼資料服務、合法外部網址（第二排），放 SSRF 圖之後。
- `push`（9 步，四種做法各兩三步）放四種做法的圖之後；`ws`（7 步）放「WebSocket 連線的一生」那張圖之後。

### Task 6: 截圖驗收、上線
- 每塊場景桌機一張、手機 390 一張；push；輪詢部署；請 Tim 走一遍。
