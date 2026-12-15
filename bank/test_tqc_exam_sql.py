"""015 TQC 考試專區：資料庫測試
用法：python3 test_tqc_exam_sql.py <dsn> <bank.json>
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
    conn.execute("select set_config('test.uid', %s, false)", (str(uid or ""),))
    conn.execute("set role authenticated")


def q(sql, *args):
    return conn.execute(sql, args).fetchall()


def expect_error(name, sql, *args, contains=""):
    try:
        conn.execute(sql, args)
        check(name, False)
    except psycopg.Error as e:
        check(name, contains in str(e))


admin = "00000000-0000-0000-0000-0000000000aa"
conn.execute("insert into auth.users (id, email) values (%s, 'admin@tqc.local')", (admin,))
conn.execute("insert into profiles (id, username, display_name, role) values (%s, 'admin', '管理員', 'admin')", (admin,))
as_user(admin)
q("select import_bank(%s::jsonb)", json.dumps(bank))
t1 = q("select admin_create_user('teacher01', 'pass1234', '王老師', 'teacher')")[0][0]
t2 = q("select admin_create_user('teacher02', 'pass1234', '李老師', 'teacher')")[0][0]
as_user(t1)
s1 = q("select admin_create_user('stu001', 'pass1234', '小明', 'student')")[0][0]
s2 = q("select admin_create_user('stu002', 'pass1234', '小華', 'student')")[0][0]
g1 = q("insert into groups (teacher_id, name) values (%s, '一班') returning id", t1)[0][0]
conn.execute("insert into group_members (group_id, student_id) values (%s, %s)", (g1, s1))

qs = q("select id, code from questions order by code limit 3")
(qa, ca), (qb, cb), (qc, cc) = qs
# 練習指派：只有 qc 給小明
a = q("insert into assignments (teacher_id, question_id) values (%s, %s) returning id", t1, qc)[0][0]
conn.execute("insert into assignment_recipients (assignment_id, student_id) values (%s, %s)", (a, s1))

as_user(s1)
check("還沒派考試：學生看不到考試題目", q("select count(*) from questions where id in (%s, %s)", qa, qb)[0][0] == 0)

as_user(t1)
ex = q("insert into tqc_exams (teacher_id, title, total_score) values (%s, '期中上機考', 90) returning id", t1)[0][0]
conn.execute("insert into tqc_exam_items (exam_id, question_id, sort_order, points) values (%s,%s,1,30),(%s,%s,2,30),(%s,%s,3,30)", (ex, qa, ex, qb, ex, qc))
conn.execute("insert into tqc_exam_recipients (exam_id, group_id) values (%s, %s)", (ex, g1))
check("老師建立考試（3 題、派給一班）", q("select count(*) from tqc_exam_items where exam_id = %s", ex)[0][0] == 3)
expect_error("老師不能把考試派給別班的學生", "insert into tqc_exam_recipients (exam_id, student_id) values (%s, %s)", ex, admin, contains="row-level")
as_user(t2)
check("其他老師看不到這份考試", q("select count(*) from tqc_exams where id = %s", ex)[0][0] == 0)
expect_error("其他老師不能用別人的名義建立考試", "insert into tqc_exams (teacher_id, title) values (%s, 'x')", t1, contains="row-level")

as_user(s1)
check("學生看得到派給自己的考試與題目", q("select count(*) from tqc_exams")[0][0] == 1 and q("select count(*) from tqc_exam_items")[0][0] == 3
      and q("select count(*) from questions where id in (%s, %s)", qa, qb)[0][0] == 2)
check("學生讀得到考試題目的範例測資", q("select count(*) from test_cases where question_id = %s and is_sample", qa)[0][0] > 0)
cases = q("select id from get_submit_cases(%s)", qa)
check("學生可以取得考試題目的測資", len(cases) > 0)
outs = json.dumps([{"test_case_id": str(c[0]), "stdout": "錯的輸出", "stderr": "", "error_type": None, "files": {}, "time_ms": 1} for c in cases])
r = q("select submit_attempt(%s, 'print(1)', %s::jsonb, '{}', %s)", qa, outs, ex)[0][0]
check("考試提交成功、記錄 exam_id", not r["io_passed"] and q("select count(*) from submissions where exam_id = %s", ex)[0][0] == 1)
check("考試提交不會改動練習進度", q("select count(*) from question_progress where question_id = %s", qa)[0][0] == 0)
check("全錯 → 這題 0 分（配分 30）", float(r["exam_score"]) == 0 and float(r["exam_points"]) == 30)
expect_error("同一題不能再提交第二次", "select submit_attempt(%s, 'print(2)', %s::jsonb, '{}', %s)", qa, outs, ex, contains="只能提交一次")
# 第 3 題（qc）只答對第一個檢查點
conn.execute("reset role")
exp_c = dict((str(i), o) for i, o in conn.execute("select id, expected_output from test_cases where question_id = %s", (qc,)).fetchall())
as_user(s1)
cases_c = q("select id from get_submit_cases(%s)", qc)
first = str(cases_c[0][0])
part = json.dumps([{"test_case_id": str(c[0]), "stdout": exp_c[str(c[0])] if str(c[0]) == first else "錯", "stderr": "", "error_type": None, "files": {}, "time_ms": 1} for c in cases_c])
r = q("select submit_attempt(%s, 'print(1)', %s::jsonb, '{}', %s)", qc, part, ex)[0][0]
n = len(cases_c)
check(f"通過 1/{n} 個檢查點 → 得 30×1/{n} 分", abs(float(r["exam_score"]) - round(30 / n, 1)) < 0.01)

# 用參考解答的輸出做一次正確提交（直接拿期望輸出）
conn.execute("reset role")
exp = conn.execute("select id, expected_output from test_cases where question_id = %s", (qb,)).fetchall()
as_user(s1)
good = json.dumps([{"test_case_id": str(i), "stdout": o, "stderr": "", "error_type": None, "files": {}, "time_ms": 1} for i, o in exp])
conn.execute("reset role")
has_files = conn.execute("select bool_or(files_after is not null) from test_cases where question_id = %s", (qb,)).fetchone()[0]
as_user(s1)
r = q("select submit_attempt(%s, 'print(2)', %s::jsonb, '{}', %s)", qb, good, ex)[0][0]
check("考試題答對 → 通過", r["io_passed"] or has_files)

check("提示：考試專用的題目不會記錄提示", (q("select use_hint(%s, 2)", qa), q("select count(*) from question_progress where question_id = %s", qa)[0][0] == 0)[1])
q("select use_hint(%s, 1)", qc)
check("提示：同時是練習指派的題目，在練習頁仍可用提示", q("select hints_used from question_progress where question_id = %s", qc)[0][0] == 1)

res = q("select * from tqc_exam_results(%s)", ex)
check("學生只看得到自己的考試結果", len(res) == 3 and all(str(x[0]) == str(s1) for x in res))
sc = {str(x[1]): float(x[9]) for x in res}
check("結果含每題得分", sc[str(qa)] == 0 and abs(sc[str(qc)] - round(30 / n, 1)) < 0.01 and (sc[str(qb)] == 30 or has_files))

as_user(s2)
check("沒被派考試的學生看不到考試", q("select count(*) from tqc_exams")[0][0] == 0)
expect_error("沒被派考試的學生不能交考試", "select submit_attempt(%s, 'x', '[]'::jsonb, '{}', %s)", qa, ex, contains="不在派給你的考試")

as_user(t1)
res = q("select student_id, attempts, passed from tqc_exam_results(%s) order by last_at", ex)
check("老師看得到考試結果（3 題、每題都只交 1 次）", len(res) == 3 and all(x[1] == 1 for x in res))
conn.execute("update tqc_exams set due_at = now() - interval '1 minute' where id = %s", (ex,))
as_user(s1)
expect_error("截止後不能再交", "select submit_attempt(%s, 'x', '[]'::jsonb, '{}', %s)", qa, ex, contains="已經截止")
check("練習題照常可以交（不帶 exam_id）", q("select submit_attempt(%s, 'x', '[]'::jsonb)", qc)[0][0]["submission_id"] is not None)

as_user(t1)
conn.execute("delete from tqc_exams where id = %s", (ex,))
check("刪除考試後提交紀錄保留（exam_id 清空）", q("select count(*) from submissions where student_id = %s and exam_id is null", s1)[0][0] == 4)

print(f"\n{sum(ok_all)}/{len(ok_all)} 通過")
sys.exit(0 if all(ok_all) else 1)
