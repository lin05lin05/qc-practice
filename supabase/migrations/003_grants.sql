-- ============================================================
-- 003 資料表存取權限（新版 Supabase 專案不會自動開放新資料表給前端）
-- 實際能讀寫哪些資料，仍由 001 的 RLS 政策逐列把關
-- ============================================================
grant usage on schema public to anon, authenticated;

grant select, insert, update, delete on all tables in schema public to authenticated;
grant usage, select on all sequences in schema public to authenticated;
grant execute on all functions in schema public to authenticated;

-- 之後新增的資料表 / 函式也自動套用
alter default privileges in schema public grant select, insert, update, delete on tables to authenticated;
alter default privileges in schema public grant usage, select on sequences to authenticated;
alter default privileges in schema public grant execute on functions to authenticated;

-- 匯入函式維持只給登入者（函式內部再檢查是否為管理員）
revoke execute on function import_bank(jsonb) from anon;
