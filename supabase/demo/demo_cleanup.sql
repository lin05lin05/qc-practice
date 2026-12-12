-- 清除示範資料：刪除 demo_teacher 與 demo01～demo05（連同示範班、指派、作答紀錄）
delete from auth.users where email in ('demo_teacher@tqc.local', 'demo01@tqc.local', 'demo02@tqc.local',
                                       'demo03@tqc.local', 'demo04@tqc.local', 'demo05@tqc.local');
select '已清除示範資料' as result;
