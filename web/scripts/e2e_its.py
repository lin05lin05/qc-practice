"""ITS 觀念挑戰題端對端測試：真的前端 + 本機 Postgres（RLS 與 RPC 都是真的）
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
sec11 = [x for x in bank["questions"] if x["section_code"] == "1-1" and not x.get("exam_only")]
m1 = next(e for e in bank["exams"] if e["code"] == "M1")
byc = {x["code"]: x for x in bank["questions"]}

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

    def menu(sel):
        """打開左上角列表，再點選單項目"""
        if not page.locator("nav.side.open").count():
            page.click(".menu-toggle")
            page.wait_for_selector("nav.side.open")
        page.click(sel)

    def logout():
        page.click("button:text-is('登出')")
        page.wait_for_selector("form.login-card", timeout=10000)

    # ── 管理員：網站名稱、匯入 ITS、建老師 ──
    page.goto(SITE + "#/login")
    page.wait_for_selector("form.login-card")
    check("登入頁顯示新網站名稱「程式訓練基地」", page.locator("h1:text-is('程式訓練基地')").count() == 1 and "程式訓練基地" in page.title())
    page.screenshot(path=f"{SHOTS}/its_00_login.png")
    login("admin", "adminpw")
    page.goto(SITE + "#/admin/import")
    page.click("text=載入 ITS 觀念題")
    page.wait_for_selector("text=ITS 匯入前預覽")
    check("ITS 匯入預覽：15 個小節、153 題、4 回模擬試題", "15 個小節、153 題" in page.inner_text(".its-import-preview") and "4 回模擬試題" in page.inner_text(".its-import-preview"))
    page.click("text=確認匯入 ITS 題目")
    page.wait_for_selector("text=ITS 匯入完成", timeout=20000)
    check("管理員匯入 ITS 題庫", True)
    page.click("text=載入 MTA 模擬題")
    page.wait_for_selector("text=ITS 匯入前預覽", timeout=10000)
    check("MTA 預覽：136 題、8 回", "136 題" in page.inner_text(".its-import-preview") and "8 回模擬試題" in page.inner_text(".its-import-preview"))
    page.click("text=確認匯入 ITS 題目")
    page.wait_for_selector("text=136 題、8 回模擬試題", timeout=20000)
    check("匯入 MTA 模擬題", True)
    page.goto(SITE + "#/its")
    page.wait_for_selector(".its-sec", timeout=10000)
    side = page.inner_text("nav.side")
    check("管理員選單的題庫和老師一樣（題目預覽、模擬試題）", "題目預覽" in side and "模擬試題" in side and page.locator(".its-sec").count() == 15)
    check("管理員在題目預覽頁有「修改題目」按鈕", page.locator("text=✏️ 修改題目／上下架").count() == 1)
    page.screenshot(path=f"{SHOTS}/its_11_admin_bank.png")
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
    check("老師選單有 ITS 指派與 ITS 成績", page.locator("nav.side >> text=ITS 成績").count() == 1 and page.locator("nav.side a[href='#/its/assign']").count() == 1)
    page.goto(SITE + "#/users")
    page.wait_for_selector("text=建立班級")
    page.fill(".class-form input[placeholder^='例：七年一班']", "三年一班")
    page.fill(".class-form input[placeholder^='例：c701']", "s0")
    page.fill(".class-form label:has-text('統一密碼') input", "stud01")
    page.fill(".class-form textarea", "陳小明\n林小華")
    page.click("text=建立班級與帳號")
    page.wait_for_selector("text=已建立班級「三年一班」與 2 個帳號", timeout=20000)
    # 指派 ITS：1-1 給全班、模擬試題 M1 給陳小明
    menu("nav.side a[href='#/its/assign']")
    page.wait_for_selector("text=新增指派", timeout=10000)
    page.check(".its-pick label:has-text('判斷變數的資料型別') input")
    page.check(".its-pick label:has-text('運算子的優先順序') input")
    page.check(".its-pick label:has-text('常用內建模組') input")
    page.check("label:has-text('三年一班') input")
    page.fill("input[placeholder^='指派名稱']", "第一週觀念")
    page.click("text=確認指派")
    page.wait_for_selector("text=已建立 3 項 ITS 指派", timeout=10000)
    page.check("text=模擬試題（單元混合）")
    page.check("label:has-text('M1') input")
    page.check("label:has-text('MTA1') input")
    page.uncheck("label:has-text('三年一班') input")
    page.click("summary:has-text('或個別選擇學生')")
    page.check("label:has-text('陳小明') input")
    page.click("text=確認指派")
    page.wait_for_selector("text=已建立 2 項 ITS 指派", timeout=10000)
    page.wait_for_function("document.querySelectorAll('main .data-table > tbody > tr.clickable').length === 5", timeout=10000)
    # 不准重複指派：陳小明已經有 M1、MTA1 → 不再列出；全班已經有 1-1 → 不再列出
    check("已指派給陳小明的模擬試題不再列出", page.locator(".assign-form label:has-text('M1 ')").count() == 0
          and page.locator(".assign-form label:has-text('MTA1')").count() == 0 and page.locator(".assign-form label:has-text('M2')").count() == 1)
    page.uncheck("label:has-text('陳小明') input")
    page.check("label:has-text('三年一班') input")
    page.check("text=單元小節")
    check("已指派給全班的小節不再列出，其他小節照常", page.locator(".its-pick label:has-text('判斷變數的資料型別')").count() == 0
          and page.locator(".its-pick label:has-text('型別轉換')").count() == 1 and page.locator(".assign-dup-note").count() == 1)
    page.uncheck("label:has-text('三年一班') input")
    check("老師建立 ITS 指派：3 個小節（班級）＋模擬試題（個別學生）", "0 / 2" in page.inner_text("main") and "0 / 1" in page.inner_text("main"))
    page.screenshot(path=f"{SHOTS}/its_08_assign.png", full_page=True)
    # 老師預覽：可作答看解析，但不留紀錄
    page.goto(SITE + "#/its/s/1-2")
    page.wait_for_selector(".its-q", timeout=10000)
    page.locator(".its-q >> nth=0").locator(".its-opt >> nth=0").click()
    fs = page.evaluate("parseFloat(getComputedStyle(document.querySelector('.its-stem')).fontSize)")
    check(f"ITS 題目字體放大（{fs}px）", fs >= 19)
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=10000)
    check("老師預覽送出後看到解析", page.locator(".its-explain").count() == len([x for x in bank["questions"] if x["section_code"] == "1-2" and not x.get("exam_only")]))
    logout()

    # ── 學生：首頁導覽、做 1-1（故意錯 2 題）──
    login("s001", "stud01")
    check("學生選單：首頁、TQC 實戰工坊、ITS 觀念挑戰題", [t.strip() for t in page.locator("nav.side .side-title").all_inner_texts()] == ["TQC 實戰工坊", "ITS 觀念挑戰題"] and page.locator("nav.side >> text=首頁").count() == 1)
    page.wait_for_selector(".student-home .its-assigned", timeout=10000)
    check("學生首頁就看得到未完成的 ITS 指派（5 項）", page.locator(".student-home .its-assigned-list li").count() == 5)
    check("ITS 前面沒有糰子圖示", "🍡" not in page.inner_text("nav.side") and "🎯" not in page.inner_text("nav.side"))
    menu("nav.side >> text=指派與單元練習")
    page.wait_for_selector(".its-sec", timeout=10000)
    page.wait_for_selector(".its-assigned-list li", timeout=10000)
    check("學生看到老師指派 5 項（都未完成）", page.locator(".its-assigned-list li").count() == 5 and "還有 5 項沒完成" in page.inner_text(".its-assigned"))
    check("學生只看到老師指派的 3 個小節（沒指派的單元不會出現）", page.locator(".its-sec").count() == 3 and page.locator(".its-domain").count() == 2 and page.locator(".its-sec:has-text('if / elif')").count() == 0)
    page.goto(SITE + "#/its/s/2-1")
    page.wait_for_selector(".empty-state, .center-msg", timeout=10000)
    check("直接輸入網址也做不了沒指派的小節", page.locator(".its-q").count() == 0)
    page.goto(SITE + "#/its")
    page.wait_for_selector(".its-sec", timeout=10000)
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
    check("完成 1-1 後指派變成已完成", "還有 4 項沒完成" in page.inner_text(".its-assigned") and page.locator(".its-assigned-list li.done:has-text('第一週觀念')").count() == 1)
    check("小節卡片顯示最佳成績", f"最佳 {len(sec11) - 2}/{len(sec11)}" in page.inner_text(".its-sec:has-text('判斷變數的資料型別')"))
    # 再做一節（6-1 全部不答）→ 留錯題給老師看
    page.goto(SITE + "#/its/s/6-1")
    page.wait_for_selector(".its-q", timeout=10000)
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=10000)
    n61 = len([x for x in bank["questions"] if x["section_code"] == "6-1" and not x.get("exam_only")])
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
    # 模擬試題 M1：從側邊選單進入、倒數計時、單元混合、整份送出
    menu("nav.side >> text=模擬試題")
    page.wait_for_selector(".its-sec", timeout=10000)
    check("模擬試題只列出老師指派的 2 回（ITS 第 1 回、MTA 模擬題 1）", page.locator(".its-sec").count() == 2)
    page.locator(".its-sec:has-text('第 1 回') >> text=開始作答").click()
    page.wait_for_selector(".its-timer", timeout=10000)
    page.wait_for_selector(".its-q", timeout=10000)
    check(f"M1 共 {len(m1['question_codes'])} 題、有倒數計時 40 分鐘", page.locator(".its-q").count() == len(m1["question_codes"]) and ("39:" in page.inner_text(".tasks-head .its-timer") or "40:" in page.inner_text(".tasks-head .its-timer")))
    doms = {page.locator(".its-q").nth(i).locator(".muted.small").first.inner_text().split("-")[0] for i in range(len(m1["question_codes"]))}
    check(f"單元混合：出現單元 {sorted(doms)}", len(doms) == 6)
    for i, code in enumerate(m1["question_codes"]):
        for a in byc[code]["answer"]:
            page.locator(".its-q").nth(i).locator(".its-opt").nth(a).click()
    page.screenshot(path=f"{SHOTS}/its_09_exam.png")
    page.click("text=📮 全部送出")
    page.wait_for_selector(".its-banner", timeout=15000)
    check(f"模擬試題全對 {len(m1['question_codes'])}/{len(m1['question_codes'])}", page.locator(".its-q.its-right").count() == len(m1["question_codes"]) and page.locator(".its-timer").count() == 0)
    page.goto(SITE + "#/its")
    page.wait_for_selector(".its-assigned", timeout=10000)
    check("做完 1-1、6-1、模擬試題後剩 1-3 與 MTA 模擬題 1 未完成", "還有 2 項沒完成" in page.inner_text(".its-assigned"))
    page.goto(SITE + "#/its/m/MTA1")
    page.wait_for_selector(".its-q", timeout=15000)
    check("學生可以作答老師指派的 MTA 模擬題 1（87 題、不限時）", page.locator(".its-q").count() == 87 and page.locator(".its-timer").count() == 0)
    page.locator(".its-q >> nth=1").scroll_into_view_if_needed()
    page.screenshot(path=f"{SHOTS}/its_10_mta.png")
    logout()

    # ── 老師：看成績 ──
    login("teacher01", "teach123")
    menu("nav.side >> text=ITS 成績")
    page.wait_for_selector(".its-matrix", timeout=10000)
    row = page.inner_text(".its-matrix tr:has-text('陳小明')")
    check("成績矩陣：陳小明 1-1 最佳 5/7、6-1 為 0 分、M1 滿分", f"{len(sec11) - 2}/{len(sec11)}" in row and f"0/{n61}" in row and "25/25" in row)
    check("林小華還沒做（15 小節＋12 回模擬試題全部 —）", page.locator(".its-matrix tr:has-text('林小華') td.cell-its.muted").count() == 27)
    check("最常錯的題目列出 6-1 的題目", page.locator("section.card:has-text('最常錯的題目') >> text=6-1-01").count() == 1)
    page.screenshot(path=f"{SHOTS}/its_05_teacher.png", full_page=True)
    page.select_option(".inline-form select >> nth=1", label="陳小明（s001）")
    page.wait_for_selector("text=陳小明 的錯題本", timeout=10000)
    check(f"學生錯題本 {n61} 題", page.locator("section.card:has-text('的錯題本') table >> nth=0").locator("tbody tr").count() == n61)
    check("作答紀錄 4 筆（含錯題再考、模擬試題）", page.locator("section.card:has-text('作答紀錄') table >> nth=1").locator("tbody tr").count() == 4 and page.locator("text=模擬試題 >> visible=true").count() >= 1
          and page.locator("text=錯題再考 >> visible=true").count() >= 1)
    page.screenshot(path=f"{SHOTS}/its_06_teacher_student.png", full_page=True)
    page.locator(".its-matrix td.cell-its.clickable >> nth=0").click()
    page.wait_for_selector(".its-banner", timeout=10000)
    check("老師點格子看到學生該次作答詳解", "陳小明 的作答" in page.inner_text(".its-banner") and page.locator(".its-explain").count() == len(sec11))
    with page.expect_download(timeout=30000) as dl:
        page.goto(SITE + "#/stats?tab=its")
        page.wait_for_selector(".its-matrix", timeout=10000)
        page.click("text=⬇ 匯出 Excel")
    path = f"{SHOTS}/its.xlsx"
    dl.value.save_as(path)
    import openpyxl
    wb = openpyxl.load_workbook(path)
    check(f"ITS 成績 Excel：{wb.sheetnames}", wb.sheetnames == ["最佳成績", "作答紀錄"])

    menu("nav.side a[href='#/its/assign']")
    page.wait_for_selector("main .data-table", timeout=10000)
    page.wait_for_function("document.querySelector('main').innerText.includes('1 / 2') && document.querySelector('main').innerText.includes('1 / 1')", timeout=10000)
    check("ITS 指派完成狀況：1-1 完成 1/2、M1 完成 1/1", True)
    page.locator("main .data-table > tbody > tr.clickable:has-text('1-1 判斷變數的資料型別')").click()
    check("展開指派看到每位學生狀態", page.locator("tr.sub-row >> text=未完成").count() == 1 and page.locator("tr.sub-row >> text=已完成").count() == 1)
    logout()
    login("admin", "adminpw")
    # ── 管理員：處理 ITS 回報、修改題目 ──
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
