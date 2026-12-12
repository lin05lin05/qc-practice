-- ============================================================
-- 示範資料：建立一位示範老師、一個示範班（5 位學生）、TQC 與 ITS 指派，
-- 以及幾筆作答紀錄，讓你可以馬上測試每一個頁面。
--
-- 使用前：
--   1. 已執行 001～013 所有 migrations
--   2. 已用管理員在「匯入題庫」匯入 TQC 第 1～3 類，以及 ITS 觀念題
-- 使用方式：在 Supabase → SQL Editor 整段貼上、按 Run（可重複執行，會先清掉舊的示範資料）
-- 清除示範資料：執行 demo_cleanup.sql
--
-- 建立的帳號（密碼都是 demo1234）：
--   老師  demo_teacher
--   學生  demo01 王小明（做得很好）  demo02 林小華（做一半）  demo03 陳小美（卡住）
--         demo04 張小強（只做 ITS）   demo05 李小安（還沒開始）
-- ============================================================

do $$
declare
  v_admin uuid;
  v_teacher uuid;
  v_group uuid;
  v_pw text := 'demo1234';
  v_names text[] := array['王小明', '林小華', '陳小美', '張小強', '李小安'];
  v_sid uuid[] := '{}';
  v_id uuid;
  v_unit1 uuid; v_unit2 uuid;
  v_a1 uuid; v_a2 uuid;
  v_sec11 uuid; v_sec21 uuid; v_exam uuid;
  q record;
  v_payload jsonb;
  i int;
begin
  -- ── 前置檢查 ──
  select id into v_admin from profiles where role = 'admin' order by created_at limit 1;
  if v_admin is null then raise exception '找不到管理員帳號，請先完成 002_bootstrap_admin.sql'; end if;
  select id into v_unit1 from units where code = 'PY1';
  select id into v_unit2 from units where code = 'PY2';
  if v_unit1 is null or v_unit2 is null then raise exception '請先用管理員匯入 TQC 第 1～3 類題庫'; end if;
  select id into v_sec11 from its_sections where code = '1-1';
  select id into v_sec21 from its_sections where code = '2-1';
  select id into v_exam from its_exams where code = 'M1';
  if v_sec11 is null or v_exam is null then raise exception '請先用管理員匯入 ITS 觀念題（含模擬試題）'; end if;

  -- ── 清掉舊的示範資料 ──
  delete from auth.users where email in ('demo_teacher@tqc.local', 'demo01@tqc.local', 'demo02@tqc.local',
                                         'demo03@tqc.local', 'demo04@tqc.local', 'demo05@tqc.local');

  -- ── 以管理員身分建立示範老師 ──
  perform set_config('request.jwt.claims', json_build_object('sub', v_admin, 'role', 'authenticated')::text, true);
  perform set_config('test.uid', v_admin::text, true);  -- 本機測試用，Supabase 上不影響
  v_teacher := admin_create_user('demo_teacher', v_pw, '示範老師', 'teacher', null);

  -- ── 以老師身分建立班級與學生 ──
  perform set_config('request.jwt.claims', json_build_object('sub', v_teacher, 'role', 'authenticated')::text, true);
  perform set_config('test.uid', v_teacher::text, true);
  insert into groups (name, teacher_id, account_prefix) values ('示範班', v_teacher, 'demo') returning id into v_group;
  insert into class_secrets (group_id, password) values (v_group, v_pw);
  for i in 1..5 loop
    v_id := admin_create_user('demo' || lpad(i::text, 2, '0'), v_pw, v_names[i], 'student', v_group);
    v_sid := v_sid || v_id;
    insert into student_secrets (student_id, password) values (v_id, v_pw);
  end loop;

  -- ── TQC 指派：第 1 類給全班、第 2 類給全班（有截止日）──
  insert into assignments (teacher_id, unit_id, title) values (v_teacher, v_unit1, '第一週：基本程式設計') returning id into v_a1;
  insert into assignment_recipients (assignment_id, group_id) values (v_a1, v_group);
  insert into assignments (teacher_id, unit_id, title, due_at) values (v_teacher, v_unit2, '第二週：選擇結構', now() + interval '7 days') returning id into v_a2;
  insert into assignment_recipients (assignment_id, group_id) values (v_a2, v_group);

  -- ── ITS 指派：小節 1-1、2-1 與模擬試題 M1 給全班 ──
  insert into its_assignments (teacher_id, section_id, title) values (v_teacher, v_sec11, '觀念練習：資料型別') returning id into v_id;
  insert into its_assignment_recipients (assignment_id, group_id) values (v_id, v_group);
  insert into its_assignments (teacher_id, section_id, title, due_at) values (v_teacher, v_sec21, '觀念練習：if 判斷', now() + interval '5 days') returning id into v_id;
  insert into its_assignment_recipients (assignment_id, group_id) values (v_id, v_group);
  insert into its_assignments (teacher_id, exam_id, title, due_at) values (v_teacher, v_exam, 'ITS 模擬考 第 1 回', now() + interval '14 days') returning id into v_id;
  insert into its_assignment_recipients (assignment_id, group_id) values (v_id, v_group);

  -- ── TQC 作答紀錄（直接寫入；程式碼用參考解答）──
  -- demo01：第 1 類全部完成，第 2 類完成前 3 題
  -- demo02：第 1 類完成 5 題，第 6 題寫到一半（用過提示一）
  -- demo03：第 1 類完成 2 題，PY103 提交 3 次都沒過（用過提示二）
  for q in
    select qu.id, qu.code, s.code as sol,
           (select jsonb_agg(jsonb_build_object('test_case_id', t.id, 'is_sample', t.is_sample, 'actual_output', t.expected_output,
                                                'stderr', '', 'passed', true, 'time_ms', 8) order by t.sort_order)
              from test_cases t where t.question_id = qu.id) as ok_results,
           (select count(*) from test_cases t where t.question_id = qu.id) as n
    from questions qu join question_solutions s on s.question_id = qu.id
    where qu.unit_id in (v_unit1, v_unit2)
    order by qu.code
  loop
    -- demo01
    if q.code like 'PY1%' or q.code in ('PY201', 'PY202', 'PY203') then
      insert into submissions (student_id, question_id, code, results, passed_count, total_count, created_at)
      values (v_sid[1], q.id, q.sol, q.ok_results, q.n, q.n, now() - interval '2 days');
      insert into question_progress (student_id, question_id, status, draft_code, completed_at, updated_at, hints_used)
      values (v_sid[1], q.id, 'completed', q.sol, now() - interval '2 days', now() - interval '2 days', 0);
    end if;
    -- demo02
    if q.code in ('PY101', 'PY102', 'PY103', 'PY104', 'PY105') then
      insert into submissions (student_id, question_id, code, results, passed_count, total_count, created_at)
      values (v_sid[2], q.id, q.sol, q.ok_results, q.n, q.n, now() - interval '1 day');
      insert into question_progress (student_id, question_id, status, draft_code, completed_at, updated_at)
      values (v_sid[2], q.id, 'completed', q.sol, now() - interval '1 day', now() - interval '1 day');
    elsif q.code = 'PY106' then
      insert into question_progress (student_id, question_id, status, draft_code, updated_at, hints_used)
      values (v_sid[2], q.id, 'in_progress', E'x = float(input())\n# 還沒寫完\n', now() - interval '3 hours', 1);
    end if;
    -- demo03
    if q.code in ('PY101', 'PY102') then
      insert into submissions (student_id, question_id, code, results, passed_count, total_count, created_at)
      values (v_sid[3], q.id, q.sol, q.ok_results, q.n, q.n, now() - interval '1 day');
      insert into question_progress (student_id, question_id, status, draft_code, completed_at, updated_at)
      values (v_sid[3], q.id, 'completed', q.sol, now() - interval '1 day', now() - interval '1 day');
    elsif q.code = 'PY103' then
      for i in 1..3 loop
        insert into submissions (student_id, question_id, code, results, passed_count, total_count, created_at)
        values (v_sid[3], q.id, E'a = input()\nprint(a)\n',
                (select jsonb_agg(jsonb_set(jsonb_set(r, '{passed}', 'false'), '{actual_output}', '"（輸出不正確）"')) from jsonb_array_elements(q.ok_results) r),
                0, q.n, now() - make_interval(hours => 5 - i));
      end loop;
      insert into question_progress (student_id, question_id, status, draft_code, updated_at, hints_used)
      values (v_sid[3], q.id, 'in_progress', E'a = input()\nprint(a)\n', now() - interval '2 hours', 2);
    end if;
  end loop;

  -- ── ITS 作答（用真正的批改函式 its_submit，以學生身分送出）──
  -- demo01：1-1 全對、2-1 全對、M1 錯 3 題
  -- demo02：1-1 錯 2 題
  -- demo03：1-1 錯 4 題，之後錯題再考答對 2 題
  -- demo04：1-1 全對、M1 錯 6 題
  for i in 1..4 loop
    perform set_config('request.jwt.claims', json_build_object('sub', v_sid[i], 'role', 'authenticated')::text, true);
    perform set_config('test.uid', v_sid[i]::text, true);
    -- 1-1：前 k 題故意選錯
    select jsonb_object_agg(x.id::text, case when x.rn <= (array[0, 2, 4, 0])[i] then to_jsonb(array[(a.answer[1] + 1) % jsonb_array_length(x.options)]) else to_jsonb(a.answer) end)
      into v_payload
      from (select id, options, row_number() over (order by sort_order) rn from its_questions
            where section_id = v_sec11 and not exam_only and is_published) x
      join its_answers a on a.question_id = x.id;
    perform its_submit(v_sec11, 'normal', v_payload);
    if i = 1 then
      select jsonb_object_agg(x.id::text, to_jsonb(a.answer)) into v_payload
        from its_questions x join its_answers a on a.question_id = x.id
        where x.section_id = v_sec21 and not x.exam_only and x.is_published;
      perform its_submit(v_sec21, 'normal', v_payload);
    end if;
    if i in (1, 4) then
      select jsonb_object_agg(x.id::text, case when x.rn <= (case when i = 1 then 3 else 6 end) then '[]'::jsonb else to_jsonb(a.answer) end)
        into v_payload
        from (select q2.id, row_number() over (order by it.sort_order) rn from its_exam_items it join its_questions q2 on q2.id = it.question_id
              where it.exam_id = v_exam and q2.is_published) x
        join its_answers a on a.question_id = x.id;
      perform its_submit(null, 'exam', v_payload, v_exam);
    end if;
    if i = 3 then
      -- 錯題再考：答對前 2 題
      select jsonb_object_agg(st.question_id::text, to_jsonb(a.answer)) into v_payload
        from (select question_id from its_question_state where student_id = v_sid[3] and not last_correct order by question_id limit 2) st
        join its_answers a on a.question_id = st.question_id;
      perform its_submit(null, 'retry', v_payload);
    end if;
  end loop;

  raise notice '示範資料建立完成：老師 demo_teacher、學生 demo01～demo05，密碼都是 %', v_pw;
end $$;

-- 確認結果
select p.username, p.display_name, p.role,
       (select count(*) from question_progress qp where qp.student_id = p.id and qp.status = 'completed') as tqc_done,
       (select count(*) from its_attempts t where t.student_id = p.id) as its_attempts
from profiles p where p.username like 'demo%' order by p.username;
