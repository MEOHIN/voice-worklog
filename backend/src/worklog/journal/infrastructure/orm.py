from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from worklog.shared.infrastructure.db import Base


class JournalRow(Base):
    __tablename__ = "journals"
    __table_args__ = (UniqueConstraint("user_id", "journal_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, default=1)
    journal_date: Mapped[date] = mapped_column(Date)
    template_code: Mapped[str] = mapped_column(String(64))
    template_version: Mapped[int] = mapped_column(Integer)
    # status, closed_at: 마감을 없앤 뒤로 쓰지 않는다. 이전 기록을 지우지 않으려고 열만 남겼다
    status: Mapped[str] = mapped_column(String(10), default="OPEN")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime)


class JournalItemRow(Base):
    __tablename__ = "journal_items"
    __table_args__ = (
        Index("ix_journal_items_journal_section", "journal_id", "section_key"),
        # 같은 원본은 한 번만 이월한다
        Index("ux_journal_items_carried_from", "carried_from_item_id", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    journal_id: Mapped[int] = mapped_column(ForeignKey("journals.id", ondelete="CASCADE"))
    section_key: Mapped[str] = mapped_column(String(64))
    content: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(20))
    user_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    evidence_quote: Mapped[str | None] = mapped_column(Text)
    evidence_status: Mapped[str | None] = mapped_column(String(10))
    evidence_score: Mapped[float | None] = mapped_column(Float)
    evidence_start: Mapped[int | None] = mapped_column(Integer)
    evidence_end: Mapped[int | None] = mapped_column(Integer)
    evidence_acknowledged: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false()
    )
    carried_from_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("journal_items.id", name="fk_journal_items_carried_from", ondelete="SET NULL")
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    recording_id: Mapped[int | None] = mapped_column(ForeignKey("recordings.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class LlmCallRow(Base):
    """LLM 호출 기록(비용·속도·오류 분석용). 받아 적은 글은 남기지 않는다."""

    __tablename__ = "llm_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    purpose: Mapped[str] = mapped_column(String(20))
    prompt_version: Mapped[str] = mapped_column(String(50))
    effort: Mapped[str] = mapped_column(String(10))
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    latency_ms: Mapped[int] = mapped_column(Integer)
    stop_reason: Mapped[str | None] = mapped_column(String(50))
    error_code: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
