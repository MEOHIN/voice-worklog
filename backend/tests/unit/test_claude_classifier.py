"""Claude 어댑터: 가짜 클라이언트로 요청 모양과 실패 처리를 확인한다(실제 호출 없음)."""

import json
from types import SimpleNamespace

import pytest

from worklog.bootstrap import Container
from worklog.journal.infrastructure.claude_classifier import (
    ClassificationFailed,
    ClaudeJournalClassifier,
)
from worklog.journal.infrastructure.orm import LlmCallRow
from worklog.template.infrastructure.repository import TemplateRepository


class StubClient:
    def __init__(self, stop_reason: str = "end_turn") -> None:
        self.beta = SimpleNamespace(messages=self)
        self.stop_reason = stop_reason
        self.request: dict = {}

    def create(self, **request):
        self.request = request
        item = {"section": "today_done", "content": "버그 수정", "evidence": "버그를 고쳤어요"}
        return SimpleNamespace(
            model="claude-test",
            usage=SimpleNamespace(input_tokens=10, output_tokens=5),
            stop_reason=self.stop_reason,
            content=[
                SimpleNamespace(type="thinking"),
                SimpleNamespace(type="text", text=json.dumps({"items": [item]})),
            ],
        )


def classify(container: Container, client: StubClient, target: str | None):
    classifier = ClaudeJournalClassifier(client, "claude-test", "low", container.db.session_factory)
    with container.db.session_factory() as s:
        template = TemplateRepository(s).get("daily-worklog")
    return classifier.classify("버그를 고쳤어요", template, target)


def allowed_sections(client: StubClient) -> list[str]:
    schema = client.request["output_config"]["format"]["schema"]
    return schema["properties"]["items"]["items"]["properties"]["section"]["enum"]


def test_target_section_limits_schema_to_that_section(container: Container) -> None:
    client = StubClient()
    [item] = classify(container, client, "today_done")
    assert (item.section_key, item.content) == ("today_done", "버그 수정")
    assert allowed_sections(client) == ["today_done"]
    classify(container, client, None)
    assert len(allowed_sections(client)) == 4


def test_unusable_response_fails_and_is_logged(container: Container) -> None:
    with pytest.raises(ClassificationFailed):
        classify(container, StubClient(stop_reason="refusal"), None)
    with container.db.session_factory() as s:
        call = s.query(LlmCallRow).one()
    assert (call.stop_reason, call.error_code) == ("refusal", "ClassificationFailed")
