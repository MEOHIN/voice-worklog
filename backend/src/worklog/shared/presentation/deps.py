"""라우터가 쓰는 공통 의존성: 조립된 컨테이너와 요청마다의 DB 세션."""

from collections.abc import Iterator
from datetime import date

from fastapi import Request
from sqlalchemy.orm import Session

from worklog.bootstrap import Container


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_session(request: Request) -> Iterator[Session]:
    yield from request.app.state.container.db.session()


def get_today() -> date:
    """오늘 날짜. 테스트에서 고정 날짜로 바꿔 끼운다."""
    return date.today()
