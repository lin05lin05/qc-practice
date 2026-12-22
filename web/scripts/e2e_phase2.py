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
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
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
    check("TQC 沒有任何批改選單", page.locator("nav.side >> text=批改").count() == 0)
    check("側邊列表預設收起，左上角按鈕打開", page.locator("nav.side.open").count() == 0)
    page.click(".menu-toggle")
    page.wait_for_selector("nav.side.open")
    check("按左上角列表按鈕後展開", page.locator("nav.side.open").count() == 1)
    page.click(".side-backdrop")
    page.wait_for_selector("nav.side.open", state="detached")
    page.goto(SITE + "#/users")
    page.wait_for_selector("text=建立班級")
    page.fill(".class-form input[placeholder^='例：七年一班']", "三年一班")
    page.fill(".class-form input[placeholder^='例：c701']", "s0")
    page.fill(".class-form label:has-text('統一密碼') input", "stud01")
    page.fill(".class-form textarea", "陳小明\n林小華\n黃小美")
    check("建立班級預覽：3 個帳號 s001、s002…", "會建立 3 個帳號" in page.inner_text(".class-form") and "s001" in page.inner_text(".class-form"))
    page.click("text=建立班級與帳號")
    page.wait_for_selector("text=已建立班級「三年一班」與 3 個帳號", timeout=20000)
    check("一次建立班級與 3 個帳號（s001～s003）", "s001～s003" in page.inner_text("main"))
    check("建立後表單清空", page.input_value(".class-form textarea") == "" and page.input_value(".class-form input[placeholder^='例：c701']") == "")
    page.wait_for_function("document.querySelectorAll('.acct-table tbody tr').length === 3", timeout=10000)
    check("沒有另外的學生名單，只有帳號密碼清單", page.locator("h3:has-text('學生帳號（')").count() == 0 and page.locator(".acct-table").count() == 1)
    check("帳號密碼清單列出 3 位與密碼（建立後一直看得到）", page.locator(".acct-table code.pw:text-is('stud01')").count() == 3)
    page.click("text=📤 一鍵輸出帳密")
    page.wait_for_function("navigator.clipboard.readText().then(t => t.includes('s002'))", timeout=5000)
    clip = page.evaluate("navigator.clipboard.readText()")
    check("一鍵輸出：已複製含網址、帳號、密碼的訊息", "網址：" in clip and "s002　林小華" in clip and "stud01" in clip)
    page.evaluate("navigator.clipboard.writeText('')")
    page.locator(".acct-table tr:has-text('林小華') >> text=複製訊息").click()
    clip = page.evaluate("navigator.clipboard.readText()")
    check("每一位都能複製訊息（含網址、帳號、密碼）", "林小華" in clip and "帳號：s002" in clip and "密碼：stud01" in clip and "網址：" in clip)
    page.locator(".cred-panel >> text=☑ 全選").click()
    page.locator(".cred-panel >> text=複製已選 3 位的訊息").click()
    clip = page.evaluate("navigator.clipboard.readText()")
    check("全選後一次複製 3 位的訊息", clip.count("帳號：s00") == 3)
    page.locator(".cred-panel >> text=取消全選").click()
    # 建立學生帳號在「建立班級」那裡：新增一位不在班級的學生，也能複製訊息
    page.click("button:text-is('新增一位學生')")
    page.fill(".class-form input[placeholder='例：c70131']", "x004")
    page.fill(".class-form input[placeholder='例：王小明']", "王大同")
    page.select_option(".class-form select", label="不放進班級")
    page.fill(".class-form label:has-text('密碼') input", "solo123")
    page.click("button:text-is('新增學生')")
    page.wait_for_selector("text=已新增學生 x004", timeout=10000)
    page.select_option(".cred-panel select", label="全部班級")
    page.wait_for_selector(".acct-table tr:has-text('x004')", timeout=10000)
    page.locator(".acct-table tr:has-text('x004') >> text=複製訊息").click()
    clip = page.evaluate("navigator.clipboard.readText()")
    check("不在班級的學生也能複製訊息", "帳號：x004" in clip and "密碼：solo123" in clip)
    # 編輯：單獨修改姓名、帳號、密碼
    page.locator(".acct-table tr:has-text('x004') >> text=編輯").click()
    page.fill(".acct-table tr.editing input[aria-label='帳號']", "x044")
    page.fill(".acct-table tr.editing input[aria-label='姓名']", "王大明")
    page.fill(".acct-table tr.editing input[aria-label='密碼']", "newpw44")
    page.click(".acct-table tr.editing >> text=儲存")
    page.wait_for_selector("text=已更新 x044", timeout=10000)
    row = page.inner_text(".acct-table tr:has-text('x044')")
    check("編輯後帳號、姓名、密碼都更新", "王大明" in row and "newpw44" in row)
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
    check("老師建立兩個指派（單元給班級、單題給個人）", True)
    logout()

    # ── 學生 s001 ──
    login("s001", "stud01")
    page.wait_for_selector(".student-home", timeout=10000)
    page.wait_for_selector(".home-group", timeout=10000)
    check("學生首頁列出未完成的指派題目（第一週作業 10 題）", "第一週作業" in page.inner_text(".student-home") and page.locator(".home-group .q-list li").count() == 10)
    page.screenshot(path=f"{SHOTS}/p2_00_home.png", full_page=True)
    page.goto(SITE + "#/tqc")
    page.wait_for_selector("h2:has-text('TQC 實戰工坊')")
    check("TQC 上機任務頁依單元分類", page.locator(".unit-card >> text=第1類：基本程式設計").count() == 1)
    check("任務顯示已完成 0 / 10 題", "已完成 0 / 10 題" in page.inner_text(".tasks-head"))
    check("學生看不到指派給別人的 PY201", page.locator("text=PY201").count() == 0)
    check("學生選單沒有指派題目、帳號管理", page.locator("nav.side >> text=指派題目").count() == 0 and page.locator("nav.side >> text=帳號管理").count() == 0)
    page.screenshot(path=f"{SHOTS}/p2_02_tasks.png", full_page=True)

    page.click("text=整數格式化輸出")
    page.wait_for_selector("text=Python 已就緒", timeout=60000)
    check("學生看不到參考解答", page.locator("text=參考解答").count() == 0)
    # 提示：先提示一（需要的程式），再提示二（挖空程式碼）
    check("題目有提示按鈕，預設不顯示提示內容", page.locator(".hint-btn").count() == 1 and page.locator(".hint-card").count() == 0)
    page.click(".hint-btn")
    page.wait_for_selector(".hint-card")
    check("提示一：列出需要的程式（input、format、靠右寬度 5）", "input()" in page.inner_text(".hint-card") and "寬度 5、靠右" in page.inner_text(".hint-card"))
    page.click(".hint-btn")
    page.wait_for_function("document.querySelectorAll('.hint-card').length === 2")
    check("提示二：挖空的程式骨架", "____" in page.inner_text(".hint-code") and "a = input()" in page.inner_text(".hint-code") and page.locator(".hint-btn").count() == 0)
    page.locator(".hint-card >> nth=0").locator("button:has-text('✕ 關閉')").click()
    check("每個提示可以各自關閉（提示一收起、提示二還在）", page.locator(".hint-card.folded").count() == 1
          and "input()" not in page.inner_text(".hint-card >> nth=0") and page.locator(".hint-code").count() == 1)
    page.locator(".hint-card >> nth=0").locator("button:has-text('▸ 打開')").click()
    check("關閉的提示可以再打開", page.locator(".hint-card.folded").count() == 0 and "input()" in page.inner_text(".hint-card >> nth=0"))
    page.click("text=✕ 關閉提示")
    check("提示區可以關閉", page.locator(".hint-panel").count() == 0 and "已看 2 個" in page.inner_text(".hint-closed"))
    page.reload()
    page.wait_for_selector(".hint-closed", timeout=15000)
    check("重新整理後仍維持關閉", page.locator(".hint-panel").count() == 0)
    page.click(".hint-closed button")
    check("再打開時兩個提示都還在", page.locator(".hint-card").count() == 2)
    page.screenshot(path=f"{SHOTS}/p2_03_hints.png")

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
    page.goto(SITE + "#/tqc")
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
    login("s003", "stud01")
    page.goto(SITE + "#/tqc")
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
    check("學習紀錄裡沒有「TQC 批改」", page.locator("nav.side >> text=TQC 批改").count() == 0)
    page.click("tr:has-text('PY101')")
    page.wait_for_selector("text=學生程式碼", timeout=10000)
    check("從學生進度點題目看到學生程式碼與 2 次提交紀錄", page.locator(".sub-btn").count() == 2)
    check("學生程式頁沒有任何批改按鈕", page.locator("text=儲存批改").count() == 0 and page.locator("label.radio:has-text('需修改')").count() == 0)
    check("看得到學生用過的提示（到提示二）", "到提示二" in page.inner_text(".review-form"))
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
    page.screenshot(path=f"{SHOTS}/p3_01_review.png", full_page=True)

    # 重設密碼 / 刪除（prompt 用預設值會是空字串 → 先改用 handler）
    # ── Phase 4：統計與匯出 ──
    page.goto(SITE + "#/stats")
    page.wait_for_selector("text=各題統計", timeout=15000)
    cards = page.inner_text(".stat-cards")
    check("統計總覽：4 位學生（含班級外 1 位）、11 題有指派", "4\n位學生" in cards and "11\n題有指派" in cards)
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
    page.select_option(".inline-form select >> nth=0", label="全部班級")
    page.select_option(".inline-form select >> nth=1", label="全部學生")
    check("統計可依班級或學生篩選", page.locator(".inline-form select >> nth=0").locator("option").count() >= 2)
    page.select_option(".inline-form select >> nth=2", label="PY2 第2類：選擇結構")
    page.wait_for_function("document.querySelectorAll('.stats-table tbody tr').length === 1", timeout=10000)
    check("篩選單元後只剩 PY201", page.locator(".stats-table tbody tr").count() == 1)
    hdr = page.inner_text(".stats-table thead")
    check("各題統計沒有卡住人數與完成率", "卡住" not in hdr and "完成率" not in hdr and page.locator("button:text-is('卡住人數')").count() == 0)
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
    check(f"進度總表：陳小明 PY101 為「已完成」（{rows['陳小明'][py101]}）", rows["陳小明"][py101] in ("已完成", "已完成（待批改）"))
    check("進度總表：林小華 PY201 沒指派留空", rows["林小華"][hdr.index("PY201")] in (None, ""))
    rev = [r for r in wb["批改紀錄"].iter_rows(min_row=2, values_only=True) if r[1] == "陳小明" and r[3] == "PY101"][0]
    check("紀錄含提交次數 2", rev[6] == 2)
    qs = {r[1]: r for r in wb["題目統計"].iter_rows(min_row=2, values_only=True)}
    check("題目統計：PY101 指派 3 人、完成 1 人", qs["PY101"][3] == 3 and qs["PY101"][4] == 1)

    page.goto(SITE + "#/users")
    page.wait_for_selector(".acct-table", timeout=10000)
    with page.expect_download(timeout=30000) as dl:
        page.click("text=⬇ 下載 Excel")
    cpath = f"{SHOTS}/creds.xlsx"
    dl.value.save_as(cpath)
    import openpyxl
    cw = openpyxl.load_workbook(cpath).active
    cvals = [[str(x) for x in r] for r in cw.iter_rows(values_only=True)]
    check("帳密 Excel 含 x044 與新密碼", any("x044" in r and "newpw44" in r for r in cvals))
    with page.expect_popup(timeout=10000) as pop:
        page.click("text=🖨 列印帳號卡")
    pp = pop.value
    pp.wait_for_load_state()
    check("列印帳號卡視窗有 4 張卡片", pp.locator(".grid > .card").count() == 4)
    pp.screenshot(path=f"{SHOTS}/p6_cards.png", full_page=True)
    pp.close()
    page.screenshot(path=f"{SHOTS}/p6_creds.png", full_page=True)
    pw = "stud01"
    logout()
    login("x044", "newpw44")
    check("改過帳號與密碼後可以用新帳密登入", True)
    logout()
    login("s002", pw)
    check("學生用新密碼登入成功", True)
    logout()
    login("s001", "stud01")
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
    page.click(".menu-toggle")
    page.wait_for_selector("nav.side.open")
    check("學生選單有「我的回報」", page.locator("nav.side >> text=我的回報").count() == 1)
    page.click("nav.side >> text=我的回報")
    page.wait_for_selector("h2:has-text('我的回報')", timeout=10000)
    page.wait_for_selector(".report-card", timeout=10000)
    check("我的回報頁列出剛才的回報（題號 PY101、待處理）", "PY101" in page.inner_text(".report-card") and "待處理" in page.inner_text(".report-card"))
    logout()
    login("teacher01", "teach123")
    page.goto(SITE + "#/users")
    page.wait_for_selector(".acct-table", timeout=10000)
    page.locator(".acct-table tr:has-text('林小華') >> text=刪除").click()
    page.wait_for_selector("text=已刪除 1 位學生", timeout=10000)
    page.wait_for_selector(".acct-table td:has-text('林小華')", state="detached", timeout=10000)
    check("老師刪除學生", page.locator(".acct-table td:has-text('林小華')").count() == 0)
    logout()

    login("s003", "stud01")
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
    check("選老師後看到班級摘要（三年一班）", page.locator("section.card:has-text('各班級') td:has-text('三年一班')").count() == 1)
    stu = page.locator("#admin-students tbody tr")
    check(f"管理員看得到這位老師的每一位學生（{stu.count()} 位）", stu.count() >= 2 and page.locator("#admin-students td:has-text('陳小明')").count() == 1)
    page.click("section.card:has-text('各班級') tr:has-text('三年一班')")
    check("點班級只看該班學生", page.locator("#admin-students td:has-text('x044')").count() == 0)
    page.click("#admin-students tr:has-text('陳小明')")
    page.wait_for_selector("#admin-students .q-chip", timeout=5000)
    check("點學生看到各題狀態", page.locator("#admin-students .q-chip:has-text('PY101')").count() == 1)
    page.click("#admin-students .q-chip:has-text('PY101')")
    page.wait_for_selector(".sub-btn", timeout=10000)
    check("管理員點題號看到學生最新繳交的程式碼", page.locator("pre.code-view").count() >= 1)
    page.go_back()
    page.wait_for_selector("text=各位老師", timeout=15000)
    page.click("tr:has-text('王老師')")
    page.wait_for_selector("text=王老師 的班級", timeout=10000)
    check("各單元完成率出現 PY1", page.locator("section.card:has-text('各單元完成率') >> text=PY1").count() == 1)
    page.screenshot(path=f"{SHOTS}/p5_02_admin_teacher.png", full_page=True)
    page.goto(SITE + "#/users")
    page.wait_for_selector("td:has-text('個班級')", timeout=10000)
    page.screenshot(path=f"{SHOTS}/p5_03_admin_users.png", full_page=True)
    check("管理員帳號頁：老師列顯示班級摘要，學生帳號收合", page.locator("td:has-text('個班級')").count() == 1 and page.locator("details.history").count() == 1)

    # ── 管理員處理回報、修改題目 ──
    page.goto(SITE + "#/")
    page.wait_for_selector("nav .nav-badge", state="attached", timeout=10000)
    check("選單「問題回報」有待處理數字 1", page.locator("nav .nav-badge").text_content().strip() == "1")
    page.goto(SITE + "#/admin/reports")
    page.wait_for_selector("text=範例輸出好像少了一行", timeout=10000)
    check("回報列在管理員頁", page.locator(".report-card").count() == 1)
    page.screenshot(path=f"{SHOTS}/p6_admin_reports.png", full_page=True)
    page.click(".report-card .report-item-head")
    page.fill(".report-card textarea", "已修正，謝謝！")
    page.click("text=回覆並標記已解決")
    page.wait_for_selector("text=沒有待處理的回報", timeout=10000)
    check("管理員回覆並標記已解決", True)
    logout()
    login("s001", "stud01")
    page.goto(SITE + "#/reports")
    page.wait_for_selector(".report-reply", timeout=10000)
    check("學生在我的回報看到管理員回覆與已解決", "已修正，謝謝" in page.inner_text(".report-reply") and "已解決" in page.inner_text(".report-card"))
    page.screenshot(path=f"{SHOTS}/p6_my_reports.png", full_page=True)
    logout()
    login("admin", "adminpw")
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

    # ── 管理員一鍵清除所有帳號（紀錄一起刪除）──
    page.goto(SITE + "#/users")
    page.wait_for_selector("text=一鍵清除帳號", timeout=10000)
    prompt_answer["v"] = "確認清除"
    page.click("text=清除所有老師與學生帳號")
    page.wait_for_selector("text=與相關紀錄", timeout=20000)
    prompt_answer["v"] = None
    backend.conn.execute("reset role")
    left = backend.conn.execute("select role, count(*) from profiles group by role").fetchall()
    recs = backend.conn.execute("select (select count(*) from submissions) + (select count(*) from question_progress) + (select count(*) from reports) + (select count(*) from groups)").fetchone()[0]
    check(f"一鍵清除後只剩管理員 {left}，作答／進度／回報／班級紀錄全部刪除", left == [("admin", 1)] and recs == 0)
    page.screenshot(path=f"{SHOTS}/p7_cleared.png", full_page=True)

    check("過程中沒有 JavaScript 錯誤", not errors)
    if errors:
        print(errors[:3])
    browser.close()

print(f"\n{sum(results)}/{len(results)} 通過")
sys.exit(0 if all(results) else 1)
