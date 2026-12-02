# Session

## 2026-12-02

The workspace started empty, with read-only placeholder Git metadata. The external active memory checkpoint belongs to VisionCall. ResearchIQ progress is in this repository.

| Milestone | Main files | Checks run and outcome | Next task |
| --- | --- | --- | --- |
| M0 | PRD.md, TASKS.md, ARCHITECTURE.md, AGENTS.md | `git status`, `git init`, tool and memory inspection. Git metadata cannot be initialized here. | Keep the repository checkpoint current. |
| M1 | compose.yaml, backend and frontend Dockerfiles, health routes | `docker compose config --quiet` passed. `docker compose up --build --wait` failed at socket access. | Boot the Compose stack on a host with Docker access. |
| M2 | Alembic initial migration, auth.py, documents.py | Python compilation passed. Migration and account isolation remain unverified against PostgreSQL. | Verify fresh migration and two sessions. |
| M3 | pdf.py, worker.py, test_pdf.py | Python compilation passed. PyMuPDF was unavailable for execution. | Upload both a real and malformed PDF and check terminal states. |
| M4 | providers.py, research.py, test_research.py | Pytest verified mock determinism and invalid vector rejection. | Verify live cosine ordering and profile filtering. |
| M5 | grounding.py, research.py, test_research.py | Pytest verified excerpt provenance and the unrelated-question path. | Run end-to-end provider and assistant checks. |
| M6 | Frontend routes and workspace, bibliography.py | Frontend lint, typecheck and Next.js 15.5.27 production build passed using cached dependencies. The built landing-page check passed. Loopback access blocked live HTTP smoke testing. Citation omission passed in Pytest. | Check interactive flows with the API running. |
| M7 | security.py, dashboard/history routes, integration and smoke tests | Backend compilation and the seven self-contained unit tests passed. Full suite collection was blocked by missing Python dependencies. | Run all tests and verify resource use on Linux Mint. |
| M8 | CI workflow, Nginx config, README, demo generator and INTERVIEW.md | Compose and Python syntax passed. CI and the live demo require a network-enabled, Docker-enabled checkout. | Run CI from Git and capture the interview screenshots. |

## M1 startup acceptance follow-up

Re-read the project instructions, requirements, architecture, API, decisions, task state and bug log, then compared them with Compose, the Dockerfiles, CI and the actual workspace. The empty, read-only .git directory still prevents Git status.

- Added scripts/start-local.sh and wired it into CI. The command preflights Docker, starts Compose, resolves the mapped port, checks both HTTP endpoints and prints bounded service logs when startup or health checks fail.
- Bash syntax and Compose configuration checks passed. Four shell-flow cases passed with Docker and curl test doubles, covering success on a custom port, denied daemon access, Compose failure and API readiness failure.
- The real invocation failed at Docker socket access before starting containers. M1 remains open until both endpoints respond from a real Compose run.

## Offline analysis follow-up

A user-run GenXAI survey displayed extracted metadata and an abstract but four insufficient-evidence analysis sections. Added a dedicated offline selector with source verification. Nine targeted tests passed. Docker socket access blocked an API image rebuild from this session. Git status now works and reports the project files as untracked.
