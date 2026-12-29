"""이월: 직전 일지의 항목을 양식 규칙(carry_over_from)에 따라 새 일지로 복사한다."""

from worklog.journal.domain.journal import Journal
from worklog.journal.infrastructure.repository import JournalRepository
from worklog.template.domain.form_template import FormTemplate


def carry_over(repo: JournalRepository, journal: Journal, template: FormTemplate) -> None:
    """저장은 하지만 커밋은 부르는 쪽이 한다.

    shortcut: 새 일지를 만들 때 한 번만 부른다. 그 뒤에 지난 일지에 더한 항목은 넘어오지 않는다.
    자주 아쉬우면 지운 이월 항목을 따로 기록하고 열 때마다 부른다.
    """
    receiving = [s for s in template.sections if s.carry_over_from]
    # 이월을 받는 칸(오늘 할 일, 진행 중)에 끝내지 않고 남은 항목도 같은 칸으로 넘어간다
    target = {s.key: s.key for s in receiving} | {s.carry_over_from: s.key for s in receiving}
    for item_id, section_key, content in repo.find_carry_over_source(
        journal.journal_date, list(target), journal.user_id
    ):
        journal.add_carried_item(target[section_key], content, item_id)
    repo.save(journal)
