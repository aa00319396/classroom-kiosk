監考小看板 V3.3｜監考可靠性與顯示優化版
版本日期：2026-12-12
正式網址：https://exam-monitor-board-504.onrender.com/

延續 V3.2.4 四格學生看板、白色介面、輕柔動態烏撒奇與五步驟教師設定。
新增：
1. 教師設定第 5 步可選「標準／大字／投影安全」，僅作用在學生顯示模式；手機優先維持不裁切。
2. 螢幕常亮開關（預設開啟）。監考模式在支援的瀏覽器會嘗試 Screen Wake Lock；返回前景會重試，教師設定顯示成功、失敗或不支援狀態。不能阻止所有電腦休眠，請配合 Windows/白板電源設定。
3. 網站版離線快取：初次連網成功開啟後，支援 Service Worker 的 HTTPS 瀏覽器能在斷網時重新載入靜態網站。個別瀏覽器、隱私模式、清理網站資料等可能移除快取。
4. 自動化檢查：Node 核心規則測試與 Playwright 瀏覽器測試，GitHub Actions 嘗試在每次 main 更新時執行。單檔仍能以 file:// 離線開啟（不需 SW）。

保留：依時間自動切換、手動暫停／恢復、出缺席防呆、JSON 備份還原、CSV 匯出、靜音及偏好減少動態效果（改靜態烏撒奇）。
相容性：保留 proctor-board-v2 本機儲存鍵；原本考程沿用。JSON 備份 schemaVersion 仍為 1，舊備份可匯入。

部署：
- Render static site 原有設定是 buildCommand: mkdir -p public && cp index.html public/index.html
- publishPath: public
- GitHub 的 public/sw.js、public/manifest.webmanifest、public/icon.svg 不會被覆蓋，直接隨網站發布。
- 更新後若仍見舊版可重新整理；離線狀態可使用已快取的版本。

安全：請勿上傳真實學生名單或點名紀錄到 GitHub/網頁原始碼；JSON 備份含出缺席資料，請自行妥善保存。公開網站的 HTML、SW、manifest 不含學生資料。考程僅存各台裝置的 localStorage。

測試：靜態 HTML 結構／JavaScript 語法／CSS 解析與 Node 核心時間、座號驗算已通過。Chromium 本機瀏覽器因環境管理政策封鎖所有 URL，需由 GitHub Actions 執行瀏覽器情境測試；不能將本機測試失敗視為應用程式執行失敗。