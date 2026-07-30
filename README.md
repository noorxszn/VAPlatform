# VAPlatform — Exploit Matrix

A vulnerability assessment orchestration platform. It runs approved, non-destructive
assessment tools against explicitly authorized lab targets, normalizes their output,
routes every detection through an analyst verification workflow, enriches confirmed
CVEs with NVD/CISA KEV/EPSS, and generates evidence-backed technical reports.

**This is not a penetration testing or exploitation framework.** There is no code
path anywhere in this repository that generates, stores, or executes exploit code,
and the Reverse Engineering workspace is strictly observational (see
`backend/app/services/re_workspace_service.py`).

Built for the NCCIA internship / Exploit Matrix team project.

---

## What's implemented in this build

This is Phase 1 + Phase 2. The full pipeline — scan → parse → dedup → verify →
enrich → report — has been run end-to-end against a real Postgres instance and
verified working, not just written to look right:

| Layer | Status |
|---|---|
| Database schema (14 tables) | ✅ Migration generated & re-verified against a **fresh** Postgres instance |
| Auth (JWT) + RBAC | ✅ Complete |
| Allowlist / pre-scan target validation | ✅ Complete — verified rejects out-of-scope targets, accepts in-scope ones |
| Scan orchestration (Nmap/Nikto/ZAP) via Celery | ✅ Complete — parameterized subprocess only |
| **Parsing / Normalization / Deduplication engine** | ✅ **New in Phase 2** — Nmap XML, Nikto XML, ZAP baseline JSON parsers; asset upsert; dedup verified to not create duplicates on re-parse |
| **File upload endpoints** (evidence, RE artifacts) | ✅ **New in Phase 2** — streamed to disk, SHA-256 verified server-side, size-capped |
| Enrichment (NVD/KEV/EPSS) | ✅ Complete, with caching + graceful degradation |
| Prioritization engine | ✅ Complete, explainable scoring |
| Finding verification workflow | ✅ Complete — enforced state machine, mandatory override reasons |
| Reverse Engineering workspace | ✅ Complete — evidence-only, fail-closed sandbox check, real file upload with hash verification |
| Report generation (HTML/PDF/DOCX) | ✅ Complete — confirmed findings only |
| Retest / baseline comparison | ✅ Complete |
| Audit logging | ✅ Complete — append-only |
| REST API (35 routes) | ✅ Complete, verified loading, no route conflicts |
| Frontend (React/Vite/TS/Tailwind) | ✅ Dashboard, Projects, Assets, **Scan Jobs (new)**, Findings **+ Finding Detail Drawer with Overview/Evidence/RE/Timeline tabs (new)**, RE Workspace, Reports, Retest, Audit Log — builds clean |

**A real bug was caught and fixed during this build**: `bcrypt` 5.x removed an
attribute `passlib` 1.7.4 depends on, which broke password hashing at runtime
despite both packages installing without error. Pinned to `bcrypt==4.0.1` in
`requirements.txt` — this is exactly the kind of thing that only surfaces when
you actually run the code, which is why every layer here was exercised against
a live database rather than just read for correctness.

Still open for a Phase 3: full shadcn/ui component set (dialogs, toasts, loading
skeletons), live scan log streaming, a richer evidence gallery in the Finding
Detail Drawer, and a formal pytest suite (the checks so far were ad-hoc
integration scripts run against live Postgres, not a committed test suite).

---

## Architecture

```
vaplatform/
├── backend/                 FastAPI + SQLAlchemy + Celery
│   ├── app/
│   │   ├── api/v1/          Route handlers, one file per resource
│   │   ├── core/            Settings (env-driven, no hardcoded secrets)
│   │   ├── database/        Async SQLAlchemy session/engine
│   │   ├── models/          ORM models (14 tables) + enums
│   │   ├── schemas/         Pydantic request/response models
│   │   ├── security/        JWT, password hashing, RBAC, target allowlist validation
│   │   ├── services/        Business logic (one service per domain concern)
│   │   ├── repositories/    Data-access helpers (currently: audit log)
│   │   ├── tasks/           Celery tasks (scan execution, enrichment, reports)
│   │   └── workers/         Celery app instance
│   ├── alembic/             DB migrations (initial schema included)
│   ├── Dockerfile           API image
│   └── Dockerfile.worker    Worker image (includes nmap, nikto)
├── frontend/                 React 18 + Vite + TypeScript + Tailwind
│   └── src/
│       ├── components/ui/    Design-system primitives
│       ├── components/layout Sidebar, TopNav, AppLayout
│       ├── pages/             One file per route
│       ├── contexts/          Auth context (JWT)
│       ├── api/                Axios client with interceptors
│       └── types/              Shared TS types mirroring backend schemas
└── docker-compose.yml         Postgres, Redis, backend, worker, frontend, optional ZAP
```

### Security invariants worth knowing about

- **Scope enforcement is a hard boundary.** `services/scan_service.py` validates
  every target against the project's allowlist *before* a Celery task is ever
  queued. Rejected targets halt the request and are written to the audit log —
  they are never silently dropped or silently allowed.
- **No shell string concatenation, anywhere.** `tasks/scan_tasks.py` builds
  commands as argument lists and calls `subprocess.run(..., shell=False)`.
  Flags come only from the fixed profile table in `tasks/scan_profiles.py` —
  never from free-text user input.
- **RE workspace is evidence-only and fails closed.** `record_dynamic_session()`
  in `services/re_workspace_service.py` rejects any dynamic-analysis submission
  where `sandbox_isolation_confirmed` isn't `True`, and logs the rejection to
  the audit trail instead of silently proceeding.
- **Reports only ever read `Finding.status == CONFIRMED`.** This is enforced
  in the SQL query in `services/report_service.py`, not just hidden in the UI.
- **Audit log is append-only.** `repositories/audit_repository.py` is the only
  place that ever creates an `AuditLogEntry` row.

---

## Running it locally

```bash
cd vaplatform
cp backend/.env.example backend/.env
# generate a real secret:
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
# paste it into backend/.env as SECRET_KEY

docker compose up --build
```

This starts Postgres, Redis, the API (port 8000), the Celery worker, and the
frontend dev server (port 5173). Alembic migrations run automatically on
backend startup.

Seed an admin user:

```bash
docker compose exec backend python -m app.utils.seed
# admin@vaplatform.local / ChangeMe123!  — change this immediately
```

Then open http://localhost:5183 and log in. API docs are at
http://localhost:8000/api/docs.

To include OWASP ZAP baseline scanning support:

```bash
docker compose --profile zap up --build
```

### Network isolation reminder (from the proposal, Section 12)

`docker-compose.yml` defines a separate `lab_network` that only the `worker`
service attaches to alongside the default network. In a real lab deployment,
your DVWA/Metasploitable2/lab targets should live on `lab_network` only, and
`lab_network` should never route to the internet or back into your host
network. The compose file has a comment marking where to flip
`internal: true` once your lab targets are containerized alongside this stack.

---

## What to build next (Phase 3 suggestions)

1. **Expand the frontend further** — full shadcn/ui component set (proper
   dialogs/modals instead of inline forms, toast notifications, loading
   skeletons, empty states), live scan log streaming (WebSocket or polling
   the `log_output` field), a richer evidence gallery with image previews
   in the Finding Detail Drawer.
2. **Formal test suite** — the checks in this build were ad-hoc integration
   scripts run against a live Postgres instance (parser correctness, dedup
   behavior, allowlist enforcement were all verified this way). Converting
   these into a committed `pytest` suite under `backend/app/tests/` with
   fixtures for a test database is the natural next step, plus the
   unit tests for parsers/dedup/prioritization described in proposal
   Section 15.
3. **Deduplication tuning** — the current dedup key (asset + port/protocol +
   CVE-or-rule-id) is a reasonable default per proposal Section 6, but real
   scan data will surface edge cases (e.g. a service restarting on a
   different ephemeral port) worth handling explicitly.
4. **RE workspace UI depth** — the frontend RE tab currently displays
   artifacts read-only; wire up the intake/static-analysis/dynamic-session/
   conclusion forms directly (the backend endpoints are complete).

---

## Team

Per the proposal: Noor Ul Ain (Orchestration/Parsing), Anas Zeeshan
(Verification Workspace, Deduplication, RE evidence integration), Ali Raza
(Enrichment/Prioritization, RE static tooling), Muhammad Imaad Khan
(Reporting, Retest, Testing, RE sandbox environment).
