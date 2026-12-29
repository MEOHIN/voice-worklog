-- 검색어가 들어간 항목을 최신 일지부터. 일지별로 묶는 일은 저장소가 한다.
-- shortcut: LIKE '%…%'는 항목을 모두 훑는다. 수만 건을 넘어 느려지면 FTS5 trigram으로 바꾼다
SELECT i.journal_id, i.section_key, i.content
FROM journal_items i
JOIN journals j ON j.id = i.journal_id
WHERE j.user_id = :user_id
  AND i.content LIKE :pattern ESCAPE '\'
ORDER BY j.journal_date DESC, i.section_key, i.position
