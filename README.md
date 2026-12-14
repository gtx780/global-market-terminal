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

## V2 覆蓋升級（現有網站）
先在 GitHub Desktop Fetch origin / Pull origin，備份本機檔案。將 ZIP 內檔案覆蓋到現有 repository 根目錄，包含 .github/workflows/update.yml。不要刪除 site/data.json 或 manual.json（升級包刻意不含這兩個檔案）。Commit to main → Push origin → Actions → Update market terminal → Run workflow。原網址與排程不變。FRED_API_KEY 已設定即可，不要把金鑰寫入檔案。

V2 新增 FRED 官方 API / CSV 備援、FRED 匯率日線備援、IMF 全年 GDP、TWSE BFI82、NY Fed 公債購買成交擷取嘗試、分市場因子、診斷及指針圖。利率因子是2年殖利率與隔夜利率差，不是 FedWatch 機率；QE 因子是持有量變化，不是購債政策分類。NY Fed 成交記錄不代表完整月度購債計畫。IMF 日期是擷取日，不是預測發布日。美股實際基金流、企業估值、FinMind、台灣央行、CFTC、ICI 尚未自動串接。手動欄位仍可用。缺失資料不計分，快取標 stale。模型未回測。外部 API 未做線上整合測試，TWSE/NY Fed 格式可能需調整。覆蓋率不能保證。若全部新增代理及 GDP 成功，台股可達75%（外資成功則90%），美股80%。
