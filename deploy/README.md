# Deploying: what runs where

*For the backend team. The architecture and the backend's own work are in the handover document
"12 Medora - system architecture and backend handover"; the AI service contracts are in
[docs/INTEGRATION.md](../docs/INTEGRATION.md) and `docs/api/*.json`.*

| File | What it is |
|---|---|
| `docker-compose.yml` | The seven AI services (ingestion, translator, record, scribe, brief, assistant, connect). Hardened: read-only file systems, no privileges, ports on 127.0.0.1 only. |
| `docker-compose.infra.yml` | What the backend needs around them, for a laptop or the team test server: PostgreSQL 17 with pgvector, a job queue (Valkey), S3-style file storage (SeaweedFS) and a one-off job that makes the buckets. |
| `infra.env.example` | The passwords and keys for the file above. Copy to `infra.env` (git-ignored) and change every value. |
| `db/001_schema.sql` | The starting database schema, run once on an empty database. Row-level security on every table. |

## On a laptop

```sh
# AI services: one .env per service, the same INTERNAL_API_KEY (32+ characters) in each
for s in ingestion translator record scribe brief assistant connect; do cp services/$s/.env.example services/$s/.env; done
cp deploy/infra.env.example deploy/infra.env          # change every value
docker compose --env-file deploy/infra.env -f deploy/docker-compose.yml -f deploy/docker-compose.infra.yml up --build
```

| What | Address (this machine only) |
|---|---|
| AI services | `http://127.0.0.1:8000` to `:8006`, `GET /health` |
| PostgreSQL | `127.0.0.1:5432`, database and user from `infra.env` |
| Job queue | `127.0.0.1:6379`, password `QUEUE_PASSWORD` |
| File storage (S3 protocol) | `http://127.0.0.1:8333`, keys `S3_ACCESS_KEY` / `S3_SECRET_KEY`; buckets `medora-documents`, `medora-audio`, `medora-shares`, `medora-exports` |

Made-up data only on a laptop. `docker compose ... down -v` deletes the database and files.

The backend connects with a role that does not own the tables and has no `BYPASSRLS`, and sets the user on
every transaction: `SET LOCAL app.user_id = '<uuid>'`. Without it, every query returns nothing.

## In production

The same AI images; the infrastructure becomes the cloud's managed services, in each legal area's own region
(`REGION=SA|AE|US`, one deployment each, never mixed):

| Here | In production |
|---|---|
| `postgres` (pgvector) | Managed PostgreSQL 16+ with pgvector, encrypted, automatic backups, point-in-time restore, private network only |
| `queue` (Valkey) | Managed Redis-compatible queue, or the cloud's own message queue |
| `storage` (SeaweedFS) | The cloud's object storage with encryption keys from its key service (KMS); pre-signed URLs only; no public buckets |
| `infra.env` | The cloud's secret manager |
| ports on 127.0.0.1 | A private network: only the backend reaches the AI services and the database; only the load balancer is public |

SeaweedFS stands in for S3 on a laptop because MinIO no longer publishes its community images (October 2025).
