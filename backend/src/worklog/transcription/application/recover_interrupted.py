"""서버가 켜질 때: 처리하다 끊긴 녹음을 실패로 바꿔 [다시 시도]를 누를 수 있게 한다.

개발 서버와 폰용 서버가 DB를 함께 쓴다. 다른 서버가 처리 중이던 녹음도 잠깐 실패로 보일 수 있지만,
그쪽 처리가 끝나면 DONE으로 덮어쓰므로 결과는 잃지 않는다.
"""

from sqlalchemy import update
from sqlalchemy.orm import Session

from worklog.transcription.domain.recording import RecordingStatus
from worklog.transcription.infrastructure.orm import RecordingRow


def recover_interrupted(session: Session) -> int:
    result = session.execute(
        update(RecordingRow)
        .where(RecordingRow.status.in_([s.value for s in RecordingStatus if s.in_progress]))
        .values(status=RecordingStatus.FAILED.value, error_code="Interrupted")
    )
    session.commit()
    return result.rowcount
