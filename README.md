# 程式訓練基地（TQC 實戰工坊 ・ ITS 觀念挑戰題）

學生在瀏覽器裡寫 Python、執行並比對測資；老師指派題目、追蹤進度、查看學生的程式碼。

- 前端：Vite + React + TypeScript，部署在 GitHub Pages
- 資料庫／登入：Supabase（免費方案即可）
- 執行程式：Pyodide（瀏覽器內的真正 Python），在背景 Worker 執行，無窮迴圈 5 秒自動中止

## 目前進度：Phase 4（全部完成）

| 功能 | 狀態 |
|---|---|
| 資料表、權限（RLS）、題庫匯入函式 | ✅ |
| 帳號登入、角色（學生／老師／管理員） | ✅ |
| 題目頁：編輯器、自訂輸入執行、範例測資比對、逐行 diff | ✅ |
| 分開式／互動式輸入、虛擬檔案（第 9 類用） | ✅ |
| 管理員匯入題庫（預覽後匯入） | ✅ |
| 題庫：第 1～9 類共 90 題（323 筆測資，含隱藏測資；第 9 類使用虛擬檔案） | ✅ |
| 管理員建老師；老師建學生（單筆／批次）、重設密碼、刪除、群組 | ✅ |
| 指派：選單元（可挑題）＋選學生（群組一鍵全選），可設截止時間；查看每位學生完成進度 | ✅ |
| 學生「我的任務」（依單元分類）、草稿自動存到資料庫、提交（伺服器比對隱藏測資）即完成 | ✅ |
| 寫死輸出提醒（沒讀輸入、直接印範例輸出） | ✅ |
| 老師審閱、重新驗證、評語 | ✅ |
| 統計頁：依群組／單元篩選、整體完成率、最多人卡住的題目、各題完成率／平均提交次數／一次就過比例、學生進度 | ✅ |
| 匯出 Excel：進度總表（學生 × 題目，顏色標示狀態）、批改紀錄（含評語）、題目統計、學生統計 | ✅ |
| 帳號密碼：建立時自動產生密碼、批次「自動編帳號」、多選重設；匯出 Excel／列印帳號卡／複製訊息傳給學生 | ✅ |
| 問題回報：老師／學生右下角「回報問題」→ 管理員在「問題回報」回覆、標記處理中／已解決 | ✅ |
| 管理員線上修改題目：題目文字、參考解答、測資（可用參考解答檢查／產生預期輸出） | ✅ |
| 按鈕特效：滑過搖一搖、按下彈一下、點擊迸出蠟筆小星星 | ✅ |
| ITS 觀念挑戰題：105 題原創選擇題（6 單元、15 小節），整節一次送出、立即看解答與解析 | ✅ |
| ITS 模擬試題：4 回、每回 25 題單元混合（含 48 題考卷專用新題），40 分鐘倒數、時間到自動交卷 | ✅ |
| MTA 模擬題：老師提供的講義 73 題（拆成 136 個作答項目），組成「MTA 模擬題 1」「MTA 模擬題 2」與 6 個單元卷；原解答錯誤已修正 | ✅ |
| 不准重複指派：指派頁先選對象，已經指派給這些學生的內容不會列出；學生原本的進度不變 | ✅ |
| TQC 考試專區：老師組卷、設定總分（平均分到每題）、派給班級或學生；考試沒有提示；每題得分 = 配分 × 通過檢查點 ÷ 檢查點總數（每題只能提交一次、交了不能改）；老師看成績表與程式碼 | ✅ |
| 一鍵切換日文：右上角「🌐 日本語／中文」，介面、TQC 題目與提示、ITS 題目與解析、Excel 匯出、帳號訊息都會變日文（題目日文版在 web/public/bank/ja_content.json，用 bank/build_ja.py 產生） | ✅ |
| 老師指派 ITS 小節（可整個單元）或模擬試題給群組／學生，查看完成人數與每人最佳成績 | ✅ |
| 側邊列表（預設收起，左上角 ☰ 打開），依相關性分組；統計可選班級／學生並點進最新繳交的程式碼 | ✅ |
| 學生首頁列出所有未完成的指派（TQC＋ITS） | ✅ |
| TQC 解題提示：提示一（需要哪些程式）→ 提示二（挖空的程式骨架），依參考解答自動產生，老師看得到學生用過幾個提示 | ✅ |
| 班級：一次建立整班帳號（班級代號＋座號），全班統一密碼，一鍵輸出網址與帳密（複製訊息／Excel／帳號卡） | ✅ |
| TQC 不再有批改：老師只看進度與程式碼 | ✅ |
| 學生只看得到老師指派的 ITS 小節與模擬試題（資料庫也會擋） | ✅ |
| 帳號密碼清單：每位學生（含不在班級的）都能複製訊息、全選、編輯帳號／姓名／密碼、刪除、匯出 Excel／帳號卡 | ✅ |
| 管理員一鍵清除所有學生（或老師＋學生）帳號，作答、進度、回報、班級等紀錄一起刪除 | ✅ |
| 示範資料：`supabase/demo/demo_seed.sql`，測試步驟見 `supabase/demo/測試步驟.md` | ✅ |
| ITS 錯題本與錯題再考（單一小節或全部錯題）；答對後自動移出錯題本 | ✅ |
| ITS 成績（老師）：學生 × 小節最佳成績、作答紀錄與詳解、學生錯題本、全班最常錯題目、匯出 Excel | ✅ |
| ITS 題庫管理（管理員）：線上修改題目／選項／答案／解析、上下架、匯入 JSON；回報可附 ITS 題號 | ✅ |

---

## 第一次設定（約 15 分鐘）

### 1. 建立 Supabase 專案
1. 到 [supabase.com](https://supabase.com) 建立新專案（Free plan）。
2. **Authentication → Sign In / Providers → Email**：
   - 關閉 **Confirm email**（帳號不需要收信驗證）
   - 關閉 **Allow new users to sign up**（只能由管理員／老師建立帳號）
3. **SQL Editor**：依序把下列檔案整段貼上執行（每個檔案一次）：
   - `supabase/migrations/001_schema.sql`（資料表與權限）
   - 建立管理員：照 `002_bootstrap_admin.sql` 檔案開頭的兩個步驟做
   - `supabase/migrations/003_grants.sql`（讓網站能存取資料表）
   - `supabase/migrations/004_phase2.sql`（帳號管理、提交、任務、進度）
   - `supabase/migrations/005_simplify.sql`（提交通過即完成，由老師批改）
   - `supabase/migrations/006_review.sql`（老師批改）
   - `supabase/migrations/007_stats.sql`（統計）
   - `supabase/migrations/008_reports.sql`（問題回報）
   - `supabase/migrations/009_its.sql`（ITS 觀念選擇題）
   - `supabase/migrations/010_its_assign_exam.sql`（ITS 指派、模擬試題）
   - `supabase/migrations/011_hints_classes.sql`（解題提示、班級統一密碼）
   - `supabase/migrations/012_its_visibility_cleanup.sql`（學生只看得到被指派的 ITS、一鍵清除帳號）
   - `supabase/migrations/013_student_accounts.sql`（帳號密碼清單：可編輯帳號／姓名／密碼）
   - `supabase/migrations/014_no_duplicate_assign.sql`（不准重複指派：同一單元／題目／ITS 小節／模擬試題不能重複指派給同一班或同一位學生）
   - `supabase/migrations/015_tqc_exams.sql`（TQC 考試專區：考試、題目配分、派發對象；考試沒有提示、依檢查點計分）

### 2. 本機試跑（可略過）
```bash
cd web
cp .env.example .env.local   # 填入 Project Settings → API 的 URL 與 anon public key
npm install
npm run dev
```

### 3. 部署到 GitHub Pages
1. 在 GitHub 建立 repo，把整個資料夾推上去（`main` 分支）。
2. repo 的 **Settings → Secrets and variables → Actions → New repository secret**，新增兩個：
   - `VITE_SUPABASE_URL`
   - `VITE_SUPABASE_ANON_KEY`
3. **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。
4. 到 **Actions** 分頁確認 “Deploy to GitHub Pages” 跑完，網址會顯示在那裡。

> anon key 本來就是公開在前端的金鑰，資料安全靠資料庫的 RLS 權限保護；**service_role key 絕對不要放進前端或 GitHub**。

### 4. 匯入題庫
用 `admin` 登入 → 上方「匯入題庫」→ 依序載入「第 1～3 類」「第 4～6 類」「第 7～9 類」→ 各自確認匯入。

---

## 角色與功能

| 角色 | 可以做的事 |
|---|---|
| 管理員 | 匯入題庫、線上修改題目與測資、處理問題回報、建立老師帳號、選老師看班級摘要 |
| 老師 | 建立學生（可批次）、群組管理、指派題目、看完成進度、批改（看程式碼、重新驗證、通過／需修改＋評語）、統計與匯出 Excel |
| 學生 | 看自己的任務、寫程式、執行範例、提交、回報問題 |

**完成狀態**：未開始 → 進行中（有存草稿或提交未過）→ 已完成（提交後全部測資含隱藏都一致）。程式邏輯是否嚴謹由老師批改：老師標「需修改」時，該題回到進行中，學生看得到評語；學生修改後重新提交通過，會再進入待批改。已完成的題目之後再提交失敗不會被改回未完成，老師看得到每次提交。

**帳號**：學生用「帳號＋密碼」登入，不需要 email（系統內部轉成 `帳號@tqc.local`）。

**發帳密給學生**：建立或重設密碼時系統會自動產生 6 碼密碼（不含容易看錯的 0/o、1/l/i），結果列在「本次產生的帳號密碼」：可以下載 Excel、列印帳號卡（A4 剪開發）、或複製訊息貼到 LINE。密碼只顯示這一次，系統不保存明碼；忘記了就再按「重設密碼」產生新的。

## 資料夾結構

```
supabase/migrations/   資料表與權限（依序在 SQL Editor 執行）
web/                   前端網站
  src/runner/          Pyodide 執行器（runner.py、Worker、比對邏輯）
  src/pages/           登入、題庫、題目頁、匯入頁
  public/bank/         內建題庫 JSON
  scripts/             測試：test-runner.mjs（執行器）、e2e_mock.py（Phase 1 瀏覽器測試）、
                       e2e_phase2.py + pg_mock_backend.py（Phase 2 完整流程，接本機 Postgres）
bank/                  題庫原始資料與驗證工具
  units_1_3.py         第 1～3 類：題目、轉錄的測資、修正後的參考解答
  units_4_6.py         第 4～6 類
  units_7_9.py         第 7～9 類（files/ 放第 9 類用到的檔案內容）
  verify_bank.py       用參考解答重跑，確認與截圖輸出一致後產生 JSON
  tqc_runner.py        與 web/src/runner/runner.py 相同的執行核心
  test_phase2_sql.py   Phase 2 資料庫函式與權限測試
```

## 比對規則

| 模式 | 說明 | 使用時機 |
|---|---|---|
| `normalized`（預設） | 忽略每行行尾空白、結尾多餘空行；其餘逐字比對 | 絕大多數題目 |
| `strict` | 完全逐字比對 | 需要嚴格檢查空白時 |
| `tokens` | 忽略所有空白與 Tab 的數量，只比內容與順序 | 參考輸出含 Tab、學生難以從畫面看出的題目（如 PY309） |

**輸入模式**：`separate`（一般題，input() 的提示字照印、輸入值不回顯）與 `interactive`（模擬終端機畫面，提示字＋輸入值都算輸出，例如第 7 類的字典題）。

## ITS 觀念題

- 題目是依 ITS Python 官方考試目標自行撰寫的**原創題**（`bank/its_bank.py`），沒有複製任何網站的題目。
- 「執行結果」類的題目都會真的執行程式碼，確認正解選項和實際輸出一致：
  ```bash
  cd bank
  python3 its_bank.py ../web/public/bank/its.json
  python3 mta_bank.py ../web/public/bank/its_mta.json   # MTA 模擬題（老師講義）
  ```
- 答案與解析另外存在 `its_answers`，學生在送出前讀不到；批改在資料庫函式 `its_submit` 中進行，學生無法自己寫入成績。
- 要放其他題目（例如有授權的題庫），可在「匯入題庫」上傳同格式的 JSON，或在「ITS 題庫」逐題新增。

## 維護題庫

題目以平台資料庫為準。新增或修改一批題目：
```bash
cd bank
python3 verify_bank.py units_1_3 ../web/public/bank/units_1_3.json
python3 verify_bank.py units_4_6 ../web/public/bank/units_4_6.json
python3 verify_bank.py units_7_9 ../web/public/bank/units_7_9.json
python3 make_hints.py ../web/public/bank/units_*.json   # 依參考解答產生提示一、提示二
```
驗證全部通過才會產生 JSON，再到「匯入題庫」上傳即可。
