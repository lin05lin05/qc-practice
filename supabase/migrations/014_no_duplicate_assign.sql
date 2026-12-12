-- 014：同一個單元／題目／ITS 小節／模擬試題，不能重複指派給同一個班級或同一位學生
-- （畫面上已經隱藏重複的選項，這裡是資料庫層的保險；學生原本的進度不受影響）

-- ── TQC ──
create or replace function check_assign_duplicate() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  na assignments;
begin
  select * into na from assignments where id = new.assignment_id;
  if exists (
    select 1
    from assignment_recipients r
    join assignments a on a.id = r.assignment_id
    where r.assignment_id <> new.assignment_id
      and (r.group_id = new.group_id or r.student_id = new.student_id)
      and (
        (na.unit_id is not null and a.unit_id = na.unit_id)
        or (na.question_id is not null and a.question_id = na.question_id)
        -- 整個單元已經指派過，裡面的題目就不用再單獨指派
        or (na.question_id is not null and a.unit_id = (select unit_id from questions where id = na.question_id))
      )
  ) then
    raise exception '這個單元或題目已經指派給這個班級／學生了，不能重複指派';
  end if;
  return new;
end $$;

drop trigger if exists assignment_recipients_no_dup on assignment_recipients;
create trigger assignment_recipients_no_dup before insert on assignment_recipients
  for each row execute function check_assign_duplicate();

-- ── ITS ──
create or replace function its_check_assign_duplicate() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  na its_assignments;
begin
  select * into na from its_assignments where id = new.assignment_id;
  if exists (
    select 1
    from its_assignment_recipients r
    join its_assignments a on a.id = r.assignment_id
    where r.assignment_id <> new.assignment_id
      and (r.group_id = new.group_id or r.student_id = new.student_id)
      and (a.section_id = na.section_id or a.exam_id = na.exam_id)
  ) then
    raise exception '這個 ITS 小節或模擬試題已經指派給這個班級／學生了，不能重複指派';
  end if;
  return new;
end $$;

drop trigger if exists its_assignment_recipients_no_dup on its_assignment_recipients;
create trigger its_assignment_recipients_no_dup before insert on its_assignment_recipients
  for each row execute function its_check_assign_duplicate();
