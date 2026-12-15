"""TQC 考試專區端對端測試
用法：python3 e2e_tqc_exam.py "<dsn>" <bank.json> [截圖資料夾]
"""
import json
import sys

from playwright.sync_api import sync_playwright

from pg_mock_backend import MockBackend

DSN, BANK, SHOTS = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "/tmp")
SITE = "http://localhost:4173/"
backend = MockBackend(DSN)
bank = json.load(open(BANK, encoding="utf-8"))
sol = {q["code"]: q["solution"]["code"] for q in bank["questions"]}
codes = [q["code"] for q in bank["questions"]][:2]

c = backend.conn
c.execute("reset role")
c.execute("""insert into auth.users (instance_id, id, aud, role, email, encrypted_password, email_confirmed_at)
             values ('00000000-0000-0000-0000-000000000000', '00000000-0000-0000-0000-0000000000aa', 'authenticated',
                     'authenticated', 'admin@tqc.local', extensions.crypt('adminpw', extensions.gen_salt('bf')), now())""")
c.execute("insert into profiles (id, username, display_name, role) values ('00000000-0000-0000-0000-0000000000aa', 'admin', '管理員', 'admin')")
c.execute("select set_config('test.uid', '00000000-0000-0000-0000-0000000000aa', false)")
c.execute("set role authenticated")
c.execute("select import_bank(%s::jsonb)", (json.dumps(bank),))
t = c.execute("select admin_create_user('teacher01', 'teach123', '王老師', 'teacher')").fetchone()[0]
c.execute("select set_config('test.uid', %s, false)", (str(t),))
s1 = c.execute("select admin_create_user('stu001', 'stud01', '陳小明', 'student')").fetchone()[0]
s2 = c.execute("select admin_create_user('stu002', 'stud01', '林小華', 'student')").fetchone()[0]
g = c.execute("insert into groups (teacher_id, name) values (%s, '三年一班') returning id", (t,)).fetchone()[0]
c.execute("insert into group_members (group_id, student_id) values (%s,%s),(%s,%s)", (g, s1, g, s2))
c.execute("reset role")

results = []
def check(name, ok):
    results.append(bool(ok))
    print(("✓ " if ok else "✗ ") + name)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    page = ctx.new_page()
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

    def menu(sel):
        if not page.locator("nav.side.open").count():
            page.click(".menu-toggle")
            page.wait_for_selector("nav.side.open")
        page.click(sel)

    def set_code(src):
        page.click(".cm-content")
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        page.keyboard.insert_text(src)

    # ── 老師建立考試 ──
    login("teacher01", "teach123")
    menu("nav.side a[href='#/tqc/exams']")
    page.wait_for_selector("text=建立考試", timeout=10000)
    check("老師選單有「考試專區」", True)
    page.fill(".tqc-exam-form input[placeholder^='例：期中']", "第一次上機考")
    page.select_option(".tqc-exam-form select", index=1)
    for code in codes:
        page.check(f".tqc-exam-form label:has-text('{code}') input")
    page.check(".tqc-exam-form label:has-text('三年一班') input")
    check("已選題目依順序列出，總分 100 平均分成各 50 分", page.locator(".tqc-exam-picked .chip").count() == 2
          and page.locator(".tqc-exam-picked .chip-pts:text-is('50 分')").count() == 2)
    page.click("text=📝 建立並派發考試")
    page.wait_for_selector("text=已建立考試「第一次上機考」（2 題，總分 100 分）", timeout=10000)
    check("考試清單：2 題、三年一班 2 人", "三年一班（2 人）" in page.inner_text(".tqc-exam-table"))
    page.screenshot(path=f"{SHOTS}/exam_01_teacher_create.png", full_page=True)
    logout()

    # ── 學生考試 ──
    login("stu001", "stud01")
    page.wait_for_selector(".tqc-exam-home", timeout=10000)
    check("學生首頁出現還沒完成的考試", "第一次上機考" in page.inner_text(".tqc-exam-home"))
    menu("nav.side a[href='#/tqc/exams']")
    page.wait_for_selector(".tqc-exam-item", timeout=10000)
    check("學生考試專區列出考試（已交 0/2 題、0 / 100 分）", "已交 0/2 題" in page.inner_text(".tqc-exam-item") and "0 / 100 分" in page.inner_text(".tqc-exam-item"))
    page.click(".tqc-exam-item")
    page.wait_for_selector(".tqc-exam-qs li", timeout=10000)
    check("考試頁列出 2 題、都還沒交", page.locator(".tqc-exam-qs li").count() == 2 and page.inner_text(".tqc-exam-qs").count("還沒交") == 2)
    page.click(f".tqc-exam-qs a:has-text('{codes[0]}')")
    page.wait_for_selector(".exam-banner", timeout=15000)
    page.wait_for_timeout(1500)
    check("考試題目沒有提示", page.locator(".hint-panel").count() == 0 and "沒有提示" in page.inner_text(".exam-banner"))
    page.wait_for_selector(".exam-score", timeout=10000)
    check("題目顯示配分 50 分", "這題 50 分" in page.inner_text(".exam-score"))
    page.screenshot(path=f"{SHOTS}/exam_02_student_question.png")
    set_code(sol[codes[0]])
    page.click("button:has-text('⬆ 提交')")
    page.wait_for_selector(".submit-box.ok", timeout=120000)
    check("考試題提交通過", "全部測資通過" in page.inner_text(".submit-box"))
    sc = page.inner_text(".exam-score")
    check("提交後顯示依檢查點得分 50 分", "已提交" in sc and "得 50 分" in sc)
    check("提交後不能再交、程式碼不能改", page.locator("button:has-text('✔ 已提交')").is_disabled()
          and page.locator(".cm-content").get_attribute("contenteditable") == "false")
    page.reload()
    page.wait_for_selector(".exam-done", timeout=15000)
    check("重新開啟題目：仍是已提交、顯示交出去的程式碼", page.locator("button:has-text('✔ 已提交')").is_disabled()
          and sol[codes[0]].strip().split("\n")[0] in page.inner_text(".cm-content"))
    c.execute("reset role")
    n_exam = c.execute("select count(*) from submissions where exam_id is not null").fetchone()[0]
    n_prog = c.execute("select count(*) from question_progress").fetchone()[0]
    check("提交記在考試裡、不影響練習進度", n_exam == 1 and n_prog == 0)
    page.click(".back")
    page.wait_for_selector(".tqc-exam-qs li", timeout=10000)
    check("回到考試頁：已交 1/2 題、目前得分 50 / 100 分", "已交 1/2 題" in page.inner_text(".exam-total") and "目前得分 50 / 100 分" in page.inner_text(".exam-total"))
    # 第 2 題故意交錯的程式：全部交完就算完成考試（沒有截止時間也一樣）
    page.click(f".tqc-exam-qs a:has-text('{codes[1]}')")
    page.wait_for_selector(".exam-banner", timeout=15000)
    set_code("print('不知道')")
    page.click("button:has-text('⬆ 提交')")
    page.wait_for_selector(".exam-done", timeout=120000)
    page.click(".back")
    page.wait_for_selector(".exam-finished", timeout=10000)
    check("全部題目交完 → 顯示「已完成考試」（沒全對、沒有截止時間）", "已完成考試" in page.inner_text(".exam-finished") and "50 / 100" in page.inner_text(".exam-finished"))
    page.goto(SITE + "#/")
    page.wait_for_selector(".tqc-exam-home", timeout=10000)
    check("首頁不再列出已完成的考試", "目前沒有要做的考試" in page.inner_text(".tqc-exam-home"))
    page.goto(SITE + "#/tqc/exams")
    page.wait_for_selector(".tqc-exam-item", timeout=10000)
    check("考試專區標示「🎉 已完成考試」", "已完成考試" in page.inner_text(".tqc-exam-item"))
    logout()

    # ── 老師看成績 ──
    login("teacher01", "teach123")
    page.goto(SITE + "#/tqc/exams")
    page.wait_for_selector(".tqc-exam-table", timeout=10000)
    page.click("text=看成績")
    page.wait_for_selector(".tqc-exam-matrix", timeout=10000)
    page.wait_for_selector(".tqc-exam-matrix tr:has-text('林小華')", timeout=10000)
    check("成績表列出 2 位學生", page.locator(".tqc-exam-matrix tbody tr").count() == 2)
    check("陳小明第 1 題 50 分 ✅、總分 50 / 100；林小華都還沒交",
          "✅" in page.inner_text(".tqc-exam-matrix tr:has-text('陳小明')") and page.inner_text(".tqc-exam-matrix tr:has-text('陳小明') td.exam-sum").strip() == "50 / 100"
          and "已完成" in page.inner_text(".tqc-exam-matrix tr:has-text('陳小明')") and "未開始" in page.inner_text(".tqc-exam-matrix tr:has-text('林小華')")
          and page.locator(".tqc-exam-matrix tr:has-text('林小華') .exam-cell.none").count() == 2)
    page.click(".tqc-exam-matrix tr:has-text('陳小明') .cell-btn")
    page.wait_for_selector(".exam-code pre", timeout=10000)
    check("點格子看到學生提交的程式碼", sol[codes[0]].strip().split("\n")[0] in page.inner_text(".exam-code pre"))
    page.screenshot(path=f"{SHOTS}/exam_03_teacher_results.png", full_page=True)
    page.click("text=← 回考試專區")
    page.wait_for_selector(".tqc-exam-table", timeout=10000)
    page.click(".tqc-exam-table button:has-text('刪除')")
    page.wait_for_selector("text=還沒有考試", timeout=10000)
    c.execute("reset role")
    check("刪除考試後提交紀錄保留", c.execute("select count(*) from submissions").fetchone()[0] == 2)
    check("沒有前端錯誤", not errors)
    if errors:
        print(errors[:3])
    browser.close()

print(f"\n{sum(results)}/{len(results)} 通過")
sys.exit(0 if all(results) else 1)
