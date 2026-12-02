# ResearchIQ task checkpoint

## Current objective

Deliver the ResearchIQ scientific-PDF workspace and verify the full local workflow with free CPU-only development defaults.

## Work completed

- Added the monorepo, acceptance criteria, architecture, migration and local Compose services.
- Implemented private library ingestion, page-level vector search, verifiable excerpts and citation export.
- Implemented the requested workspace routes and offline provider.
- Added dashboard and history, tests, deployment configuration, synthetic demo generator and interview documentation.

## Files changed

- Root documentation, environment template and Compose configuration.
- `backend/` application, migration, Docker packaging, dependencies and tests.
- `frontend/` App Router pages, workspace, Tailwind styling, Docker packaging and smoke tests.
- `deploy/nginx.conf`, `.github/workflows/ci.yml` and `scripts/make-demo.py`.

## Commands executed

- Git status and initialization, dependency and memory inspection.
- `docker compose config --quiet` and `docker compose up --build --wait --wait-timeout 30`.
- npm install, offline lockfile attempt, lint, TypeScript check and production build.
- `node frontend/tests/smoke.test.mjs` with and without an HTTP origin.
- Python dependency install, byte compilation, full Pytest collection attempt and targeted Pytest.

## Errors encountered

- Read-only Git metadata and external memory path.
- Docker daemon socket access denied.
- Registry or package index access unavailable, so a clean dependency install and frontend lockfile are pending.

## Tests and verification results

- Compose configuration accepted.
- Python application, migrations, tests and demo script compiled.
- Seven targeted Pytest checks passed for embeddings, grounding and citation omissions.
- Full Pytest collection was blocked by missing HTTPX and PyMuPDF. Live database, worker, authentication and API integration tests remain unverified.
- Frontend lint, TypeScript checking and the Next.js 15.5.27 production build passed using a locally assembled dependency tree. The built landing-page test passed, and the built health handler returned the expected JSON. This is partial verification of the declared dependencies.
- Live frontend HTTP smoke testing was blocked by loopback socket restrictions.

## Pending work

- Verify the application through the production Compose stack and run the full API suite with a fresh PostgreSQL volume.
- Generate and retain the npm lockfile from an online checkout, then confirm a clean Docker build and CI run.
- Exercise the hosted provider with user-configured credentials, check response latency, and capture interview screenshots.

## Exact next step

In a writable checkout with access to package registries and the Docker daemon, run `docker compose up --build --wait`. Check `curl http://localhost:3000/api/ready`, then run the first-party test commands in README.md against that stack.

## Startup follow-up

- Confirmed `docker compose up --build --wait` fails immediately with Docker Unix socket permission denied. A direct request to `127.0.0.1:3000/health` was refused. Prior direct Next startup hit `listen EPERM`.
- Changed container health checks to use explicit IPv4. PostgreSQL readiness now checks TCP, and the web service can start independently of API health. A live Compose test still requires a host terminal with Docker access.

## M1 acceptance workflow

- Files changed in this follow-up include scripts/start-local.sh, .github/workflows/ci.yml and project documentation.
- Verified Bash syntax and Compose configuration. Four shell-flow tests passed using Docker and curl test doubles.
- Real command attempted: `bash scripts/start-local.sh`. It exited at the Docker daemon preflight with socket permission denied. Git and external memory remain read-only.
- Exact next step: Run `bash scripts/start-local.sh` from a terminal with Docker daemon access. If the Linux Mint host requires sudo for Docker, run `sudo bash scripts/start-local.sh` there. M1 is accepted when the command reports both HTTP endpoints healthy.

## Offline analysis fix

Updated backend/researchiq/paper_analysis.py, backend/researchiq/research.py and backend/tests/test_research.py. Nine targeted Pytest checks, Python compilation and Compose validation passed. Next run `sudo docker compose up -d --build api` in the host terminal and reanalyze the existing GenXAI paper. The new analysis reads existing chunks without requiring reingestion.
