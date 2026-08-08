# NFLIP / CSIC — Technical Understanding Notes

> Internal reference built from `csic-code/AGENTS.md`, `csic-code/README.md`,
> `csic-code/app/main.py`, `csic-code/app/config.py`, and `benchmarks/stats.txt`.
> Not a research-paper draft — technical grounding only.

---

## 1. System Overview

**NFLIP (Cryptographically Enforced AI-Driven Forensic Intelligence Platform)**,
product-branded **"NFLIP Forensic Intelligence,"** is a FastAPI backend
(`app/main.py`, app factory `new_app`) paired with a Next.js frontend
(`csic_frontend/`, plus a separate **Operation Room** Next.js app under
`app/phase_5_CISC/operation-room/frontend`).

Its purpose is **cyber forensic log triage**: ingest raw logs/evidence from
untrusted sources under strict cryptographic custody guarantees, normalize
and enrich them with AI/NLP, detect anomalies explainably, and let analysts
investigate via a case-management UI with a local (zero-trust) RAG copilot —
without ever letting evidence integrity or chain-of-custody become
disputable.

The system is organized as **5 phases**, each a FastAPI router/mount:

| Phase | Role | Mount |
|---|---|---|
| 1 | Secure ingestion (JIT auth, WS chunk streaming, Merkle seal, sandbox triage, WORM ledger) | `POST /api/ingestion/*`, `WS /ws/secure-stream/{session_id}` |
| 2 | Universal Translator: lineage → deobfuscation → Drain3 parsing → NER → chronograph → staging → human commit → DuckDB `normalized_logs` | `/api/phase2/*` |
| 3 | Hot/cold storage gateway: Parquet cold (S3 or local) + DuckDB hot, TTL janitor | `/api/phase3` (optional deps, degrades gracefully) |
| 4 | Magic Query: NL→SQL querying over normalized logs | `GET /api/phase4/parsed-logs`, Next routes in Operation Room |
| 5 | Operation Room: case management, evidence import, analysis modules, Report Studio | `/api/phase5`, frontend `/operation-room` |

Deployment note: on Vercel (`VERCEL` env set), Phases 3 and 5 and the
WebSocket ingestion route are disabled/stubbed (`app/main.py`) since they
need persistent local storage or optional deps; local/full-server runs get
everything.

---

## 2. End-to-End Pipeline (Phase 1 — Secure Ingestion, 6 Nodes)

This is the cryptographic backbone of the platform — every other phase
consumes data that has already passed through it.

1. **Node 1 — Entry Routes** (`app/ingestion/router.py`)
   Three REST endpoints issue a **JIT session** before any bytes move:
   - `POST /api/ingestion/manual` — analyst browser upload
   - `POST /api/ingestion/cloud` — S3/GDrive/Azure pull (OAuth2 token required)
   - `POST /api/ingestion/generate-telemetry-link` — agentless victim-endpoint OTP link
   Each returns `session_id` + `websocket_url`; no data is accepted outside a
   WebSocket bound to that session.

2. **Node 2 — JIT Authentication Gateway** (`app/ingestion/auth_gateway.py`)
   Three enforced rules before any WS frame is processed:
   - **IP binding** — `bound_ip` must equal `websocket.client.host`
   - **TTL** — session expires `SESSION_TTL_MINUTES` (default 30) after creation
   - **Burn-on-use** — `used=True` set atomically; replay → WS close `4403`
   Backed by SQLite `IngestionSession` (swappable for Redis).

3. **Node 3 — Chunk Streaming** (`app/ingestion/ws_router.py`, `WS /ws/secure-stream/{session_id}`)
   JSON envelope per chunk: `{chunk_number, chunk_hash, data (base64), is_final}`.
   Server recomputes `SHA-256(base64_decode(data))` and compares to
   `chunk_hash` before writing to disk. Guards: out-of-order → `4400`,
   >5 MB chunk → `4413`, binary frame → `4415`, max 10,000 chunks/session.

4. **Node 4 — Merkle Tree Crypto Seal** (`app/core/merkle.py`)
   After the final chunk, `build_merkle_root(chunk_hashes)` computes a
   tamper-evident root (Bitcoin-style padding for odd layers), stored in
   `AuditLog.merkle_root`. A single altered chunk changes the root without
   needing to replay all data. Proof generation/verification also supported
   (`build_merkle_proof`, `verify_merkle_proof`).

5. **Node 5 — Sandbox Triage** (`app/ingestion/sandbox.py`)
   Three-filter pipeline run synchronously pre-commit:
   - ZIP bomb check (compression ratio > 100×)
   - Magic-byte check (MZ `\x4D\x5A` / ELF `\x7fELF` in non-exe files)
   - Async deep scan (entropy > 7.2, YARA match, blacklisted extension) —
     runs in background, can still quarantine post-commit
   Quarantined files move to `data/quarantine/`, get a `QuarantineLog` row,
   and **no ledger entry is written**.

6. **Node 6 — WORM Ledger Commit** (`app/ingestion/secure_ledger.py`)
   Only reached after sandbox pass. Writes `AuditLog` with `sha256_hash`,
   `merkle_root`, `previous_hash` (hash-chain link to prior entry),
   `source_ip`, `ingestion_mode`. File is copied to
   `data/worm/<audit_id>/` and chmod'd `0o444` (read-only, POSIX WORM) —
   the app itself cannot overwrite or delete it afterward.

**Downstream chain:** Phase 2 (`node6_staging.py`) POSTs enriched, committed
rows to Phase 3 via `PHASE3_WEBHOOK_URL`; Phase 3 persists to DuckDB hot +
Parquet cold (S3 if `S3_BUCKET_NAME` set, else `data/phase3_cold`); Phase 4
queries the same DuckDB `normalized_logs` table for Magic Query; Phase 5
imports evidence from Phase 3 or via Magic Query results into case vaults
(`raw_events`, `evidence_hashes`) preserving the same chain-of-custody
pattern used at ingestion.

---

## 3. Core Technical Pillars

### 3.1 Cryptographic Evidence Preservation
- **SHA-256 hash chains** — every `AuditLog` row links to the previous via
  `previous_hash`; `verify_hash_chain()` (`app/ingestion/integrity.py`) walks
  the whole chain and is run automatically on server startup
  (`startup_integrity_check` in `app/main.py`), logging (non-fatally) if
  broken.
- **Merkle trees** — per-upload chunk-level tamper evidence (`core/merkle.py`),
  independent of the inter-record hash chain; enables proving/disproving a
  single chunk without full replay.
- **POSIX WORM storage** — committed files sealed read-only (`0o444`) under
  `data/worm/<audit_id>/`; enforced at the filesystem permission layer, not
  just application logic, so writes raise `PermissionError`.
- **JIT session security** — ephemeral, IP-bound, TTL-limited, single-use
  tokens gate every ingestion entry point before any payload is accepted.

### 3.2 Explainable AI and Anomaly Detection
- **Drain3** log-template parsing as part of Phase 2's Universal Translator
  pipeline (lineage → deobfuscation → Drain3 → NER → chronograph → staging →
  human commit).
- **Isolation Forest** anomaly detection surfaced via `/api/run-detection`,
  `/api/detection/summary`, `/api/detection/results`.
- **SHAP** explainability layered on detection output so anomaly flags are
  interpretable by analysts rather than opaque scores (per project
  documentation; not directly inspected in the limited file set reviewed).

### 3.3 Zero-Trust Local RAG Copilot
- Local inference via **Ollama** (per project docs/presentation) — keeps
  case data and queries off third-party model APIs, consistent with the
  forensic chain-of-custody / zero-trust posture of the rest of the system.
- **Presidio** PII redaction applied before data reaches the copilot or
  leaves the trust boundary, per project documentation.
- Sits alongside Phase 4 Magic Query (NL→SQL, optionally via
  `GEMINI_API_KEY` when configured) as an alternate analyst-facing query
  surface within Operation Room.

*(3.2/3.3 component names are drawn from project documentation/presentation
context, not directly confirmed against source in this pass — only
`app/main.py`, `app/config.py`, `AGENTS.md`, and `README.md` were read in
depth.)*

---

## 4. Benchmark and Verification Summary

**Performance** (`benchmarks/stats.txt`, 1000 logs evaluated):

| Metric | Value |
|---|---|
| Throughput | 9,837.77 logs/sec |
| Vectorization latency | 9.47 ms |
| Detection latency | 92.18 ms |
| Precision | 1.0000 |
| Recall | 1.0000 |
| F1-score | 1.0000 |

**Adversarial security test suite** (`csic-code/README.md`, Phase-1 only):
**57/57 tests pass** (5.91s), covering 8 guarantee classes (A–H):

| Class | Tests | Focus |
|---|---|---|
| A — JIT Gateway | 11 | session issuance, IP binding, TTL, burn-on-use |
| B — WebSocket Stream | 9 | chunk assembly, hash mismatch handling, ordering, size/frame limits, WORM creation, temp cleanup |
| C — Merkle Tree | 10 | root computation (1/2/4-leaf), tamper detection, proof verify, empty-input error |
| D — SHA-256 Integrity | 3 | full-file hash correctness, collision resistance, streaming vs bulk parity |
| E — Sandbox Security | 11 | zip-bomb ratio detection, magic-byte flagging, quarantine DB record, no ledger entry on quarantine |
| F — WORM Behavior | 3 | read-only permissions, write raises `PermissionError`, post-seal readability |
| G — Hash Chain Integrity | 5 | genesis null prev-hash, correct chaining, tamper detection |
| H — Concurrency & Isolation | 5 | session/state/temp-dir isolation across concurrent uploads |

Self-assessed **security rating: 9/10** — the single deduction is for
non-critical deprecation warnings (`datetime.utcnow()`, `@app.on_event`,
Pydantic v1-style `class Config`), not for any found vulnerability.

---

## 5. Open Items / Things Not Yet Verified From Source

- SHAP, Isolation Forest specifics, Ollama, and Presidio integration points
  were referenced in AGENTS.md/README.md context and presentation framing
  but not directly located in the 4 code files read (`main.py`, `config.py`
  plus the two markdown docs) — worth confirming against
  `app/detection/`, `app/features/`, and the RAG copilot module if deeper
  verification is needed later.
- `stats.txt` lives at `benchmarks/stats.txt`, not the workspace root as
  initially assumed.
