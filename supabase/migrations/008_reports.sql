-- ============================================================
-- 008 問題回報：老師／學生回報題目或網站的問題，管理員處理並回覆
-- 在 SQL Editor 整段貼上執行一次即可（可重複執行）
-- ============================================================

do $$ begin
  create type report_status as enum ('open', 'in_progress', 'resolved');
exception when duplicate_object then null; end $$;

create table if not exists reports (
  id          uuid primary key default gen_random_uuid(),
  reporter_id uuid references profiles(id) on delete set null,   -- 帳號刪除後回報仍保留
  question_id uuid references questions(id) on delete set null,
  category    text not null,              -- 題目內容、測資或答案、網站操作、帳號登入、其他
  message     text not null check (length(message) between 1 and 2000),
  page        text,                       -- 回報時所在的頁面
  status      report_status not null default 'open',
  admin_reply text,
  handled_by  uuid references profiles(id) on delete set null,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
-- 若之前跑過舊版：讓刪除帳號時保留回報
alter table reports alter column reporter_id drop not null;
alter table reports drop constraint if exists reports_reporter_id_fkey;
alter table reports add constraint reports_reporter_id_fkey foreign key (reporter_id) references profiles(id) on delete set null;
create index if not exists reports_status_idx on reports(status, created_at desc);

alter table reports enable row level security;

drop policy if exists reports_select on reports;
drop policy if exists reports_insert on reports;
drop policy if exists reports_update on reports;
drop policy if exists reports_delete on reports;

-- 回報者看自己的；管理員看全部
create policy reports_select on reports for select
  using (reporter_id = auth.uid() or is_admin());
-- 任何登入者都能回報，但只能以自己的名義、狀態必須是 open
create policy reports_insert on reports for insert
  with check (reporter_id = auth.uid() and status = 'open' and admin_reply is null);
-- 只有管理員能更新（回覆、改狀態）與刪除
create policy reports_update on reports for update using (is_admin()) with check (is_admin());
create policy reports_delete on reports for delete using (is_admin());

grant select, insert, update, delete on reports to authenticated;

notify pgrst, 'reload schema';
