from __future__ import annotations
import os
import clickhouse_connect

def get_ch_client():
    host = os.getenv("CH_HOST", "localhost")
    port = int(os.getenv("CH_PORT", "8123"))
    username = os.getenv("CH_USERNAME", "solana")
    password = os.getenv("CH_PASSWORD", "solana123")
    return clickhouse_connect.get_client(host=host, port=port, username=username, password=password, database="solana")

def get_state(client, name: str):
    q = "SELECT value FROM solana.ingestion_state WHERE name = %(name)s ORDER BY updated_at DESC LIMIT 1"
    rows = client.query(q, parameters={"name": name}).result_rows
    return rows[0][0] if rows else None

def set_state(client, name: str, value: str):
    client.insert(
        "solana.ingestion_state",
        [(name, value)],
        column_names=["name", "value"],
    )
