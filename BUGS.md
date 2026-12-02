# Bugs and environment blockers

- Docker daemon access fails on its Unix socket. Compose accepted the configuration, but startup and all database-backed verification are pending.
- Git initialization fails because the empty .git directory is mounted read-only.
- npm registry DNS and the Python package index were unavailable. Cached pytest ran provider and citation tests. The full Python suite stopped during collection because HTTPX and PyMuPDF were unavailable. A fresh npm install and lockfile generation also remain pending.
- The permanent memory directory is outside the writable roots. The repository task checkpoint holds the current project record.
- Loopback restrictions blocked frontend HTTP smoke testing. The production build and its static landing-page test completed.
- Standalone startup exposed a missing SWC helper in the cached build. Restoring the complete helper package reached the listen step. Added explicit tracing for that package in future builds. The current sandbox denies local server binding.

- M1 follow-up confirmed that the shared startup script stops at its Docker access preflight in this session. No new Compose runtime result is available.

- Offline paper analysis previously used generic question keywords and could return four empty sections for a survey with explicit abstract evidence. The dedicated offline selector now verifies abstract sentences and matches paper-analysis cues against owned chunks. Regression tests pass. The updated API image could not be deployed from this session.
