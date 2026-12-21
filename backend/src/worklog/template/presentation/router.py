from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from worklog.shared.presentation.deps import get_session
from worklog.template.domain.form_template import FormTemplate
from worklog.template.infrastructure.repository import TemplateRepository

router = APIRouter(prefix="/api/templates", tags=["templates"])
SessionDep = Annotated[Session, Depends(get_session)]


class SectionOut(BaseModel):
    key: str
    label: str
    order: int


class TemplateOut(BaseModel):
    code: str
    version: int
    name: str
    sections: list[SectionOut]
    stt_terms: list[str]


def to_out(t: FormTemplate) -> TemplateOut:
    return TemplateOut(
        code=t.code,
        version=t.version,
        name=t.name,
        sections=[SectionOut(key=s.key, label=s.label, order=s.order) for s in t.sections],
        stt_terms=list(t.stt_terms),
    )


@router.get("", response_model=list[TemplateOut])
def list_templates(session: SessionDep) -> list[TemplateOut]:
    return [to_out(t) for t in TemplateRepository(session).list_latest()]


@router.get("/{code}", response_model=TemplateOut)
def get_template(code: str, session: SessionDep) -> TemplateOut:
    return to_out(TemplateRepository(session).get(code))
