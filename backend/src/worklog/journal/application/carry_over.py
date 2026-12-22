"""이월: 직전에 마감한 일지의 항목을 양식 규칙(carry_over_from)에 따라 오늘 일지로 복사한다."""

from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.template.domain.form_template import FormTemplate


def carry_over(repo: JournalRepository, journal: Journal, template: FormTemplate) -> None:
    """저장은 하지만 커밋은 부르는 쪽이 한다.

    shortcut: 이월된 항목을 지우면 이월 표시도 사라져, 마감을 여러 날 밀렸다가 처리할 때
    다시 나타날 수 있다. 실제로 불편하면 이월 기록을 별도 테이블로 옮긴다.
    """
    target = {s.carry_over_from: s.key for s in template.sections if s.carry_over_from}
    for item_id, section_key, content in repo.find_carry_over_source(
        journal.journal_date, list(target), journal.user_id
    ):
        journal.add_carried_item(target[section_key], content, item_id)
    repo.save(journal)
