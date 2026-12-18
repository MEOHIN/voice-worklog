# 음성 업무일지 (voice-worklog)

말로 하루 업무를 기록하면 STT로 받아 적고, LLM이 업무일지 양식(오늘 할 일 · 진행 중 · 오늘 한 일 · 내일 할 일)에 자동으로 채워 주는 도구입니다.

> 현재 단계: **설계 완료, 개발 시작 전** (2026-12-18)

## 핵심 흐름

녹음 → STT로 텍스트 변환 → LLM이 양식 칸별로 분류해 자동 입력(근거 문장 포함) → 같은 화면에서 바로 수정·자동 저장 → 하루 한 번 마감 → PDF 출력

## 설계 원칙

- 양식은 코드에 고정하지 않고 **데이터(JSON)**로 정의
- 외부 서비스(STT·LLM·PDF)는 **Port/Adapter**로 감싸 교체 가능하게
- "말하지 않은 내용은 넣지 않는다" — 프롬프트만이 아니라 **서버 검증 코드**로 보장
- 결정은 ADR로, 실험은 리포트로 저장소에 남김

## 기술 스택 (예정)

Next.js(React · TypeScript) · FastAPI(Python 3.12) · SQLite + SQLAlchemy · OpenAI `gpt-4o-transcribe`(STT) · Claude Opus 5.5(분류) · Playwright(PDF)

## 설계 문서

| 문서 | 내용 |
|---|---|
| [`plan/output/01_시스템_아키텍처.html`](plan/output/01_시스템_아키텍처.html) | 구성도, 처리 흐름, 상태 전이, ADR 11개, 확정 사항 |
| [`plan/output/02_소프트웨어_아키텍처.html`](plan/output/02_소프트웨어_아키텍처.html) | DDD 컨텍스트, 도메인 모델, 폴더 트리, 데이터 모델, API |
| [`plan/output/03_기능구조도_WBS.html`](plan/output/03_기능구조도_WBS.html) | 기능 구조(WBS, 4단계) |
| [`plan/output/04_IA_정보구조도.html`](plan/output/04_IA_정보구조도.html) | 사이트맵, 화면 정의, 사용자 흐름 |
| [`plan/output/05_작업일정.html`](plan/output/05_작업일정.html) | 날짜별 작업 계획 |
| [`plan/기획.md`](plan/기획.md) | 원본 기획 |

HTML 문서는 저장소를 내려받아 브라우저로 열어 보세요.

## 개인정보와 외부 전송

- 오디오는 OpenAI로, 받아 적은 텍스트와 양식 정의는 Anthropic으로 전송됩니다.
- DB·오디오 원본·PDF는 로컬에만 저장합니다. API 키는 `backend/.env`에만 둡니다(Git 제외).
