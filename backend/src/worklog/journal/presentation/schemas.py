"""일지 API의 요청·응답 모양. 화면(frontend)과의 약속이므로 바꿀 때는 양쪽을 함께 고친다."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from worklog.template.presentation.router import SectionOut

RecordingStatusLiteral = Literal["UPLOADED", "TRANSCRIBING", "CLASSIFYING", "DONE", "FAILED"]


class ItemOut(BaseModel):
    id: int
    section_key: str
    content: str
    position: int
    source: Literal["AI", "USER", "CARRIED_OVER"]
    user_edited: bool
    evidence_quote: str | None
    evidence_status: Literal["VERIFIED", "FUZZY", "NOT_FOUND"] | None
    evidence_start: int | None  # 받아 적은 말에서의 위치(글자 단위)
    evidence_end: int | None
    evidence_acknowledged: bool
    completed_at: datetime | None
    recording_id: int | None


class RecordingOut(BaseModel):
    id: int
    status: RecordingStatusLiteral
    section: str | None
    error_message: str | None  # 실패한 이유. 사용자가 할 수 있는 일이 있을 때만


class JournalOut(BaseModel):
    date: date
    status: Literal["OPEN", "CLOSED"]
    template_code: str
    template_version: int
    sections: list[SectionOut]
    items: list[ItemOut]
    recordings: list[RecordingOut]
    unclosed_date: date | None  # 이 날짜보다 앞선, 아직 마감하지 않은 가장 최근 일지
    closed_at: datetime | None
    prev_date: date | None  # 바로 앞뒤 일지의 날짜
    next_date: date | None


class SectionCountOut(BaseModel):
    key: str
    label: str
    count: int


class MatchOut(BaseModel):
    label: str  # 칸 이름
    content: str


class JournalSummaryOut(BaseModel):
    date: date
    status: Literal["OPEN", "CLOSED"]
    sections: list[SectionCountOut]
    matches: list[MatchOut]  # 검색어가 들어간 항목. 검색하지 않으면 빈 목록


class JournalListOut(BaseModel):
    items: list[JournalSummaryOut]
    total: int


class StatusOut(BaseModel):
    recordings: list[RecordingOut]


class ItemOpIn(BaseModel):
    op: Literal["add", "update", "move", "delete", "acknowledge", "complete"]
    id: int | None = None
    section_key: str | None = None
    content: str | None = Field(default=None, max_length=2000)


class PatchItemsIn(BaseModel):
    ops: list[ItemOpIn]


class CloseIn(BaseModel):
    confirm_unverified: bool = False


class TranscriptOut(BaseModel):
    text: str
    original_text: str


class TranscriptIn(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]


class UploadOut(BaseModel):
    recording_id: int
    status: RecordingStatusLiteral
