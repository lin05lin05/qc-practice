-- ============================================================
-- 015 TQC 考試專區
-- 老師把多題 TQC 實戰題組成一份考試，派給班級或學生。
-- 考試中的題目「沒有提示」；考試的提交另外記錄（submissions.exam_id），
-- 不會改動學生平常練習的進度。可以設定截止時間，過了就不能再交。
-- 每題只能提交一次，提交後不能更改。
-- 計分：老師設定總分，平均分到每一題（tqc_exam_items.points）；
--       每題得分 = 配分 × 最佳一次提交通過的檢查點（測資）數 ÷ 檢查點總數。
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

create table if not exists tqc_exams (
  id         uuid primary key default gen_random_uuid(),
  teacher_id uuid not null references profiles(id) on delete cascade,
  title      text not null,
  due_at     timestamptz,
  total_score numeric not null default 100 check (total_score > 0),
  created_at timestamptz not null default now()
);
create table if not exists tqc_exam_items (
  exam_id     uuid not null references tqc_exams(id) on delete cascade,
  question_id uuid not null references questions(id) on delete cascade,
  sort_order  int not null default 0,
  points      numeric not null default 0 check (points >= 0),
  primary key (exam_id, question_id)
);
-- 舊版（沒有計分）重跑時補上欄位
alter table tqc_exams add column if not exists total_score numeric not null default 100;
alter table tqc_exam_items add column if not exists points numeric not null default 0;
create table if not exists tqc_exam_recipients (
  id         uuid primary key default gen_random_uuid(),
  exam_id    uuid not null references tqc_exams(id) on delete cascade,
  student_id uuid references profiles(id) on delete cascade,
  group_id   uuid references groups(id) on delete cascade,
  check ((student_id is null) <> (group_id is null))
);
create unique index if not exists tqc_exam_recipients_student on tqc_exam_recipients(exam_id, student_id) where student_id is not null;
create unique index if not exists tqc_exam_recipients_group on tqc_exam_recipients(exam_id, group_id) where group_id is not null;

alter table submissions add column if not exists exam_id uuid references tqc_exams(id) on delete set null;
create index if not exists submissions_exam on submissions(exam_id) where exam_id is not null;

-- ── 權限輔助 ──
create or replace function tqc_my_exam_ids() returns setof uuid
language sql stable security definer set search_path = public as $$
  select exam_id from tqc_exam_recipients
  where student_id = auth.uid() or group_id in (select my_group_ids())
$$;

create or replace function tqc_owns_exam(p_exam_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from tqc_exams where id = p_exam_id and (teacher_id = auth.uid() or is_admin()))
$$;

-- 這題在不在「派給我的考試」裡
create or replace function tqc_in_my_exam(p_question_id uuid, p_exam_id uuid default null) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from tqc_exam_items i
    where i.question_id = p_question_id
      and i.exam_id in (select tqc_my_exam_ids())
      and (p_exam_id is null or i.exam_id = p_exam_id)
  )
$$;

-- 學生被指派了這一題：原本的練習指派，或考試裡的題目（讓學生讀得到題目與範例測資）
create or replace function is_assigned_to_me(p_question_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (
    select 1
    from assignments a
    join assignment_recipients r on r.assignment_id = a.id
    join questions q on q.id = p_question_id
    where (a.question_id = q.id or a.unit_id = q.unit_id)
      and (r.student_id = auth.uid()
           or r.group_id in (select group_id from group_members where student_id = auth.uid()))
  ) or tqc_in_my_exam(p_question_id)
$$;

-- ── RLS ──
alter table tqc_exams           enable row level security;
alter table tqc_exam_items      enable row level security;
alter table tqc_exam_recipients enable row level security;

drop policy if exists tqc_exams_select on tqc_exams;
drop policy if exists tqc_exams_insert on tqc_exams;
drop policy if exists tqc_exams_update on tqc_exams;
drop policy if exists tqc_exams_delete on tqc_exams;
drop policy if exists tqc_exam_items_select on tqc_exam_items;
drop policy if exists tqc_exam_items_write on tqc_exam_items;
drop policy if exists tqc_exam_rcp_select on tqc_exam_recipients;
drop policy if exists tqc_exam_rcp_insert on tqc_exam_recipients;
drop policy if exists tqc_exam_rcp_delete on tqc_exam_recipients;

create policy tqc_exams_select on tqc_exams for select
  using (teacher_id = auth.uid() or is_admin() or id in (select tqc_my_exam_ids()));
create policy tqc_exams_insert on tqc_exams for insert with check (is_staff() and teacher_id = auth.uid());
create policy tqc_exams_update on tqc_exams for update using (tqc_owns_exam(id));
create policy tqc_exams_delete on tqc_exams for delete using (tqc_owns_exam(id));

create policy tqc_exam_items_select on tqc_exam_items for select
  using (tqc_owns_exam(exam_id) or exam_id in (select tqc_my_exam_ids()));
create policy tqc_exam_items_write on tqc_exam_items for all
  using (tqc_owns_exam(exam_id)) with check (tqc_owns_exam(exam_id));

create policy tqc_exam_rcp_select on tqc_exam_recipients for select
  using (tqc_owns_exam(exam_id) or student_id = auth.uid() or group_id in (select my_group_ids()));
create policy tqc_exam_rcp_insert on tqc_exam_recipients for insert
  with check (tqc_owns_exam(exam_id)
              and ((student_id is not null and manages_student(student_id))
                   or (group_id is not null and (owns_group(group_id) or is_admin()))));
create policy tqc_exam_rcp_delete on tqc_exam_recipients for delete using (tqc_owns_exam(exam_id));

grant select, insert, update, delete on tqc_exams, tqc_exam_items, tqc_exam_recipients to authenticated;

-- ── 提交：新增 p_exam_id。考試的提交不更新練習進度 ──
drop function if exists submit_attempt(uuid, text, jsonb, text[]);
create or replace function submit_attempt(
  p_question_id uuid, p_code text, p_outputs jsonb, p_hardcode_flags text[] default '{}', p_exam_id uuid default null
) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid();
  tc record;
  o jsonb;
  v_pass boolean;
  v_results jsonb := '[]'::jsonb;
  v_passed int := 0;
  v_total int := 0;
  v_sub_id uuid;
  v_io boolean;
  v_status progress_status;
  v_due timestamptz;
  v_points numeric;
  v_best int;
  k text;
begin
  if v_uid is null then raise exception '請先登入'; end if;
  if p_exam_id is not null then
    if not tqc_in_my_exam(p_question_id, p_exam_id) then raise exception '這題不在派給你的考試裡'; end if;
    select due_at into v_due from tqc_exams where id = p_exam_id;
    if v_due is not null and now() > v_due then raise exception '考試已經截止，不能再提交'; end if;
    -- 每題只能交一次（鎖住同一位學生同一題，避免連按兩下同時送出）
    perform pg_advisory_xact_lock(hashtext(p_exam_id::text || v_uid::text || p_question_id::text));
    if exists (select 1 from submissions where exam_id = p_exam_id and question_id = p_question_id and student_id = v_uid) then
      raise exception '這題已經提交過了，考試每題只能提交一次';
    end if;
  elsif not (is_staff() or is_assigned_to_me(p_question_id)) then
    raise exception '這題沒有指派給你';
  end if;
  if length(p_code) > 50000 then raise exception '程式碼太長'; end if;

  for tc in select * from test_cases where question_id = p_question_id order by is_sample desc, sort_order loop
    v_total := v_total + 1;
    select e into o from jsonb_array_elements(p_outputs) e where e->>'test_case_id' = tc.id::text limit 1;
    v_pass := o is not null
      and coalesce(o->>'error_type', '') = ''
      and tqc_normalize(o->>'stdout', tc.compare) = tqc_normalize(tc.expected_output, tc.compare);
    if v_pass and tc.files_after is not null then
      for k in select jsonb_object_keys(tc.files_after) loop
        if tqc_normalize(coalesce(o->'files'->>k, ''), 'normalized')
           <> tqc_normalize(coalesce(tc.files_after->>k, ''), 'normalized') then
          v_pass := false;
        end if;
      end loop;
    end if;
    if v_pass then v_passed := v_passed + 1; end if;
    v_results := v_results || jsonb_build_object(
      'test_case_id', tc.id, 'is_sample', tc.is_sample, 'passed', v_pass,
      'actual_output', left(coalesce(o->>'stdout', ''), 20000),
      'stderr', left(coalesce(o->>'stderr', ''), 5000),
      'error_type', o->>'error_type',
      'time_ms', (o->>'time_ms')::int
    );
  end loop;

  insert into submissions (student_id, question_id, code, results, passed_count, total_count, hardcode_flags, exam_id)
  values (v_uid, p_question_id, p_code, v_results, v_passed, v_total, coalesce(p_hardcode_flags, '{}'), p_exam_id)
  returning id, io_passed into v_sub_id, v_io;

  if p_exam_id is null then
    insert into question_progress (student_id, question_id, status, draft_code, best_submission_id, completed_at, updated_at)
    values (v_uid, p_question_id,
            case when v_io then 'completed' else 'in_progress' end::progress_status,
            p_code, case when v_io then v_sub_id end, case when v_io then now() end, now())
    on conflict (student_id, question_id) do update set
      status = case when v_io or question_progress.status = 'completed' then 'completed'::progress_status
                    else 'in_progress'::progress_status end,
      completed_at = case when v_io then now() else question_progress.completed_at end,
      draft_code = excluded.draft_code,
      best_submission_id = coalesce(case when v_io then v_sub_id end, question_progress.best_submission_id),
      review = case when v_io then 'unreviewed'::review_status else question_progress.review end,
      updated_at = now()
    returning status into v_status;
  else
    v_status := case when v_io then 'completed' else 'in_progress' end;
    select points into v_points from tqc_exam_items where exam_id = p_exam_id and question_id = p_question_id;
    select max(passed_count) into v_best from submissions
      where exam_id = p_exam_id and question_id = p_question_id and student_id = v_uid;
  end if;

  return jsonb_build_object(
    'submission_id', v_sub_id, 'passed_count', v_passed, 'total_count', v_total, 'io_passed', v_io,
    'status', v_status,
    'exam_points', v_points,
    'exam_score', case when p_exam_id is not null and v_total > 0 then round(v_points * v_passed / v_total, 1) end,
    'exam_best_score', case when p_exam_id is not null and v_total > 0 then round(v_points * v_best / v_total, 1) end,
    'results', (select coalesce(jsonb_agg(jsonb_build_object(
        'test_case_id', r->'test_case_id', 'is_sample', r->'is_sample', 'passed', r->'passed')), '[]'::jsonb)
      from jsonb_array_elements(v_results) r)
  );
end;
$$;
revoke execute on function submit_attempt(uuid, text, jsonb, text[], uuid) from public, anon;
grant execute on function submit_attempt(uuid, text, jsonb, text[], uuid) to authenticated;

-- 考試題目不能用提示：題目只在考試裡（沒有另外指派練習）時，use_hint 一律不記錄
create or replace function use_hint(p_question_id uuid, p_level int) returns void
language plpgsql security definer set search_path = public as $$
begin
  if app_role() <> 'student' then return; end if;
  if not exists (
    select 1 from assignments a join assignment_recipients r on r.assignment_id = a.id
    join questions q on q.id = p_question_id
    where (a.question_id = q.id or a.unit_id = q.unit_id)
      and (r.student_id = auth.uid() or r.group_id in (select my_group_ids()))
  ) then return; end if;
  insert into question_progress (student_id, question_id, status, hints_used, updated_at)
  values (auth.uid(), p_question_id, 'in_progress', greatest(p_level, 0), now())
  on conflict (student_id, question_id) do update
    set hints_used = greatest(question_progress.hints_used, excluded.hints_used),
        status = case when question_progress.status = 'not_started' then 'in_progress'::progress_status else question_progress.status end,
        updated_at = now();
end $$;

-- 考試結果：每位學生每題的最佳成績與得分（老師看全部、學生看自己）
drop function if exists tqc_exam_results(uuid);
create function tqc_exam_results(p_exam_id uuid) returns table (
  student_id uuid, question_id uuid, attempts int, best_passed int, total int, passed boolean,
  last_at timestamptz, last_submission_id uuid, points numeric, score numeric
)
language sql stable security definer set search_path = public as $$
  select s.student_id, s.question_id, count(*)::int,
         max(s.passed_count), max(s.total_count), bool_or(s.io_passed),
         max(s.created_at),
         (array_agg(s.id order by s.created_at desc))[1],
         i.points,
         case when max(s.total_count) > 0 then round(i.points * max(s.passed_count) / max(s.total_count), 1) else 0 end
  from submissions s
  join tqc_exam_items i on i.exam_id = s.exam_id and i.question_id = s.question_id
  where s.exam_id = p_exam_id
    and (tqc_owns_exam(p_exam_id) or s.student_id = auth.uid())
  group by s.student_id, s.question_id, i.points
$$;
revoke execute on function tqc_exam_results(uuid) from public, anon;
grant execute on function tqc_exam_results(uuid) to authenticated;

notify pgrst, 'reload schema';
