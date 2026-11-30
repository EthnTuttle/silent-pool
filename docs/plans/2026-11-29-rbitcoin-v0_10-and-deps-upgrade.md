# Plan: rbitcoin v0.10.0 and dependency updates (2026-11-29)

This is an implementation plan, not a normative protocol change. Existing pins
remain authoritative until each packet merges.

## Findings

- The testnet5 dev/deploy node is `rbitcoin-org/rbitcoin @ 8af95b8`
  (`nix/dev/testnet5-node.nix`, `nix/dev/testnet5/source.json`, `flake.lock`).
  Release `v0.10.0` is commit `c04e9fc7c213e6549691252d53086ecce8fa8265`
  (annotated tag object `7670069572b8d87ea1bb09e1b99f5f332cebbd5b`), 1390
  commits ahead, and keeps Testnet5/BIP54, Esplora, the SV2 TP wire format and
  Rust 1.95. It adds useful consensus/store durability fixes, SP Frigate
  serving, V3/TRUC relay needed by Bark exit packages, and release-grade
  Esplora/RPC fixes.
- The v0.10.0 upgrade is not backward-compatible at the datadir: opening an
  old directory rewrites it to schema 31 and a 0.9 binary then refuses it.
  `peers` also gains a v3 header the old binary does not preserve. Unknown
  conf keys now fail startup. Overlay forwarding changes loopback P2P grant
  semantics. These are deployment risks, not reasons to stay on 0.9 forever.
- The lab/AP5 node is a different pin: `EthnTuttle/rbitcoin @ c150577`
  (`nix/lab/ark-node.nix`). It does not move in this upgrade.
- rust-bitcoin PR #7160 merged on 2026-11-19, but the latest stable crate is
  still 0.32.102 and has no Testnet5; 0.33.0-beta predates it. Bark has no
  Testnet5 release. Keep both adopted fork pins until a real upstream release
  permits the documented re-convergence; do not rebase the forks onto master.
- `cargo update --workspace --dry-run` proposes no semver-compatible changes.
  `cargo audit` reports four advisories. Two have bounded fixes: sqlx
  0.8.0 -> 0.8.6 (RUSTSEC-2024-0363) and url 2.5.8 -> 2.5.9
  (RUSTSEC-2026-0592). `libsqlite3-sys` 0.28 reaches the graph through
  bark-wallet/rusqlite 0.31; the advisory's >=0.39 fix needs a breaking
  rusqlite/bark change and is deferred, not hidden. `rsa` has no current
  inverse dependency path in the workspace graph; record that explicitly
  rather than forcing a major upgrade.
- stratum-core 0.7.0 and stratum-apps 0.9.0 exist (ours: 0.6.0/0.8.0).
  v0.10.0's TP uses the November 2026 crates with unchanged wire bytes. Do not
  couple this API migration to the node upgrade; it is a later, separately
  gated candidate.
- The explorer moved 64 commits since our pin. Keep the proven Testnet5 pin
  for this upgrade; do not take a frontend refactor merely because it exists.

## Ordered implementation and gates

### Lane A: testnet5 node v0.10.0 (packet `wp-rbitcoin-v0_10`)

1. Pin the tag's commit, never the tag name or branch. Update source record,
   `flake.lock`, UPSTREAM_DEPS and the node package atomically. Recompute and
   record the real NAR/source counts/Cargo.lock hash; do not invent metadata.
2. Keep the lab/AP5 pin, pool crates, fork pins and deployment behavior
   unchanged. Fresh regtest/testnet5 datadirs only during validation.
3. Prove packaging and config: build the node and deployment toplevel, run the
   repository's testnet5 validators, and check that the module's current conf
   contains no newly rejected keys.
4. Differential contract tests against the old and new binaries on independent
   fresh regtest datadirs: chain identity/genesis, getnetworkinfo/getblockchaininfo,
   GBT rules/target/time/tx decoding, getblock/getblockheader/getblockstats,
   cookie auth, submitblock, invalidateblock/reorg, and every field the pool
   consumes. Assert the SPc block and BIP54/witness behavior, not merely RPC 200.
5. Existing e2e gates with the new binary: `regtest-rbitcoin-e2e.sh`,
   `regtest-rbitcoin-reorg-e2e.sh`, and `regtest-rbitcoin-tp-e2e.sh` (native
   TP + SubmitSolution). Set `RBITCOIN_NODE` and `RBITCOIN_CLI` explicitly -
   their defaults are an external checkout, and an absent binary can produce
   a zero-exit `SKIP`; require the final `OK`. `spc_ark_e2e/run_e2e.sh` uses
   ark-testing's `bitcoind`, so it is an independent Ark regression gate, NOT
   proof of rbitcoin compatibility. Additionally run a direct forked-captaind
   + new-rbitcoin wiring smoke with v31-compatible config, then the
   bark-wallet/Esplora and `rbitcoin-space-testnet5` smokes against that node.
6. Migration test on a disposable 0.9 regtest datadir: capture a backup, open
   it with v0.10, prove schema 31 behavior, then prove the old binary refuses
   it. The deploy runbook must require a fresh datadir or a verified backup and
   must not promise rollback after opening with v0.10.
7. Public testnet5 smoke: fresh datadir at the known genesis, explicit seed/peer
   configuration only (the release has no built-in Testnet5 seeds), captaind
   with `rpc-client-version=310000`, Esplora/Electrum health. No public pool,
   funded float, automatic datadir migration or deployment by the agent.

### Lane B: bounded crate security updates (packet `wp-dep-security`)

1. Move only sqlx to 0.8.6 and url to 2.5.9 with Cargo's minimal targeted
   update; keep direct manifests compatible and record all resulting lockfile
   changes. Refresh the flake vendor hash in the same change.
2. Run workspace fmt/clippy/tests, `spc-pool` and `spc-store` against
   disposable Postgres and Redis, migration/reopen/orphan/settlement paths,
   and `cargo audit` again. No lab run is needed for this lane.
3. Record the deferred libsqlite3-sys/rusqlite and rsa findings with their
   actual dependency paths; no broad dependency sweep and no sqlx 0.9,
   stratum, bark or rusqlite migration in this packet.

### Adversarial review (independent agent, after both merge)

The reviewer starts from the merged tree and the raw logs, not from the
implementers' conclusions. It must try to disprove each claim: wrong source
hash or tag object, silent fallback to an old cached binary, old-vs-new result
confusion, skipped DB tests, a green run that did not mine/settle/recover,
datadir rollback assumptions, missed consumer (TP, Ark, Esplora, deploy), and
a security fix that did not reach the actual build graph. It re-runs a risk-
selected subset itself. Any finding returns to the owning packet for rework;
only an explicit APPROVE closes the upgrade.

## Test selection rationale

- **Frozen vectors and property tests** protect SPc derivation, BIP54 compact
  target handling, accounting conservation and zero-rounded-share settlement
  across the dependency movement. These are the existing fast gate.
- **Differential old/new RPC and live e2e tests** are the primary protection
  here: the change is an upstream binary, not just a library version, so green
  unit tests alone would miss altered daemon behavior.
- **Mutation testing is targeted, not a vanity metric.** If either packet has
  to change chain-identity, GBT, TP or settlement Rust code, run `cargo
  mutants` only on those modules and require every survivor to be justified.
  Upstream rbitcoin v0.10.0 already has its own mutation program; running
  mutants over unchanged silent-pool modules is not evidence about the node.
- **Operational/migration tests** deter the largest deployment risk: an
  irreversible datadir rewrite and changed startup/network semantics. These
  must be demonstrated even when all protocol tests pass.

## Merge and rollout boundaries

Independent worktrees, sequential merges with the full gate on the merged
result. Push master and both packet branches only after the review is clean.
The public deployment remains opt-in: an operator chooses a fresh datadir or
an explicitly backed-up migration and supplies Testnet5 peers. Lab/AP5
requalification, stratum upgrades, rusqlite/bark migration and upstream fork
re-convergence are separate packets.
