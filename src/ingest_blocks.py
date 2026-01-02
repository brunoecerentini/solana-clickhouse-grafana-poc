from __future__ import annotations
import os
import time
from datetime import datetime, timezone
from dotenv import load_dotenv

from rpc_client import SolanaRpcClient
from ch_client import get_ch_client, get_state, set_state

def to_dt(ts: int | None):
    if ts is None:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)

def main():
    load_dotenv()
    rpc_url = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    commitment = os.getenv("SOLANA_COMMITMENT", "finalized")
    batch_size = int(os.getenv("BLOCK_BATCH_SIZE", "25"))
    poll_interval = float(os.getenv("POLL_INTERVAL_SECONDS", "2"))
    backfill_slots = int(os.getenv("BACKFILL_SLOTS", "250"))

    rpc = SolanaRpcClient(rpc_url)
    ch = get_ch_client()

    # Determine starting slot
    current_slot = rpc.call("getSlot", [{"commitment": commitment}])
    last_slot = get_state(ch, "blocks_last_slot")
    if last_slot is None:
        start_slot = max(0, int(current_slot) - backfill_slots)
    else:
        start_slot = int(last_slot) + 1

    print(f"[blocks] RPC={rpc_url}")
    print(f"[blocks] current_slot={current_slot} start_slot={start_slot}")

    while True:
        current_slot = int(rpc.call("getSlot", [{"commitment": commitment}]))
        if start_slot > current_slot:
            time.sleep(poll_interval)
            continue

        end_slot = min(current_slot, start_slot + batch_size - 1)
        slots = list(range(start_slot, end_slot + 1))

        # Fetch leaders for this range (getSlotLeaders)
        leaders = rpc.call("getSlotLeaders", [start_slot, len(slots)])
        leader_rows = [(s, leaders[i]) for i, s in enumerate(slots) if i < len(leaders)]
        if leader_rows:
            ch.insert("solana.slot_leaders", leader_rows, column_names=["slot", "leader"])

        block_rows = []
        for s in slots:
            # Keep payload small: signatures only
            cfg = {
                "commitment": commitment,
                "transactionDetails": "signatures",
                "rewards": False,
                "encoding": "json",
                "maxSupportedTransactionVersion": 0,
            }
            result = rpc.call("getBlock", [s, cfg])
            if result is None:
                # Slot might be skipped or not available at this commitment
                continue

            txs = result.get("transactions") or []
            tx_count = len(txs)
            block_rows.append((
                int(s),
                to_dt(result.get("blockTime")),
                result.get("blockhash", ""),
                int(result.get("parentSlot") or 0),
                int(result.get("blockHeight") or 0),
                int(tx_count),
            ))

        if block_rows:
            ch.insert(
                "solana.blocks",
                block_rows,
                column_names=["slot", "block_time", "blockhash", "parent_slot", "block_height", "tx_count"],
            )

        # checkpoint
        set_state(ch, "blocks_last_slot", str(end_slot))
        start_slot = end_slot + 1
        print(f"[blocks] ingested up to slot={end_slot} (rows={len(block_rows)})")

        time.sleep(poll_interval)

if __name__ == "__main__":
    main()
