"""양식 저장소와 기본 양식 시드."""

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from worklog.shared.domain.errors import NotFound
from worklog.template.domain.form_template import FormTemplate
from worklog.template.infrastructure.orm import FormTemplateRow

SEED_DIR = Path(__file__).parent / "seeds"
DEFAULT_SEED = SEED_DIR / "daily_worklog.v1.json"


class TemplateRepository:
    def __init__(self, session: Session) -> None:
        self.s = session

    def list_latest(self) -> list[FormTemplate]:
        rows = self.s.scalars(select(FormTemplateRow).order_by(FormTemplateRow.code)).all()
        latest: dict[str, FormTemplateRow] = {}
        for r in rows:
            if r.code not in latest or r.version > latest[r.code].version:
                latest[r.code] = r
        return [FormTemplate.from_definition(r.definition_json) for r in latest.values()]

    def get(self, code: str, version: int | None = None) -> FormTemplate:
        q = select(FormTemplateRow).where(FormTemplateRow.code == code)
        q = (
            q.where(FormTemplateRow.version == version)
            if version is not None
            else q.order_by(FormTemplateRow.version.desc())
        )
        row = self.s.scalars(q.limit(1)).first()
        if row is None:
            raise NotFound(f"양식을 찾을 수 없어요: {code}")
        return FormTemplate.from_definition(row.definition_json)

    def get_default(self) -> FormTemplate:
        row = self.s.scalars(
            select(FormTemplateRow)
            .where(FormTemplateRow.is_default.is_(True))
            .order_by(FormTemplateRow.version.desc())
            .limit(1)
        ).first()
        if row is None:
            raise NotFound("기본 양식이 없어요. 시드를 먼저 넣어 주세요.")
        return FormTemplate.from_definition(row.definition_json)


def seed_default_template(session: Session, path: Path = DEFAULT_SEED) -> bool:
    """기본 양식을 넣는다. 이미 있으면 건너뛴다(여러 번 실행해도 안전). 넣었으면 True."""
    definition = json.loads(path.read_text(encoding="utf-8"))
    exists = session.scalars(
        select(FormTemplateRow).where(
            FormTemplateRow.code == definition["code"],
            FormTemplateRow.version == definition["version"],
        )
    ).first()
    if exists:
        return False
    session.add(
        FormTemplateRow(
            code=definition["code"],
            version=definition["version"],
            name=definition["name"],
            definition_json=definition,
            is_default=True,
        )
    )
    session.commit()
    return True
