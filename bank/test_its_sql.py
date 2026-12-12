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
check(f"管理員匯入 ITS 題庫 {res}", res == {"sections": 15, "questions": len(bank["questions"])})
res2 = q("select its_import(%s::jsonb)", json.dumps(bank))[0][0]
check("重複匯入不會多出題目（以題號更新）", q("select count(*) from its_questions")[0][0] == len(bank["questions"]))

as_user(t1)
s1 = q("select admin_create_user('stu1', 'pass1234', '小明', 'student')")[0][0]
expect_error("老師不能匯入 ITS", "select its_import(%s::jsonb)", json.dumps(bank), contains="只有管理員")
check("老師可以讀答案（批改／預覽用）", q("select count(*) from its_answers")[0][0] == len(bank["questions"]))
expect_error("老師不能記錄作答", "select its_submit(null, 'normal', '{}'::jsonb)", contains="只有學生")
as_user(t2)
s2 = q("select admin_create_user('stu2', 'pass1234', '小華', 'student')")[0][0]

# 學生
as_user(s1)
check("學生看得到題目", q("select count(*) from its_questions")[0][0] == len(bank["questions"]))
check("學生讀不到答案表", q("select count(*) from its_answers")[0][0] == 0)
expect_error("學生不能自己寫作答紀錄", "insert into its_attempts (student_id, question_ids, answers, correct_ids, score, total) values (%s, '{}', '{}', '{}', 9, 9)", s1, contains="permission")
expect_error("學生不能改錯題狀態", "insert into its_question_state (student_id, question_id, last_correct) select %s, id, true from its_questions limit 1", s1, contains="permission")

sec = q("select id from its_sections where code = '1-1'")[0][0]
qs = [x for x in bank["questions"] if x["section_code"] == "1-1"]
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
mq = next(x for x in bank["questions"] if x["qtype"] == "multi" and x["section_code"] != "1-1")
mid = str(q("select id from its_questions where code = %s", mq["code"])[0][0])
r = q("select its_submit(null, 'normal', %s::jsonb)", json.dumps({mid: list(reversed(mq["answer"]))}))[0][0]
check("多選題順序不同也算答對", r["score"] == 1)
r = q("select its_submit(null, 'normal', %s::jsonb)", json.dumps({mid: mq["answer"][:1]}))[0][0]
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
expect_error("下架的題目不能送出", "select its_submit(null, 'normal', %s::jsonb)", json.dumps({mid: mq["answer"]}), contains="找不到")

# 回報可附 ITS 題號
qid = q("select id from its_questions limit 1")[0][0]
conn.execute("insert into reports (reporter_id, its_question_id, category, message) values (%s, %s, '題目內容', '選項怪怪的')", (s1, qid))
check("學生回報可附 ITS 題目", q("select count(*) from reports where its_question_id is not null")[0][0] == 1)

# 刪除學生 → 紀錄一起刪
as_user(t1)
q("select admin_delete_user(%s)", s1)
conn.execute("reset role")
check("刪除學生後作答紀錄與錯題狀態一起刪除", q("select count(*) from its_attempts")[0][0] == 0 and q("select count(*) from its_question_state")[0][0] == 0)

print(f"\n{sum(ok_all)}/{len(ok_all)} 通過")
sys.exit(0 if all(ok_all) else 1)
