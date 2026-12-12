-- ============================================================
-- 005 簡化完成流程：提交後全部測資（含隱藏）一致 → 直接算「已完成」，程式邏輯由老師批改
-- 已完成的題目之後再提交失敗，不會被改回未完成（老師仍看得到每次提交）
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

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
  v_status progress_status;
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

  return jsonb_build_object(
    'submission_id', v_sub_id, 'passed_count', v_passed, 'total_count', v_total, 'io_passed', v_io,
    'status', v_status,
    'results', (select coalesce(jsonb_agg(jsonb_build_object(
        'test_case_id', r->'test_case_id', 'is_sample', r->'is_sample', 'passed', r->'passed')), '[]'::jsonb)
      from jsonb_array_elements(v_results) r)
  );
end;
$$;

-- 舊流程留下的「通過測資・待確認」一律改為已完成
update question_progress set status = 'completed', completed_at = coalesce(completed_at, updated_at)
where status = 'io_passed';

notify pgrst, 'reload schema';
