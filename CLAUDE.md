# CLAUDE.md

Notes for anyone (human or agent) changing this repo.

## Layout
- `backend/` Django 5.2 + DRF (token auth), Celery/Redis. Apps: accounts, content, practice, tutor,
  parents, exams, billing, ops. AI code in `backend/ai/` (providers, pipelines, PII redaction), prompts in
  `backend/prompts/`.
- `frontend/` Next.js App Router, TypeScript, client components, plain CSS. `/api/*` and `/media/*` are
  rewritten to `BACKEND_URL` (build-time).
- `content/` YAML is the single source for lessons: the backend loader, the AI tutor context and the
  Remotion video all read it. `build_segments` (backend) and `buildSegments` (video/src/timing.ts) must
  stay identical; `video/tests/timing.test.ts` checks it.
- `video/` Remotion 4 project, composition `Lesson`.

## Rules
- Every AI provider is swappable and defaults to `fake`. Tests must pass with no keys and no network.
- Never commit keys. New settings go in `backend/config/settings.py` via `env()` and in `.env.example`.
- Child name, phone and school never go to AI providers: use `redact_with_map` / `restore_pii`.
- Scores are computed once neutrally, then the persona only rewrites the feedback text.
- Daily limits are enforced server-side using the Asia/Tashkent date. AI features require parent consent.
- Every AI call is logged (`AICall`) with its cost.
- User-facing text is Uzbek (Latin script).

## Commands
```bash
cd backend && pytest && ruff check . && ruff format --check .
cd frontend && npm run typecheck && npm test && npm run build
cd video && npm run typecheck && npm test
docker compose up --build   # needs .env (copy .env.example)
```
