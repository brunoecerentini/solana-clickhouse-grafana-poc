# Solana → ClickHouse → Grafana (POC)

A minimal end-to-end data engineering proof-of-concept:
- Pull **real-time + recent historical** Solana data via JSON-RPC
- Store it in **ClickHouse** (OLAP)
- Visualize it in **Grafana** (ClickHouse datasource plugin)

## What this POC demonstrates (aligned to Temporal role)
- Reliable ingestion pipelines (checkpointing, retries, rate limiting)
- RPC interaction (slots, blocks, leaders, vote accounts, rewards)
- OLAP modeling in ClickHouse + dashboard-ready tables
- Operational mindset (idempotency via ReplacingMergeTree, state table)

## 1) Start ClickHouse + Grafana
```bash
docker compose up -d
```

Grafana: http://localhost:3000  (admin / admin)
ClickHouse HTTP: http://localhost:8123

> If you need a clean reset (to rerun init SQL):
```bash
docker compose down -v
docker compose up -d
```

## 2) Create your local Python environment (recommended)
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env  # Windows PowerShell: Copy-Item
```

## 3) Run the ingestors
### A) Blocks + slot leaders (tail + backfill)
```bash
python src/ingest_blocks.py
```

### B) Validator snapshots + inflation rewards
```bash
python src/ingest_validators.py
```

## 4) Grafana queries (example panels)
### Blocks per time
```sql
SELECT
  toStartOfMinute(block_time) AS t,
  count() AS blocks
FROM solana.blocks
WHERE block_time > now() - INTERVAL 6 HOUR
GROUP BY t
ORDER BY t
```

### Transactions per block (avg)
```sql
SELECT
  toStartOfMinute(block_time) AS t,
  avg(tx_count) AS avg_tx_per_block
FROM solana.blocks
WHERE block_time > now() - INTERVAL 6 HOUR
GROUP BY t
ORDER BY t
```

### Top leaders (last 1 hour)
```sql
SELECT leader, count() AS slots_led
FROM solana.slot_leaders
WHERE fetched_at > now() - INTERVAL 1 HOUR
GROUP BY leader
ORDER BY slots_led DESC
LIMIT 10
```

### Delinquent validators (latest snapshot)
```sql
WITH latest AS (
  SELECT max(fetched_at) AS t FROM solana.vote_accounts
)
SELECT
  delinquent,
  count() AS validators
FROM solana.vote_accounts
WHERE fetched_at = (SELECT t FROM latest)
GROUP BY delinquent
```

## Notes
- Public RPC endpoints can be rate-limited. If you hit errors, switch `SOLANA_RPC_URL` to a provider (Helius/QuickNode/GetBlock/etc.).
- This is intentionally small. Once it runs, you can add:
  - WebSocket subscriptions
  - More metrics (fees, prioritization fees, program-specific stats)
  - Partitioning by day/week, materialized views, rollups
