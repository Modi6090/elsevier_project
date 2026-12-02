# ResearchIQ API

JSON routes have the `/api` prefix. Errors have a `detail` field with a message or validation entries. Protected routes use the `researchiq_session` cookie. Mutations are subject to origin checks and Redis rate limits.

| Method and path | Inputs and outcome |
| --- | --- |
| GET /health | Process liveness |
| GET /ready | PostgreSQL vector support and Redis readiness |
| POST /auth/register | Email and password, sets session cookie |
| POST /auth/login | Email and password, sets session cookie |
| GET /auth/me | Session account |
| POST /auth/logout | Revokes the current session |
| GET /documents | Paginated private library, `limit` and `offset` |
| POST /documents | Multipart `file` field, returns queued paper |
| GET /documents/{id} | Extracted bibliographic fields, page count and processing state |
| GET /documents/{id}/file | Private attachment download |
| DELETE /documents/{id} | Removes owned paper and its derived passages |
| POST /documents/{id}/retry | Resets a failed job and queues it |
| POST /search | `query`, optional `limit` and `document_id`, returns ranked passages |
| POST /assistant | Same input as search, returns verified quotes or insufficient evidence |
| POST /documents/{id}/analysis | Separate evidence lists for summary, methods, findings and limitations |
| POST /comparison | Two to four distinct `document_ids` in display order |
| GET /documents/{id}/citations | IEEE, APA and MLA plain-text strings |
| GET /dashboard | Paper counts by status and frequent terms |
| GET /history | Cursor-paginated private search history, `limit` and optional `before` |

Documents in another account return 404. Invalid types return 415 and oversized bodies return 413. A failed provider call returns 503, while insufficient evidence is a successful response with `status: "insufficient"`.

```bash
curl -c /tmp/researchiq-demo.cookies -H 'Content-Type: application/json' \
  -d '{"email":"researcher@example.org","password":"local-demo-passphrase"}' \
  http://localhost:3000/api/auth/register
curl -b /tmp/researchiq-demo.cookies -F 'file=@demo/polar-ice-core-methane.pdf' \
  http://localhost:3000/api/documents
curl -b /tmp/researchiq-demo.cookies -H 'Content-Type: application/json' \
  -d '{"query":"ice core methane measurements"}' http://localhost:3000/api/search
```

The frontend exposes `GET /health` for its own liveness. The startup check reaches this route and `GET /api/ready` through the same published web origin.

In mock mode, paper analysis checks the stored abstract and explicit section cues against the selected paper's indexed passages. Sections without a matching excerpt report insufficient evidence.
