from datetime import date

import pytest

from worklog.journal.domain.journal import (
    ItemSource,
    Journal,
    JournalStatus,
    UnknownSection,
)
from worklog.journal.infrastructure.fake_classifier import FakeJournalClassifier
from worklog.shared.domain.errors import JournalClosed
from worklog.template.domain.form_template import FormTemplate
from worklog.template.infrastructure.repository import DEFAULT_SEED

KEYS = ("today_todo", "in_progress", "today_done", "tomorrow_todo")


def make_journal() -> Journal:
    return Journal(date(2026, 12, 21), "daily-worklog", 1, KEYS)


def test_new_ai_items_append_after_existing_ones() -> None:
    j = make_journal()
    j.add_user_item("today_done", "직접 쓴 항목")
    item = j.add_ai_item("today_done", "AI 항목", "근거 문장", recording_id=1)
    assert item.position == 2
    assert item.source is ItemSource.AI


def test_closed_journal_rejects_changes() -> None:
    j = make_journal()
    j.status = JournalStatus.CLOSED
    with pytest.raises(JournalClosed):
        j.add_user_item("today_todo", "추가")


def test_unknown_section_is_rejected() -> None:
    with pytest.raises(UnknownSection):
        make_journal().add_user_item("lunch_menu", "김밥")


def test_editing_marks_item_as_user_edited() -> None:
    j = make_journal()
    item = j.add_ai_item("today_todo", "원래", "원래", recording_id=1)
    item.id = 10
    j.edit_item(10, "고친 내용")
    assert item.user_edited and item.content == "고친 내용"


def test_fake_classifier_respects_target_section() -> None:
    import json

    template = FormTemplate.from_definition(json.loads(DEFAULT_SEED.read_text(encoding="utf-8")))
    items = FakeJournalClassifier().classify("하나. 둘.", template, "tomorrow_todo")
    assert [i.section_key for i in items] == ["tomorrow_todo", "tomorrow_todo"]
    assert items[0].evidence_quote == "하나."
