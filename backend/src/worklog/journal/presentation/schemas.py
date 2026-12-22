"""일지 API의 요청·응답 모양. 화면(frontend)과의 약속이므로 바꿀 때는 양쪽을 함께 고친다."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from worklog.template.presentation.router import SectionOut

RecordingStatusLiteral = Literal["UPLOADED", "TRANSCRIBING", "CLASSIFYING", "DONE", "FAILED"]


class ItemOut(BaseModel):
    id: int
    section_key: str
    content: str
    position: int
    source: Literal["AI", "USER"]
    user_edited: bool
    evidence_quote: str | None
    evidence_status: Literal["VERIFIED", "FUZZY", "NOT_FOUND"] | None
    evidence_acknowledged: bool
    recording_id: int | None


class RecordingOut(BaseModel):
    id: int
    status: RecordingStatusLiteral
    section: str | None


class JournalOut(BaseModel):
    date: date
    status: Literal["OPEN", "CLOSED"]
    template_code: str
    template_version: int
    sections: list[SectionOut]
    items: list[ItemOut]
    recordings: list[RecordingOut]


class StatusOut(BaseModel):
    recordings: list[RecordingOut]


class ItemOpIn(BaseModel):
    op: Literal["add", "update", "move", "delete", "acknowledge"]
    id: int | None = None
    section_key: str | None = None
    content: str | None = Field(default=None, max_length=2000)


class PatchItemsIn(BaseModel):
    ops: list[ItemOpIn]


class UploadOut(BaseModel):
    recording_id: int
    status: RecordingStatusLiteral
