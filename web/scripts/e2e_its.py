"""ITS 觀念糰子鋪端對端測試：真的前端 + 本機 Postgres（RLS 與 RPC 都是真的）
用法：python3 e2e_its.py "<dsn>" <its.json> [截圖資料夾]
"""
import json
import sys

from playwright.sync_api import sync_playwright

from pg_mock_backend import MockBackend

DSN, BANK, SHOTS = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "/tmp")
SITE = "http://localhost:4173/"
backend = MockBackend(DSN)
bank = json.load(open(BANK, encoding="utf-8"))
sec11 = [x for x in bank["questions"] if x["section_code"] == "1-1"]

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
    page = browser.new_page(viewport={"width": 1300, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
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
        page.wait_for_selector("form.login-card", timeout=10000)

    # ── 管理員：網站名稱、匯入 ITS、建老師 ──
    page.goto(SITE + "#/login")
    page.wait_for_selector("form.login-card")
    check("登入頁顯示新網站名稱「糰糰程式島」", page.locator("h1:text-is('糰糰程式島')").count() == 1 and "糰糰程式島" in page.title())
    page.screenshot(path=f"{SHOTS}/its_00_login.png")
    login("admin", "adminpw")
    page.goto(SITE + "#/admin/import")
    page.click("text=載入 ITS 觀念題")
    page.wait_for_selector("text=ITS 匯入前預覽")
    check("ITS 匯入預覽：15 個小節、105 題", "15 個小節、105 題" in page.inner_text(".its-import-preview"))
    page.click("text=確認匯入 ITS 題目")
    page.wait_for_selector("text=ITS 匯入完成", timeout=20000)
    check("管理員匯入 ITS 題庫", True)
    page.goto(SITE + "#/users")
    page.click("text=＋ 新增老師")
    page.fill("input[placeholder^='帳號']", "teacher01")
    page.fill("input[placeholder='姓名']", "王老師")
    page.fill("input[placeholder^='密碼']", "teach123")
    page.click("button:text-is('建立')")
    page.wait_for_selector("text=已建立老師帳號 teacher01")
    logout()

    # ── 老師：建學生 ──
    login("teacher01", "teach123")
    check("老師選單有「ITS 成績」", page.locator("nav >> text=ITS 成績").count() == 1)
    page.goto(SITE + "#/users")
    page.fill("input[placeholder^='新群組名稱']", "三年一班")
    page.click("text=建立群組")
    page.wait_for_selector("text=已建立群組「三年一班」")
    page.click("text=＋ 批次新增學生")
    page.fill(".bulk textarea", "s001,陳小明,stud01\ns002,林小華,stud02")
    page.select_option(".bulk select", label="加入：三年一班")
    page.click("text=開始建立")
    page.wait_for_function("document.querySelectorAll('.bulk-log li').length === 2", timeout=20000)
    # 老師預覽：可作答看解析，但不留紀錄
    page.goto(SITE + "#/its/s/1-2")
    page.wait_for_selector(".its-q", timeout=10000)
    page.locator(".its-q >> nth=0").locator(".its-opt >> nth=0").click()
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=10000)
    check("老師預覽送出後看到解析", page.locator(".its-explain").count() == len([x for x in bank["questions"] if x["section_code"] == "1-2"]))
    logout()

    # ── 學生：首頁導覽、做 1-1（故意錯 2 題）──
    login("s001", "stud01")
    check("學生選單：TQC 實戰工坊、ITS 觀念糰子鋪", page.locator("nav >> text=TQC 實戰工坊").count() == 1 and page.locator("nav >> text=ITS 觀念糰子鋪").count() == 1)
    page.click("nav >> text=ITS 觀念糰子鋪")
    page.wait_for_selector(".its-sec", timeout=10000)
    check("糰子鋪列出 15 個小節、6 個單元", page.locator(".its-sec").count() == 15 and page.locator(".its-domain").count() == 6)
    page.screenshot(path=f"{SHOTS}/its_01_home.png", full_page=True)
    page.locator(".its-sec:has-text('判斷變數的資料型別') >> text=開始").click()
    page.wait_for_selector(".its-q", timeout=10000)
    check(f"1-1 共 {len(sec11)} 題全部在同一頁", page.locator(".its-q").count() == len(sec11))
    for i, qd in enumerate(sec11):
        card = page.locator(".its-q").nth(i)
        picks = qd["answer"] if i >= 2 else [(qd["answer"][0] + 1) % len(qd["options"])]
        for a in picks:
            card.locator(".its-opt").nth(a).click()
    check(f"已作答計數 {len(sec11)} / {len(sec11)}", f"已作答 {len(sec11)} / {len(sec11)}" in page.inner_text(".tasks-head"))
    page.screenshot(path=f"{SHOTS}/its_02_quiz.png", full_page=True)
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=10000)
    check(f"一次送出後顯示得分 {len(sec11) - 2}/{len(sec11)}", f"{len(sec11) - 2}\n / {len(sec11)}" in page.inner_text(".its-score") or f"{len(sec11) - 2} / {len(sec11)}" in page.inner_text(".its-score"))
    check("每題都有解析，答錯 2 題被標記", page.locator(".its-explain").count() == len(sec11) and page.locator(".its-q.its-wrong").count() == 2)
    check("答錯的題目同時標出正解與你的選擇", page.locator(".its-q.its-wrong >> text=正解").count() == 2 and page.locator(".its-q.its-wrong >> text=你的選擇").count() == 2)
    page.screenshot(path=f"{SHOTS}/its_03_result.png", full_page=True)
    page.check("text=只看答錯的")
    check("只看答錯的 → 剩 2 題", page.locator(".its-q").count() == 2)

    # 錯題再考
    page.click("text=📕 這節錯題再考")
    page.wait_for_selector("h2:has-text('錯題再考')", timeout=10000)
    page.wait_for_selector(".its-q", timeout=10000)
    check("錯題再考只出 2 題", page.locator(".its-q").count() == 2)
    for i in range(2):
        for a in sec11[i]["answer"]:
            page.locator(".its-q").nth(i).locator(".its-opt").nth(a).click()
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=10000)
    check("錯題再考全對", page.locator(".its-q.its-right").count() == 2)
    page.goto(SITE + "#/its")
    page.wait_for_selector(".its-hero-stats")
    check("錯題本歸零", page.locator(".its-retry-all").count() == 0)
    check("小節卡片顯示最佳成績", f"最佳 {len(sec11) - 2}/{len(sec11)}" in page.inner_text(".its-sec:has-text('判斷變數的資料型別')"))
    # 再做一節（6-1 全部不答）→ 留錯題給老師看
    page.goto(SITE + "#/its/s/6-1")
    page.wait_for_selector(".its-q", timeout=10000)
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=10000)
    n61 = len([x for x in bank["questions"] if x["section_code"] == "6-1"])
    page.goto(SITE + "#/its")
    page.wait_for_selector(".its-retry-all", timeout=10000)
    check(f"未作答算錯：錯題本 {n61} 題", f"錯題本裡有 {n61} 題" in page.inner_text(".its-retry-all"))
    page.screenshot(path=f"{SHOTS}/its_04_home_after.png", full_page=True)
    # 回報 ITS 題目
    page.goto(SITE + "#/its/s/1-3")
    page.wait_for_selector(".its-q", timeout=10000)
    page.locator(".its-q >> nth=0 >> text=回報這題").click()
    page.wait_for_selector("text=回報問題給管理員")
    check("回報這題自動帶入 ITS 題號 1-3-01", page.input_value(".modal input[placeholder='1-2-03']") == "1-3-01")
    page.fill(".modal textarea", "解析好像少寫了一步")
    page.click("text=送出回報")
    page.wait_for_selector("text=已送出", timeout=10000)
    check("學生回報 ITS 題目", True)
    page.keyboard.press("Escape")
    check("按 Esc 關閉回報視窗", page.locator(".modal-backdrop").count() == 0)
    logout()

    # ── 老師：看成績 ──
    login("teacher01", "teach123")
    page.click("nav >> text=ITS 成績")
    page.wait_for_selector(".its-matrix", timeout=10000)
    row = page.inner_text(".its-matrix tr:has-text('陳小明')")
    check("成績矩陣：陳小明 1-1 最佳 5/7、6-1 為 0 分", f"{len(sec11) - 2}/{len(sec11)}" in row and f"0/{n61}" in row)
    check("林小華還沒做（全部 —）", page.locator(".its-matrix tr:has-text('林小華') td.cell-its.muted").count() == 15)
    check("最常錯的題目列出 6-1 的題目", page.locator("section.card:has-text('最常錯的題目') >> text=6-1-01").count() == 1)
    page.screenshot(path=f"{SHOTS}/its_05_teacher.png", full_page=True)
    page.select_option(".inline-form select >> nth=1", label="陳小明（s001）")
    page.wait_for_selector("text=陳小明 的錯題本", timeout=10000)
    check(f"學生錯題本 {n61} 題", page.locator("section.card:has-text('的錯題本') table >> nth=0").locator("tbody tr").count() == n61)
    check("作答紀錄 3 筆（含 1 次錯題再考）", page.locator("section.card:has-text('作答紀錄') table >> nth=1").locator("tbody tr").count() == 3
          and page.locator("text=錯題再考 >> visible=true").count() >= 1)
    page.screenshot(path=f"{SHOTS}/its_06_teacher_student.png", full_page=True)
    page.locator(".its-matrix td.cell-its.clickable >> nth=0").click()
    page.wait_for_selector(".its-banner", timeout=10000)
    check("老師點格子看到學生該次作答詳解", "陳小明 的作答" in page.inner_text(".its-banner") and page.locator(".its-explain").count() == len(sec11))
    with page.expect_download(timeout=30000) as dl:
        page.goto(SITE + "#/its/results")
        page.wait_for_selector(".its-matrix", timeout=10000)
        page.click("text=⬇ 匯出 Excel")
    path = f"{SHOTS}/its.xlsx"
    dl.value.save_as(path)
    import openpyxl
    wb = openpyxl.load_workbook(path)
    check(f"ITS 成績 Excel：{wb.sheetnames}", wb.sheetnames == ["各小節最佳成績", "作答紀錄"])
    logout()

    # ── 管理員：處理 ITS 回報、修改題目 ──
    login("admin", "adminpw")
    page.goto(SITE + "#/admin/reports")
    page.wait_for_selector("text=解析好像少寫了一步", timeout=10000)
    page.click(".report-card .report-item-head")
    page.click("text=修改 ITS 題目 1-3-01")
    page.wait_for_selector("#its-editor", timeout=10000)
    check("從回報直接打開 ITS 題目編輯器", "修改 1-3-01" in page.inner_text("#its-editor h3"))
    page.fill("#its-editor label:has-text('解析') textarea", "乘法優先於加法：先算 3 * 4 = 12，再加 2 得 14。（已補充）")
    page.click("#its-editor >> text=💾 儲存")
    try:
        page.wait_for_selector("text=已儲存 1-3-01", timeout=10000)
    except Exception:
        print("DEBUG", page.locator(".error").all_inner_texts(), backend.calls[-5:]); raise
    page.screenshot(path=f"{SHOTS}/its_07_admin_edit.png", full_page=True)
    c.execute("reset role")
    exp = c.execute("select a.explanation from its_answers a join its_questions q on q.id = a.question_id where q.code = '1-3-01'").fetchone()[0]
    check("解析修改已存入資料庫", exp.endswith("（已補充）"))
    check("過程中沒有 JavaScript 錯誤", not errors)
    if errors:
        print(errors[:3])
    browser.close()

print(f"\n{sum(results)}/{len(results)} 通過")
sys.exit(0 if all(results) else 1)
