/* 課文逐步場景（規格 docs/superpowers/specs/2026-12-02-step-scenes-design.md）。
   前段是純邏輯（排版、狀態、儲存鍵），node 測試會載入，所以不碰 document；後段才是畫面。 */
var NotesScene = {};
if (typeof module !== 'undefined') module.exports = NotesScene;
