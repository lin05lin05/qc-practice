-- ============================================================
-- 004 Phase 2：帳號管理、提交（伺服器端比對隱藏測資）、完成狀態、學生任務、進度
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

-- ---------- 帳號管理 ----------
-- 老師「管理的學生」= 自己建立的學生，或在自己群組裡的學生
create or replace function manages_student(p_student_id uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select is_admin() or exists (
    select 1 from profiles s
    where s.id = p_student_id and s.role = 'student'
      and (s.created_by = auth.uid()
           or s.id in (select gm.student_id from group_members gm
                       join groups g on g.id = gm.group_id where g.teacher_id = auth.uid()))
  )
$$;

-- 建立帳號：管理員可建老師與學生；老師只能建學生
create or replace function admin_create_user(
  p_username text, p_password text, p_display_name text,
  p_role user_role default 'student', p_group_id uuid default null
) returns uuid
language plpgsql security definer set search_path = public, extensions as $$
declare
  v_caller user_role := app_role();
  v_username text := lower(trim(p_username));
  v_email text;
  v_id uuid := gen_random_uuid();
begin
  if v_caller is null or v_caller = 'student' then
    raise exception '沒有建立帳號的權限';
  end if;
  if v_caller = 'teacher' and p_role <> 'student' then
    raise exception '老師只能建立學生帳號';
  end if;
  if v_username !~ '^[a-z0-9_.-]{3,32}$' then
    raise exception '帳號「%」格式不正確：需 3～32 個英文小寫、數字或 _ . -', p_username;
  end if;
  if length(coalesce(p_password, '')) < 6 then
    raise exception '帳號「%」的密碼至少要 6 個字元', v_username;
  end if;
  if coalesce(trim(p_display_name), '') = '' then
    raise exception '帳號「%」沒有填姓名', v_username;
  end if;
  v_email := v_username || '@tqc.local';
  if exists (select 1 from profiles where username = v_username)
     or exists (select 1 from auth.users where email = v_email) then
    raise exception '帳號「%」已經有人使用', v_username;
  end if;
  if p_group_id is not null and not (is_admin() or owns_group(p_group_id)) then
    raise exception '不能把學生加入不屬於你的群組';
  end if;

  insert into auth.users (
    instance_id, id, aud, role, email, encrypted_password, email_confirmed_at,
    raw_app_meta_data, raw_user_meta_data, created_at, updated_at,
    confirmation_token, recovery_token, email_change_token_new, email_change,
    email_change_token_current, phone_change, phone_change_token, reauthentication_token
  ) values (
    '00000000-0000-0000-0000-000000000000', v_id, 'authenticated', 'authenticated',
    v_email, crypt(p_password, gen_salt('bf')), now(),
    '{"provider":"email","providers":["email"]}'::jsonb,
    jsonb_build_object('display_name', trim(p_display_name)), now(), now(),
    '', '', '', '', '', '', '', ''
  );
  insert into auth.identities (id, user_id, provider_id, identity_data, provider, last_sign_in_at, created_at, updated_at)
  values (gen_random_uuid(), v_id, v_id::text,
          jsonb_build_object('sub', v_id::text, 'email', v_email, 'email_verified', true),
          'email', now(), now(), now());

  insert into profiles (id, username, display_name, role, created_by)
  values (v_id, v_username, trim(p_display_name), p_role, auth.uid());

  if p_group_id is not null then
    insert into group_members (group_id, student_id) values (p_group_id, v_id);
  end if;
  return v_id;
end;
$$;

create or replace function admin_reset_password(p_user_id uuid, p_password text) returns void
language plpgsql security definer set search_path = public, extensions as $$
declare v_role user_role;
begin
  select role into v_role from profiles where id = p_user_id;
  if v_role is null then raise exception '找不到這個帳號'; end if;
  if not (is_admin() or (v_role = 'student' and manages_student(p_user_id))) then
    raise exception '沒有權限重設這個帳號的密碼';
  end if;
  if length(coalesce(p_password, '')) < 6 then raise exception '密碼至少要 6 個字元'; end if;
  update auth.users set encrypted_password = crypt(p_password, gen_salt('bf')), updated_at = now()
  where id = p_user_id;
end;
$$;

create or replace function admin_update_name(p_user_id uuid, p_display_name text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (is_admin() or manages_student(p_user_id)) then raise exception '沒有權限修改這個帳號'; end if;
  if coalesce(trim(p_display_name), '') = '' then raise exception '姓名不能空白'; end if;
  update profiles set display_name = trim(p_display_name) where id = p_user_id;
end;
$$;

-- 刪除帳號（連同提交紀錄、進度一起刪除）
create or replace function admin_delete_user(p_user_id uuid) returns void
language plpgsql security definer set search_path = public as $$
declare v_role user_role;
begin
  if p_user_id = auth.uid() then raise exception '不能刪除自己的帳號'; end if;
  select role into v_role from profiles where id = p_user_id;
  if v_role is null then raise exception '找不到這個帳號'; end if;
  if not (is_admin() or (v_role = 'student' and manages_student(p_user_id))) then
    raise exception '沒有權限刪除這個帳號';
  end if;
  delete from auth.users where id = p_user_id;   -- profiles 等資料會跟著刪除
end;
$$;

-- ---------- 輸出比對（與前端 compare.ts、runner.py 規則一致） ----------
create or replace function tqc_normalize(t text, mode compare_mode) returns text
language plpgsql immutable as $$
declare s text;
begin
  if t is null then return null; end if;
  s := replace(replace(t, E'\r\n', E'\n'), E'\r', E'\n');
  if mode = 'strict' then return s; end if;
  if mode = 'tokens' then
    s := btrim(s, E' \t\n\v\f');
    if s = '' then return ''; end if;
    return array_to_string(regexp_split_to_array(s, E'\\s+'), ' ');
  end if;
  s := regexp_replace(s, E'[ \t\v\f]+(\n|$)', E'\\1', 'g');  -- 去掉每行行尾空白
  s := regexp_replace(s, E'\n+$', '');                         -- 去掉結尾空行
  return s;
end;
$$;

-- 學生取得隱藏測資的「輸入」（看不到預期輸出），提交時在瀏覽器執行
create or replace function get_submit_cases(p_question_id uuid) returns table (
  id uuid, input text, is_sample boolean, files_before jsonb, files_after_names text[], sort_order int
)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (is_staff() or is_assigned_to_me(p_question_id)) then
    raise exception '這題沒有指派給你';
  end if;
  return query
    select t.id, t.input, t.is_sample, t.files_before,
           coalesce(array(select jsonb_object_keys(t.files_after)), '{}'::text[]),
           t.sort_order
    from test_cases t where t.question_id = p_question_id
    order by t.is_sample desc, t.sort_order;
end;
$$;

-- 提交：前端送來每筆測資的實際輸出，伺服器比對後寫入紀錄並更新進度
-- p_outputs: [{test_case_id, stdout, stderr, error_type, files, time_ms}]
create or replace function submit_attempt(
  p_question_id uuid, p_code text, p_outputs jsonb, p_hardcode_flags text[] default '{}'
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
  k text;
begin
  if v_uid is null then raise exception '請先登入'; end if;
  if not (is_staff() or is_assigned_to_me(p_question_id)) then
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

  insert into submissions (student_id, question_id, code, results, passed_count, total_count, hardcode_flags)
  values (v_uid, p_question_id, p_code, v_results, v_passed, v_total, coalesce(p_hardcode_flags, '{}'))
  returning id, io_passed into v_sub_id, v_io;

  insert into question_progress (student_id, question_id, status, draft_code, best_submission_id, updated_at)
  values (v_uid, p_question_id, case when v_io then 'io_passed' else 'in_progress' end::progress_status,
          p_code, case when v_io then v_sub_id end, now())
  on conflict (student_id, question_id) do update set
    status = case when v_io then 'io_passed'::progress_status else 'in_progress'::progress_status end,
    completed_at = null,
    draft_code = excluded.draft_code,
    best_submission_id = coalesce(case when v_io then v_sub_id end, question_progress.best_submission_id),
    review = 'unreviewed',
    updated_at = now();

  -- 回傳時隱藏測資只給通過與否，不給實際輸出內容
  return jsonb_build_object(
    'submission_id', v_sub_id, 'passed_count', v_passed, 'total_count', v_total, 'io_passed', v_io,
    'results', (select coalesce(jsonb_agg(jsonb_build_object(
        'test_case_id', r->'test_case_id', 'is_sample', r->'is_sample', 'passed', r->'passed')), '[]'::jsonb)
      from jsonb_array_elements(v_results) r)
  );
end;
$$;

-- 學生確認後標記完成（必須是最近一次提交已通過全部測資）
create or replace function mark_complete(p_question_id uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  update question_progress set status = 'completed', completed_at = now(), updated_at = now()
  where student_id = auth.uid() and question_id = p_question_id and status in ('io_passed', 'completed');
  if not found then raise exception '要先提交並通過全部測資，才能標記完成'; end if;
end;
$$;

-- 自動儲存草稿
create or replace function save_draft(p_question_id uuid, p_code text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (is_staff() or is_assigned_to_me(p_question_id)) then return; end if;
  if length(p_code) > 50000 then return; end if;
  insert into question_progress (student_id, question_id, status, draft_code, updated_at)
  values (auth.uid(), p_question_id, 'in_progress', p_code, now())
  on conflict (student_id, question_id) do update
    set draft_code = excluded.draft_code,
        status = case when question_progress.status = 'not_started' then 'in_progress'::progress_status
                      else question_progress.status end,
        updated_at = now();
end;
$$;

-- ---------- 學生：我的任務 ----------
create or replace function my_tasks() returns table (
  assignment_id uuid, assignment_title text, due_at timestamptz, assigned_at timestamptz,
  unit_code text, unit_title text, is_unit_assignment boolean,
  question_id uuid, question_code text, question_title text, question_sort int,
  status progress_status, completed_at timestamptz
)
language sql stable security definer set search_path = public as $$
  select a.id, a.title, a.due_at, a.created_at,
         u.code, u.title, a.unit_id is not null,
         q.id, q.code, q.title, q.sort_order,
         coalesce(p.status, 'not_started'), p.completed_at
  from assignments a
  join questions q on (q.id = a.question_id or q.unit_id = a.unit_id) and q.is_published
  join units u on u.id = q.unit_id
  left join question_progress p on p.question_id = q.id and p.student_id = auth.uid()
  where a.id in (select my_assignment_ids())
  order by a.created_at desc, q.sort_order
$$;

-- ---------- 老師：某個指派的學生進度 ----------
create or replace function assignment_progress(p_assignment_id uuid) returns table (
  student_id uuid, username text, display_name text,
  total int, completed int, io_passed int, in_progress int, last_activity timestamptz
)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (is_admin() or owns_assignment(p_assignment_id)) then
    raise exception '沒有權限查看這個指派';
  end if;
  return query
  with a as (select * from assignments where id = p_assignment_id),
  qs as (select q.id from questions q, a where (q.id = a.question_id or q.unit_id = a.unit_id) and q.is_published),
  studs as (
    select r.student_id as sid from assignment_recipients r where r.assignment_id = p_assignment_id and r.student_id is not null
    union
    select gm.student_id from assignment_recipients r join group_members gm on gm.group_id = r.group_id
    where r.assignment_id = p_assignment_id
  )
  select s.id, s.username, s.display_name,
         (select count(*) from qs)::int,
         count(p.*) filter (where p.status = 'completed')::int,
         count(p.*) filter (where p.status = 'io_passed')::int,
         count(p.*) filter (where p.status = 'in_progress')::int,
         max(p.updated_at)
  from studs st
  join profiles s on s.id = st.sid
  left join question_progress p on p.student_id = s.id and p.question_id in (select id from qs)
  group by s.id, s.username, s.display_name
  order by s.username;
end;
$$;

-- ---------- 權限 ----------
revoke execute on function admin_create_user(text, text, text, user_role, uuid) from public, anon;
revoke execute on function admin_reset_password(uuid, text) from public, anon;
revoke execute on function admin_update_name(uuid, text) from public, anon;
revoke execute on function admin_delete_user(uuid) from public, anon;
revoke execute on function get_submit_cases(uuid) from public, anon;
revoke execute on function submit_attempt(uuid, text, jsonb, text[]) from public, anon;
revoke execute on function mark_complete(uuid) from public, anon;
revoke execute on function save_draft(uuid, text) from public, anon;
revoke execute on function my_tasks() from public, anon;
revoke execute on function assignment_progress(uuid) from public, anon;
grant execute on function admin_create_user(text, text, text, user_role, uuid) to authenticated;
grant execute on function admin_reset_password(uuid, text) to authenticated;
grant execute on function admin_update_name(uuid, text) to authenticated;
grant execute on function admin_delete_user(uuid) to authenticated;
grant execute on function get_submit_cases(uuid) to authenticated;
grant execute on function submit_attempt(uuid, text, jsonb, text[]) to authenticated;
grant execute on function mark_complete(uuid) to authenticated;
grant execute on function save_draft(uuid, text) to authenticated;
grant execute on function my_tasks() to authenticated;
grant execute on function assignment_progress(uuid) to authenticated;
