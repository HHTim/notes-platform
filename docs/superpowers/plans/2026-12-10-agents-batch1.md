# AI 代理人模組第一批：第 1 講六課（2026-12-10）

規格：`docs/superpowers/specs/2026-12-10-agents-module-design.md`

來源（commit `c9d6eb7`）：`lectures/01-introduction-to-agentic-systems.md` 與 `01a` 到 `01f` 六篇延伸頁。

| 資料夾 | 來源 | 內容 |
|---|---|---|
| `01-agent-loop` | 01 的 In brief、From agents to LLM agents、The agent loop and its components；01a 全篇 | 代理人的定義與歷史、代理人迴圈、ReAct 對 CoT |
| `02-memory-tools-control` | 01 的 Agent memory、Tool use、Compound systems and control、Challenges、Questions | 記憶、工具、複合式系統、誰決定下一步 |
| `03-reflexion-debate-orchestrator` | 01b 全篇 | Reflexion、多代理人辯論、協調者 |
| `04-workflow-agent-examples` | 01c 全篇 | SWE-agent、Agentless、AlphaCode 2 |
| `05-adversarial-popups` | 01d 全篇 | 惡意彈出視窗與動作驗證 |
| `06-privacy-and-sycophancy` | 01e、01f 全篇 | PrivacyLens、討好與問法 |

## 寫課守則

1. 檔案格式、可用元件、測驗格式照 `.claude/skills/add-note/SKILL.md` 第 5 步。樣板課：`content/interview/15-microservices-architecture-qa/`。
2. 用詞照 `~/.claude/tim-style/RULES.md` 與規格的對照表。台灣講法、不造字、不發明編號代號。
3. 教科書寫法：直接寫事實，句尾接 `fixsrc`。不寫「這門課說」「投影片第 N 頁」「論文說」。
4. 來源筆記裡每個數字、實驗設定、結論，都要打開原始出處核對。對得上才寫；對不上照規格的查核規則處理。
5. 來源標成 Practical extension 的內容可以收，但一樣要查到原始出處。
6. 來源的 Practice connections（實務筆記連結）不改寫。可以在最後一個 section 用一個 `plainlist` 放一到兩個連結，講明是某位貢獻者的個人經驗、英文。
7. 每課結尾、keys 框之前，放一段 `<p class="muted">`：改寫自哪一頁（連到 GitHub 上 commit `c9d6eb7` 的那個檔），CC BY 4.0。
8. 每課 8 題測驗，考理解，`opts[0]` 是正解，誘答項要合理。
9. 並列的項目用條列。learn 3 到 4 條、keys 4 到 7 條。開頭不寫關於這課本身的話。
10. 需要圖就畫 inline SVG，不複製投影片的圖。沒有把握就不畫。

## 步驟

- [x] 三個代理人各寫兩課，回報：每課的標題、一句話簡介、分鐘數、查核紀錄
- [x] 建 `content/agents/module.json`、`modules.json` 加一筆、`icons.svg` 加 `ic-agents`
- [x] 跑測驗與建置
- [x] 一個獨立代理人審查六課（技術正確、用詞、寫課守則）
- [x] 修正、再跑測驗與建置、推上 main、確認部署
- [x] 查核紀錄寫在這個檔案最後

## 查核紀錄

六課共 1 個更正標記，其餘數字都對得上原始出處。獨立審查抽查每課 10 句以上，沒有找到會教錯人的錯。

### 更正（已標 fixnote）

- 第 1 課：來源筆記（`01a`）寫 Russell 與 Norvig 1995 年的課本把代理人分五類。初版第 2 章原文是「We will consider four types of agent program: Simple reflex agents / Agents that keep track of the world / Goal-based agents / Utility-based agents」。出處 https://people.eecs.berkeley.edu/~russell/aima1e/chapter02.pdf

### 來源筆記不精確、課文照原始出處寫（沒標 fixnote）

- `01b`：說辯論論文表 1 附的是標準差。論文沒寫 ± 是什麼，數值比較像 100 題的標準誤。課文寫「誤差範圍」。
- `01b`：Reflexion 只用 ReAct 那組的幻覺比例寫圖上讀值 0.21，論文內文寫 22%。課文用 22%。
- `01`：Russell 與 Norvig 的定義寫 actuators，初版用字是 effectors。
- `01`：MRKL 舉天氣 API 當例子，論文內文舉的是計算機、匯率換算、資料庫 API。
- `01`：OpenClaw 事故轉述成「開始刪信」，Business Insider 的寫法是「打算刪」而且叫不停。
- `01`：AutoGPT 寫 2023-03-30，只有維基百科這樣寫。課文改寫 GitHub 專案建立日 2023-03-16。
- `01f`：五個討好面向的名稱是意譯，例句是貢獻者自己改寫的。課文照論文原名與附錄原例句。
- `01c`：AlphaCode 2 的過濾只寫「輸出錯的刪掉」，技術報告是輸出不對加編譯不過。
- 投影片寫彈出視窗攻擊成功率 87%，論文摘要寫平均 86%。課文用 86%。

### 存疑（沒寫進課文，或保守改寫）

- Maes《Designing Autonomous Agents》的年份（1990、1991、1994 三種說法）：課文寫「1990 年代初」。
- 「agent 一詞 15 世紀末出現」「1973 年是人工智慧領域第一次有索引的用法」：查不到出處，沒寫。
- 模型能力與代理人能力的兩張圖：沒查評測基準原始頁，沒寫。
- Reflexion 成功率曲線的讀值（0.63、0.75、0.94、0.32、0.03）：只能看圖，課文寫「約」。
- Cheng 等人的 Science 論文打不開：課文連 arXiv 預印本，不寫百分比。
- 工具呼叫四步、「執行前驗三件事」是來源筆記與投影片的整理，沒有外部出處，課文沒掛出處連結。

### 寫課者自己加的（審查後保留）

- 第 4 課：「有 30 題是寫得出正解、卻沒選到」（126 減 96，兩個數字出自同一批候選，相減成立）。
- 第 6 課：PostgreSQL 的例子，後面註明實驗沒有測這種輸入。
- 第 1、5 課：從論文補了來源筆記沒寫的數字（DQN 49 款、AlphaGo 99.8%、ReAct 錯誤分析、猜的情況 33.3%）。

### 譯名（後面各批沿用）

思考鏈（chain-of-thought）、自我一致性（self-consistency）、反思（reflection）、任務帳本／進度帳本（task／progress ledger）、消融實驗（ablation study）、修補（patch）、問題回報（issue）、沙盒（sandbox）、微調（fine-tune）、穩健性（robustness）、評審模型（LLM-as-a-judge）。

