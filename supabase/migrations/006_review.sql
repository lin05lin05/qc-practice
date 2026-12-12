-- ============================================================
-- 006 Phase 3：老師批改
-- - review_question：老師標示「通過」或「需修改」並寫評語
--   需修改 → 學生該題回到「進行中」；學生重新提交通過後，批改狀態自動重設為未批改
-- - my_tasks：多回傳批改狀態，讓學生在任務清單看到「需修改」「老師已確認」
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

create or replace function review_question(
  p_student_id uuid, p_question_id uuid, p_review review_status, p_comment text default null
) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not manages_student(p_student_id) then
    raise exception '沒有權限批改這位學生';
  end if;
  if p_review = 'unreviewed' then
    raise exception '請選擇「通過」或「需修改」';
  end if;
  update question_progress set
    review = p_review,
    teacher_comment = nullif(trim(coalesce(p_comment, '')), ''),
    reviewed_by = auth.uid(),
    reviewed_at = now(),
    status = case when p_review = 'needs_revision' then 'in_progress'::progress_status else status end,
    completed_at = case when p_review = 'needs_revision' then null else completed_at end,
    updated_at = now()
  where student_id = p_student_id and question_id = p_question_id;
  if not found then
    raise exception '這位學生還沒有作答這一題';
  end if;
end;
$$;

-- my_tasks 回傳欄位有變，需要先刪除再重建
drop function if exists my_tasks();
create function my_tasks() returns table (
  assignment_id uuid, assignment_title text, due_at timestamptz, assigned_at timestamptz,
  unit_code text, unit_title text, is_unit_assignment boolean,
  question_id uuid, question_code text, question_title text, question_sort int,
  status progress_status, completed_at timestamptz,
  review review_status, has_comment boolean
)
language sql stable security definer set search_path = public as $$
  select a.id, a.title, a.due_at, a.created_at,
         u.code, u.title, a.unit_id is not null,
         q.id, q.code, q.title, q.sort_order,
         coalesce(p.status, 'not_started'), p.completed_at,
         coalesce(p.review, 'unreviewed'), p.teacher_comment is not null
  from assignments a
  join questions q on (q.id = a.question_id or q.unit_id = a.unit_id) and q.is_published
  join units u on u.id = q.unit_id
  left join question_progress p on p.question_id = q.id and p.student_id = auth.uid()
  where a.id in (select my_assignment_ids())
  order by a.created_at desc, q.sort_order
$$;

revoke execute on function review_question(uuid, uuid, review_status, text) from public, anon;
revoke execute on function my_tasks() from public, anon;
grant execute on function review_question(uuid, uuid, review_status, text) to authenticated;
grant execute on function my_tasks() to authenticated;

notify pgrst, 'reload schema';
