-- ============================================================
-- 011 TQC 題目提示（提示一、提示二）＋ 班級（統一帳號開頭與密碼）
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

-- ---------- 題目提示 ----------
alter table questions add column if not exists hints jsonb;           -- [{"title","body","code"}]
alter table question_progress add column if not exists hints_used int not null default 0;

-- 學生打開提示：記錄用到第幾個提示（老師在學生紀錄看得到）
create or replace function use_hint(p_question_id uuid, p_level int) returns void
language plpgsql security definer set search_path = public as $$
begin
  if app_role() <> 'student' or not is_assigned_to_me(p_question_id) then return; end if;
  insert into question_progress (student_id, question_id, status, hints_used, updated_at)
  values (auth.uid(), p_question_id, 'in_progress', greatest(p_level, 0), now())
  on conflict (student_id, question_id) do update
    set hints_used = greatest(question_progress.hints_used, excluded.hints_used),
        status = case when question_progress.status = 'not_started' then 'in_progress'::progress_status else question_progress.status end,
        updated_at = now();
end $$;
revoke execute on function use_hint(uuid, int) from public, anon;
grant execute on function use_hint(uuid, int) to authenticated;

-- 只更新提示（不動題目、測資）
create or replace function import_hints(payload jsonb) returns int
language plpgsql security definer set search_path = public as $$
declare q jsonb; n int := 0;
begin
  if not is_admin() then raise exception '只有管理員可以更新提示'; end if;
  for q in select * from jsonb_array_elements(payload->'questions') loop
    if q ? 'hints' then
      update questions set hints = q->'hints', updated_at = now() where code = q->>'code';
      if found then n := n + 1; end if;
    end if;
  end loop;
  return n;
end $$;
revoke execute on function import_hints(jsonb) from public, anon;
grant execute on function import_hints(jsonb) to authenticated;

-- 匯入題庫：一併寫入提示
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
    insert into questions (unit_id, code, title, description_md, input_spec, output_spec, io_mode, sort_order, hints)
    values (v_unit_id, q->>'code', q->>'title', q->>'description_md', q->>'input_spec', q->>'output_spec',
            coalesce(q->>'io_mode', 'separate')::io_mode, coalesce((q->>'sort_order')::int, 0), q->'hints')
    on conflict (code) do update
      set unit_id = excluded.unit_id, title = excluded.title, description_md = excluded.description_md,
          input_spec = excluded.input_spec, output_spec = excluded.output_spec,
          io_mode = excluded.io_mode, sort_order = excluded.sort_order,
          hints = coalesce(excluded.hints, questions.hints), updated_at = now()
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

-- ---------- 班級 ----------
-- 班級沿用 groups 表，多一個帳號開頭（例如 c701 → c70101、c70102…）
alter table groups add column if not exists account_prefix text;

-- 班級統一密碼：只有該班老師與管理員讀得到（學生讀不到）
create table if not exists class_secrets (
  group_id uuid primary key references groups(id) on delete cascade,
  password text not null check (length(password) >= 6)
);
alter table class_secrets enable row level security;
drop policy if exists class_secrets_all on class_secrets;
create policy class_secrets_all on class_secrets for all
  using (owns_group(group_id) or is_admin()) with check (owns_group(group_id) or is_admin());
grant select, insert, update, delete on class_secrets to authenticated;

notify pgrst, 'reload schema';
