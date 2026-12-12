"""端對端測試（不需真的 Supabase）：攔截 Supabase API，用題庫 JSON 假裝資料庫回應。
用法：先以 VITE_SUPABASE_URL=http://mock.supabase.test 建置並在 4173 埠提供網站，再執行本檔。
"""
import json
import sys
import time
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

BANK = {"units": [], "questions": []}
for path in sys.argv[1].split(","):
    part = json.load(open(path, encoding="utf-8"))
    BANK["units"] += part["units"]
    BANK["questions"] += part["questions"]
SHOTS = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
N_Q = len(BANK["questions"])
UNITS = [{"id": u["code"], "code": u["code"], "title": u["title"], "description": None, "sort_order": u["sort_order"]} for u in BANK["units"]]
QUESTIONS = [{"id": q["code"], "unit_id": q["unit_code"], "code": q["code"], "title": q["title"], "description_md": q["description_md"],
              "input_spec": q["input_spec"], "output_spec": q["output_spec"], "io_mode": q["io_mode"], "sort_order": q["sort_order"],
              "is_published": True} for q in BANK["questions"]]
TESTS = [{"id": f"{q['code']}-{i}", "question_id": q["code"], **tc} for q in BANK["questions"] for i, tc in enumerate(q["test_cases"])]
SOLS = {q["code"]: {"question_id": q["code"], **q["solution"]} for q in BANK["questions"]}
USER = {"id": "u-admin", "aud": "authenticated", "role": "authenticated", "email": "admin@tqc.local"}
PROFILE = {"id": "u-admin", "username": "admin", "display_name": "測試管理員", "role": "admin"}


session = {"access_token": "x", "refresh_token": "y", "token_type": "bearer", "expires_in": 3600,
           "expires_at": int(time.time()) + 3600, "user": USER}


def eqs(qs):
    return {k: v[0][3:] for k, v in qs.items() if v[0].startswith("eq.")}


def handle(route):
    req = route.request
    u = urlparse(req.url)
    qs = parse_qs(u.query)
    single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
    table = u.path.split("/rest/v1/")[-1] if "/rest/v1/" in u.path else None
    if "/auth/v1/token" in u.path:
        return route.fulfill(json=session)
    if "/auth/v1/" in u.path:
        return route.fulfill(json=USER)
    rows = []
    if table == "profiles":
        rows = [PROFILE]
    elif table == "units":
        rows = UNITS
    elif table == "questions":
        rows = QUESTIONS
    elif table == "test_cases":
        rows = TESTS
    elif table == "question_solutions":
        rows = list(SOLS.values())
    elif table == "rpc/import_bank":
        return route.fulfill(json={"units": 3, "questions": 30, "test_cases": 119})
    f = eqs(qs)
    for k, v in f.items():
        rows = [r for r in rows if str(r.get(k)).lower() == v.lower()]
    if single:
        if rows:
            return route.fulfill(json=rows[0])
        return route.fulfill(status=406, json={"code": "PGRST116", "message": "no rows"})
    return route.fulfill(json=rows)



results = []
def check(name, ok):
    results.append(ok)
    print(("✓ " if ok else "✗ ") + name)

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("http://mock.supabase.test/**", handle)
    # 登入
    page.goto("http://localhost:4173/#/login")
    page.fill("input[autocomplete=username]", "admin")
    page.fill("input[type=password]", "secret")
    page.click("button.btn.primary")
    page.wait_for_selector("text=登出")
    page.goto("http://localhost:4173/#/bank")
    page.wait_for_selector("text=第1類：基本程式設計")
    page.click("text=第1類：基本程式設計")
    check("題庫列表顯示單元與題目", page.locator("text=整數格式化輸出").count() == 1)
    page.screenshot(path=f"{SHOTS}/01_bank.png")

    # 題目頁：先寫錯
    page.goto("http://localhost:4173/#/q/PY101")
    page.wait_for_selector("text=Python 已就緒", timeout=60000)
    check("Python 執行環境載入", True)

    def set_code(code):
        page.click(".cm-content")
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        page.keyboard.insert_text(code)

    set_code("a=input()\nb=input()\nc=input()\nd=input()\nprint('|{:>5s} {:>5s}|'.format(a,b))\nprint('|{:>5s} {:>5s}|'.format(c,d))\n")
    page.click("text=✔ 執行範例測資")
    page.wait_for_selector(".case.bad", timeout=20000)
    check("輸出不完整時判定不一致", page.locator(".case.bad").count() >= 1)
    check("diff 標出不一致的行", page.locator("text=第 3 行開始不一致").count() == 1)
    page.screenshot(path=f"{SHOTS}/02_wrong.png")

    # 寫死輸出：範例會過（隱藏測資在 Phase 2 擋），確認提醒文字出現
    page.click("text=參考解答（老師專用）")
    check("參考解答標示僅供參考", page.locator("text=此解答僅為其中一種解題方式").count() >= 1)
    page.click("text=載入到編輯器試跑")
    time.sleep(0.3)
    check("載入解答後編輯器畫面同步更新", "{:<5s}" in page.inner_text(".cm-content"))
    page.click("text=✔ 執行範例測資")
    page.wait_for_selector(".pass-line", timeout=20000)
    check("正確程式通過並顯示通過訊息", "範例測資通過" in page.inner_text(".pass-line"))
    page.screenshot(path=f"{SHOTS}/03_pass.png")

    # 自訂輸入
    page.click("text=自訂輸入 / 輸出")
    page.fill(".custom-io textarea", "1\n22\n333\n4444")
    page.click("text=▶ 自訂輸入執行")
    page.wait_for_function("document.querySelector('pre.io.out').innerText.includes('4444')", timeout=20000)
    check("自訂輸入執行", "|    1    22|" in page.inner_text("pre.io.out"))

    # 無窮迴圈 → 逾時後可以繼續使用
    set_code("while True:\n    pass\n")
    page.click("text=✔ 執行範例測資")
    page.wait_for_selector("text=執行超過 5 秒被中止", timeout=20000, state="attached")
    check("無窮迴圈 5 秒後中止", True)
    set_code("print('ok')\n")
    page.click("text=▶ 自訂輸入執行")
    page.wait_for_function("document.querySelector('pre.io.out') && document.querySelector('pre.io.out').innerText.trim()==='ok'", timeout=60000)
    check("逾時後 Worker 重建、可再次執行", True)

    # 草稿保存
    page.reload()
    page.wait_for_selector(".cm-content")
    time.sleep(0.5)
    check("重新整理後草稿還在", "print('ok')" in page.inner_text(".cm-content"))

    # 第 3 類 tokens 比對題
    page.goto("http://localhost:4173/#/q/PY309")
    page.wait_for_selector("text=Python 已就緒", timeout=60000)
    set_code("t=eval(input())\ny=eval(input())\nm=eval(input())\nprint('Month    Amount')\nfor i in range(1,m+1):\n    t+=t*y/1200\n    print('%3d     %.2f'%(i,t))\n")
    page.click("text=✔ 執行範例測資")
    page.wait_for_selector(".pass-line", timeout=20000)
    check("PY309 用空白取代 Tab 也能通過（忽略空白比對）", True)

    # 互動式題目：用參考解答跑 PY609、PY610
    for code in ("PY609", "PY610", "PY708"):
        page.goto(f"http://localhost:4173/#/q/{code}")
        page.wait_for_selector("text=Python 已就緒", timeout=60000)
        check(f"{code} 顯示互動式輸入說明", page.locator("text=互動式輸入").count() >= 1)
        page.click("text=參考解答（老師專用）")
        page.click("text=載入到編輯器試跑")
        page.click("text=✔ 執行範例測資")
        page.wait_for_selector(".pass-line", timeout=20000)
        check(f"{code} 參考解答通過（提示字＋輸入回顯）", True)
    page.screenshot(path=f"{SHOTS}/05_interactive.png")

    # 第 9 類檔案題：範例顯示檔案內容，參考解答以「全部測資（含隱藏）」通過
    for code in ("PY901", "PY905", "PY910"):
        page.goto(f"http://localhost:4173/#/q/{code}")
        page.wait_for_selector("text=Python 已就緒", timeout=60000)
        page.click("text=參考解答（老師專用）")
        page.click("text=載入到編輯器試跑")
        page.click("text=✔ 全部測資（含隱藏）")
        page.wait_for_selector(".pass-line", timeout=30000)
        check(f"{code} 檔案題參考解答通過全部測資", "全部測資通過" in page.inner_text(".pass-line"))
    check("PY910 範例顯示 read.dat 內容", page.locator("text=檔案 read.dat").count() >= 1)
    page.screenshot(path=f"{SHOTS}/06_file.png")

    # 匯入頁
    page.goto("http://localhost:4173/#/admin/import")
    page.click("text=載入 第 1～3 類（30 題）")
    page.wait_for_selector("text=匯入前預覽")
    check("匯入預覽辨識出 30 題已存在（更新）", "更新題目：30 題" in page.inner_text("body"))
    page.click("text=載入 第 4～6 類（30 題）")
    page.wait_for_function("document.body.innerText.includes('PY610')", timeout=10000)
    check("第 4～6 類可從匯入頁載入", True)
    page.click("text=確認匯入")
    page.wait_for_selector("text=匯入完成")
    check("匯入完成訊息", True)
    page.screenshot(path=f"{SHOTS}/04_import.png")

    check("頁面沒有 JavaScript 錯誤", not errors)
    if errors:
        print(errors)
    browser.close()

print(f"\n{sum(results)}/{len(results)} 通過")
sys.exit(0 if all(results) else 1)
