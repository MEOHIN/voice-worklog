# frontend — 음성 업무일지 웹 화면 (Next.js)

실행 방법은 저장소 루트의 `README.md`를 보세요.

| 명령 | 하는 일 |
|---|---|
| `npm run dev` | 개발 서버 (http://localhost:3000) |
| `npm run gen:api` | `openapi.json`으로 API 타입(`src/lib/api-types.ts`) 다시 만들기 |
| `npm run typecheck` | 타입 검사 |
| `npm run lint` | ESLint |

API를 바꿨다면: `backend`에서 `uv run python scripts/dump_openapi.py` → 여기서 `npm run gen:api`.
