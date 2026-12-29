"""Claude 분류 어댑터: 받아 적은 글 → 칸별 항목. 출력은 양식에서 만든 JSON 스키마로 강제한다."""

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import anthropic
from sqlalchemy.orm import Session

from worklog.journal.domain.ports import CarriedItem, ClassifiedItem
from worklog.journal.infrastructure.orm import LlmCallRow
from worklog.template.domain.form_template import FormTemplate

PROMPT_VERSION = "classify.v2"
_PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")


class ClassificationFailed(Exception):
    """응답은 왔지만 쓸 수 없음(거절, 길이 초과 등)."""


NEW = "new"  # 이월된 항목과 다른 일


def _schema(section_keys: list[str], carried_ids: list[str]) -> dict[str, Any]:
    item = {
        "type": "object",
        "properties": {
            "section": {"type": "string", "enum": section_keys},
            "content": {"type": "string", "description": "간결한 명사형 항목"},
            "evidence": {"type": "string", "description": "받아 적은 글에서 그대로 복사한 근거"},
            "same_as": {
                "type": "string",
                "enum": [NEW, *carried_ids],
                "description": "같은 일인 이월 항목의 번호. 없으면 new",
            },
        },
        "required": ["section", "content", "evidence", "same_as"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"items": {"type": "array", "items": item}},
        "required": ["items"],
        "additionalProperties": False,
    }


class ClaudeJournalClassifier:
    def __init__(
        self,
        client: anthropic.Anthropic,
        model: str,
        effort: str,
        session_factory: Callable[[], Session],
    ) -> None:
        self.client = client
        self.model = model
        self.effort = effort
        self.session_factory = session_factory

    def classify(
        self,
        transcript: str,
        template: FormTemplate,
        target_section: str | None,
        carried: list[CarriedItem],
    ) -> list[ClassifiedItem]:
        sections = [s for s in template.sections if target_section in (None, s.key)]
        guide = "\n".join(f"- {s.key} ({s.label}): {s.llm_hint}" for s in sections)
        labels = {s.key: s.label for s in template.sections}
        known = "\n".join(
            f"- {c.id} [{labels[c.section_key]}] {' '.join(c.content.split())}" for c in carried
        )
        schema = _schema([s.key for s in sections], [str(c.id) for c in carried])
        call = LlmCallRow(
            provider="anthropic",
            model=self.model,
            purpose="classify",
            prompt_version=PROMPT_VERSION,
            effort=self.effort,
        )
        started = time.perf_counter()
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": f"<sections>\n{guide}\n</sections>\n\n"
                        f"<carried>\n{known}\n</carried>\n\n"
                        f"<transcript>\n{transcript}\n</transcript>",
                    }
                ],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": schema},
                },
                # 안전 분류기가 잘못 거절하면 서버가 다른 모델로 이어서 처리한다
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
            call.model = response.model
            call.input_tokens = response.usage.input_tokens
            call.output_tokens = response.usage.output_tokens
            call.stop_reason = response.stop_reason
            if response.stop_reason != "end_turn":
                raise ClassificationFailed(response.stop_reason)
            text = next(b.text for b in reversed(response.content) if b.type == "text")
            return [
                ClassifiedItem(
                    i["section"],
                    i["content"],
                    i["evidence"],
                    None if i["same_as"] == NEW else int(i["same_as"]),
                )
                for i in json.loads(text)["items"]
            ]
        except Exception as exc:
            call.error_code = type(exc).__name__[:50]
            raise
        finally:
            call.latency_ms = round((time.perf_counter() - started) * 1000)
            with self.session_factory() as s:
                s.add(call)
                s.commit()
