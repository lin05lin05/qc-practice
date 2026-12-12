"""Phase 2 端對端測試：真的前端 + 本機 Postgres（RLS 與 RPC 都是真的）。
流程：管理員匯入題庫、建老師 → 老師建群組與學生、指派 → 學生做題、提交、標記完成 → 老師看進度
用法：python3 e2e_phase2.py "<dsn>" <bank.json> [截圖資料夾]
"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

from pg_mock_backend import MockBackend

DSN, BANK, SHOTS = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "/tmp")
SITE = "http://localhost:4173/"
backend = MockBackend(DSN)
bank = json.load(open(BANK, encoding="utf-8"))
sol = {q["code"]: q["solution"]["code"] for q in bank["questions"]}

# 第一個管理員（模擬 002_bootstrap）
c = backend.conn
c.execute("reset role")
c.execute("""insert into auth.users (instance_id, id, aud, role, email, encrypted_password, email_confirmed_at)
             values ('00000000-0000-0000-0000-000000000000', '00000000-0000-0000-0000-0000000000aa', 'authenticated',
                     'authenticated', 'admin@tqc.local', extensions.crypt('adminpw', extensions.gen_salt('bf')), now())""")
c.execute("insert into profiles (id, username, display_name, role) values ('00000000-0000-0000-0000-0000000000aa', 'admin', '管理員', 'admin')")

results = []
def check(name, ok):
    results.append(bool(ok))
    print(("✓ " if ok else "✗ ") + name)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    prompt_answer = {"v": None}
    def on_dialog(d):
        if d.type == "prompt":
            d.accept(prompt_answer["v"] if prompt_answer["v"] is not None else d.default_value)
        else:
            d.accept()
    page.on("dialog", on_dialog)
    page.route("http://mock.supabase.test/**", backend.handle)

    def login(user, pw):
        page.goto(SITE + "#/login")
        page.evaluate("localStorage.clear()")
        page.reload()
        page.fill("input[autocomplete=username]", user)
        page.fill("input[type=password]", pw)
        page.click("button.btn.primary")
        page.wait_for_selector("text=登出", timeout=15000)

    def logout():
        page.click("button:text-is('登出')")
        try:
            page.wait_for_selector("form.login-card", timeout=10000)
        except Exception:
            print("DEBUG logout:", page.url, errors[-3:], page.inner_text("body")[:300]); raise

    def set_code(src):
        page.click(".cm-content")
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        page.keyboard.insert_text(src)

    # ── 管理員 ──
    login("admin", "adminpw")
    page.goto(SITE + "#/admin/import")
    page.click("text=載入 第 1～3 類（30 題）")
    page.wait_for_selector("text=匯入前預覽")
    page.click("text=確認匯入")
    page.wait_for_selector("text=匯入完成")
    check("管理員匯入題庫", True)

    page.goto(SITE + "#/users")
    page.wait_for_selector("text=老師帳號")
    page.click("text=＋ 新增老師")
    page.fill("input[placeholder^='帳號']", "teacher01")
    page.fill("input[placeholder='姓名']", "王老師")
    page.fill("input[placeholder^='密碼']", "teach123")
    page.click("button:text-is('建立')")
    page.wait_for_selector("text=已建立老師帳號 teacher01")
    check("管理員建立老師帳號（帳密清單也列出）", page.locator(".cred-panel td:has-text('王老師')").count() == 1 and page.locator("td:has-text('王老師')").count() == 2)
    logout()

    # ── 老師 ──
    login("teacher01", "teach123")
    check("老師的側邊選單依相關性分組：TQC 實戰題／ITS 觀念題／學習紀錄／班級",
          [t.strip() for t in page.locator("nav.side .side-title").all_inner_texts()] == ["TQC 實戰題", "ITS 觀念題", "學習紀錄", "班級"]
          and page.locator("nav.side >> text=匯入題庫").count() == 0)
    check("老師選單沒有單獨的「批改」，改在學習紀錄裡", page.locator("nav.side a:text-is('批改')").count() == 0 and page.locator("nav.side >> text=TQC 批改").count() == 1)
    page.goto(SITE + "#/users")
    page.fill("input[placeholder^='新群組名稱']", "三年一班")
    page.click("text=建立群組")
    page.wait_for_selector("text=已建立群組「三年一班」")
    check("老師建立群組", True)

    page.click("text=＋ 新增學生")
    page.fill("input[placeholder^='帳號']", "s001")
    page.fill("input[placeholder='姓名']", "陳小明")
    page.fill("input[placeholder^='密碼']", "stud01")
    page.select_option("form.inline-form select", label="三年一班")
    page.click("button:text-is('建立')")
    page.wait_for_selector("text=已建立學生帳號 s001")
    check("老師單筆建立學生並加入群組", True)

    page.click("text=＋ 批次新增學生")
    page.fill(".bulk textarea", "s002,林小華,stud02\ns003，黃小美，stud03\nbad-line\ns001,重複,stud01")
    page.select_option(".bulk select", label="加入：三年一班")
    page.click("text=開始建立")
    page.wait_for_function("document.querySelectorAll('.bulk-log li').length === 4", timeout=20000)
    log = page.inner_text(".bulk-log")
    check("批次建立：成功 2 筆、格式錯誤與重複帳號各回報 1 筆",
          log.count("✓") == 2 and "格式不對" in log and "已經有人使用" in log)
    page.wait_for_function("document.body.innerText.includes('學生帳號（3）')", timeout=10000)
    check("學生清單顯示 3 位", True)
    page.click("text=▸ 三年一班")
    check("群組成員 3 人", page.locator(".chip").count() == 3)
    page.screenshot(path=f"{SHOTS}/p2_01_users.png", full_page=True)

    page.goto(SITE + "#/assign")
    page.wait_for_selector("text=新增指派")
    page.select_option(".assign-form select", label="PY1 第1類：基本程式設計")
    page.check("label.check:has-text('三年一班') input")
    page.fill("input[placeholder^='指派名稱']", "第一週作業")
    page.click("text=確認指派")
    page.wait_for_selector("text=指派完成")
    page.click("label.radio:has-text('指定題目') input")
    page.select_option(".assign-form select", label="PY2 第2類：選擇結構")
    page.check("label.check:has-text('PY201') input")
    page.click("text=或個別選擇學生")
    page.check("label.check:has-text('黃小美') input")
    page.click("text=確認指派")
    page.wait_for_function("document.body.innerText.includes('指派紀錄') && document.body.innerText.includes('（2 筆')", timeout=10000)
    check("老師建立兩個指派（單元給群組、單題給個人）", True)
    logout()

    # ── 學生 s001 ──
    login("s001", "stud01")
    page.wait_for_selector("h2:has-text('TQC 實戰工坊')")
    check("學生登入後首頁是「TQC 實戰工坊」，依單元分類", page.locator(".unit-card >> text=第1類：基本程式設計").count() == 1)
    check("任務顯示已完成 0 / 10 題", "已完成 0 / 10 題" in page.inner_text(".tasks-head"))
    check("學生看不到指派給別人的 PY201", page.locator("text=PY201").count() == 0)
    check("學生選單沒有指派題目、帳號管理", page.locator("nav.side >> text=指派題目").count() == 0 and page.locator("nav.side >> text=帳號管理").count() == 0)
    page.screenshot(path=f"{SHOTS}/p2_02_tasks.png", full_page=True)

    page.click("text=整數格式化輸出")
    page.wait_for_selector("text=Python 已就緒", timeout=60000)
    check("學生看不到參考解答", page.locator("text=參考解答").count() == 0)

    # 寫死輸出 → 範例過、隱藏不過
    set_code("print('|   85     4|')\nprint('|  299   478|')\nprint('|85    4    |')\nprint('|299   478  |')\n")
    page.click("text=⬆ 提交")
    page.wait_for_selector(".submit-box", timeout=30000)
    box = page.inner_text(".submit-box")
    check("寫死輸出被隱藏測資擋下", "未通過" in box and "隱藏測資通過 0 / 2" in box)
    check("寫死輸出提醒出現", "沒有讀取輸入" in box or "直接寫了範例輸出" in box)
    page.screenshot(path=f"{SHOTS}/p2_03_hardcode.png")

    # 正確程式 → 通過 → 勾選確認 → 標記完成
    set_code(sol["PY101"])
    page.click("text=⬆ 提交")
    try:
        page.wait_for_selector(".submit-box.ok", timeout=30000)
        check("提交通過跳出糰糰動畫（沒有讚）", page.locator(".thumbs-pop .mascot").count() == 1 and "👍" not in page.inner_text(".thumbs-pop"))
        page.screenshot(path=f"{SHOTS}/p4_03_thumb.png")
    except Exception:
        print("DEBUG:", page.inner_text(".tests")[:800]); print(backend.calls[-5:]); raise
    check("正確程式提交通過（含隱藏測資）", "已完成：全部測資通過" in page.inner_text(".submit-box"))
    check("提交通過直接變成「已完成」", page.locator(".q-meta >> text=已完成").count() == 1)
    check("學生畫面沒有確認勾選區塊", page.locator(".confirm-line").count() == 0 and page.locator("text=標記完成").count() == 0)
    page.screenshot(path=f"{SHOTS}/p2_04_completed.png")

    # 第二題只存草稿
    page.goto(SITE + "#/q/PY102")
    page.wait_for_selector(".cm-content")
    time.sleep(0.5)
    set_code("a = float(input())\n")
    time.sleep(4)  # 等草稿同步到資料庫
    page.goto(SITE + "#/")
    page.wait_for_selector("h2:has-text('TQC 實戰工坊')")
    page.wait_for_function("document.body.innerText.includes('已完成 1 / 10 題')", timeout=10000)
    tasks_text = page.inner_text("body")
    check("任務頁：1 / 10 題已完成，PY102 顯示進行中", "進行中" in tasks_text)

    # 換一個瀏覽器環境（清掉 localStorage）草稿還在 → 來自資料庫
    page.evaluate("localStorage.clear()")
    login("s001", "stud01")
    page.goto(SITE + "#/q/PY102")
    page.wait_for_selector(".cm-content")
    time.sleep(1)
    check("清掉瀏覽器資料後草稿仍從資料庫載回", "float(input())" in page.inner_text(".cm-content"))
    logout()

    # ── 學生 s003：只有 PY201 + 第一週作業 ──
    login("s003", "stud03")
    page.wait_for_selector("h2:has-text('TQC 實戰工坊')")
    check("s003 看到兩個單元（第 1 類 10 題 + 第 2 類 PY201）", "已完成 0 / 11 題" in page.inner_text(".tasks-head") and page.locator(".unit-card").count() == 2)
    page.screenshot(path=f"{SHOTS}/p2_02_tasks.png", full_page=True)
    logout()

    # ── 老師看進度 ──
    login("teacher01", "teach123")
    page.goto(SITE + "#/assign")
    page.wait_for_selector("text=學生進度")
    page.select_option("section.card:has-text('學生進度') select >> nth=0", label="陳小明（s001）")
    page.wait_for_selector(".student-unit", timeout=10000)
    prog = page.inner_text("section.card:has-text('學生進度')")
    check("老師選學生後依單元看到進度 1 / 10", "1 / 10" in prog)
    check("PY101 顯示已完成、PY102 顯示進行中", page.locator("tr:has-text('PY101') >> text=已完成").count() == 1 and page.locator("tr:has-text('PY102') >> text=進行中").count() == 1)
    page.select_option("section.card:has-text('學生進度') select >> nth=0", label="黃小美（s003）")
    page.wait_for_function("document.querySelectorAll('.student-unit').length === 2", timeout=10000)
    check("黃小美看到兩個單元（第 1 類、第 2 類）", True)
    page.select_option("section.card:has-text('學生進度') select >> nth=1", label="PY2 第2類：選擇結構")
    page.wait_for_function("document.querySelectorAll('.student-unit').length === 1", timeout=10000)
    check("選單元後只顯示該單元（PY201 一題）", page.locator(".student-unit tr").count() == 1)
    page.select_option("section.card:has-text('學生進度') select >> nth=0", label="陳小明（s001）")
    page.select_option("section.card:has-text('學生進度') select >> nth=1", label="全部單元")
    page.screenshot(path=f"{SHOTS}/p2_05_progress.png", full_page=True)

    # ── Phase 3：批改 ──
    check("學習紀錄裡有「TQC 批改」", page.locator("nav.side >> text=TQC 批改").count() == 1)
    page.click("tr:has-text('PY101')")
    page.wait_for_selector("text=學生程式碼", timeout=10000)
    check("從學生進度點題目進入批改頁，看得到 2 次提交紀錄", page.locator(".sub-btn").count() == 2)
    check("最新一次提交 3/3、看得到學生程式碼", "3/3" in page.inner_text(".sub-btn.on") and "a = input()" in page.inner_text(".code-view"))
    check("批改頁有參考解答並標示僅供參考", page.locator("text=此解答僅為其中一種解題方式").count() == 1)
    page.click(".sub-btn >> nth=1")
    check("切到第 1 次提交（寫死輸出）顯示系統提醒", page.locator("text=系統提醒").count() >= 1 and "0/3" in page.inner_text(".sub-btn.on") or "1/3" in page.inner_text(".sub-btn.on"))
    page.click("tr.clickable:has-text('隱藏 1')")
    check("點開隱藏測資看到逐行比對", page.locator(".diff").count() == 1)
    page.click(".sub-btn >> nth=0")
    page.click("text=↻ 在我的瀏覽器重新驗證")
    page.wait_for_selector("text=重新驗證：3 / 3 通過", timeout=60000)
    check("老師在自己瀏覽器重新驗證 3/3 通過", True)
    page.click("label.radio:has-text('需修改') input")
    page.fill(".review-form textarea", "請把四個 print 改用迴圈寫寫看")
    page.click("text=儲存批改")
    page.wait_for_selector("text=已批改：需修改", timeout=10000)
    check("老師批改「需修改」並寫評語", True)
    page.screenshot(path=f"{SHOTS}/p3_01_review.png", full_page=True)
    logout()

    login("s001", "stud01")
    page.wait_for_selector("h2:has-text('TQC 實戰工坊')")
    check("學生任務頁出現「老師退回 1 題」提醒與「需修改」標籤", "老師退回了 1 題" in page.inner_text("body") and page.locator("text=需修改").count() >= 1)
    check("被退回後完成數變回 0", "已完成 0 / 10 題" in page.inner_text(".tasks-head"))
    page.click("text=整數格式化輸出")
    page.wait_for_selector("text=Python 已就緒", timeout=60000)
    check("學生題目頁看到老師評語", "請把四個 print 改用迴圈寫寫看" in page.inner_text(".comment-box"))
    page.screenshot(path=f"{SHOTS}/p3_02_student_comment.png")
    page.click("text=⬆ 提交")
    page.wait_for_selector(".submit-box.ok", timeout=30000)
    check("學生重新提交通過後評語區塊消失、回到已完成", page.locator(".comment-box").count() == 0 and page.locator(".q-meta >> text=已完成").count() == 1)
    logout()

    login("teacher01", "teach123")
    page.click("nav.side >> text=TQC 批改")
    page.wait_for_selector("text=待批改（1）", timeout=10000)
    check("批改清單出現 1 筆待批改", page.locator("tr.clickable").count() == 1)
    page.screenshot(path=f"{SHOTS}/p3_03_review_list.png")
    page.click("tr.clickable")
    page.wait_for_selector("text=學生程式碼")
    check("第 3 次提交出現在紀錄裡", page.locator(".sub-btn").count() == 3)
    page.click("label.radio:has-text('通過') input")
    page.fill(".review-form textarea", "很好")
    page.click("text=儲存批改")
    page.wait_for_selector("text=已批改：通過")
    page.goto(SITE + "#/review")
    page.wait_for_selector("text=已通過（1）")
    check("批改後移到「已通過」", "待批改（0）" in page.inner_text("main"))
    logout()

    login("s001", "stud01")
    page.wait_for_selector("h2:has-text('TQC 實戰工坊')")
    check("學生看到「✓ 老師已確認」", page.locator("text=✓ 老師已確認").count() == 1)
    logout()
    login("teacher01", "teach123")

    # 重設密碼 / 刪除（prompt 用預設值會是空字串 → 先改用 handler）
    # ── Phase 4：統計與匯出 ──
    page.goto(SITE + "#/stats")
    page.wait_for_selector("text=各題統計", timeout=15000)
    cards = page.inner_text(".stat-cards")
    check("統計總覽：3 位學生、11 題有指派", "3\n位學生" in cards and "11\n題有指派" in cards)
    check("最多人卡住的題目包含 PY102", "PY102" in page.inner_text("section.card:has-text('最多人卡住')"))
    check("誰卡在哪一題：列出陳小明卡在 PY102", page.locator("section.card:has-text('誰卡在哪一題') tr:has-text('陳小明'):has-text('PY102')").count() == 1)
    page.select_option(".inline-form select >> nth=1", label="陳小明（s001）")
    page.wait_for_selector("text=陳小明 的各題狀況", timeout=10000)
    check("選學生後顯示該學生各題狀況（10 題）", page.locator("section.card:has-text('的各題狀況') tbody tr").count() == 10)
    page.screenshot(path=f"{SHOTS}/p4_02_student.png", full_page=True)
    page.locator("section.card:has-text('的各題狀況') tr:has-text('PY101')").click()
    page.wait_for_selector(".sub-btn", timeout=10000)
    check("從統計點學生的題目，看到他最新繳交的程式碼", page.locator("pre.code-view").count() >= 1 and page.locator(".sub-btn.on").count() == 1)
    page.go_back()
    page.wait_for_selector("text=各題統計", timeout=15000)
    page.select_option(".inline-form select >> nth=1", label="全部學生")
    page.locator("section.card:has-text('學生進度') tr:has-text('林小華')").click() if page.locator("section.card:has-text('學生進度') tr:has-text('林小華')").count() else None
    page.select_option(".inline-form select >> nth=0", label="全部群組")
    page.select_option(".inline-form select >> nth=1", label="全部學生")
    check("統計可依群組或學生篩選", page.locator(".inline-form select >> nth=0").locator("option").count() >= 2)
    page.select_option(".inline-form select >> nth=2", label="PY2 第2類：選擇結構")
    page.wait_for_function("document.querySelectorAll('.stats-table tbody tr').length === 1", timeout=10000)
    check("篩選單元後只剩 PY201", page.locator(".stats-table tbody tr").count() == 1)
    page.select_option(".inline-form select >> nth=2", label="全部單元")
    page.screenshot(path=f"{SHOTS}/p4_01_stats.png", full_page=True)
    with page.expect_download(timeout=30000) as dl:
        page.click("text=⬇ 匯出 Excel")
    path = f"{SHOTS}/export.xlsx"
    dl.value.save_as(path)
    import openpyxl
    wb = openpyxl.load_workbook(path)
    check(f"Excel 有 4 個工作表 {wb.sheetnames}", wb.sheetnames == ["進度總表", "批改紀錄", "題目統計", "學生統計"])
    ws = wb["進度總表"]
    hdr = [c.value for c in ws[1]]
    rows = {r[1]: r for r in ws.iter_rows(min_row=2, values_only=True) if r[0]}
    py101 = hdr.index("PY101")
    check("進度總表：陳小明 PY101 為「老師已確認」", rows["陳小明"][py101] == "老師已確認")
    check("進度總表：林小華 PY201 沒指派留空", rows["林小華"][hdr.index("PY201")] in (None, ""))
    rev = [r for r in wb["批改紀錄"].iter_rows(min_row=2, values_only=True) if r[1] == "陳小明" and r[3] == "PY101"][0]
    check("批改紀錄含評語「很好」與提交次數 3", rev[10] == "很好" and rev[6] == 3)
    qs = {r[1]: r for r in wb["題目統計"].iter_rows(min_row=2, values_only=True)}
    check("題目統計：PY101 指派 3 人、完成 1 人", qs["PY101"][3] == 3 and qs["PY101"][4] == 1)

    page.goto(SITE + "#/users")
    page.wait_for_selector("text=學生帳號")
    page.locator("tr:has-text('林小華') >> text=重設密碼").click()
    page.wait_for_selector("text=已重設 s002 的密碼")
    pw = page.inner_text(".cred-panel tr:has-text('s002') code.pw").strip()
    check(f"重設密碼自動產生 6 碼新密碼並列在帳密清單（{pw}）", len(pw) == 6)
    page.check("tr:has-text('陳小明') td.w-check input")
    page.check("tr:has-text('黃小美') td.w-check input")
    page.click("text=幫已選的 2 位重設密碼")
    page.wait_for_selector("text=已重設 2 位的密碼", timeout=15000)
    check("多選重設：清單共 3 筆", page.locator(".cred-panel tbody tr").count() == 3)
    pw3 = page.inner_text(".cred-panel tr:has-text('s003') code.pw").strip()
    with page.expect_download(timeout=30000) as dl:
        page.click("text=⬇ 下載 Excel")
    cpath = f"{SHOTS}/creds.xlsx"
    dl.value.save_as(cpath)
    import openpyxl
    cw = openpyxl.load_workbook(cpath).active
    cvals = [[str(x) for x in r] for r in cw.iter_rows(values_only=True)]
    check("帳密 Excel 含 s002 與新密碼", any("s002" in r and pw in r for r in cvals))
    with page.expect_popup(timeout=10000) as pop:
        page.click("text=🖨 列印帳號卡")
    pp = pop.value
    pp.wait_for_load_state()
    check("列印帳號卡視窗有 3 張卡片", pp.locator(".grid > .card").count() == 3)
    pp.screenshot(path=f"{SHOTS}/p6_cards.png", full_page=True)
    pp.close()
    page.screenshot(path=f"{SHOTS}/p6_creds.png", full_page=True)
    logout()
    login("s002", pw)
    check("學生用新密碼登入成功", True)
    page.goto(SITE + "#/q/PY101")
    page.wait_for_selector(".cm-content", timeout=15000)
    page.click(".report-fab")
    page.wait_for_selector("text=回報問題給管理員")
    check("回報視窗自動帶入題號 PY101", page.locator(".modal code:text-is('PY101')").count() == 1)
    page.fill(".modal textarea", "範例輸出好像少了一行")
    page.screenshot(path=f"{SHOTS}/p6_report.png")
    page.click("text=送出回報")
    page.wait_for_selector("text=已送出", timeout=10000)
    check("學生送出回報", True)
    page.click(".modal .seg >> text=我的回報")
    page.wait_for_selector(".report-item", timeout=10000)
    check("我的回報顯示待處理", page.locator(".report-item >> text=待處理").count() == 1)
    page.click(".modal-backdrop", position={"x": 5, "y": 5})
    logout()
    login("teacher01", "teach123")
    page.goto(SITE + "#/users")
    page.wait_for_selector("text=學生帳號")
    page.locator("tr:has-text('林小華') >> text=刪除").click()
    page.wait_for_selector("text=已刪除 s002")
    check("老師刪除學生", page.locator("td:has-text('林小華')").count() == 0)
    logout()

    login("s003", pw3)
    check("學生帳號可正常再次登入", True)
    logout()

    # ── 管理員總覽 ──
    login("admin", "adminpw")
    page.wait_for_selector("text=各位老師", timeout=15000)
    check("管理員首頁是總覽，選單是總覽／題庫（TQC、ITS、匯入）／管理（回報、帳號）",
          page.locator("nav.side >> text=總覽").count() == 1 and page.locator("nav.side >> text=批改").count() == 0 and page.locator("nav.side >> text=指派").count() == 0)
    check("總覽列出王老師", page.locator("tr:has-text('王老師')").count() == 1)
    page.screenshot(path=f"{SHOTS}/p5_01_admin_all.png", full_page=True)
    page.click("tr:has-text('王老師')")
    page.wait_for_selector("text=王老師 的班級", timeout=10000)
    check("選老師後看到群組摘要（三年一班）", page.locator("td:has-text('三年一班')").count() == 1)
    check("各單元完成率出現 PY1", page.locator("section.card:has-text('各單元完成率') >> text=PY1").count() == 1)
    page.screenshot(path=f"{SHOTS}/p5_02_admin_teacher.png", full_page=True)
    page.goto(SITE + "#/users")
    page.wait_for_selector("td:has-text('個群組')", timeout=10000)
    page.screenshot(path=f"{SHOTS}/p5_03_admin_users.png", full_page=True)
    check("管理員帳號頁：老師列顯示班級摘要，學生帳號收合", page.locator("td:has-text('個群組')").count() == 1 and page.locator("details.history").count() == 1)

    # ── 管理員處理回報、修改題目 ──
    page.goto(SITE + "#/")
    page.wait_for_selector("nav .nav-badge", timeout=10000)
    check("選單「問題回報」有待處理數字 1", page.inner_text("nav .nav-badge").strip() == "1")
    page.goto(SITE + "#/admin/reports")
    page.wait_for_selector("text=範例輸出好像少了一行", timeout=10000)
    check("回報列在管理員頁（回報者帳號已刪除仍保留）", page.locator(".report-card").count() == 1)
    page.screenshot(path=f"{SHOTS}/p6_admin_reports.png", full_page=True)
    page.click(".report-card .report-item-head")
    page.fill(".report-card textarea", "已修正，謝謝！")
    page.click("text=回覆並標記已解決")
    page.wait_for_selector("text=沒有待處理的回報", timeout=10000)
    check("管理員回覆並標記已解決", True)
    page.goto(SITE + "#/admin/q/PY101")
    page.wait_for_selector("text=用參考解答檢查", timeout=15000)
    title = page.locator(".edit-form input >> nth=0")
    title.fill(title.input_value() + "（已修正）")
    page.click("text=用參考解答檢查")
    page.wait_for_selector("text=全部測資都和參考解答的輸出一致", timeout=90000)
    check("題目編輯器：參考解答通過全部測資", True)
    page.screenshot(path=f"{SHOTS}/p6_edit.png", full_page=True)
    page.click(".save-bar button")
    try:
        page.wait_for_selector("text=已儲存", timeout=10000)
    except Exception:
        print("DEBUG save:", [t for t in page.locator(".error").all_inner_texts()], backend.calls[-6:]); raise
    page.goto(SITE + "#/q/PY101")
    page.wait_for_selector("h2:has-text('（已修正）')", timeout=10000)
    check("修改後題目頁顯示新標題", True)

    check("過程中沒有 JavaScript 錯誤", not errors)
    if errors:
        print(errors[:3])
    browser.close()

print(f"\n{sum(results)}/{len(results)} 通過")
sys.exit(0 if all(results) else 1)
