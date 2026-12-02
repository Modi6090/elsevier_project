# Milestones

| Milestone | Implementation | Verification and next step |
| --- | --- | --- |
| M0 | Requirements, database design, decisions and checkpoint | Workspace and tool inspection complete. Initialize Git in a writable checkout. |
| M1 | Compose, migrations service, PostgreSQL/pgvector, Redis, web and API health | **First incomplete acceptance check.** Run the shared startup script on a Docker-enabled host. Live verification is blocked here by Docker socket permissions. |
| M2 | Argon2id credentials, opaque sessions and private library | Isolation and logout checks are in the Compose suite. Run against a newly migrated database. |
| M3 | Bounded upload, original storage, leases, retries and PyMuPDF extraction | Extraction tests and real PDF fixture are ready. Install Python dependencies and run them. |
| M4 | Page-aware chunks, provider interfaces, embeddings and owner-scoped cosine search | Deterministic mock and invalid-vector unit tests pass. Verify pgvector ranking end to end. |
| M5 | Verified evidence selection and explicit insufficient-evidence path | Quote provenance and unrelated-question unit tests pass. Run the pipeline with mock, then the selected hosted provider. |
| M6 | Search, assistant, detail and analysis, metadata comparison and citation export | Frontend lint, typecheck, build and built landing-page check pass with cached dependencies. Verify in a browser with a working API. |
| M7 | Dashboard, history, rate limits, bounded ingestion, failure handling and tests | Partial local verification. Complete live tests and measure latency and resource use on the ThinkPad. |
| M8 | Dockerfiles, Nginx configuration, CI, demo generator and interview guide | CI is defined. Run it from a writable Git checkout and capture the documented screenshots. |

See [TASK_STATE.md](TASK_STATE.md) for the verification record and continuation steps.
