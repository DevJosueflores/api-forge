# Credits from real connector events

The priority goal is Claude Code: connectors and platforms work together so
completed work can earn or preserve usable credit for Claude Code through
mechanisms that actually exist, balances add up across connectors, low
balances raise alerts, and tasks route to alternative connectors to minimize
Claude Code consumption. No official Claude Code/Anthropic connector or real Claude Code
credits exist in API Forge yet.

## The non-negotiable rule

API Forge records an `earn` entry **only** for a real, verifiable event:

- `official_reward` — a reward granted by a provider's official mechanism.
- `referral` — a referral credit granted under a provider's official program.
- `marketplace` — a marketplace payout/credit from an official program.
- `verified_savings` — proven savings from a completed task, with a receipt
  showing the cost that was actually avoided.
- `official_balance` — a balance returned by a provider's official, permitted
  API for the operator's own account.

Every earn entry must carry `origin`, `evidence_id` (provider receipt/event
id), `rule` (the official mechanism/rule), and a unique `idempotency_key`;
`evidence_url` may link the receipt. Entries without evidence are rejected,
and replaying the same idempotency key is rejected, so one event cannot be
counted twice.

Without a connected official provider adapter, API Forge does **not** claim
external credit was earned. There is no farming, no synthetic/invented credit
presented as real, and no bypassing quotas, rate limits, billing, or terms.
Contributor adapters must use only official, permitted provider surfaces and
prove each credited event with evidence and tests.

## Ledger

Balances are tracked per account (connector, local worker, or provider
budget) in an append-only JSON Lines ledger with sequence numbers, balances
after each entry, and a SHA-256 hash chain so tampering is detectable.
Spending records the estimated/actual cost of routing a task and cannot
overdraw an account. Route advice picks the cheapest candidate whose balance
covers its cost and alerts on low/unaffordable candidates; it does not call
providers or move external credit by itself.

## CLI

```bash
api-forge credits --ledger credits.jsonl earn local 100 \
  --reason "offline connector completed the task" --task scan \
  --origin verified_savings \
  --evidence-id receipt-2026-001 \
  --rule "completed local task avoided provider cost" \
  --idempotency-key scan-2026-001
api-forge credits --ledger credits.jsonl spend claude 12 \
  --reason "routed task cost" --task summarize
api-forge credits --ledger credits.jsonl balance --threshold 40
api-forge credits --ledger credits.jsonl history --account claude
api-forge credits --ledger credits.jsonl verify
api-forge credits --ledger credits.jsonl route \
  --candidate claude:12:40 --candidate local:3:0
```

## HTTP

Enable the ledger when serving:

```bash
API_FORGE_CREDITS_LEDGER=credits.jsonl api-forge serve --db starter.db
# or: api-forge serve --db starter.db --credits-ledger credits.jsonl
```

| Method | Route | Meaning |
| --- | --- | --- |
| `GET` | `/credits?threshold=40` | Balances and low-budget alerts |
| `GET` | `/credits/history?account=claude&limit=100` | Ledger history |
| `POST` | `/credits/entries` | Append a spend, or an evidenced earn |
| `POST` | `/credits/route` | Routing advice for candidate costs |

Example evidenced earn:

```json
{
  "account": "local",
  "kind": "earn",
  "amount": 10,
  "reason": "local connector avoided a provider call",
  "task": "scan",
  "origin": "verified_savings",
  "evidence_id": "receipt-2026-001",
  "rule": "completed local task avoided provider cost",
  "idempotency_key": "scan-2026-001"
}
```

The MVP has no authentication, so credit write endpoints inherit the same
warning as CRUD: do not expose the server directly to the public internet.
Put reviewed authentication, TLS, and rate limiting in front of it.

## Concurrency limit

One API Forge process may append through its ledger object safely. Multiple
writer processes sharing one ledger file are not supported yet; use a single
writer or contribute a transactional store with tests.
