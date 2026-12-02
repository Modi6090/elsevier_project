# ResearchIQ

ResearchIQ is a private scientific-paper workspace for uploading PDFs, finding related passages, reviewing evidence, comparing bibliographic records and exporting citations. It uses Next.js App Router and Tailwind over a FastAPI service, PostgreSQL with pgvector, Redis and a separate PyMuPDF worker.

## Run on Linux Mint

Install Docker Engine or Docker Desktop with the Compose plugin. Install `curl` and confirm `docker info` can reach its daemon. The first build downloads images and packages. A GPU and hosted AI account are optional.

```bash
test -f .env || cp .env.example .env
bash scripts/start-local.sh
```

Open http://localhost:3000, create an account and upload a text-based scientific PDF. Open the paper in Library to see its progress. Once ready, use Semantic search or Research assistant. For logs, run `docker compose logs -f api worker`. Use `docker compose down` to stop the services while preserving the database and PDFs.

## Diagnose startup

Run `docker info` first. If it reports a permission error on `/var/run/docker.sock`, Compose cannot start any service. Run the command from a Linux Mint terminal with Docker access. If Docker requires administrator access on your machine, use `sudo bash scripts/start-local.sh` from that terminal.

The shared startup script checks both HTTP endpoints through the published port and prints service logs on startup failure. For further diagnosis, run `docker compose ps -a` and `docker compose logs --tail=80 db redis migrate api worker web` if startup fails. The web service can start independently. Check `/health` for frontend liveness and `/api/ready` for database, vector extension and Redis readiness through the frontend proxy.

## Configuration

| Variable | Purpose |
| --- | --- |
| `POSTGRES_PASSWORD` | Local database password. Set a unique URL-safe value for deployments before initializing the database. |
| `WEB_PORT` | Loopback port for the web service. Defaults to 3000. |
| `WEB_ORIGIN` | Comma-separated exact origins authorized for browser writes. Set this when changing ports or using a public hostname. |
| `SESSION_SECURE` | Set to `true` behind HTTPS. |
| `AI_PROVIDER` | `mock` for local development or `openai-compatible` for a hosted provider. |
| `AI_BASE_URL` | HTTPS base URL of the selected compatible API. |
| `AI_API_KEY` | Server-only credential. |
| `AI_EMBEDDING_MODEL` | Model that accepts a 256-dimension embedding request. Use the same embedding profile at indexing and search time. |
| `AI_CHAT_MODEL` | Model that supports JSON-object responses through chat completions. |
| `DATABASE_URL`, `REDIS_URL`, `STORAGE_DIR` | Backend-only settings supplied by Compose. Use a persistent database and writable private storage for custom deployments. |

Mock embeddings use deterministic hashed token counts and mock answers select matching source sentences. Hosted mode sends query and passage text to the configured provider. Existing vectors are indexed under their original embedding profile. Reingest affected documents after changing model or provider. Use the Nginx example in `deploy/nginx.conf` as a starting point and configure TLS and the exact public origin before exposing the application. Keep PostgreSQL and Redis private.

## Demo and screenshots

With dependencies installed, run `python scripts/make-demo.py` from the repository root. It creates two clearly labeled synthetic PDFs in `demo/`. Upload both. Search for **methane concentrations in ice cores** and ask **What did ice core methane measurements reveal?**. Inspect the returned paper title and page, compare the two records and download a citation. For interview screenshots, capture Overview after both papers are ready, a ranked passage and its page, the assistant's evidence panel, and the comparison view on desktop and mobile.

## API and checks

Swagger is served at `/api/docs`. Authenticated requests use the session cookie acquired at `POST /api/auth/login` or `/api/auth/register`. See [API.md](API.md) for routes and [ARCHITECTURE.md](ARCHITECTURE.md) for the data flow.

From the repository root after starting Compose:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements-dev.txt
(cd backend && .venv/bin/ruff check researchiq migrations tests && .venv/bin/python -m pytest -q)
(cd backend && RESEARCHIQ_TEST_URL=http://localhost:3000 .venv/bin/python -m pytest -q tests/test_integration.py)
(cd frontend && npm install && npm run lint && npm run typecheck && npm run build)
RESEARCHIQ_TEST_URL=http://localhost:3000 node --test frontend/tests/smoke.test.mjs
```

## Scope and limits

- Uploads are limited to 20 MiB, 200 pages and 1,500 passages. Scans need external OCR. Encrypted PDFs are unsupported.
- Bibliographic extraction is best effort. Bibliographic fields such as volume, issue and page ranges are unavailable. Export styles are partial when the PDF lacks bibliographic fields. Author names retain their extracted form.
- Answers are extractive. The service validates each quote and its page; readers still determine whether the excerpt answers their question.
- Comparison aligns stored metadata and abstracts. Paper analysis runs on each detail page.
- Analytics use title and abstract term frequency from up to 100 recent ready papers.
- Exact cosine ranking and one worker suit a small research library. Shared proxy IPs can share a rate-limit budget.
- The managed development workspace blocked Docker daemon access and remote package resolution. See [TASK_STATE.md](TASK_STATE.md) for the precise local verification results.
