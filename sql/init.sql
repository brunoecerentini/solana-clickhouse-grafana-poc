CREATE DATABASE IF NOT EXISTS solana;

CREATE TABLE IF NOT EXISTS solana.blocks (
  slot UInt64,
  block_time DateTime,
  blockhash String,
  parent_slot UInt64,
  block_height UInt64,
  tx_count UInt32,
  fetched_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(fetched_at)
ORDER BY slot;

CREATE TABLE IF NOT EXISTS solana.slot_leaders (
  slot UInt64,
  leader String,
  fetched_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(fetched_at)
ORDER BY slot;

CREATE TABLE IF NOT EXISTS solana.vote_accounts (
  fetched_at DateTime,
  epoch UInt64,
  vote_pubkey String,
  node_pubkey String,
  commission UInt16,
  activated_stake UInt64,
  last_vote UInt64,
  root_slot UInt64,
  delinquent UInt8
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(fetched_at)
ORDER BY (vote_pubkey, fetched_at);

CREATE TABLE IF NOT EXISTS solana.inflation_rewards (
  fetched_at DateTime,
  epoch UInt64,
  address String,
  amount Float64,
  post_balance UInt64,
  effective_slot UInt64,
  commission UInt16
)
ENGINE = MergeTree
PARTITION BY epoch
ORDER BY (address, fetched_at);

CREATE TABLE IF NOT EXISTS solana.ingestion_state (
  name String,
  value String,
  updated_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY name;
