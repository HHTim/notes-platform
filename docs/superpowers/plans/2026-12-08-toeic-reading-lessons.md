# 多益閱讀新課（單字題、段落填空、閱讀測驗）計畫

- 狀態：Tim 2026-12-08 說「直接寫」，略過課綱確認。八課同時寫完、各自獨立審查修正後同日上線，待 Tim 驗收。
- 來由：混合練習設計文件（`docs/superpowers/specs/2026-12-07-mixed-practice-design.md`）的下一步：多益閱讀第五部分的單字題、第六部分、第七部分還沒有課。

## 題型官方事實（只有這些有出處）

出處：ETS〈TOEIC Listening & Reading Test Examinee Handbook〉
https://www.ets.org/content/dam/ets-org/pdfs/toeic/toeic-listening-reading-test-examinee-handbook.pdf

- 閱讀測驗共 100 題、75 分鐘。
- 第五部分句子填空 30 題。
- 第六部分段落填空 16 題：短文裡有字、片語缺掉，每格四個選項（官方範例有一格是選整句）。
- 第七部分閱讀理解：單篇 29 題（10 篇，每篇 2〜4 題）、多篇 25 題（5 組雙篇或三篇，每組 5 題）；文章類型舉例有雜誌與報紙文章、電子郵件、即時訊息。
- 官方範例題型（只描述，不照抄題目）：「文中的某個字最接近哪個意思」「某人寫某句話是什麼意思」「關於某人可以推知什麼」。
- 怎麼出題、哪類最常考，沒有官方出處，一律用建議語氣。

## 課表

| 資料夾 | slug | 標題 | 組 |
|---|---|---|---|
| 24-toeic-vocab-hr | toeic-vocab-hr | 職場單字：徵才、人事與辦公室 | 多益單字 |
| 25-toeic-vocab-sales | toeic-vocab-sales | 職場單字：行銷、業務與合約 | 多益單字 |
| 26-toeic-vocab-finance | toeic-vocab-finance | 職場單字：財務、採購與物流 | 多益單字 |
| 27-toeic-vocab-travel | toeic-vocab-travel | 職場單字：出差、活動與設施 | 多益單字 |
| 28-toeic-vocab-confusables | toeic-vocab-confusables | 長得像的字與固定搭配 | 多益單字 |
| 29-toeic-part6 | toeic-part6 | 段落填空：看上下文選字與選句 | 多益閱讀 |
| 30-toeic-part7-single | toeic-part7-single | 閱讀測驗：單篇文章 | 多益閱讀 |
| 31-toeic-part7-multi | toeic-part7-multi | 閱讀測驗：雙篇與三篇 | 多益閱讀 |

- 兩組放在 `module.json` 文法五組之後、面試英文之前。
- 第一批：單字五課。第二批：閱讀三課。每批寫完先獨立審查、修完再上線。
- 「多益單字」加進混合練習的 `mix.groups`；開始畫面的「N 課文法」改成「N 課」。

## 寫課守則（每個寫課代理都照做）

沿用 `docs/superpowers/plans/2026-10-02-toeic-grammar-batch2.md` 的守則 1〜6、8、9，另外：

1. **題目全部自編**，不得照抄或改寫 ETS 範例題、市售題本、網路題庫。人名、公司名自編。
2. **教科書寫法**：不寫「你」、不寫第一人稱、開頭不寫自述與指路長串；不寫「牛津說」、不附英文辭典原句，出處只留 `<a class="fixsrc" …>出處</a>` 小連結。
3. **單字意思與用法要查證**：每個教的字到牛津學習者辭典（oxfordlearnersdictionaries.com，curl 帶瀏覽器 UA 可抓）確認詞性、意思、搭配；劍橋辭典會擋自動抓取。查不到的字不教。
4. **單字課的課中練習必須是單句挖空**（`______`，六個底線），整句英文、四個選項全是英文，正解只看這句就能唯一決定（會被抽進混合練習）；解析第一句是 `<span class="dtr">整句：中文翻譯。</span>`，再說為什麼另外三個不行。
5. **新題只能加在一課最後面**（錯題紀錄照「第幾個課中練習」記）。
6. 並列項目用條列；中文用台灣講法（`~/.claude/tim-style/china-terms.md`）；新名詞第一次出現附白話。
7. 長度：單字課 45〜60 題課中練習；閱讀課依文章數；課末測驗 10 題、正解在 `opts[0]`。

## 驗證

- `python3 builder/build.py` 通過、`python3 -m unittest discover -s builder/tests` 全過。
- 每課一個獨立審查代理：逐題檢查正解唯一、陷阱選項確實錯、解析與翻譯正確、單字用法有出處撐。
- 本機開網頁看每課與混合練習。
