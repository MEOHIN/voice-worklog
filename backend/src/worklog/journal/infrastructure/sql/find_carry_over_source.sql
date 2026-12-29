-- 오늘보다 앞선, 항목이 있는 가장 최근 일지에서 이월할 항목.
-- 달력상 어제가 아니라 일지를 찾으므로 주말·휴가는 저절로 건너뛴다.
-- from_sections = 이월할 칸 목록 (예: 'tomorrow_todo', 'today_todo', 'in_progress')
SELECT i.id, i.section_key, i.content
FROM journal_items i
JOIN journals j ON j.id = i.journal_id
WHERE j.user_id = :user_id
  AND j.journal_date = (
        SELECT MAX(p.journal_date) FROM journals p
        WHERE p.user_id = :user_id AND p.journal_date < :today
          AND EXISTS (SELECT 1 FROM journal_items x WHERE x.journal_id = p.id))
  AND i.section_key IN :from_sections  -- 괄호는 SQLAlchemy가 붙인다
  AND i.completed_at IS NULL  -- 완료 처리한 항목은 이월하지 않음
  AND NOT EXISTS (            -- 이미 다른 일지로 이월한 항목은 다시 이월하지 않음
        SELECT 1 FROM journal_items c WHERE c.carried_from_item_id = i.id)
ORDER BY i.section_key, i.position
