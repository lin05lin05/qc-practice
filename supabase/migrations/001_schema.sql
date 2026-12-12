-- ============================================================
-- TQC 程式練習與指派追蹤平台 — 001 資料表、權限、匯入函式
-- 在 Supabase Dashboard → SQL Editor 整段貼上執行一次即可
-- ============================================================

-- ---------- 列舉型別 ----------
create type user_role       as enum ('student', 'teacher', 'admin');
create type io_mode         as enum ('separate', 'interactive');
create type compare_mode    as enum ('normalized', 'strict', 'tokens');
create type progress_status as enum ('not_started', 'in_progress', 'io_passed', 'completed');
create type review_status   as enum ('unreviewed', 'approved', 'needs_revision');

-- ---------- 帳號 ----------
create table profiles (
  id           uuid primary key references auth.users on delete cascade,
  username     text unique not null check (username ~ '^[a-zA-Z0-9_.-]{3,32}$'),
  display_name text not null,
  role         user_role not null default 'student',
  created_by   uuid references profiles(id) on delete set null,
  created_at   timestamptz not null default now()
);

-- ---------- 群組（班級） ----------
create table groups (
  id         uuid primary key default gen_random_uuid(),
  name       text not null,
  teacher_id uuid not null references profiles(id) on delete cascade,
  created_at timestamptz not null default now()
);
create table group_members (
  group_id   uuid references groups(id) on delete cascade,
  student_id uuid references profiles(id) on delete cascade,
  primary key (group_id, student_id)
);

-- ---------- 題庫 ----------
create table units (
  id          uuid primary key default gen_random_uuid(),
  code        text unique not null,
  title       text not null,
  description text,
  sort_order  int not null default 0,
  updated_at  timestamptz not null default now()
);

create table questions (
  id             uuid primary key default gen_random_uuid(),
  unit_id        uuid not null references units(id) on delete cascade,
  code           text unique not null,
  title          text not null,
  description_md text not null,
  input_spec     text,
  output_spec    text,
  io_mode        io_mode not null default 'separate',
  difficulty     smallint,
  sort_order     int not null default 0,
  is_published   boolean not null default true,
  updated_at     timestamptz not null default now()
);
create index on questions(unit_id);

-- 參考解答：獨立一張表，只有老師／管理員讀得到
create table question_solutions (
  question_id uuid primary key references questions(id) on delete cascade,
  code        text not null,
  note        text not null default '此解答僅為其中一種解題方式，供參考。',
  updated_at  timestamptz not null default now()
);

create table test_cases (
  id              uuid primary key default gen_random_uuid(),
  question_id     uuid not null references questions(id) on delete cascade,
  input           text not null default '',
  expected_output text not null,
  is_sample       boolean not null default true,       -- false = 隱藏測資
  compare         compare_mode not null default 'normalized',
  files_before    jsonb,                                -- {"read.txt": "..."} 執行前放好的檔案
  files_after     jsonb,                                -- {"write.txt": "..."} 執行後要檢查的檔案
  sort_order      int not null default 0
);
create index on test_cases(question_id);

-- ---------- 指派 ----------
create table assignments (
  id          uuid primary key default gen_random_uuid(),
  teacher_id  uuid not null references profiles(id) on delete cascade,
  unit_id     uuid references units(id) on delete cascade,
  question_id uuid references questions(id) on delete cascade,
  title       text,
  due_at      timestamptz,
  created_at  timestamptz not null default now(),
  check ((unit_id is null) <> (question_id is null))
);
create table assignment_recipients (
  id            uuid primary key default gen_random_uuid(),
  assignment_id uuid not null references assignments(id) on delete cascade,
  student_id    uuid references profiles(id) on delete cascade,
  group_id      uuid references groups(id) on delete cascade,
  check ((student_id is null) <> (group_id is null))
);
create index on assignment_recipients(assignment_id);

-- ---------- 提交與進度 ----------
create table submissions (
  id             uuid primary key default gen_random_uuid(),
  student_id     uuid not null references profiles(id) on delete cascade,
  question_id    uuid not null references questions(id) on delete cascade,
  code           text not null,
  results        jsonb not null,   -- [{test_case_id, is_sample, actual_output, stderr, passed, time_ms}]
  passed_count   int not null,
  total_count    int not null,
  io_passed      boolean generated always as (passed_count = total_count and total_count > 0) stored,
  hardcode_flags text[] not null default '{}',
  runtime        text not null default 'pyodide',
  created_at     timestamptz not null default now()
);
create index on submissions(student_id, question_id, created_at desc);

create table question_progress (
  student_id         uuid references profiles(id) on delete cascade,
  question_id        uuid references questions(id) on delete cascade,
  status             progress_status not null default 'not_started',
  draft_code         text,
  best_submission_id uuid references submissions(id) on delete set null,
  completed_at       timestamptz,
  review             review_status not null default 'unreviewed',
  teacher_comment    text,
  reviewed_by        uuid references profiles(id) on delete set null,
  reviewed_at        timestamptz,
  updated_at         timestamptz not null default now(),
  primary key (student_id, question_id)
);

-- ============================================================
-- 權限輔助函式
-- ============================================================
create or replace function app_role() returns user_role
language sql stable security definer set search_path = public as $$
  select role from profiles where id = auth.uid()
$$;

create or replace function is_staff() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select role in ('teacher', 'admin') from profiles where id = auth.uid()), false)
$$;

create or replace function is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select role = 'admin' from profiles where id = auth.uid()), false)
$$;

-- 以下輔助函式用 security definer 繞過 RLS，避免政策互相引用造成無窮遞迴
create or replace function my_group_ids() returns setof uuid
language sql stable security definer set search_path = public as $$
  select group_id from group_members where student_id = auth.uid()
$$;

create or replace function my_assignment_ids() returns setof uuid
language sql stable security definer set search_path = public as $$
  select assignment_id from assignment_recipients
  where student_id = auth.uid() or group_id in (select my_group_ids())
$$;

create or replace function owns_group(p_group_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from groups where id = p_group_id and teacher_id = auth.uid())
$$;

create or replace function owns_assignment(p_assignment_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from assignments where id = p_assignment_id and teacher_id = auth.uid())
$$;

-- 學生是否被指派了這一題（直接指派該題，或指派整個單元；對象為本人或所屬群組）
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
  )
$$;

-- ============================================================
-- Row Level Security
-- ============================================================
alter table profiles              enable row level security;
alter table groups                enable row level security;
alter table group_members         enable row level security;
alter table units                 enable row level security;
alter table questions             enable row level security;
alter table question_solutions    enable row level security;
alter table test_cases            enable row level security;
alter table assignments           enable row level security;
alter table assignment_recipients enable row level security;
alter table submissions           enable row level security;
alter table question_progress     enable row level security;

-- profiles：自己、老師、管理員看得到；修改交給 Edge Function（service role）
create policy profiles_select on profiles for select
  using (id = auth.uid() or is_staff());

-- groups / members：老師管自己的群組、管理員全部；學生看自己所屬
create policy groups_select on groups for select
  using (is_admin() or teacher_id = auth.uid()
         or id in (select my_group_ids()));
create policy groups_write on groups for all
  using (is_admin() or (teacher_id = auth.uid() and is_staff()))
  with check (is_admin() or (teacher_id = auth.uid() and is_staff()));

create policy members_select on group_members for select
  using (student_id = auth.uid() or is_staff());
create policy members_write on group_members for all
  using (is_admin() or owns_group(group_id))
  with check (is_admin() or owns_group(group_id));

-- 題庫：單元名稱人人可讀；題目、範例測資只給老師/管理員或被指派的學生
create policy units_select on units for select using (auth.uid() is not null);
create policy units_write  on units for all using (is_admin()) with check (is_admin());

create policy questions_select on questions for select
  using (is_staff() or (is_published and is_assigned_to_me(id)));
create policy questions_write on questions for all using (is_admin()) with check (is_admin());

create policy solutions_select on question_solutions for select using (is_staff());
create policy solutions_write  on question_solutions for all using (is_admin()) with check (is_admin());

create policy tests_select on test_cases for select
  using (is_staff() or (is_sample and is_assigned_to_me(question_id)));
create policy tests_write on test_cases for all using (is_admin()) with check (is_admin());

-- 指派：老師管自己的、管理員全部；學生看得到發給自己的
create policy assignments_select on assignments for select
  using (is_admin() or teacher_id = auth.uid()
         or id in (select my_assignment_ids()));
create policy assignments_write on assignments for all
  using (is_admin() or (teacher_id = auth.uid() and is_staff()))
  with check (is_admin() or (teacher_id = auth.uid() and is_staff()));

create policy recipients_select on assignment_recipients for select
  using (is_staff() or student_id = auth.uid()
         or group_id in (select my_group_ids()));
create policy recipients_write on assignment_recipients for all
  using (is_admin() or owns_assignment(assignment_id))
  with check (is_admin() or owns_assignment(assignment_id));

-- 提交與進度：只能讀自己的；老師/管理員讀全部。寫入一律透過 Phase 2 的 RPC
create policy submissions_select on submissions for select
  using (student_id = auth.uid() or is_staff());
create policy progress_select on question_progress for select
  using (student_id = auth.uid() or is_staff());

-- ============================================================
-- 題庫匯入（管理員專用，整批在同一個交易內完成）
-- 依 code 比對：已存在就更新、不存在就新增；該題的測資整批換新
-- ============================================================
create or replace function import_bank(payload jsonb) returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  u jsonb; q jsonb; tc jsonb;
  v_unit_id uuid; v_qid uuid;
  n_units int := 0; n_questions int := 0; n_cases int := 0;
begin
  if not is_admin() then
    raise exception '只有管理員可以匯入題庫';
  end if;

  for u in select * from jsonb_array_elements(payload->'units') loop
    insert into units (code, title, description, sort_order)
    values (u->>'code', u->>'title', u->>'description', coalesce((u->>'sort_order')::int, 0))
    on conflict (code) do update
      set title = excluded.title, description = excluded.description,
          sort_order = excluded.sort_order, updated_at = now();
    n_units := n_units + 1;
  end loop;

  for q in select * from jsonb_array_elements(payload->'questions') loop
    select id into v_unit_id from units where code = q->>'unit_code';
    if v_unit_id is null then
      raise exception '題目 % 的單元 % 不存在', q->>'code', q->>'unit_code';
    end if;

    insert into questions (unit_id, code, title, description_md, input_spec, output_spec, io_mode, sort_order)
    values (v_unit_id, q->>'code', q->>'title', q->>'description_md', q->>'input_spec', q->>'output_spec',
            coalesce(q->>'io_mode', 'separate')::io_mode, coalesce((q->>'sort_order')::int, 0))
    on conflict (code) do update
      set unit_id = excluded.unit_id, title = excluded.title, description_md = excluded.description_md,
          input_spec = excluded.input_spec, output_spec = excluded.output_spec,
          io_mode = excluded.io_mode, sort_order = excluded.sort_order, updated_at = now()
    returning id into v_qid;

    if q ? 'solution' then
      insert into question_solutions (question_id, code, note)
      values (v_qid, q->'solution'->>'code',
              coalesce(q->'solution'->>'note', '此解答僅為其中一種解題方式，供參考。'))
      on conflict (question_id) do update
        set code = excluded.code, note = excluded.note, updated_at = now();
    end if;

    if q ? 'test_cases' then
      delete from test_cases where question_id = v_qid;
      for tc in select * from jsonb_array_elements(q->'test_cases') loop
        insert into test_cases (question_id, input, expected_output, is_sample, compare,
                                files_before, files_after, sort_order)
        values (v_qid, coalesce(tc->>'input', ''), tc->>'expected_output',
                coalesce((tc->>'is_sample')::boolean, true),
                coalesce(tc->>'compare', 'normalized')::compare_mode,
                nullif(tc->'files_before', 'null'::jsonb), nullif(tc->'files_after', 'null'::jsonb),
                coalesce((tc->>'sort_order')::int, 0));
        n_cases := n_cases + 1;
      end loop;
    end if;
    n_questions := n_questions + 1;
  end loop;

  return jsonb_build_object('units', n_units, 'questions', n_questions, 'test_cases', n_cases);
end;
$$;

revoke all on function import_bank(jsonb) from public, anon;
grant execute on function import_bank(jsonb) to authenticated;
