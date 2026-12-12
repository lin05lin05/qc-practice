"""014：不能重複指派（資料庫層）"""
import json, sys, psycopg
c = psycopg.connect(sys.argv[1], autocommit=True)
ok = fail = 0
def check(name, cond):
    global ok, fail
    print(("✓ " if cond else "✗ ") + name); ok += bool(cond); fail += (not cond)
def as_(u):
    c.execute("reset role"); c.execute("select set_config('test.uid', %s, false)", (str(u),)); c.execute("set role authenticated")
def err(sql, args=()):
    try:
        c.execute(sql, args); return None
    except Exception as e:
        return str(e)
admin = '00000000-0000-0000-0000-0000000000aa'
c.execute("insert into auth.users (id, email) values (%s,'admin@tqc.local')", (admin,))
c.execute("insert into profiles (id, username, display_name, role) values (%s,'admin','管理員','admin')", (admin,))
as_(admin)
c.execute("select its_import(%s::jsonb)", (open(sys.argv[2]).read(),))
c.execute("insert into units (code, title, sort_order) values ('U1','單元一',1) returning id"); u = c.execute("select id from units where code='U1'").fetchone()[0]
q1 = c.execute("insert into questions (unit_id, code, title, description_md, sort_order, is_published) values (%s,'Q1','一','x',1,true) returning id", (u,)).fetchone()[0]
t = c.execute("select admin_create_user('tea1','pass1234','王老師','teacher')").fetchone()[0]
as_(t)
s1 = c.execute("select admin_create_user('stu1','pass1234','小明','student')").fetchone()[0]
s2 = c.execute("select admin_create_user('stu2','pass1234','小華','student')").fetchone()[0]
g = c.execute("insert into groups (name, teacher_id) values ('甲班', %s) returning id", (t,)).fetchone()[0]
c.execute("insert into group_members (group_id, student_id) values (%s,%s),(%s,%s)", (g, s1, g, s2))
def tqc(unit=None, q=None):
    return c.execute("insert into assignments (teacher_id, unit_id, question_id) values (%s,%s,%s) returning id", (t, unit, q)).fetchone()[0]
a1 = tqc(unit=u)
check("第一次指派單元給班級", err("insert into assignment_recipients (assignment_id, group_id) values (%s,%s)", (a1, g)) is None)
a2 = tqc(unit=u)
check("同一單元再指派給同一班 → 拒絕", "不能重複指派" in (err("insert into assignment_recipients (assignment_id, group_id) values (%s,%s)", (a2, g)) or ""))
a3 = tqc(q=q1)
check("單元已指派，再單獨指派裡面的題目給同一班 → 拒絕", "不能重複指派" in (err("insert into assignment_recipients (assignment_id, group_id) values (%s,%s)", (a3, g)) or ""))
check("指派給不同對象（個別學生）可以", err("insert into assignment_recipients (assignment_id, student_id) values (%s,%s)", (a2, s1)) is None)
a4 = tqc(q=q1)
check("同一題再指派給同一位學生 → 拒絕", "不能重複指派" in (err("insert into assignment_recipients (assignment_id, student_id) values (%s,%s)", (a4, s1)) or ""))
sec = c.execute("select id from its_sections where code='1-1'").fetchone()[0]
ex = c.execute("select id from its_exams where code='M1'").fetchone()[0]
def its(section=None, exam=None):
    return c.execute("insert into its_assignments (teacher_id, section_id, exam_id) values (%s,%s,%s) returning id", (t, section, exam)).fetchone()[0]
b1 = its(section=sec)
check("ITS 第一次指派小節", err("insert into its_assignment_recipients (assignment_id, group_id) values (%s,%s)", (b1, g)) is None)
b2 = its(section=sec)
check("ITS 同一小節再指派給同一班 → 拒絕", "不能重複指派" in (err("insert into its_assignment_recipients (assignment_id, group_id) values (%s,%s)", (b2, g)) or ""))
b3 = its(exam=ex)
check("ITS 不同內容（模擬試題）可以指派給同一班", err("insert into its_assignment_recipients (assignment_id, group_id) values (%s,%s)", (b3, g)) is None)
b4 = its(exam=ex)
check("ITS 同一份模擬試題再指派 → 拒絕", "不能重複指派" in (err("insert into its_assignment_recipients (assignment_id, group_id) values (%s,%s)", (b4, g)) or ""))
print(f"\n{ok}/{ok + fail} 通過")
sys.exit(1 if fail else 0)
