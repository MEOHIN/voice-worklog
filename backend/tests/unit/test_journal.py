from datetime import date

import pytest

from worklog.journal.domain.evidence import Evidence, EvidenceStatus
from worklog.journal.domain.journal import (
    ItemSource,
    Journal,
    NotCompletable,
    UnknownSection,
)
from worklog.journal.infrastructure.fake_classifier import FakeJournalClassifier
from worklog.template.domain.form_template import FormTemplate
from worklog.template.infrastructure.repository import DEFAULT_SEED

NO_EVIDENCE = Evidence("지어낸 말", EvidenceStatus.NOT_FOUND, 0)
KEYS = ("today_todo", "in_progress", "today_done", "tomorrow_todo")


def make_journal() -> Journal:
    return Journal(date(2026, 12, 21), "daily-worklog", 1, KEYS)


def test_new_ai_items_append_after_existing_ones() -> None:
    j = make_journal()
    j.add_user_item("today_done", "직접 쓴 항목")
    item = j.add_ai_item("today_done", "AI 항목", NO_EVIDENCE, recording_id=1)
    assert item.position == 2
    assert item.source is ItemSource.AI


@pytest.mark.parametrize("section", ["today_todo", "in_progress"])
def test_complete_moves_item_to_done_and_moving_back_undoes_it(section: str) -> None:
    j = make_journal()
    item = j.add_user_item(section, "검색 기능")
    item.id = 10
    j.complete_item(10)
    assert item.section_key == "today_done" and item.completed_at
    with pytest.raises(NotCompletable):
        j.complete_item(10)
    j.move_item(10, section)
    assert item.completed_at is None


def test_move_places_item_before_target_or_at_end() -> None:
    j = make_journal()
    for n in (1, 2, 3):
        j.add_user_item("today_todo", str(n)).id = n
    j.add_user_item("in_progress", "4").id = 4

    def order(section: str) -> str:
        items = [i for i in j.items if i.section_key == section]
        return "".join(i.content for i in sorted(items, key=lambda i: i.position))

    j.move_item(3, "today_todo", before_id=1)
    assert order("today_todo") == "312"
    assert not any(i.user_edited for i in j.items)  # 순서만 바꾼 것은 고친 것이 아니다
    j.move_item(3, "today_todo")
    assert order("today_todo") == "123"
    j.move_item(4, "today_todo", before_id=2)
    assert order("today_todo") == "1423"
    j.move_item(1, "today_todo", before_id=99)  # 그 사이 사라진 항목이면 맨 끝
    assert order("today_todo") == "4231"


def test_unknown_section_is_rejected() -> None:
    with pytest.raises(UnknownSection):
        make_journal().add_user_item("lunch_menu", "김밥")


def test_editing_marks_item_as_user_edited() -> None:
    j = make_journal()
    item = j.add_ai_item("today_todo", "원래", NO_EVIDENCE, recording_id=1)
    item.id = 10
    j.edit_item(10, "고친 내용")
    assert item.user_edited and item.content == "고친 내용"
    assert item.evidence_acknowledged  # 고치면 근거 없음 경고도 풀린다


def test_moving_keeps_warning_until_acknowledged() -> None:
    j = make_journal()
    item = j.add_ai_item("today_todo", "항목", NO_EVIDENCE, recording_id=1)
    item.id = 10
    j.move_item(10, "today_done")
    assert not item.evidence_acknowledged
    j.acknowledge_evidence(10)
    assert item.evidence_acknowledged


def test_fake_classifier_respects_target_section() -> None:
    import json

    template = FormTemplate.from_definition(json.loads(DEFAULT_SEED.read_text(encoding="utf-8")))
    items = FakeJournalClassifier().classify("하나. 둘.", template, "tomorrow_todo")
    assert [i.section_key for i in items] == ["tomorrow_todo", "tomorrow_todo"]
    assert items[0].evidence_quote == "하나."
