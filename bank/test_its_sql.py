"""ITS 觀念題資料庫測試（本機 Postgres + 模擬的 auth schema）
用法：python3 test_its_sql.py <dsn> <its.json>
"""
import json
import sys

import psycopg

dsn, bank_path = sys.argv[1], sys.argv[2]
bank = json.load(open(bank_path, encoding="utf-8"))
conn = psycopg.connect(dsn, autocommit=True)
ok_all = []


def check(name, cond):
    ok_all.append(bool(cond))
    print(("✓ " if cond else "✗ ") + name)


def as_user(uid):
    conn.execute("reset role")
    conn.execute("select set_config('test.uid', %s, false)", (str(uid) if uid else "",))
    conn.execute("set role authenticated")


def q(sql, *args):
    return conn.execute(sql, args).fetchall()


def expect_error(name, sql, *args, contains=""):
    try:
        conn.execute(sql, args)
        check(name, False)
    except psycopg.Error as e:
        check(name, contains in str(e))


conn.execute("reset role")
admin = "00000000-0000-0000-0000-0000000000aa"
conn.execute("insert into auth.users (id, email) values (%s, 'admin@tqc.local')", (admin,))
conn.execute("insert into profiles (id, username, display_name, role) values (%s, 'admin', '管理員', 'admin')", (admin,))

as_user(admin)
t1 = q("select admin_create_user('tea1', 'pass1234', '王老師', 'teacher')")[0][0]
t2 = q("select admin_create_user('tea2', 'pass1234', '李老師', 'teacher')")[0][0]
res = q("select its_import(%s::jsonb)", json.dumps(bank))[0][0]
check(f"管理員匯入 ITS 題庫 {res}", res == {"sections": 15, "questions": len(bank["questions"]), "exams": 4})
res2 = q("select its_import(%s::jsonb)", json.dumps(bank))[0][0]
check("重複匯入不會多出題目（以題號更新）", q("select count(*) from its_questions")[0][0] == len(bank["questions"]))

as_user(t1)
s1 = q("select admin_create_user('stu1', 'pass1234', '小明', 'student')")[0][0]
expect_error("老師不能匯入 ITS", "select its_import(%s::jsonb)", json.dumps(bank), contains="只有管理員")
check("老師可以讀答案（批改／預覽用）", q("select count(*) from its_answers")[0][0] == len(bank["questions"]))
expect_error("老師不能記錄作答", "select its_submit(null, 'normal', '{}'::jsonb)", contains="只有學生")
as_user(t2)
s2 = q("select admin_create_user('stu2', 'pass1234', '小華', 'student')")[0][0]

# 學生：還沒指派前看不到任何 ITS 題目
as_user(s1)
check("沒有指派時學生看不到 ITS 題目與模擬試題", q("select count(*) from its_questions")[0][0] == 0 and q("select count(*) from its_exams")[0][0] == 0)
sec_any = q("select id from its_sections where code = '1-1'")[0][0]
expect_error("沒有指派的小節不能送出", "select its_submit(%s, 'normal', '{\"00000000-0000-0000-0000-000000000001\": [0]}'::jsonb)", sec_any, contains="沒有指派")
# 老師把所有小節與模擬試題 M1 指派給小明
as_user(t1)
for (sid,) in q("select id from its_sections"):
    aid = q("insert into its_assignments (teacher_id, section_id) values (%s, %s) returning id", t1, sid)[0][0]
    conn.execute("insert into its_assignment_recipients (assignment_id, student_id) values (%s, %s)", (aid, s1))
aid = q("insert into its_assignments (teacher_id, exam_id) values (%s, (select id from its_exams where code = 'M1')) returning id", t1)[0][0]
conn.execute("insert into its_assignment_recipients (assignment_id, student_id) values (%s, %s)", (aid, s1))
as_user(s1)
m1_x = sum(1 for c in next(e for e in bank["exams"] if e["code"] == "M1")["question_codes"] if "-X" in c)
n_practice = sum(1 for x in bank["questions"] if not x.get("exam_only"))
check(f"指派後學生看得到練習題 {n_practice} 題＋M1 的考卷專用題 {m1_x} 題", q("select count(*) from its_questions")[0][0] == n_practice + m1_x)
check("學生只看得到被指派的模擬試題 M1", [r[0] for r in q("select code from its_exams")] == ["M1"])
check("學生讀不到答案表", q("select count(*) from its_answers")[0][0] == 0)
expect_error("學生不能自己寫作答紀錄", "insert into its_attempts (student_id, question_ids, answers, correct_ids, score, total) values (%s, '{}', '{}', '{}', 9, 9)", s1, contains="permission")
expect_error("學生不能改錯題狀態", "insert into its_question_state (student_id, question_id, last_correct) select %s, id, true from its_questions limit 1", s1, contains="permission")

sec = q("select id from its_sections where code = '1-1'")[0][0]
qs = [x for x in bank["questions"] if x["section_code"] == "1-1" and not x.get("exam_only")]
ids = {x["code"]: q("select id from its_questions where code = %s", x["code"])[0][0] for x in qs}
# 前兩題故意答錯，其他答對
payload = {}
for i, x in enumerate(qs):
    ans = x["answer"]
    payload[str(ids[x["code"]])] = ([(ans[0] + 1) % len(x["options"])] if i < 2 else ans)
r = q("select its_submit(%s, 'normal', %s::jsonb)", sec, json.dumps(payload))[0][0]
check(f"送出 1-1：{r['score']}/{r['total']}（應為 {len(qs) - 2}/{len(qs)}）", r["score"] == len(qs) - 2 and r["total"] == len(qs))
check("回傳每題的正解與解析", all("explanation" in x and "answer" in x for x in r["results"]) and r["results"][0]["explanation"])
check("錯題本有 2 題", q("select count(*) from its_question_state where student_id = %s and not last_correct", s1)[0][0] == 2)

# 多選題：選項順序不同也算對、少選算錯
mq = next(x for x in bank["questions"] if x["qtype"] == "multi" and x["section_code"] != "1-1" and not x.get("exam_only"))
mid = str(q("select id from its_questions where code = %s", mq["code"])[0][0])
msec = q("select id from its_sections where code = %s", mq["section_code"])[0][0]
r = q("select its_submit(%s, 'normal', %s::jsonb)", msec, json.dumps({mid: list(reversed(mq["answer"]))}))[0][0]
check("多選題順序不同也算答對", r["score"] == 1)
r = q("select its_submit(%s, 'normal', %s::jsonb)", msec, json.dumps({mid: mq["answer"][:1]}))[0][0]
check("多選題少選算錯", r["score"] == 0)

# 錯題再考：答對後移出錯題本
wrong = [str(x[0]) for x in q("select question_id from its_question_state where student_id = %s and not last_correct and question_id <> %s", s1, mid)]
retry = {w: next(x["answer"] for x in qs if str(ids[x["code"]]) == w) for w in wrong}
r = q("select its_submit(%s, 'retry', %s::jsonb)", sec, json.dumps(retry))[0][0]
check("錯題再考全對", r["score"] == 2 and r["total"] == 2)
st = q("select wrong_count, correct_count, last_correct from its_question_state where student_id = %s and question_id = %s", s1, wrong[0])[0]
check("錯題狀態更新：錯過 1 次、對 1 次、目前答對", st == (1, 1, True))
check("作答紀錄共 4 筆（含 1 筆錯題再考）", q("select count(*), count(*) filter (where mode = 'retry') from its_attempts")[0] == (4, 1))
expect_error("其他小節的題目不能混進指定小節的送出", "select its_submit(%s, 'normal', %s::jsonb)", sec, json.dumps({mid: [0]}), contains="找不到")

att = q("select id from its_attempts where mode = 'normal' and section_id is not null")[0][0]
d = q("select its_attempt_detail(%s)", att)[0][0]
check("學生可看自己某次作答的詳解", len(d["answers"]) == len(qs))

as_user(s2)
check("別的學生看不到小明的紀錄", q("select count(*) from its_attempts")[0][0] == 0)
expect_error("別的學生不能看小明的詳解", "select its_attempt_detail(%s)", att, contains="找不到")

as_user(t1)
check("小明的老師看得到作答紀錄與錯題狀態", q("select count(*) from its_attempts")[0][0] == 4 and q("select count(*) from its_question_state")[0][0] > 0)
check("小明的老師可看詳解", "answers" in q("select its_attempt_detail(%s)", att)[0][0])
as_user(t2)
check("其他老師看不到小明的紀錄", q("select count(*) from its_attempts")[0][0] == 0)
expect_error("其他老師不能看小明的詳解", "select its_attempt_detail(%s)", att, contains="找不到")

# 下架的題目學生看不到也不能送
as_user(admin)
conn.execute("update its_questions set is_published = false where id = %s", (mid,))
as_user(s1)
check("下架的題目學生看不到", q("select count(*) from its_questions where id = %s", mid)[0][0] == 0)
expect_error("下架的題目不能送出", "select its_submit(%s, 'normal', %s::jsonb)", msec, json.dumps({mid: mq["answer"]}), contains="找不到")

# ── 模擬試題 ──
as_user(s1)
m1 = q("select id from its_exams where code = 'M1'")[0][0]
mcodes = next(e for e in bank["exams"] if e["code"] == "M1")["question_codes"]
bq = {x["code"]: x for x in bank["questions"]}
mids = {c: str(q("select id from its_questions where code = %s", c)[0][0]) for c in mcodes}
xq = next(c for c in mcodes if "-X" in c)
check("考卷專用題學生看得到（作答需要）", q("select count(*) from its_questions where code = %s", xq)[0][0] == 1)
xsec = q("select id from its_sections where code = %s", bq[xq]["section_code"])[0][0]
expect_error("考卷專用題不能用一般練習送出", "select its_submit(%s, 'normal', %s::jsonb)", xsec, json.dumps({mids[xq]: bq[xq]["answer"]}), contains="找不到")
expect_error("模擬試題只送一部分會被拒絕", "select its_submit(null, 'exam', %s::jsonb, %s)", json.dumps({mids[mcodes[0]]: [0]}), m1, contains="整份")
payload = {mids[c]: bq[c]["answer"] for c in mcodes}
payload[mids[mcodes[0]]] = []
r = q("select its_submit(null, 'exam', %s::jsonb, %s)", json.dumps(payload), m1)[0][0]
check(f"模擬試題整份送出 {r['score']}/{r['total']}", r["score"] == len(mcodes) - 1 and r["total"] == len(mcodes))
check("模擬試題紀錄 mode=exam 且帶 exam_id", q("select count(*) from its_attempts where mode = 'exam' and exam_id = %s and section_id is null", m1)[0][0] == 1)
r = q("select its_submit(null, 'retry', %s::jsonb)", json.dumps({mids[mcodes[0]]: bq[mcodes[0]]["answer"]}))[0][0]
check("模擬試題答錯的題目可以錯題再考", r["score"] == 1)

# ── ITS 指派 ──
as_user(t1)
g1 = q("insert into groups (teacher_id, name) values (%s, '一班') returning id", t1)[0][0]
conn.execute("insert into group_members (group_id, student_id) values (%s, %s)", (g1, s1))
a1 = q("insert into its_assignments (teacher_id, exam_id, title) values (%s, %s, '模擬考一') returning id", t1, m1)[0][0]
conn.execute("insert into its_assignment_recipients (assignment_id, group_id) values (%s, %s)", (a1, g1))
sec22 = q("select id from its_sections where code = '2-2'")[0][0]
a2 = q("insert into its_assignments (teacher_id, section_id) values (%s, %s) returning id", t1, sec22)[0][0]
expect_error("同一小節不能重複指派給同一位學生", "insert into its_assignment_recipients (assignment_id, student_id) values (%s, %s)", a2, s1, contains="不能重複指派")
check("老師建立 ITS 指派（群組）", q("select count(*) from its_assignment_recipients")[0][0] == 17)
expect_error("老師不能指派給別班學生", "insert into its_assignment_recipients (assignment_id, student_id) values (%s, %s)", a2, s2, contains="row-level")
expect_error("老師不能用別人的名義建立指派", "insert into its_assignments (teacher_id, section_id) values (%s, %s)", t2, sec22, contains="row-level")
as_user(s1)
check("學生看得到指派給自己的項目（15 小節＋M1＋新增 1 項；重複的 2-2 被擋下，該筆指派沒有對象）", q("select count(*) from its_assignments")[0][0] == 17)
expect_error("學生不能建立指派", "insert into its_assignments (teacher_id, section_id) values (%s, %s)", s1, sec22, contains="row-level")
as_user(s2)
check("別的學生看不到", q("select count(*) from its_assignments")[0][0] == 0)
check("沒被指派的學生看不到 ITS 題目", q("select count(*) from its_questions")[0][0] == 0)
expect_error("沒被指派的學生不能做模擬試題", "select its_submit(null, 'exam', '{\"00000000-0000-0000-0000-000000000001\": [0]}'::jsonb, %s)", m1, contains="沒有指派")
as_user(t2)
check("別的老師看不到", q("select count(*) from its_assignments")[0][0] == 0)
check("別的老師刪除無效", len(q("delete from its_assignments where id = %s returning id", a1)) == 0)
as_user(s1)

# 回報可附 ITS 題號
qid = q("select id from its_questions limit 1")[0][0]
conn.execute("insert into reports (reporter_id, its_question_id, category, message) values (%s, %s, '題目內容', '選項怪怪的')", (s1, qid))
check("學生回報可附 ITS 題目", q("select count(*) from reports where its_question_id is not null")[0][0] == 1)

# 刪除學生 → 紀錄一起刪
as_user(t1)
q("select admin_delete_user(%s)", s1)
conn.execute("reset role")
check("刪除學生後作答紀錄、錯題狀態、問題回報一起刪除", q("select count(*) from its_attempts")[0][0] == 0 and q("select count(*) from its_question_state")[0][0] == 0 and q("select count(*) from reports")[0][0] == 0)

# 管理員一鍵清除
as_user(admin)
t3 = q("select admin_create_user('tea3', 'pass1234', '張老師', 'teacher')")[0][0]
as_user(t3)
q("select admin_create_user('stu9', 'pass1234', '小九', 'student')")
expect_error("老師不能一鍵清除", "select admin_delete_all_accounts('all', '確認清除')", contains="只有管理員")
as_user(admin)
expect_error("沒有輸入「確認清除」不會執行", "select admin_delete_all_accounts('all', '好')", contains="確認清除")
r = q("select admin_delete_all_accounts('students', '確認清除')")[0][0]
check(f"只清學生：{r}", r["students"] >= 1 and q("select count(*) from profiles where role = 'student'")[0][0] == 0 and q("select count(*) from profiles where role = 'teacher'")[0][0] == 3)
r = q("select admin_delete_all_accounts('all', '確認清除')")[0][0]
conn.execute("reset role")
check(f"清除老師與學生：{r}，只剩管理員、班級與指派也清空",
      [x[0] for x in q("select role from profiles")] == ["admin"] and q("select count(*) from groups")[0][0] == 0
      and q("select count(*) from its_assignments")[0][0] == 0 and q("select count(*) from auth.users")[0][0] == 1)
check("題庫保留", q("select count(*) from its_questions")[0][0] == len(bank["questions"]))

print(f"\n{sum(ok_all)}/{len(ok_all)} 通過")
sys.exit(0 if all(ok_all) else 1)
