"""日文模式掃描：用三種身分走過主要頁面，列出還沒翻成日文的畫面文字，並檢查題目內容有換成日文
用法：python3 i18n_scan.py "<dsn>" <bank 資料夾> [截圖資料夾]
"""
import glob
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright

from pg_mock_backend import MockBackend

DSN, BANKDIR, SHOTS = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "/tmp")
SITE = "http://localhost:4173/"
backend = MockBackend(DSN)
c = backend.conn
ADMIN = "00000000-0000-0000-0000-0000000000aa"
c.execute("reset role")
c.execute("""insert into auth.users (instance_id, id, aud, role, email, encrypted_password, email_confirmed_at)
             values ('00000000-0000-0000-0000-000000000000', %s, 'authenticated', 'authenticated', 'admin@tqc.local',
                     extensions.crypt('adminpw', extensions.gen_salt('bf')), now())""", (ADMIN,))
c.execute("insert into profiles (id, username, display_name, role) values (%s, 'admin', '管理員', 'admin')", (ADMIN,))


def as_(uid):
    c.execute("reset role")
    c.execute("select set_config('test.uid', %s, false)", (str(uid),))
    c.execute("set role authenticated")


as_(ADMIN)
for f in sorted(glob.glob(os.path.join(BANKDIR, "units_*.json"))):
    c.execute("select import_bank(%s::jsonb)", (open(f, encoding="utf-8").read(),))
for f in ("its.json", "its_mta.json"):
    c.execute("select its_import(%s::jsonb)", (open(os.path.join(BANKDIR, f), encoding="utf-8").read(),))
t = c.execute("select admin_create_user('teacher01', 'teach123', '王老師', 'teacher')").fetchone()[0]
as_(t)
s1 = c.execute("select admin_create_user('stu001', 'stud01', '陳小明', 'student')").fetchone()[0]
g = c.execute("insert into groups (teacher_id, name, account_prefix) values (%s, '三年一班', 'c3') returning id", (t,)).fetchone()[0]
c.execute("insert into group_members (group_id, student_id) values (%s, %s)", (g, s1))
u = c.execute("select id from units where code = 'PY1'").fetchone()[0]
a = c.execute("insert into assignments (teacher_id, unit_id, title) values (%s, %s, '第一週') returning id", (t, u)).fetchone()[0]
c.execute("insert into assignment_recipients (assignment_id, group_id) values (%s, %s)", (a, g))
sec = c.execute("select id from its_sections where code = '1-1'").fetchone()[0]
ex = c.execute("select id from its_exams where code = 'MTA1'").fetchone()[0]
for col, val in (("section_id", sec), ("exam_id", ex)):
    ia = c.execute(f"insert into its_assignments (teacher_id, {col}) values (%s, %s) returning id", (t, val)).fetchone()[0]
    c.execute("insert into its_assignment_recipients (assignment_id, group_id) values (%s, %s)", (ia, g))
te = c.execute("insert into tqc_exams (teacher_id, title, total_score) values (%s, '期中上機考', 100) returning id", (t,)).fetchone()[0]
q1 = c.execute("select id from questions where code = 'PY101'").fetchone()[0]
c.execute("insert into tqc_exam_items (exam_id, question_id, sort_order, points) values (%s, %s, 1, 100)", (te, q1))
c.execute("insert into tqc_exam_recipients (exam_id, group_id) values (%s, %s)", (te, g))
c.execute("reset role")
mid = str(c.execute("select id from its_assignments where exam_id is null").fetchone()[0])

ROUTES = {
    "admin": ["#/", "#/bank", "#/its", "#/its/exams", "#/admin/its", "#/admin/import", "#/admin/reports", "#/users", "#/tqc/exams", "#/q/PY101", "#/admin/q/PY101"],
    "teacher": ["#/", "#/assign", "#/its/assign", "#/stats", "#/stats?tab=its", "#/users", "#/tqc/exams", f"#/tqc/exam/{te}", "#/reports", "#/its", "#/its/s/1-1"],
    "student": ["#/", "#/tqc", "#/q/PY101", "#/its", "#/its/s/1-1", "#/its/exams", "#/its/m/MTA1", "#/tqc/exams", f"#/tqc/exam/{te}", f"#/tqc/exam/{te}/q/PY101", "#/reports", "#/its/results"],
}
USERS = {"admin": ("admin", "adminpw"), "teacher": ("teacher01", "teach123"), "student": ("stu001", "stud01")}
missing = {}
checks = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.dismiss())
    page.route("http://mock.supabase.test/**", backend.handle)
    page.goto(SITE + "#/login")
    page.evaluate("localStorage.clear(); localStorage.setItem('tqc-lang', 'ja')")
    page.reload()
    page.wait_for_selector("form.login-card")
    page.wait_for_timeout(500)
    checks.append(("登入頁變成日文", "ログイン" in page.inner_text("form.login-card") and "🌐 中文" in page.inner_text(".login-lang")))
    page.screenshot(path=f"{SHOTS}/ja_00_login.png")
    for role, routes in ROUTES.items():
        user, pw = USERS[role]
        page.goto(SITE + "#/login")
        page.evaluate("localStorage.removeItem('sb-mock-auth-token'); Object.keys(localStorage).filter(k => k.startsWith('sb-')).forEach(k => localStorage.removeItem(k))")
        page.reload()
        page.wait_for_selector("form.login-card")
        page.fill("input[autocomplete=username]", user)
        page.fill("input[type=password]", pw)
        page.click("button.btn.primary")
        page.wait_for_selector("text=ログアウト", timeout=15000)
        for r in routes:
            page.goto(SITE + r)
            page.wait_for_timeout(2200)
            got = page.evaluate("Array.from(window.__i18nMissing || [])")
            for m in got:
                missing.setdefault(m, f"{role} {r}")
            page.evaluate("window.__i18nMissing && window.__i18nMissing.clear()")
            name = re.sub(r"[^a-z0-9]+", "_", f"{role}{r}".lower())[:60]
            page.screenshot(path=f"{SHOTS}/ja_{name}.png")
            if role == "student" and r == "#/q/PY101":
                checks.append(("TQC 題目內容是日文", "プログラムを作成してください" in page.inner_text(".q-desc")))
            if role == "student" and r == "#/its/s/1-1":
                checks.append(("ITS 題目是日文", "次のプログラム" in page.inner_text(".its-q >> nth=0")))
                # 作答送出 → 看結果與解析
                for i in range(page.locator(".its-q").count()):
                    page.locator(".its-q").nth(i).locator(".its-opt").first.click()
                page.click(".its-submit-bar button.primary, button:has-text('まとめて送信')")
                page.wait_for_selector(".its-explain", timeout=15000)
                page.wait_for_timeout(1500)
                checks.append(("ITS 解析是日文", any("。" in t and ("です" in t or "ます" in t) for t in page.locator(".its-explain").all_inner_texts())))
                page.screenshot(path=f"{SHOTS}/ja_student_its_result.png", full_page=False)
            if role == "admin" and r == "#/admin/import":
                page.click("button:has-text('ITS 概念問題を読み込む')")
                page.wait_for_timeout(2500)
                page.screenshot(path=f"{SHOTS}/ja_admin_import_preview.png")
            if role == "teacher" and r == "#/stats":
                sel = page.locator("main select")
                if sel.count():
                    sel.first.select_option(index=1)
                    page.wait_for_timeout(1500)
            got = page.evaluate("Array.from(window.__i18nMissing || [])")
            for m in got:
                missing.setdefault(m, f"{role} {r}+")
            page.evaluate("window.__i18nMissing && window.__i18nMissing.clear()")
        page.click("button.logout")
    # 切回中文
    page.goto(SITE + "#/login")
    page.wait_for_selector("form.login-card")
    page.click(".lang-toggle")
    page.wait_for_timeout(500)
    checks.append(("可以切回中文", "帳號" in page.inner_text("form.login-card") and "🌐 日本語" in page.inner_text(".login-lang")))
    checks.append(("沒有前端錯誤", not errs))
    if errs:
        print(errs[:3])
    browser.close()

for name, ok in checks:
    print(("✓ " if ok else "✗ ") + name)
json.dump(missing, open("/tmp/i18n/missing.json", "w"), ensure_ascii=False, indent=1)
print(f"還沒翻的文字：{len(missing)} 筆 → /tmp/i18n/missing.json")
for k, v in list(missing.items())[:200]:
    print(f"  [{v}] {k!r}")
