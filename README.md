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

## V2.1 升級（覆蓋包）
先在 GitHub Desktop Fetch origin / Pull origin，再解壓並複製本包內容到原 repository 根目錄，保留 site/data.json、manual.json、.git。Commit to main、Push origin，至 Actions 手動 Run workflow。原 FRED_API_KEY 不變。排程 UTC 01/07/13/19。

新增 enrich.py、官方 SEP 表格嘗試擷取、官方發布索引、新聞 RSS 索引、個股估值、同日淨流動性代理。台灣 GDP/M1B/M2 官方數值解析、新聞淨流量數字自動解析、精確 FedWatch、月度購債計畫及 GDP 修正自動計算尚未完成。可自行建立 releases.json 補入經核實的數字（不含金鑰），格式為物件，鍵名例如「全球基金流向」「美國基金流向」「台灣GDP官方」「台灣貨幣」「購債政策」「GDP預測修正」，每項包含 value、source、asof、basis。基金 value 為分類到數字的映射，單位億美元；GDP value 為年份到百分比的映射。手動資料標 manual，不自動當成新資料。不要使用未核實的新聞數字。GDP 評分仍使用 IMF 同口徑，調整為水準及放緩綜合，未回測。舊分數歷史保留但模型版本不同，不宜直接比較。

## V3.0 AI 搜尋增量升級
沿用 FRED_API_KEY、GEMINI_API_KEY；OpenAI 選用 OPENAI_API_KEY。Settings → Secrets and variables → Actions → Variables 可設定 AI_PROVIDER=gemini 或 openai、GEMINI_MODEL（預設 gemini-2.5-flash）、OPENAI_MODEL（預設 gpt-6.2，亦可填帳戶實際可用的 GPT-6.3 API ID）、AI_DAILY_LIMIT=8、AI_BACKUP=true。模型名稱及搜尋權限需實測。每次最多兩個研究主題，失敗才切換；每日最多八次本地計數，並非硬性供應商費用上限，工作流程未成功提交時可能漏計。搜尋工具可能一次產生多個付費查詢。不要啟用付費帳單除非接受費用。

AI 結果以獨立研究卡顯示，要求引用及日期，檢查 API 搜尋引用存在，不代表逐筆數字核實。未將 AI 文字直接轉入正式資金流量圖或評分。Google 搜尋建議以查詢連結呈現；正式公開使用前請確認 Google Grounding 顯示、保存與授權條款。原有官方資料擷取與圖表保留，尚未修復全部官方端點。先 Fetch/Pull origin，解壓覆蓋，Commit、Push，再 Run workflow。不要刪除 data.json、manual.json、releases.json 或 .git。API 金鑰不寫入檔案。尚未進行實際外部 API 測試。

## V3.1
覆蓋原 repo（保留 site/data.json、manual.json、releases.json），Commit / Push / Run workflow。新增 metrics.py。AI JSON 行需精確匹配搜尋引用、日期、單位；不等於獨立核實，AI 流量不納入評分。美股歷史來源 Multpl，台股 TWSE C04001 月報逐次回補最多12月/次，解析失敗保留缺值。歷史至少90%月數才計算平均與分位；估值因子沿用原10%權重。台股為上市市場口徑，不保證與加權指數完全相同。預估本益比/PB/台債殖利率為AI引用資料，可能缺值。利差非完整風險溢價。未實測外部API，請查看診斷。公開展示前確認各來源授權。

## V3.2 更新（覆蓋 V3.1）
- 保留原排程、金鑰及 data.json；新增 adapters.py 與 xlrd。
- Gemini 先列出帳戶可用 Flash 模型，實際搜尋成功才算可用；優先既有設定與上次成功模型，最多試三個，受每日呼叫上限限制。HTTP 錯誤內容會顯示於診斷；不保證免費搜尋。
- TWSE 外資嘗試兩個端點及最近交易日；NY Fed 嘗試兩個端點。台股歷史月報仍需逐月驗證；美股新增 Shiller 月均價格／過去盈餘備援，口徑與其他來源可能不同。
- 固定導覽及九大區塊；資產價格圖不是資金流。AI 引用匹配非獨立驗證。
- 本地環境 DNS 無法連線外部 API，未完成實際資料端點測試；不得視為 Missing 已消除。GitHub Actions 手動執行後檢查診斷。不要刪除原始資料或金鑰。

## V3.3 增量升級
覆蓋 ZIP 全部檔案，保留 site/data.json、manual.json、releases.json。新增 site/seed.json 與 seed.py。首次 Run workflow 後才會合併初始資料。主計總處 GDP 優先於 IMF，FED SEP 使用 Q4/Q4。初始資料有來源與日期，基金流量為億美元、不可跨重疊分類加總。預估本益比歷史平均與實際本益比分開。未取得完整歷史估值、M2、購債成交、升降息機率初始資料，不填造數字；原有 API 仍保留。部署拆成兩個 job 並明確指定 artifact 名稱，未經 GitHub 實際部署測試。初始基金流量歷史為固定公開報導快照，AI 更新仍在原有流量面板，不自動混入 Lipper 歷史。公開展示前確認資料授權。

## V3.4
債券殖利率、利差與 ETF 調整價格分開；新增同日殖利率曲線、債券基金流量、橫向流量條及固定 0–100 評分歷史圖。舊評分版本未知；新紀錄標示 V3.3 評分模型（公式未變）。FRED 新增序列尚待 GitHub 實測。

## V3.5.0 多週期趨勢

本版沿用 V3.4.2 GDP 評分與每日四次排程，技術分數獨立。請將解壓後 global-market-terminal 資料夾內的檔案放在儲存庫根目錄，保留 .github/workflows/update.yml。若線上 site/data.json 更新時間較晚，保留線上檔案，提交程式後手動執行 Update market terminal 產生新欄位，避免覆蓋近期歷史。

在專案根目錄執行 python -m http.server 3123 --directory site，開啟 http://localhost:3123/。測試執行 python -m unittest test_gdp test_trend。僅網頁內容可使用獨立離線快照查看，快照不會自動更新。

更新時以 Yahoo Finance ^TWII、^GSPC 兩年日線取得最近最多 480 筆當地收盤，原股市卡仍使用近三個月行情。未滿 260 筆、日期間斷超過 16 天或來源失敗時保留上次結果並標記舊資料，無前值則不計分。超過 5 個日曆日未更新亦標記舊資料，長假可能觸發。以固定收盤緩衝時間處理提早收盤日，可能延遲顯示。252 日高點為最近 252 個交易日最高收盤，非歷史盤中最高。

短中長期分別採 5/20、20/60/120、60/120/200 日簡單均線，斜率使用相對 5、20、60 日前的變化率。MACD 採 12、26 日 EMA 差與 9 日訊號線之差。RSI 採 Wilder 14 日。門檻與等權計算詳見頁面。分數只描述方向，相關指標可能重複反映價格變化，尚未經報酬回測。技術分數與回撤風險不影響總經權重、評分歷史與情境模擬。
