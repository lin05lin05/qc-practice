-- ============================================================
-- 012 學生只看得到老師指派的 ITS 題目＋管理員一鍵清除帳號（連同所有紀錄）
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

-- ---------- 學生被指派的 ITS 小節／模擬試題 ----------
create or replace function its_my_section_ids() returns setof uuid
language sql stable security definer set search_path = public as $$
  select a.section_id from its_assignments a
  where a.section_id is not null and its_assigned_to_me(a.id)
$$;
create or replace function its_my_exam_ids() returns setof uuid
language sql stable security definer set search_path = public as $$
  select a.exam_id from its_assignments a
  where a.exam_id is not null and its_assigned_to_me(a.id)
$$;
-- 學生可以看的題目：被指派小節的練習題、被指派模擬試題裡的題目、以前作答過的題目（看詳解、錯題再考）
create or replace function its_question_visible(p_qid uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from its_questions q
                 where q.id = p_qid and not q.exam_only and q.section_id in (select its_my_section_ids()))
      or exists (select 1 from its_exam_items i where i.question_id = p_qid and i.exam_id in (select its_my_exam_ids()))
      or exists (select 1 from its_question_state s where s.question_id = p_qid and s.student_id = auth.uid())
$$;
revoke execute on function its_my_section_ids(), its_my_exam_ids(), its_question_visible(uuid) from anon;
grant execute on function its_my_section_ids(), its_my_exam_ids(), its_question_visible(uuid) to authenticated;

drop policy if exists its_questions_select on its_questions;
create policy its_questions_select on its_questions for select
  using (is_staff() or (is_published and its_question_visible(id)));

drop policy if exists its_exam_items_select on its_exam_items;
create policy its_exam_items_select on its_exam_items for select
  using (is_staff() or exam_id in (select its_my_exam_ids()));

drop policy if exists its_exams_select on its_exams;
create policy its_exams_select on its_exams for select
  using (is_staff() or (is_published and id in (select its_my_exam_ids())));

-- 送出作答也要檢查：一般練習只能做被指派的小節、模擬試題只能做被指派的那份、錯題再考只能做作答過的題目
create or replace function its_check_allowed(p_section_id uuid, p_mode text, p_exam_id uuid, p_ids uuid[])
returns void language plpgsql stable security definer set search_path = public as $$
begin
  if p_mode = 'exam' then
    if p_exam_id not in (select its_my_exam_ids()) then raise exception '這份模擬試題沒有指派給你'; end if;
  elsif p_mode = 'normal' then
    if p_section_id is null or p_section_id not in (select its_my_section_ids()) then
      raise exception '這個小節沒有指派給你';
    end if;
  elsif p_mode = 'retry' then
    if exists (select 1 from unnest(p_ids) x
               where not exists (select 1 from its_question_state s where s.student_id = auth.uid() and s.question_id = x)) then
      raise exception '錯題再考只能做作答過的題目';
    end if;
  end if;
end $$;

-- 在 its_submit 開頭加上檢查（其餘與 010 相同）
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
  perform its_check_allowed(p_section_id, p_mode, p_exam_id, v_ids);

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
revoke execute on function its_submit(uuid, text, jsonb, uuid) from anon;
grant execute on function its_submit(uuid, text, jsonb, uuid) to authenticated;

-- ---------- 刪除帳號時，紀錄全部一起刪除 ----------
-- 問題回報：原本保留，改成跟著帳號刪除
delete from reports where reporter_id is null;
alter table reports drop constraint if exists reports_reporter_id_fkey;
alter table reports add constraint reports_reporter_id_fkey foreign key (reporter_id) references profiles(id) on delete cascade;

-- 管理員一鍵清除：p_scope = 'students'（只清學生）或 'all'（老師與學生）；管理員帳號不會被刪
-- 會一起刪除：作答與提交紀錄、進度、ITS 紀錄、問題回報、班級、指派
create or replace function admin_delete_all_accounts(p_scope text, p_confirm text) returns jsonb
language plpgsql security definer set search_path = public, auth as $$
declare n_t int := 0; n_s int := 0;
begin
  if not is_admin() then raise exception '只有管理員可以清除帳號'; end if;
  if p_confirm <> '確認清除' then raise exception '請輸入「確認清除」'; end if;
  if p_scope not in ('students', 'all') then raise exception 'p_scope 要是 students 或 all'; end if;
  select count(*) into n_s from profiles where role = 'student';
  delete from auth.users where id in (select id from profiles where role = 'student');
  if p_scope = 'all' then
    select count(*) into n_t from profiles where role = 'teacher';
    delete from auth.users where id in (select id from profiles where role = 'teacher');
  end if;
  -- 保險：清掉沒有對象的班級與指派
  delete from groups where teacher_id not in (select id from profiles);
  return jsonb_build_object('students', n_s, 'teachers', n_t);
end $$;
revoke execute on function admin_delete_all_accounts(text, text) from public, anon;
grant execute on function admin_delete_all_accounts(text, text) to authenticated;

notify pgrst, 'reload schema';
