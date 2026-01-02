from __future__ import annotations
import os
import time
from datetime import datetime
from dotenv import load_dotenv

from rpc_client import SolanaRpcClient, RpcError
from ch_client import get_ch_client

def main():
    load_dotenv()
    rpc_url = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    commitment = os.getenv("SOLANA_COMMITMENT", "finalized")
    interval = int(os.getenv("VALIDATOR_SNAPSHOT_INTERVAL_SECONDS", "60"))
    top_n = int(os.getenv("TOP_VALIDATORS_FOR_REWARDS", "10"))

    rpc = SolanaRpcClient(rpc_url)
    ch = get_ch_client()

    print(f"[validators] RPC={rpc_url} interval={interval}s top_n_rewards={top_n}")

    while True:
        epoch_info = rpc.call("getEpochInfo", [{"commitment": commitment}])
        epoch = int(epoch_info.get("epoch")) if epoch_info else 0

        va = rpc.call("getVoteAccounts", [{"commitment": commitment}]) or {}
        now = datetime.utcnow()

        rows = []
        for delinquent_flag, key in [(0, "current"), (1, "delinquent")]:
            for v in va.get(key, []) or []:
                rows.append((
                    now,
                    epoch,
                    v.get("votePubkey", ""),
                    v.get("nodePubkey", ""),
                    int(v.get("commission") or 0),
                    int(v.get("activatedStake") or 0),
                    int(v.get("lastVote") or 0),
                    int(v.get("rootSlot") or 0),
                    int(delinquent_flag),
                ))

        if rows:
            ch.insert(
                "solana.vote_accounts",
                rows,
                column_names=[
                    "fetched_at","epoch","vote_pubkey","node_pubkey","commission",
                    "activated_stake","last_vote","root_slot","delinquent"
                ],
            )
            print(f"[validators] stored vote_accounts snapshot rows={len(rows)} epoch={epoch}")

        # Rewards for top N validators by stake (from current list)
        # Try previous epoch since current epoch rewards may not be available yet
        reward_epoch = epoch - 1 if epoch > 0 else epoch
        current = va.get("current", []) or []
        current_sorted = sorted(current, key=lambda x: int(x.get("activatedStake") or 0), reverse=True)
        addresses = [v.get("votePubkey") for v in current_sorted[:top_n] if v.get("votePubkey")]
        if addresses:
            try:
                rewards = rpc.call("getInflationReward", [addresses, {"epoch": reward_epoch, "commitment": commitment}]) or []
                reward_rows = []
                for addr, r in zip(addresses, rewards):
                    if r is None:
                        continue
                    reward_rows.append((
                        now,
                        reward_epoch,
                        addr,
                        float(r.get("amount") or 0.0),
                        int(r.get("postBalance") or 0),
                        int(r.get("effectiveSlot") or 0),
                        int(r.get("commission") or 0),
                    ))
                if reward_rows:
                    ch.insert(
                        "solana.inflation_rewards",
                        reward_rows,
                        column_names=["fetched_at","epoch","address","amount","post_balance","effective_slot","commission"],
                    )
                    print(f"[validators] stored inflation_rewards rows={len(reward_rows)} epoch={reward_epoch}")
            except RpcError as e:
                print(f"[validators] skipping inflation_rewards (RPC data unavailable): {e}")

        time.sleep(interval)

if __name__ == "__main__":
    main()
