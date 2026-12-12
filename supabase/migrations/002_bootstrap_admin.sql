-- ============================================================
-- 建立第一個管理員帳號（只需執行一次）
-- 步驟 1：Supabase Dashboard → Authentication → Users → Add user → Create new user
--         Email：admin@tqc.local　Password：自己設定　勾選 Auto Confirm User
-- 步驟 2：把下面這段貼到 SQL Editor 執行
--         （登入時帳號輸入 admin，系統會自動轉成 admin@tqc.local）
-- ============================================================
insert into profiles (id, username, display_name, role)
select id, 'admin', '管理員', 'admin'
from auth.users
where email = 'admin@tqc.local'
on conflict (id) do update set role = 'admin';

-- 確認：應該看到一筆 role = admin
select username, display_name, role from profiles;
