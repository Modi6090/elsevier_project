# Architecture

Next.js renders the web workspace. FastAPI handles authentication and owner-scoped operations. PostgreSQL stores identities, documents and page-level vectors. Redis provides rate limits and worker wakeups. A worker processes PDFs outside request handlers and writes results transactionally. A shared local volume holds originals under server-generated names.

## Database design

Users have unique normalized emails and password hashes. Sessions have unique hashed tokens, expiration and a user foreign key. Documents belong to users and store bibliographic metadata, processing state and retry state. Chunks belong to documents and carry 1-based page numbers, ordering and embeddings. Search events belong to users. All ownership checks happen before data leaves a service boundary. Begin with exact vector ranking within the owner's ready documents.

## Processing and retrieval

1. The web process proxies same-origin API calls. The API validates the upload and writes the original under a UUID on the private volume.
2. The API commits a queued document to PostgreSQL, then sends a Redis wakeup. The worker polls the database when wakeups are absent.
3. The worker claims a leased job with `FOR UPDATE SKIP LOCKED`, extracts page text, and embeds bounded overlapping passages. Lease tokens prevent stale workers from overwriting later attempts. The completed state and passages commit in one transaction.
4. Search joins vectors to ready papers scoped to the account and embedding profile. It ranks by exact cosine distance and returns a bounded result set.
5. The answer provider proposes chunk IDs and verbatim quotes. The API verifies each quote against the matching retrieved chunk and derives its title and source page from the database.

## Startup acceptance

The API and worker wait for a successful migration. The web service can start independently. The shared local and CI startup script checks `/health` and `/api/ready` through the published port.
