# 음성 업무일지 (voice-worklog)

[![CI](https://github.com/MEOHIN/voice-worklog/actions/workflows/ci.yml/badge.svg)](https://github.com/MEOHIN/voice-worklog/actions/workflows/ci.yml)

말로 하루 업무를 기록하면 STT로 받아 적고, LLM이 업무일지 양식(오늘 할 일 · 진행 중 · 오늘 한 일 · 내일 할 일)에 자동으로 채워 주는 도구입니다.

[![음성 업무일지 데모 영상 보기](https://i.ytimg.com/vi/VXAvOU0977o/maxresdefault.jpg)](https://youtu.be/VXAvOU0977o)

**[데모 영상 (89초)](https://youtu.be/VXAvOU0977o)**: 녹음 → 자동 정리 → 근거 확인 → PDF → 이월 → 검색. 실제 앱을 실제 AI API에 연결했고, 목소리는 이 앱으로 남긴 실제 녹음입니다.

**[개발 기록](https://blog.naver.com/PostList.naver?blogId=meohin&categoryNo=93&from=postList)**: 기획부터 CI까지의 고민과 결정을 블로그에 연재했습니다.

> 현재 단계: **MVP 완성** (2026-12-29) — 녹음 → 받아 적기 → 칸별 분류 → 근거 검증 → 수정 → 자동 이월 → 지난 일지 보기·검색 → PDF까지 연결됨

## 실행 방법 (Windows 기준)

> 개발 환경을 다시 만들거나 코드를 검토할 때 보는 안내입니다. 그 밖의 사용은 허락이 필요합니다([저작권](#저작권)).

필요한 것: [uv](https://docs.astral.sh/uv/)(Python 3.12를 알아서 받음), Node.js 22 이상

**1) 백엔드** — 터미널 하나에서
```
cd backend
uv sync
uv run playwright install chromium --only-shell
uv run alembic upgrade head
uv run python scripts/seed_templates.py
uv run uvicorn worklog.main:create_app --factory --reload
```
http://localhost:8000/docs 에서 API 문서를 볼 수 있습니다.

**2) 프론트엔드** — 다른 터미널에서
```
cd frontend
npm install
npm run dev
```
브라우저에서 http://localhost:3000 을 열고, 녹음 → 정지하면 내용에 맞는 칸에 항목이 채워집니다. 항목을 눌러 바로 고칠 수 있습니다(자동 저장).

처음에는 API 키 없이 동작하는 **Fake 어댑터**를 씁니다. 무엇을 말하든 정해 둔 문장이 받아 적힌 것으로 처리됩니다.

실제 API를 쓰려면 `backend/.env.example`을 `backend/.env`로 복사해 키를 넣고 `STT_PROVIDER=openai`, `CLASSIFIER_PROVIDER=claude`로 바꾼 뒤 백엔드를 다시 켭니다. 녹음할 때마다 두 회사로 데이터가 전송되고 비용이 나옵니다. 테스트는 이 설정과 상관없이 외부 API를 부르지 않습니다.

## 폰에서 쓰기 (Tailscale)

앱과 데이터는 PC에 두고, 폰은 [Tailscale](https://tailscale.com/) 사설망으로 접속합니다. PC가 켜져 있어야 합니다. 폰용 서버는 개발 서버(3000·8000)와 따로 3100·8100에서 돕니다.

1. `backend/.env`의 `PHONE_LOGIN`에 내 Tailscale 로그인 이메일을 넣습니다. 이 계정만 일지를 볼 수 있습니다. `DEPLOY_REPO`에는 **내가 관리하는 저장소**(`계정/이름`)를 넣습니다. 그 저장소의 `main`이 이 PC에서 자동으로 실행되므로 남의 저장소는 적지 않습니다.
2. `scripts/start-server.ps1`을 실행합니다. 처음에는 GitHub에서 받아 빌드하느라 몇 분 걸립니다. 서버가 꺼지면 다시 켭니다. 시작프로그램에 바로 가기를 넣으면 로그인할 때 자동으로 켜집니다.
3. PC에서 한 번만 실행합니다.
   ```
   tailscale set --unattended
   tailscale serve --bg http://127.0.0.1:3100
   tailscale serve --bg --set-path /api http://127.0.0.1:8100/api
   ```
4. 폰에 Tailscale을 설치해 같은 계정으로 로그인하고, `tailscale serve status`에 나온 https 주소를 엽니다.

### 자동 배포

폰용 서버는 이 폴더가 아니라 옆의 `voice-worklog-live` 폴더에서 돌고, 일지와 `.env`만 이 폴더의 것을 씁니다. 2분마다 `main`을 확인해 이렇게 반영합니다.

1. CI를 통과한 새 커밋만 별도 폴더에 받아 빌드합니다. 그동안 쓰던 서버는 계속 돕니다. 문서만 바뀐 커밋은 건너뜁니다.
2. 처리 중인 녹음이 없을 때 서버를 바꿔 켭니다. DB 구조가 바뀌면 먼저 `data/backups`에 백업합니다.
3. 새 버전이 응답하지 않으면 이전 버전과 백업한 DB로 되돌립니다.

기록은 `data/logs/deploy.log`, 빌드 출력은 `data/logs/deploy-steps.log`에 남습니다. 반영에 실패한 커밋은 다시 시도하지 않습니다. 다시 하려면 `voice-worklog-live/failed.txt`를 지웁니다.

일지에서 **PDF 받기**를 누르면 A4 PDF로 저장합니다. 머리말에 작성자를 넣으려면 `backend/.env`에 `AUTHOR_NAME`을 적습니다. 한글 글꼴은 PC에 설치된 것을 씁니다.

**테스트·검사**
```
cd backend && uv run pytest && uv run ruff check .
cd frontend && npm run typecheck && npm run lint
```

`main`에 푸시하거나 PR을 올리면 GitHub Actions가 같은 검사와 배포용 빌드를 자동으로 돌립니다. 가짜 STT·LLM을 쓰므로 API 키가 필요 없습니다.

## 핵심 흐름

녹음 → STT로 텍스트 변환 → LLM이 양식 칸별로 분류해 자동 입력(근거 문장 포함) → 같은 화면에서 바로 수정·자동 저장 → PDF 출력

다음 일지를 처음 열 때 직전 일지의 '내일 할 일'은 '오늘 할 일'로 바뀌고, 끝내지 않은 '오늘 할 일'과 '진행 중'도 저절로 넘어옵니다. 끝낸 일은 [완료]를 누르고, 순서를 바꾸거나 다른 칸으로 옮길 때는 항목 오른쪽 손잡이를 끕니다.

## 설계 원칙

- 양식은 코드에 고정하지 않고 **데이터(JSON)**로 정의
- 외부 서비스(STT·LLM·PDF)는 **Port/Adapter**로 감싸 교체 가능하게
- "말하지 않은 내용은 넣지 않는다" — 프롬프트만이 아니라 **서버 검증 코드**로 보장
- 결정은 ADR로 저장소에 남김

## 기술 스택

Next.js(React · TypeScript · Tailwind, 글꼴 Pretendard) · FastAPI(Python 3.12) · SQLite + SQLAlchemy · OpenAI `gpt-transcribe`(STT) · Claude Opus 5.5(분류) · Playwright(PDF)

## 설계 문서

| 문서 | 내용 |
|---|---|
| [`plan/output/01_시스템_아키텍처.html`](plan/output/01_시스템_아키텍처.html) | 구성도, 처리 흐름, 상태 전이, ADR 12개, 확정 사항 |
| [`plan/output/02_소프트웨어_아키텍처.html`](plan/output/02_소프트웨어_아키텍처.html) | DDD 컨텍스트, 도메인 모델, 폴더 트리, 데이터 모델, API |
| [`plan/output/03_기능구조도_WBS.html`](plan/output/03_기능구조도_WBS.html) | 기능 구조(WBS, 4단계) |
| [`plan/output/04_IA_정보구조도.html`](plan/output/04_IA_정보구조도.html) | 사이트맵, 화면 정의, 사용자 흐름 |
| [`plan/output/05_작업일정.html`](plan/output/05_작업일정.html) | 날짜별 작업 계획 |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | 화면 안내별 할 일, 로그 보는 법, 겪은 문제와 해결 |
| [`plan/기획.md`](plan/기획.md) | 원본 기획 |

HTML 문서는 저장소를 내려받아 브라우저로 열어 보세요.

## 개인정보와 외부 전송

- 오디오는 OpenAI로, 받아 적은 텍스트, 양식 정의, 그날 일지의 이월 항목은 Anthropic으로 전송됩니다.
- DB와 오디오 원본은 로컬에만 저장합니다. 로그에는 말한 내용과 검색어를 남기지 않습니다. API 키는 `backend/.env`에만 둡니다(Git 제외).

## 저작권

© 2026 MEOHIN. 코드는 참고용으로 공개합니다. 검토 목적의 실행을 제외하고, 허락 없이 사용·수정·배포할 수 없습니다.
