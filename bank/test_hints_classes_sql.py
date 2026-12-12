"""011：提示與班級統一密碼的權限測試
用法：python3 test_hints_classes_sql.py <dsn> <units_1_3.json>
"""
import json
import sys

import psycopg

conn = psycopg.connect(sys.argv[1], autocommit=True)
bank = json.load(open(sys.argv[2], encoding="utf-8"))
ok = []


def check(name, cond):
    ok.append(bool(cond))
    print(("✓ " if cond else "✗ ") + name)


def as_user(uid):
    conn.execute("reset role")
    conn.execute("select set_config('test.uid', %s, false)", (str(uid) if uid else "",))
    conn.execute("set role authenticated")


q = lambda sql, *a: conn.execute(sql, a).fetchall()
admin = "00000000-0000-0000-0000-0000000000aa"
conn.execute("insert into auth.users (id, email) values (%s, 'admin@tqc.local')", (admin,))
conn.execute("insert into profiles (id, username, display_name, role) values (%s, 'admin', '管理員', 'admin')", (admin,))
as_user(admin)
nohint = json.loads(json.dumps(bank))
for x in nohint["questions"]:
    x.pop("hints", None)
q("select import_bank(%s::jsonb)", json.dumps(nohint))
check("舊題庫（沒有提示）匯入後 hints 為空", q("select count(*) from questions where hints is not null")[0][0] == 0)
n = q("select import_hints(%s::jsonb)", json.dumps(bank))[0][0]
check(f"只補上提示：{n} 題", n == 30 and q("select count(*) from questions where hints is not null")[0][0] == 30)
q("select import_bank(%s::jsonb)", json.dumps(nohint))
check("再次匯入沒有提示的檔案不會清掉提示", q("select count(*) from questions where hints is not null")[0][0] == 30)
py201 = q("select id from questions where code = 'PY201'")[0][0]
t1 = q("select admin_create_user('tea1', 'pass1234', '王老師', 'teacher')")[0][0]
t2 = q("select admin_create_user('tea2', 'pass1234', '李老師', 'teacher')")[0][0]

as_user(t1)
g = q("insert into groups (name, teacher_id, account_prefix) values ('七年一班', %s, 'c701') returning id", t1)[0][0]
conn.execute("insert into class_secrets (group_id, password) values (%s, 'class123')", (g,))
s1 = q("select admin_create_user('c70101', 'class123', '陳小明', 'student', %s)", g)[0][0]
check("老師讀得到自己班級的統一密碼", q("select password from class_secrets where group_id = %s", g) == [("class123",)])
uid = q("select id from units where code = 'PY1'")[0][0]
a = q("insert into assignments (teacher_id, unit_id) values (%s, %s) returning id", t1, uid)[0][0]
conn.execute("insert into assignment_recipients (assignment_id, group_id) values (%s, %s)", (a, g))
as_user(t2)
check("別的老師讀不到統一密碼", q("select count(*) from class_secrets")[0][0] == 0)
try:
    conn.execute("insert into class_secrets (group_id, password) values (%s, 'hack1234') on conflict (group_id) do update set password = excluded.password", (g,))
    check("別的老師不能改統一密碼", False)
except psycopg.Error:
    check("別的老師不能改統一密碼", True)
as_user(s1)
check("學生讀不到統一密碼", q("select count(*) from class_secrets")[0][0] == 0)
check("學生看得到班級但看不到密碼欄位", q("select count(*) from groups")[0][0] == 1)
check("學生讀得到題目的提示", q("select hints from questions where code = 'PY101'")[0][0][0]["title"].startswith("提示一"))
py101 = q("select id from questions where code = 'PY101'")[0][0]
q("select use_hint(%s, 1)", py101)
q("select use_hint(%s, 2)", py101)
q("select use_hint(%s, 1)", py101)
check("記錄用過的提示（取最大值 2）", q("select hints_used, status from question_progress where question_id = %s", py101) == [(2, "in_progress")])
q("select use_hint(%s, 2)", py201)
check("沒指派的題目不記錄", q("select count(*) from question_progress where question_id = %s", py201)[0][0] == 0)
as_user(t1)
check("老師看得到學生用了幾個提示", q("select hints_used from question_progress where student_id = %s and question_id = %s", s1, py101) == [(2,)])
# ── 013 學生密碼清單、修改帳號 ──
as_user(t1)
conn.execute("insert into student_secrets (student_id, password) values (%s, 'class123') on conflict (student_id) do update set password = excluded.password", (s1,))
check("老師可以記錄並讀取自己學生的密碼", q("select password from student_secrets where student_id = %s", s1) == [("class123",)])
q("select admin_update_username(%s, 'c70199')", s1)
conn.execute("reset role")
check("修改帳號：profiles 與登入 email 一起更新", q("select username from profiles where id = %s", s1) == [("c70199",)]
      and q("select email from auth.users where id = %s", s1) == [("c70199@tqc.local",)]
      and q("select identity_data->>'email' from auth.identities where user_id = %s", s1) == [("c70199@tqc.local",)])
as_user(t1)
try:
    q("select admin_update_username(%s, 'tea2')", s1)
    check("帳號重複不能改", False)
except psycopg.Error as e:
    check("帳號重複不能改", "已經有人使用" in str(e))
as_user(t2)
check("別的老師讀不到學生密碼", q("select count(*) from student_secrets")[0][0] == 0)
try:
    q("select admin_update_username(%s, 'hacked')", s1)
    check("別的老師不能改帳號", False)
except psycopg.Error:
    check("別的老師不能改帳號", True)
as_user(s1)
check("學生讀不到密碼表（連自己的也讀不到）", q("select count(*) from student_secrets")[0][0] == 0)

print(f"\n{sum(ok)}/{len(ok)} 通過")
sys.exit(0 if all(ok) else 1)
