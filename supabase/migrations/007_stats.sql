-- ============================================================
-- 007 Phase 4：統計
-- submission_stats：老師管理的學生，每人每題的提交次數、第一次提交是否通過、最後提交時間
-- （只回傳統計數字，不回傳程式碼，資料量小）
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

create or replace function submission_stats() returns table (
  student_id uuid, question_id uuid, attempts int, first_passed boolean, ever_passed boolean, last_submitted timestamptz
)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_staff() then
    raise exception '只有老師與管理員可以查看統計';
  end if;
  return query
    select s.student_id, s.question_id,
           count(*)::int,
           (array_agg(s.io_passed order by s.created_at))[1],
           bool_or(s.io_passed),
           max(s.created_at)
    from submissions s
    where manages_student(s.student_id)
    group by s.student_id, s.question_id;
end;
$$;

revoke execute on function submission_stats() from public, anon;
grant execute on function submission_stats() to authenticated;

notify pgrst, 'reload schema';
