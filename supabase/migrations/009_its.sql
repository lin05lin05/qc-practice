-- ============================================================
-- 009 ITS 觀念選擇題：小節、題目、答案（另存，學生送出前看不到）、作答紀錄、錯題狀態
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

create table if not exists its_sections (
  id           uuid primary key default gen_random_uuid(),
  code         text not null unique,          -- 例：1-1
  domain_no    int  not null,                 -- 考照單元 1~6
  domain_title text not null,
  title        text not null,
  sort_order   int  not null default 0,
  is_published boolean not null default true
);

create table if not exists its_questions (
  id           uuid primary key default gen_random_uuid(),
  section_id   uuid not null references its_sections(id) on delete cascade,
  code         text not null unique,          -- 例：1-1-03
  qtype        text not null check (qtype in ('single', 'multi')),
  stem         text not null,                 -- 題目文字
  code_snippet text,                          -- 題目附的程式碼（可空）
  options      jsonb not null,                -- ["選項A", "選項B", ...]
  sort_order   int not null default 0,
  is_published boolean not null default true
);
create index if not exists its_questions_section_idx on its_questions(section_id, sort_order);

-- 答案與解析另外一張表：只有老師／管理員能直接讀，學生要送出後由函式回傳
create table if not exists its_answers (
  question_id uuid primary key references its_questions(id) on delete cascade,
  answer      int[] not null,                 -- 正確選項的索引（從 0 開始）
  explanation text not null default ''
);

create table if not exists its_attempts (
  id           uuid primary key default gen_random_uuid(),
  student_id   uuid not null references profiles(id) on delete cascade,
  section_id   uuid references its_sections(id) on delete set null,   -- 錯題再考跨小節時為 null
  mode         text not null default 'normal' check (mode in ('normal', 'retry')),
  question_ids uuid[] not null,
  answers      jsonb not null,                -- {"題目id": [選的索引...]}
  correct_ids  uuid[] not null,
  score        int not null,
  total        int not null,
  created_at   timestamptz not null default now()
);
create index if not exists its_attempts_student_idx on its_attempts(student_id, created_at desc);

-- 每位學生每題的最新狀態（錯題再考用）
create table if not exists its_question_state (
  student_id    uuid not null references profiles(id) on delete cascade,
  question_id   uuid not null references its_questions(id) on delete cascade,
  last_correct  boolean not null,
  wrong_count   int not null default 0,
  correct_count int not null default 0,
  updated_at    timestamptz not null default now(),
  primary key (student_id, question_id)
);

alter table its_sections       enable row level security;
alter table its_questions      enable row level security;
alter table its_answers        enable row level security;
alter table its_attempts       enable row level security;
alter table its_question_state enable row level security;

drop policy if exists its_sections_select on its_sections;
drop policy if exists its_sections_write  on its_sections;
drop policy if exists its_questions_select on its_questions;
drop policy if exists its_questions_write  on its_questions;
drop policy if exists its_answers_select on its_answers;
drop policy if exists its_answers_write  on its_answers;
drop policy if exists its_attempts_select on its_attempts;
drop policy if exists its_state_select on its_question_state;

create policy its_sections_select on its_sections for select using (auth.uid() is not null and (is_published or is_staff()));
create policy its_sections_write  on its_sections for all using (is_admin()) with check (is_admin());
create policy its_questions_select on its_questions for select using (auth.uid() is not null and (is_published or is_staff()));
create policy its_questions_write  on its_questions for all using (is_admin()) with check (is_admin());
create policy its_answers_select on its_answers for select using (is_staff());
create policy its_answers_write  on its_answers for all using (is_admin()) with check (is_admin());
-- 作答紀錄只能透過 its_submit 寫入；本人、管理學生的老師、管理員可讀
create policy its_attempts_select on its_attempts for select using (student_id = auth.uid() or manages_student(student_id));
create policy its_state_select on its_question_state for select using (student_id = auth.uid() or manages_student(student_id));

grant select, insert, update, delete on its_sections, its_questions, its_answers to authenticated;
grant select on its_attempts, its_question_state to authenticated;
revoke insert, update, delete on its_attempts, its_question_state from authenticated;

-- 送出作答：一次批改整份，回傳每題對錯、正解與解析
create or replace function its_submit(p_section_id uuid, p_mode text, p_answers jsonb)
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
  if p_mode not in ('normal', 'retry') then raise exception 'mode 不正確'; end if;
  select array_agg(k::uuid) into v_ids from jsonb_object_keys(p_answers) k;
  if v_ids is null or array_length(v_ids, 1) = 0 then raise exception '沒有作答內容'; end if;
  if array_length(v_ids, 1) > 200 then raise exception '一次最多 200 題'; end if;

  for r in
    select q.id, q.code, a.answer, a.explanation
    from its_questions q join its_answers a on a.question_id = q.id
    where q.id = any(v_ids) and q.is_published
      and (p_section_id is null or q.section_id = p_section_id)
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
  insert into its_attempts (student_id, section_id, mode, question_ids, answers, correct_ids, score, total)
  values (v_uid, p_section_id, p_mode,
          (select array_agg((e->>'question_id')::uuid) from jsonb_array_elements(v_results) e),
          p_answers, v_correct, coalesce(array_length(v_correct, 1), 0), jsonb_array_length(v_results))
  returning id into v_attempt;

  return jsonb_build_object('attempt_id', v_attempt, 'score', coalesce(array_length(v_correct, 1), 0),
                            'total', jsonb_array_length(v_results), 'results', v_results);
end $$;

-- 看某次作答的詳解（本人或管理該學生的老師）
create or replace function its_attempt_detail(p_attempt_id uuid)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare a its_attempts;
begin
  select * into a from its_attempts where id = p_attempt_id;
  if a.id is null or not (a.student_id = auth.uid() or manages_student(a.student_id)) then
    raise exception '找不到這次作答';
  end if;
  return jsonb_build_object(
    'attempt', to_jsonb(a),
    'answers', coalesce((select jsonb_object_agg(question_id, jsonb_build_object('answer', answer, 'explanation', explanation))
                         from its_answers where question_id = any(a.question_ids)), '{}'));
end $$;

-- 管理員匯入 ITS 題庫（以 code 為準：已存在就更新）
create or replace function its_import(payload jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare s jsonb; q jsonb; v_sid uuid; v_qid uuid; n_s int := 0; n_q int := 0;
begin
  if not is_admin() then raise exception '只有管理員可以匯入'; end if;
  for s in select * from jsonb_array_elements(payload->'sections') loop
    insert into its_sections (code, domain_no, domain_title, title, sort_order)
    values (s->>'code', (s->>'domain_no')::int, s->>'domain_title', s->>'title', coalesce((s->>'sort_order')::int, 0))
    on conflict (code) do update set domain_no = excluded.domain_no, domain_title = excluded.domain_title,
                                     title = excluded.title, sort_order = excluded.sort_order
    returning id into v_sid;
    n_s := n_s + 1;
  end loop;
  for q in select * from jsonb_array_elements(payload->'questions') loop
    select id into v_sid from its_sections where code = q->>'section_code';
    if v_sid is null then raise exception '題目 % 的小節 % 不存在', q->>'code', q->>'section_code'; end if;
    insert into its_questions (section_id, code, qtype, stem, code_snippet, options, sort_order)
    values (v_sid, q->>'code', q->>'qtype', q->>'stem', nullif(q->>'code_snippet', ''), q->'options', coalesce((q->>'sort_order')::int, 0))
    on conflict (code) do update set section_id = excluded.section_id, qtype = excluded.qtype, stem = excluded.stem,
      code_snippet = excluded.code_snippet, options = excluded.options, sort_order = excluded.sort_order
    returning id into v_qid;
    insert into its_answers (question_id, answer, explanation)
    values (v_qid, (select array_agg(x::int) from jsonb_array_elements_text(q->'answer') x), coalesce(q->>'explanation', ''))
    on conflict (question_id) do update set answer = excluded.answer, explanation = excluded.explanation;
    n_q := n_q + 1;
  end loop;
  return jsonb_build_object('sections', n_s, 'questions', n_q);
end $$;

revoke execute on function its_submit(uuid, text, jsonb) from anon;
revoke execute on function its_attempt_detail(uuid) from anon;
revoke execute on function its_import(jsonb) from anon;
grant execute on function its_submit(uuid, text, jsonb), its_attempt_detail(uuid), its_import(jsonb) to authenticated;

-- 回報可以附 ITS 題號
alter table reports add column if not exists its_question_id uuid references its_questions(id) on delete set null;

notify pgrst, 'reload schema';
