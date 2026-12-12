-- ============================================================
-- 013 學生帳號密碼清單：老師可隨時看到、複製、修改學生的帳號／姓名／密碼
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

-- 學生目前的登入密碼（由老師設定，方便隨時輸出給學生）。只有管理該學生的老師與管理員讀得到，學生讀不到。
create table if not exists student_secrets (
  student_id uuid primary key references profiles(id) on delete cascade,
  password   text not null check (length(password) >= 6),
  updated_at timestamptz not null default now()
);
alter table student_secrets enable row level security;
drop policy if exists student_secrets_all on student_secrets;
create policy student_secrets_all on student_secrets for all
  using (manages_student(student_id)) with check (manages_student(student_id));
grant select, insert, update, delete on student_secrets to authenticated;

-- 既有班級學生：先帶入班級統一密碼
insert into student_secrets (student_id, password)
select gm.student_id, cs.password
from group_members gm join class_secrets cs on cs.group_id = gm.group_id
join profiles p on p.id = gm.student_id and p.role = 'student'
on conflict (student_id) do nothing;

-- 修改帳號名稱（登入用的帳號）
create or replace function admin_update_username(p_user_id uuid, p_username text) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_role user_role;
  v_username text := lower(trim(p_username));
  v_email text;
begin
  select role into v_role from profiles where id = p_user_id;
  if v_role is null then raise exception '找不到這個帳號'; end if;
  if not (is_admin() or (v_role = 'student' and manages_student(p_user_id))) then
    raise exception '沒有權限修改這個帳號';
  end if;
  if v_username !~ '^[a-z0-9_.-]{3,32}$' then
    raise exception '帳號「%」格式不正確：需 3～32 個英文小寫、數字或 _ . -', p_username;
  end if;
  v_email := v_username || '@tqc.local';
  if exists (select 1 from profiles where username = v_username and id <> p_user_id)
     or exists (select 1 from auth.users where email = v_email and id <> p_user_id) then
    raise exception '帳號「%」已經有人使用', v_username;
  end if;
  update profiles set username = v_username where id = p_user_id;
  update auth.users set email = v_email, updated_at = now() where id = p_user_id;
  update auth.identities set identity_data = jsonb_set(identity_data, '{email}', to_jsonb(v_email)), updated_at = now()
  where user_id = p_user_id and provider = 'email';
end $$;
revoke execute on function admin_update_username(uuid, text) from public, anon;
grant execute on function admin_update_username(uuid, text) to authenticated;

notify pgrst, 'reload schema';
