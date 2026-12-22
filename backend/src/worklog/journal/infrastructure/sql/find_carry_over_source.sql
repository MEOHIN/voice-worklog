-- 오늘보다 앞선, 가장 최근에 마감한 일지에서 이월할 항목.
-- 달력상 어제가 아니라 마감한 일지를 찾으므로 주말·휴가는 저절로 건너뛴다.
-- from_sections = 양식의 carry_over_from 값 목록 (예: 'tomorrow_todo', 'in_progress')
SELECT i.id, i.section_key, i.content
FROM journal_items i
JOIN journals j ON j.id = i.journal_id
WHERE j.user_id = :user_id
  AND j.status = 'CLOSED'
  AND j.journal_date = (
        SELECT MAX(journal_date) FROM journals
        WHERE user_id = :user_id AND status = 'CLOSED' AND journal_date < :today)
  AND i.section_key IN :from_sections  -- 괄호는 SQLAlchemy가 붙인다
  AND i.completed_at IS NULL  -- 완료 처리한 '진행 중' 항목은 이월하지 않음
  AND NOT EXISTS (            -- 이미 다른 일지로 이월한 항목은 다시 이월하지 않음
        SELECT 1 FROM journal_items c WHERE c.carried_from_item_id = i.id)
ORDER BY i.section_key, i.position
