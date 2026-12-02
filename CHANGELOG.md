# Changelog

## Unreleased

- Established the ResearchIQ monorepo and Compose topology.
- Added password authentication, private sessions, document listing, upload, download, deletion and retries.
- Added leased PDF ingestion, bibliographic extraction and page-aware vector search.
- Added evidence-only assistant and paper analysis, metadata comparison, bibliographic export, search history and term analytics.
- Added backend unit and Compose integration tests, frontend HTTP smoke checks, a CI workflow, Nginx example, synthetic data generator and interview guide.

- Added shared local and CI Compose startup checks with Docker access preflight, published HTTP health checks and bounded diagnostics.

- Fixed offline paper analysis for surveys by using the stored abstract and section cues to select page-verified excerpts.
