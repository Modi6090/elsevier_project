# ResearchIQ interview walkthrough

## Demo

Generate the synthetic dataset, register a fresh account, and upload two papers. Show the queued or processing state and wait for ready. Search for methane measurements, verify the page of a supporting excerpt, then deliberately ask a question absent from the library. Compare the papers and download an IEEE citation. To demonstrate isolation, use a private window with a second account and revisit the first paper's detail URL.

## Engineering decisions to explain

- PostgreSQL owns job state. Redis wakeups improve latency and a worker can still discover queued jobs through polling.
- Atomic job claims and lease tokens address worker crashes and stale writes. A single transaction commits the completed record and its passages.
- The retrieval filter joins through paper ownership before applying the vector ranking. Hosted model responses never supply the public citation title or page.
- Exact cosine ranking is straightforward at library scale. Benchmark team-size workloads before adding HNSW and tune ownership filtering with recall measurements.
- Deterministic mock embeddings exercise the data path on a CPU laptop. Compare hosted and offline retrieval using manually labeled question-passage pairs.

Use the verification record to distinguish interface, test coverage, and live behavior. For a real deployment review upload sandboxing, data retention, provider data handling, backups and bibliographic accuracy.

Before the demo, run `bash scripts/start-local.sh` and confirm that both health endpoints respond.
