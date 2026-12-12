-- ============================================================
-- 010 ITS：模擬試題（單元混合）＋ 老師指派 ITS 小節／模擬試題
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

-- 考卷專用題：不出現在小節練習，只出現在模擬試題（錯題再考仍可重做）
alter table its_questions add column if not exists exam_only boolean not null default false;

create table if not exists its_exams (
  id             uuid primary key default gen_random_uuid(),
  code           text not null unique,          -- 例：M1
  title          text not null,
  description    text not null default '',
  time_limit_min int  not null default 40,
  sort_order     int  not null default 0,
  is_published   boolean not null default true
);

create table if not exists its_exam_items (
  exam_id     uuid not null references its_exams(id) on delete cascade,
  question_id uuid not null references its_questions(id) on delete cascade,
  sort_order  int  not null default 0,
  primary key (exam_id, question_id)
);

alter table its_attempts add column if not exists exam_id uuid references its_exams(id) on delete set null;
alter table its_attempts drop constraint if exists its_attempts_mode_check;
alter table its_attempts add constraint its_attempts_mode_check check (mode in ('normal', 'retry', 'exam'));

-- 指派：一筆指派 = 一個小節或一份模擬試題
create table if not exists its_assignments (
  id         uuid primary key default gen_random_uuid(),
  teacher_id uuid not null references profiles(id) on delete cascade,
  section_id uuid references its_sections(id) on delete cascade,
  exam_id    uuid references its_exams(id) on delete cascade,
  title      text,
  due_at     timestamptz,
  created_at timestamptz not null default now(),
  check ((section_id is null) <> (exam_id is null))
);
create table if not exists its_assignment_recipients (
  id            uuid primary key default gen_random_uuid(),
  assignment_id uuid not null references its_assignments(id) on delete cascade,
  student_id    uuid references profiles(id) on delete cascade,
  group_id      uuid references groups(id) on delete cascade,
  check ((student_id is null) <> (group_id is null))
);
create index if not exists its_assignment_recipients_idx on its_assignment_recipients(assignment_id);

create or replace function its_owns_assignment(p_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from its_assignments where id = p_id and (teacher_id = auth.uid() or is_admin()))
$$;
create or replace function its_assigned_to_me(p_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from its_assignment_recipients
                 where assignment_id = p_id and (student_id = auth.uid() or group_id in (select my_group_ids())))
$$;

alter table its_exams                 enable row level security;
alter table its_exam_items            enable row level security;
alter table its_assignments           enable row level security;
alter table its_assignment_recipients enable row level security;

drop policy if exists its_exams_select on its_exams;
drop policy if exists its_exams_write on its_exams;
drop policy if exists its_exam_items_select on its_exam_items;
drop policy if exists its_exam_items_write on its_exam_items;
drop policy if exists its_asg_select on its_assignments;
drop policy if exists its_asg_insert on its_assignments;
drop policy if exists its_asg_update on its_assignments;
drop policy if exists its_asg_delete on its_assignments;
drop policy if exists its_rcp_select on its_assignment_recipients;
drop policy if exists its_rcp_insert on its_assignment_recipients;
drop policy if exists its_rcp_delete on its_assignment_recipients;

create policy its_exams_select on its_exams for select using (auth.uid() is not null and (is_published or is_staff()));
create policy its_exams_write on its_exams for all using (is_admin()) with check (is_admin());
create policy its_exam_items_select on its_exam_items for select using (auth.uid() is not null);
create policy its_exam_items_write on its_exam_items for all using (is_admin()) with check (is_admin());

create policy its_asg_select on its_assignments for select
  using (teacher_id = auth.uid() or is_admin() or its_assigned_to_me(id));
create policy its_asg_insert on its_assignments for insert with check (is_staff() and teacher_id = auth.uid());
create policy its_asg_update on its_assignments for update using (teacher_id = auth.uid() or is_admin());
create policy its_asg_delete on its_assignments for delete using (teacher_id = auth.uid() or is_admin());

create policy its_rcp_select on its_assignment_recipients for select
  using (its_owns_assignment(assignment_id) or student_id = auth.uid() or group_id in (select my_group_ids()));
-- 只能指派給自己管理的學生或自己的群組
create policy its_rcp_insert on its_assignment_recipients for insert
  with check (its_owns_assignment(assignment_id)
              and ((student_id is not null and manages_student(student_id)) or (group_id is not null and (owns_group(group_id) or is_admin()))));
create policy its_rcp_delete on its_assignment_recipients for delete using (its_owns_assignment(assignment_id));

grant select on its_exams, its_exam_items to authenticated;
grant insert, update, delete on its_exams, its_exam_items to authenticated;
grant select, insert, update, delete on its_assignments, its_assignment_recipients to authenticated;

-- 送出作答（新增 p_exam_id：模擬試題）
drop function if exists its_submit(uuid, text, jsonb);
create or replace function its_submit(p_section_id uuid, p_mode text, p_answers jsonb, p_exam_id uuid default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid();
  v_ids uuid[];
  v_correct uuid[] := '{}';
  v_results jsonb := '[]';
  v_attempt uuid;
  r record;
  v_chosen int[];
  v_ok boolean;
begin
  if v_uid is null then raise exception '請先登入'; end if;
  if (select role from profiles where id = v_uid) <> 'student' then
    raise exception '只有學生帳號會記錄作答（老師可在題目頁預覽）';
  end if;
  if p_mode not in ('normal', 'retry', 'exam') then raise exception 'mode 不正確'; end if;
  if p_mode = 'exam' and p_exam_id is null then raise exception '模擬試題需要 exam_id'; end if;
  if p_mode = 'exam' and not exists (select 1 from its_exams where id = p_exam_id and is_published) then
    raise exception '找不到這份模擬試題';
  end if;
  select array_agg(k::uuid) into v_ids from jsonb_object_keys(p_answers) k;
  if v_ids is null or array_length(v_ids, 1) = 0 then raise exception '沒有作答內容'; end if;
  if array_length(v_ids, 1) > 200 then raise exception '一次最多 200 題'; end if;

  for r in
    select q.id, q.code, a.answer, a.explanation
    from its_questions q join its_answers a on a.question_id = q.id
    where q.id = any(v_ids) and q.is_published
      and (p_mode = 'retry' or p_mode = 'exam' or not q.exam_only)
      and (p_mode = 'exam' or p_section_id is null or q.section_id = p_section_id)
      and (p_mode <> 'exam' or exists (select 1 from its_exam_items i where i.exam_id = p_exam_id and i.question_id = q.id))
    order by q.code
  loop
    select coalesce(array_agg(distinct x::int order by x::int), '{}') into v_chosen
    from jsonb_array_elements_text(coalesce(p_answers -> r.id::text, '[]')) x;
    v_ok := v_chosen = (select array_agg(distinct x order by x) from unnest(r.answer) x);
    if v_ok then v_correct := v_correct || r.id; end if;
    v_results := v_results || jsonb_build_object('question_id', r.id, 'code', r.code, 'chosen', to_jsonb(v_chosen),
                                                 'answer', to_jsonb(r.answer), 'correct', v_ok, 'explanation', r.explanation);
    insert into its_question_state (student_id, question_id, last_correct, wrong_count, correct_count, updated_at)
    values (v_uid, r.id, v_ok, case when v_ok then 0 else 1 end, case when v_ok then 1 else 0 end, now())
    on conflict (student_id, question_id) do update
      set last_correct = excluded.last_correct,
          wrong_count = its_question_state.wrong_count + excluded.wrong_count,
          correct_count = its_question_state.correct_count + excluded.correct_count,
          updated_at = now();
  end loop;

  if jsonb_array_length(v_results) = 0 then raise exception '找不到這些題目'; end if;
  if p_mode = 'exam' and jsonb_array_length(v_results) <> (select count(*) from its_exam_items i join its_questions q on q.id = i.question_id
                                                           where i.exam_id = p_exam_id and q.is_published) then
    raise exception '模擬試題要整份一起送出';
  end if;
  insert into its_attempts (student_id, section_id, exam_id, mode, question_ids, answers, correct_ids, score, total)
  values (v_uid, case when p_mode = 'exam' then null else p_section_id end, case when p_mode = 'exam' then p_exam_id end, p_mode,
          (select array_agg((e->>'question_id')::uuid) from jsonb_array_elements(v_results) e),
          p_answers, v_correct, coalesce(array_length(v_correct, 1), 0), jsonb_array_length(v_results))
  returning id into v_attempt;

  return jsonb_build_object('attempt_id', v_attempt, 'score', coalesce(array_length(v_correct, 1), 0),
                            'total', jsonb_array_length(v_results), 'results', v_results);
end $$;

-- 匯入：題目可帶 exam_only；可帶 exams（以題號組卷）
create or replace function its_import(payload jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare s jsonb; q jsonb; e jsonb; v_sid uuid; v_qid uuid; v_eid uuid; n_s int := 0; n_q int := 0; n_e int := 0; i int;
begin
  if not is_admin() then raise exception '只有管理員可以匯入'; end if;
  for s in select * from jsonb_array_elements(coalesce(payload->'sections', '[]')) loop
    insert into its_sections (code, domain_no, domain_title, title, sort_order)
    values (s->>'code', (s->>'domain_no')::int, s->>'domain_title', s->>'title', coalesce((s->>'sort_order')::int, 0))
    on conflict (code) do update set domain_no = excluded.domain_no, domain_title = excluded.domain_title,
                                     title = excluded.title, sort_order = excluded.sort_order;
    n_s := n_s + 1;
  end loop;
  for q in select * from jsonb_array_elements(coalesce(payload->'questions', '[]')) loop
    select id into v_sid from its_sections where code = q->>'section_code';
    if v_sid is null then raise exception '題目 % 的小節 % 不存在', q->>'code', q->>'section_code'; end if;
    insert into its_questions (section_id, code, qtype, stem, code_snippet, options, sort_order, exam_only)
    values (v_sid, q->>'code', q->>'qtype', q->>'stem', nullif(q->>'code_snippet', ''), q->'options',
            coalesce((q->>'sort_order')::int, 0), coalesce((q->>'exam_only')::boolean, false))
    on conflict (code) do update set section_id = excluded.section_id, qtype = excluded.qtype, stem = excluded.stem,
      code_snippet = excluded.code_snippet, options = excluded.options, sort_order = excluded.sort_order, exam_only = excluded.exam_only
    returning id into v_qid;
    insert into its_answers (question_id, answer, explanation)
    values (v_qid, (select array_agg(x::int) from jsonb_array_elements_text(q->'answer') x), coalesce(q->>'explanation', ''))
    on conflict (question_id) do update set answer = excluded.answer, explanation = excluded.explanation;
    n_q := n_q + 1;
  end loop;
  for e in select * from jsonb_array_elements(coalesce(payload->'exams', '[]')) loop
    insert into its_exams (code, title, description, time_limit_min, sort_order)
    values (e->>'code', e->>'title', coalesce(e->>'description', ''), coalesce((e->>'time_limit_min')::int, 40), coalesce((e->>'sort_order')::int, 0))
    on conflict (code) do update set title = excluded.title, description = excluded.description,
                                     time_limit_min = excluded.time_limit_min, sort_order = excluded.sort_order
    returning id into v_eid;
    delete from its_exam_items where exam_id = v_eid;
    i := 0;
    for q in select * from jsonb_array_elements(e->'question_codes') loop
      select id into v_qid from its_questions where code = q #>> '{}';
      if v_qid is null then raise exception '模擬試題 % 的題目 % 不存在', e->>'code', q #>> '{}'; end if;
      i := i + 1;
      insert into its_exam_items (exam_id, question_id, sort_order) values (v_eid, v_qid, i);
    end loop;
    n_e := n_e + 1;
  end loop;
  return jsonb_build_object('sections', n_s, 'questions', n_q, 'exams', n_e);
end $$;

revoke execute on function its_submit(uuid, text, jsonb, uuid) from anon;
grant execute on function its_submit(uuid, text, jsonb, uuid), its_import(jsonb) to authenticated;

notify pgrst, 'reload schema';
