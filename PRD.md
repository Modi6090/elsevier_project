# ResearchIQ product requirements

Researchers need to find and verify evidence in a private PDF library. The MVP supports account creation, queued ingestion, page-level semantic retrieval, evidence-grounded questions and citation export. Extend it with paper analysis, comparison, analytics and search history.

## Acceptance criteria

A fresh Compose install migrates the database. Two accounts cannot access each other's documents. A real PDF advances through processing states and produces searchable passages. Answers reference exact source pages and report insufficient evidence. Invalid files, unavailable providers and failed jobs produce actionable errors. Citation export omits unknown facts.

Local startup acceptance includes frontend liveness and API readiness over the published web port.
