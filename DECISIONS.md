# Decisions

- Compose is the reference runtime. Keep PostgreSQL and Redis internal to the container network.
- Use a database-backed job state and Redis wakeups so Redis outages do not lose accepted documents.
- Configure providers server-side. Use deterministic embeddings and extractive answers in explicit offline mode.
- Use opaque server-managed sessions and same-origin browser API requests.
- Answer with verified excerpts. Database source identifiers and exact substring validation preserve attribution even when a model proposes an invalid quote or page.
- Associate stored vectors with the embedding profile to avoid cross-model cosine comparisons.
- Preserve PDF metadata provenance by omitting absent title and author fields. Display the filename as the library label when the title is unavailable.
- Keep metadata comparison synchronous and run paper analysis on demand.

- Share Compose startup acceptance between developer terminals and CI. Resolve the listener through Compose so the checks honor the configured web port.
