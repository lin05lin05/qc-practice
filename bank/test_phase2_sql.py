"""Phase 2 資料庫函式測試（本機 Postgres + 模擬的 auth schema）
用法：python3 test_phase2_sql.py <dsn> <bank.json>
"""
import json
import random
import sys

import psycopg

from tqc_runner import normalize, run_user_code

dsn, bank_path = sys.argv[1], sys.argv[2]
bank = json.load(open(bank_path, encoding="utf-8"))
conn = psycopg.connect(dsn, autocommit=True)
ok_all = []


def check(name, cond):
    ok_all.append(bool(cond))
    print(("✓ " if cond else "✗ ") + name)


def as_user(uid):
    conn.execute("reset role")
    conn.execute("select set_config('test.uid', %s, false)", (uid or "",))
    conn.execute("set role authenticated")


def q(sql, *args):
    return conn.execute(sql, args).fetchall()


def expect_error(name, sql, *args, contains=""):
    try:
        conn.execute(sql, args)
        check(name, False)
    except psycopg.Error as e:
        check(name, contains in str(e))


# 建立管理員（模擬 002 bootstrap）
conn.execute("reset role")
admin = "00000000-0000-0000-0000-0000000000aa"
conn.execute("insert into auth.users (id, email) values (%s, 'admin@tqc.local')", (admin,))
conn.execute("insert into profiles (id, username, display_name, role) values (%s, 'admin', '管理員', 'admin')", (admin,))

# 匯入題庫
as_user(admin)
res = q("select import_bank(%s::jsonb)", json.dumps(bank))[0][0]
check(f"管理員匯入題庫 {res}", res["questions"] > 0)

# 帳號管理
t1 = q("select admin_create_user('teacher01', 'pass1234', '王老師', 'teacher')")[0][0]
t2 = q("select admin_create_user('teacher02', 'pass1234', '李老師', 'teacher')")[0][0]
check("管理員建立老師", t1 and t2)
conn.execute("reset role")
row = conn.execute("select email, encrypted_password = extensions.crypt('pass1234', encrypted_password), email_confirmed_at is not null, confirmation_token from auth.users where id=%s", (t1,)).fetchone()
check("auth.users 寫入正確（email、bcrypt 密碼、已啟用、token 欄位為空字串）", row == ("teacher01@tqc.local", True, True, ""))
idn = conn.execute("select provider, provider_id from auth.identities where user_id=%s", (t1,)).fetchone()
check("auth.identities 也一併建立", idn == ("email", str(t1)))

as_user(str(t1))
expect_error("老師不能建立老師帳號", "select admin_create_user('tx', 'pass1234', 'x', 'teacher')", contains="只能建立學生")
g = q("insert into groups (name, teacher_id) values ('三年一班', %s) returning id", t1)[0][0]
s1 = q("select admin_create_user('s001', 'stud01', '陳小明', 'student', %s)", g)[0][0]
s2 = q("select admin_create_user('S002', 'stud02', '林小華', 'student', %s)", g)[0][0]
s3 = q("select admin_create_user('s003', 'stud03', '黃小美', 'student')")[0][0]
check("老師建立學生並加入群組", q("select count(*) from group_members where group_id=%s", g)[0][0] == 2)
check("帳號自動轉小寫", q("select username from profiles where id=%s", s2)[0][0] == "s002")
expect_error("重複帳號會被擋下", "select admin_create_user('s001', 'stud01', '重複')", contains="已經有人使用")
expect_error("密碼太短會被擋下", "select admin_create_user('s009', '123', '短')", contains="至少要 6")
expect_error("帳號格式錯誤會被擋下", "select admin_create_user('王', '123456', '中文')", contains="格式不正確")

as_user(str(t2))
expect_error("其他老師不能重設別班學生密碼", "select admin_reset_password(%s, 'newpass')", s1, contains="沒有權限")
expect_error("其他老師不能刪除別班學生", "select admin_delete_user(%s)", s1, contains="沒有權限")
expect_error("其他老師不能把學生加進別人的群組", "insert into group_members values (%s, %s)", g, s3, contains="row-level security")

as_user(str(t1))
conn.execute("select admin_reset_password(%s, 'newpass1')", (s1,))
conn.execute("reset role")
check("老師重設自己學生的密碼", conn.execute("select encrypted_password = extensions.crypt('newpass1', encrypted_password) from auth.users where id=%s", (s1,)).fetchone()[0])

# 指派：第 1 類整個單元給群組、PY201 單題給 s3
as_user(str(t1))
u1 = q("select id from units where code='PY1'")[0][0]
q201 = q("select id from questions where code='PY201'")[0][0]
a1 = q("insert into assignments (teacher_id, unit_id, title) values (%s, %s, '第一類練習') returning id", t1, u1)[0][0]
conn.execute("insert into assignment_recipients (assignment_id, group_id) values (%s, %s)", (a1, g))
a2 = q("insert into assignments (teacher_id, question_id) values (%s, %s) returning id", t1, q201)[0][0]
conn.execute("insert into assignment_recipients (assignment_id, student_id) values (%s, %s)", (a2, s3))

as_user(str(s1))
tasks = q("select question_code, status from my_tasks()")
check(f"學生 s001 的任務是第 1 類 10 題（實際 {len(tasks)}）", len(tasks) == 10 and all(t[1] == "not_started" for t in tasks))
check("學生看不到沒指派的題目", q("select count(*) from questions where code='PY201'")[0][0] == 0)
check("學生讀不到隱藏測資表", q("select count(*) from test_cases where not is_sample")[0][0] == 0)
check("學生讀不到參考解答", q("select count(*) from question_solutions")[0][0] == 0)
as_user(str(s3))
check("學生 s003 只有 PY201", [t[0] for t in q("select question_code from my_tasks()")] == ["PY201"])
expect_error("學生不能對沒指派的題目提交", "select submit_attempt((select id from units limit 0), 'x', '[]'::jsonb)", contains="")

# 提交流程（用 Python 執行器產生實際輸出）
qbank = {x["code"]: x for x in bank["questions"]}


def submit(uid, code, src):
    as_user(str(uid))
    qid = q("select id from questions where code=%s", code)[0][0] if True else None
    cases = q("select id, input, files_before, files_after_names from get_submit_cases(%s)", qid)
    outs = []
    for cid, inp, fb, fa in cases:
        r = run_user_code(src, inp, qbank[code]["io_mode"], fb or {}, fa or [], "/tmp/tqc_t")
        outs.append({"test_case_id": str(cid), "stdout": r["stdout"], "stderr": r["stderr"],
                     "error_type": r["error_type"], "files": r["files"], "time_ms": 1})
    return q("select submit_attempt(%s, %s, %s::jsonb, %s)", qid, src, json.dumps(outs), ["no_input"])[0][0], len(cases)


as_user(str(s1))
qid101 = q("select id from questions where code='PY101'")[0][0]
n_cases = q("select count(*) from get_submit_cases(%s)", qid101)[0][0]
check(f"學生取得 PY101 的全部測資輸入（含隱藏，共 {n_cases} 筆）", n_cases == len(qbank["PY101"]["test_cases"]))
cols = [c.name for c in conn.execute("select * from get_submit_cases(%s)", (qid101,)).description]
check("提交用的測資不含預期輸出", "expected_output" not in cols)

hard = "print('|   85     4|')\nprint('|  299   478|')\nprint('|85    4    |')\nprint('|299   478  |')\n"
r, n = submit(s1, "PY101", hard)
check(f"寫死輸出：範例會過但隱藏測資擋下（{r['passed_count']}/{r['total_count']}）", not r["io_passed"] and r["passed_count"] == 1)
check("回傳結果不洩漏隱藏測資的輸出內容", all(set(x) == {"test_case_id", "is_sample", "passed"} for x in r["results"]))

r, n = submit(s1, "PY101", qbank["PY101"]["solution"]["code"])
check(f"正確程式全部通過（{r['passed_count']}/{r['total_count']}）", r["io_passed"] and r["passed_count"] == n)
as_user(str(s1))
check("全部測資通過後直接變成已完成", r.get("status") == "completed" and q("select status from question_progress where question_id=%s", qid101)[0][0] == "completed")
r, n = submit(s1, "PY101", "print('oops')")
as_user(str(s1))
check("已完成後再提交失敗，仍維持已完成", not r["io_passed"] and q("select status from question_progress where question_id=%s", qid101)[0][0] == "completed")
check("學生讀得到自己的提交紀錄", q("select count(*) from submissions")[0][0] == 3)

# 其他題型：tokens 比對、互動式、各題參考解答都能通過
for code in ["PY102", "PY104"]:
    r, n = submit(s1, code, qbank[code]["solution"]["code"])
    check(f"{code} 參考解答透過伺服器比對通過", r["io_passed"])

as_user(str(s2))
conn.execute("select save_draft(%s, 'print(1)')", (qid101,))
check("草稿自動儲存，狀態變為進行中", q("select status, draft_code from question_progress where question_id=%s", qid101)[0] == ("in_progress", "print(1)"))
as_user(str(s3))
conn.execute("select save_draft(%s, 'hack')", (qid101,))
check("沒指派的題目不會存草稿", q("select count(*) from question_progress")[0][0] == 0)

as_user(str(t1))
prog = {row[1]: row for row in q("select * from assignment_progress(%s)", a1)}
check("老師看指派進度：s001 完成 3 題", prog["s001"][3:7] == (10, 3, 0, 0))
check("老師看指派進度：s002 進行中 1 題", prog["s002"][3:7] == (10, 0, 0, 1))
check("老師看得到學生提交的程式碼", q("select count(*) from submissions where student_id=%s", s1)[0][0] >= 5)
as_user(str(t2))
expect_error("其他老師看不到別人的指派進度", "select * from assignment_progress(%s)", a1, contains="沒有權限")

# ── Phase 3：批改 ──
as_user(str(t2))
expect_error("其他老師不能批改別班學生", "select review_question(%s, %s, 'approved')", s1, qid101, contains="沒有權限")
as_user(str(t1))
conn.execute("select review_question(%s, %s, 'needs_revision', '第 3 行可以用迴圈改寫')", (s1, qid101))
as_user(str(s1))
row = q("select status, review, teacher_comment from question_progress where question_id=%s", qid101)[0]
check("批改「需修改」：學生該題回到進行中並看得到評語", row == ("in_progress", "needs_revision", "第 3 行可以用迴圈改寫"))
t = [r for r in q("select question_code, status, review, has_comment from my_tasks()") if r[0] == "PY101"][0]
check("my_tasks 回傳批改狀態與是否有評語", t[2] == "needs_revision" and t[3] is True)
expect_error("學生不能自己批改", "select review_question(%s, %s, 'approved')", s1, qid101, contains="沒有權限")
r, n = submit(s1, "PY101", qbank["PY101"]["solution"]["code"])
as_user(str(s1))
row = q("select status, review from question_progress where question_id=%s", qid101)[0]
check("學生修改後重新提交通過：回到已完成、批改狀態重設為未批改", row == ("completed", "unreviewed"))
as_user(str(t1))
conn.execute("select review_question(%s, %s, 'approved', '很好')", (s1, qid101))
check("老師批改「通過」", q("select review, status from question_progress where student_id=%s and question_id=%s", s1, qid101)[0] == ("approved", "completed"))
expect_error("沒作答的題目不能批改", "select review_question(%s, (select id from questions where code='PY110'), 'approved')", s1, contains="還沒有作答")

# ── Phase 4：統計 ──
as_user(str(t1))
st = {(str(r[0]), str(r[1])): r for r in q("select * from submission_stats()")}
row = st.get((str(s1), str(qid101)))
check(f"統計：s001 在 PY101 的提交次數與首次是否通過（{row[2] if row else None} 次）", row and row[2] >= 4 and row[3] is False and row[4] is True)
as_user(str(t2))
check("其他老師的統計看不到別班學生", all(str(k[0]) != str(s1) for k in [(r[0],) for r in q("select * from submission_stats()")]))
as_user(str(s1))
expect_error("學生不能查看統計", "select * from submission_stats()", contains="只有老師")

# ── 問題回報 ──
as_user(str(s1))
conn.execute("insert into reports (reporter_id, question_id, category, message) values (%s, %s, '測資或答案', '範例輸出好像少一個空格')", (s1, qid101))
expect_error("不能冒用別人名義回報", "insert into reports (reporter_id, category, message) values (%s, '其他', 'x')", t1, contains="row-level security")
expect_error("回報時不能自己填管理員回覆", "insert into reports (reporter_id, category, message, admin_reply) values (%s, '其他', 'x', '已修正')", s1, contains="row-level security")
as_user(str(s3))
check("學生看不到別人的回報", q("select count(*) from reports")[0][0] == 0)
as_user(str(t1))
check("老師也看不到學生的回報（只有管理員看得到）", q("select count(*) from reports")[0][0] == 0)
conn.execute("update reports set status='resolved'")
as_user(admin)
check("管理員看得到全部回報，老師改不了狀態", q("select status from reports")[0][0] == "open")
conn.execute("update reports set status='resolved', admin_reply='已修正範例輸出', handled_by=%s", (admin,))
as_user(str(s1))
check("回報者看到管理員回覆與處理狀態", q("select status, admin_reply from reports")[0] == ("resolved", "已修正範例輸出"))

as_user(str(t1))
conn.execute("select admin_delete_user(%s)", (s2,))
conn.execute("reset role")
check("刪除學生帳號（連同資料）", conn.execute("select count(*) from auth.users where id=%s", (s2,)).fetchone()[0] == 0
      and conn.execute("select count(*) from question_progress where student_id=%s", (s2,)).fetchone()[0] == 0)

# 伺服器端比對與 Python 規則一致（隨機字串）
random.seed(1)
alphabet = ["a", "b", " ", "  ", "\t", "\n", "\r\n", "\r", "x y", "\n\n", " \n"]
mismatch = 0
for _ in range(3000):
    s = "".join(random.choice(alphabet) for _ in range(random.randint(0, 12)))
    for mode in ("normalized", "strict", "tokens"):
        db = conn.execute("select tqc_normalize(%s, %s::compare_mode)", (s, mode)).fetchone()[0]
        if db != normalize(s, mode):
            mismatch += 1
            if mismatch < 4:
                print("   差異:", repr(s), mode, repr(db), repr(normalize(s, mode)))
check("tqc_normalize 與 Python normalize 9000 組比對一致", mismatch == 0)

print(f"\n{sum(ok_all)}/{len(ok_all)} 通過")
sys.exit(0 if all(ok_all) else 1)
