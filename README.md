# 全球市場監控網站
1. 在 GitHub 建立 public repository，預設分支 main。
2. 解壓縮後使用 Git 或 GitHub Desktop 將所有檔案（包括隱藏的 .github 目錄）提交至 main。
3. Settings → Pages → Source 選 GitHub Actions；Settings → Actions → General 允許 workflow read/write permissions（若組織政策限制需管理員處理）。
4. Actions → Update market terminal → Run workflow。成功後在 Settings → Pages 取得網址。
5. 排程 UTC 01、07、13、19 對應台灣 09、15、21、03；可能延遲。公開 repo 長期無活動可能停用排程。

本機：Python 3.12，執行 `pip install -r requirements.txt`、`python update.py`、`python -m http.server 8000 --directory site`，瀏覽 http://localhost:8000。

免費資料：Yahoo Finance 非官方介面可能限流，FRED CSV 無需金鑰。行情可能延遲。失敗保留舊資料並標記 stale。圖表使用最近22筆日線作為約一月，當日使用來源最近交易時段5分鐘線。台灣產業以單一代表股代理，不是產業指數；短期國庫券ETF不是貨幣基金流量。價格變化不是實際資金流。

尚未自動化的資料：FedWatch、NY Fed 購債規模與QE分類、台美GDP預估、獲利估值、實際基金淨流量及外資買賣超。可編輯 manual.json 對應項目，例如 {"value":{"降息":30,"不變":60,"升息":10},"signal":0,"source":"官方來源網址","asof":"YYYY-MM-DD","expires":"YYYY-MM-DD"}。signal 必須在 -2 至 2，缺失不評分。實際資金流可在 value 放各板塊及債券分類的淨流量、幣別、期間。不要把價格當淨流量。來源： https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html 、https://www.newyorkfed.org/markets 、https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm 、https://www.stat.gov.tw/ 、https://www.twse.com.tw/ 。

模型為啟發式，未回測。覆蓋率不足50%不發布分數。歷史快照最多1460筆。公開網站及 repo 資料所有人可見，請確認行情再散布授權，不要提交密鑰或私人資料。未在真實 GitHub 環境或外部 API 進行整合測試。
