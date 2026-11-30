# Dependency upgrade adversarial review (2026-11-30)

Verdict: APPROVE

No material defect was found in either upgrade lane. I independently fetched
and peeled the release, rebuilt and exercised the locked node, reproduced the
irreversible migration, ran the RPC differential and live pool/TP paths,
repeated the direct captaind/Esplora/explorer smoke, and rechecked the lock,
vendor, audit and SQLx claims. The remaining limitations below are scope
limits, not hidden passes.

## Scope and evidence

Review base: `3ce72cb`; merged implementation: `638e9f1`; requested merged
HEAD: `b27c7d4` (a MERGE-QUEUE-only successor, fast-forwarded into this review
branch before this report). No production source was changed.

Commands below ran in `/home/ethan/code/silent-pool-packets/upgrade-review`
unless stated otherwise. Fresh logs and disposable datadirs are under
`/tmp/opencode/upgrade-review/`; implementer evidence was read from the two
paths named in the review request but was not accepted without the selected
reruns below.

## Findings, ordered by severity

### Blocker / critical / high / medium

None.

### Low and residual risks

1. **The public-network result is only a height-zero connectivity smoke.**
   My rerun started and finished at block/header height 0 with
   `initialblockdownload=true`; its sole peer was
   `175.45.182.145:18353`, `connection_type="addr-fetch"`. It proves neither
   IBD, tip correctness nor deployment readiness. The report and runbook must
   retain that distinction. The runbook does so and also says to verify the
   tip independently before trusting it.
2. **The differential is strong but is not a full consensus suite.** It uses
   independent old/new processes and fresh datadirs, and its raw parser really
   recomputes transaction IDs, Merkle roots, compact-target PoW and the BIP141
   witness commitment. Economics are independently asserted as a 50 BTC
   subsidy and 1000-sat fee. However, its old-versus-new cross-comparison is
   deliberately narrow, and its Testnet5 BIP54 check asserts the
   `!consensuscleanup` GBT rule rather than every BIP54 consensus rejection.
   The separately logged upstream vector tests and the live SPc block tests
   cover additional ground; full upstream consensus qualification remains
   outstanding.
3. **The default bootstrap address is time-sensitive configuration.** A fresh
   `getent ahostsv4 lapis.erisian.com.au` again returned `175.45.182.145`, so
   replacing the rejected `seed_node` hostname was justified on this date.
   DNS can change; the module comment and runbook correctly require peer
   revalidation before deployment.
4. **Security debt remains visible.** Root audit still exits 1 for
   `libsqlite3-sys`, `rsa` and `sqlx`; standalone e2e audit additionally exits
   1 for six `zip` advisories. These are disclosed in the changelog. The SQLx
   fix is blocked, not completed, and the rsa lock entry has no active inverse
   dependency path under the requested `cargo tree` query.
5. **Direct DB-gated logs are not uniformly green.** The before/after logs
   contain the same two `spc-pool` failures and the same
   `scrub_preserves_scheduled_ark_snapshots_and_clears_settled_ones` failure,
   which supports pre-existing rather than upgrade-introduced status. The
   additional parallel Redis MONITOR failure passed on focused retry and in
   the six-test serial rerun. The merged `nix flake check` itself passed; two
   exclusively allocated Redis tests remained explicitly ignored.

## A. Pin, scope, source binding and artifact

### Scope attack

`git diff --name-status 3ce72cb..HEAD` showed only the two lockfiles, the
Testnet5 node/module/source fixtures, the node source lock/pin documentation,
the deployment runbook, upgrade changelogs/plan/queue, and the new differential
harness. There was no lab/AP5, network identity, Cargo manifest, Bark,
rust-bitcoin, stratum or SPEC change. `git diff 3ce72cb..HEAD -- nix/lab
Cargo.toml spc_ark_e2e/Cargo.toml nix/dev/testnet5/network.json` was empty.
Current-file searches found no stale old revision, NAR, Cargo.lock hash,
version or gitlink in the owned pin paths.

### Independent release fetch and source hash

I created a new Git repository, fetched the tag from the named upstream, and
peeled it:

```sh
git init /tmp/opencode/upgrade-review/rbitcoin-fetch
git -C /tmp/opencode/upgrade-review/rbitcoin-fetch fetch --depth=1 \
  https://github.com/rbitcoin-org/rbitcoin.git refs/tags/v0.10.0
git -C /tmp/opencode/upgrade-review/rbitcoin-fetch rev-parse FETCH_HEAD
git -C /tmp/opencode/upgrade-review/rbitcoin-fetch rev-parse 'FETCH_HEAD^{}'
```

Results: tag object `7670069572b8d87ea1bb09e1b99f5f332cebbd5b`, type `tag`,
commit `c04e9fc7c213e6549691252d53086ecce8fa8265`, timestamp `1795996672`.
Independent `git ls-tree`/`git show` checks produced 1369 blobs, 25,304,711
bytes, gitlink `third_party/bitcoin@e211dd0186e9646167d063a16f0da88e5f72e05f`,
Cargo.lock SHA256
`421332a178bfe316cf4de3440438c8985fcf63c35f754685c13ec30e02494360`,
Rust `1.95.0`, and workspace `0.10.0`.

```sh
nix flake prefetch --json \
  'git+https://github.com/rbitcoin-org/rbitcoin.git?rev=c04e9fc7c213e6549691252d53086ecce8fa8265&shallow=1'
```

returned NAR `sha256-lWajvB0BozA+ww28sB38ov0vAyxR1ocLlJu90u9JBas=`, the same
revision/timestamp, and `/nix/store/vp63jwxrdrg5p1nrjd8pa84hhxzjfmq6-source`.
These all match `source.json` and the lock input.

`python3 nix/dev/testnet5/check-source.py --source
/nix/store/vp63jwxrdrg5p1nrjd8pa84hhxzjfmq6-source` passed. As a negative
control I prefetched old commit `8af95b8...` and ran the same current checker;
it exited 1 with `ValueError: wrong pinned source bytes: Cargo.lock`. The
updated checker therefore cannot rubber-stamp the old source.

### Build and exact tested binary

```sh
nix build --no-link --no-write-lock-file --print-out-paths \
  .#rbitcoin-node-testnet5-dev
```

built `/nix/store/l98h8lh2k9qr4mcg3ygi682qr21b3av8-rbitcoin-node-testnet5-dev-0.10.0-c04e9fc`.
Its installed version and `--version` both say `rbitcoin-node 0.10.0`;
`sha256sum -c share/testnet5-dev/binaries.sha256` passed for node and CLI. Its
node SHA256 is `b23c961d7f53d5299434e95bac45baaf6b4f69d61f318883eb705cb9b59fd588`,
byte-identical to the implementer's `q84nm...` test artifact. Installed
`source.json` matches this tree and installed Cargo.lock matches the newly
prefetched source. Every runtime command below used the `l98h8...` artifact,
not a default external checkout.

## B. Differential and live rbitcoin/TP execution

I read `testing/regtest-rbitcoin-differential.py` and
`testing/lab-ark-funded/raw_verify.py` before running them. The harness starts
old and new nodes separately with no discovery/listening and distinct fresh
regtest/Testnet5 datadirs. It includes cookie negative controls, absolute
chain/GBT/RPC assertions, a funded transaction, block/header/stats reads,
unknown-valid-block `submitblock`, and invalidate/competing-branch reorg. It
does not merely assert that two RPC calls both return HTTP 200.

```sh
python3 testing/regtest-rbitcoin-differential.py \
  --old-node /nix/store/12gnmysz66v1zn95v2zzzqzhdwqvk06m-rbitcoin-node-testnet5-dev-0.9.99-8af95b8/bin/rbitcoin-node \
  --new-node /nix/store/l98h8lh2k9qr4mcg3ygi682qr21b3av8-rbitcoin-node-testnet5-dev-0.10.0-c04e9fc/bin/rbitcoin-node \
  --work-dir /tmp/opencode/upgrade-review/differential
```

returned `passed=true`, old `0.9.99`, new `0.10.0`. Both reports independently
contain subsidy `5000000000`, fee/totalfee `1000`, successful unknown-block
submission, verified witness blocks, a competing reorg, and Testnet5
`!consensuscleanup` GBT rules.

For the live run I used `nix develop --no-write-lock-file -c bash
/tmp/opencode/upgrade-review/run-live.sh`, which explicitly exported the new
node/CLI and used a disposable Redis with the required regtest chain binding.
The initial reviewer attempt without Redis failed pool startup with
`Connection refused`; this was the already-documented harness precondition,
not accepted as a pass. With the precondition satisfied:

- `testing/regtest-rbitcoin-e2e.sh`: blocks `101 -> 103`, 990 scanned outputs,
  final `OK: rbitcoin regtest e2e passed`; no SKIP.
- `testing/regtest-rbitcoin-tp-e2e.sh`: blocks `101 -> 103`, two confirmed
  blocks, final `OK: rbitcoin SV2-TP full-stack regtest e2e passed`; no SKIP.

I repeated TP with `KEEP=1` under a fresh review temporary directory. Its
retained pool log contains two actual lines:

```text
sv2-tp: SubmitSolution accepted by the TP template_id=1 height=102
sv2-tp: SubmitSolution accepted by the TP template_id=2 height=103
```

The retained implementer reorg log also finishes with confirmed settlement,
one orphan booked without a ledger row, more blocks on the competing branch,
and `OK: rbitcoin regtest reorg e2e passed`; I did not independently rerun that
third harness.

## C. Disposable migration and rollback contract

I ran `/tmp/opencode/upgrade-review/migration-check.py`, a fresh reviewer
harness using only `/tmp/opencode/upgrade-review/migration`. It created two
blocks with the 0.9 binary, stopped it, copied the closed datadir to original,
backup and migration copies, opened only the migration copy with 0.10, and
then attempted an old-binary reopen. Runtime Unix sockets were excluded from
copying; the first copy attempt correctly failed on one and the entire test
was restarted from fresh directories.

Result (`migration/report.json`):

```json
{
  "new_height": 2,
  "old_reopen_status": 1,
  "original_and_backup_unchanged": true,
  "passed": true,
  "peers_header": "rbitcoin-peers-v3",
  "schema": 31,
  "store_meta_hex": "524254311f00"
}
```

The old reopen log contains `ERROR unsupported schema version 31`. No run,
lab or deployment datadir was opened. `docs/DEPLOY-TESTNET5.md` prefers a fresh
datadir, requires a verified whole-datadir backup for an explicit migration,
and states there is no in-place rollback after 0.10 opens it; restoring the
backup elsewhere is the only described return path.

## D. Direct captaind, Esplora, explorer and public-network limits

I built the current `.#captaind-testnet5`, `.#bark-testnet5` and
`.#rbitcoin-space-testnet5` packages and ran a path-adjusted copy of the
implementer's public smoke script against the `l98h8...` node and entirely
fresh review state. This is the direct NEW-rbitcoin path, not
`spc_ark_e2e`'s Core-bitcoind substitute.

The run passed all of the following:

- rbitcoin RPC version override 310000 and real subversion 0.10.0;
- captaind `check-config` (`Captaind config is valid`), wallet create and start;
- Bark `ark-info`, Ark balance and on-chain balance through the local server;
- Esplora genesis and tip hash, Electrum `server.version`, health and metrics;
- explorer HTML and its proxied Testnet5 tip hash;
- one explicit public peer.

As noted above, chain start/final height remained 0 and the peer was only
`addr-fetch`. This verdict does not promote that smoke to IBD or deployment
readiness. I also inspected, but did not rerun, the independent Ark e2e logs:
they identify Bitcoin Core 32.1 and forked captaind `8c38e07`, and end with
`e2e ok: boarded 1000000 sats, paid 500000 sats, receipt verified`.

## E. Dependency lane, vendor graph, audits and SQLx blocker

`git diff 3ce72cb..HEAD -- Cargo.lock spc_ark_e2e/Cargo.lock` contains exactly
two package changes in each lock (four package entries total):
`url 2.5.8 -> 2.5.9` and `form_urlencoded 1.2.2 -> 1.2.3`. No manifest changed.

```sh
nix build --no-link --no-write-lock-file --print-out-paths .#spc-pool
```

succeeded through the refreshed vendor hash and produced
`/nix/store/dcdixa5hvkcla59s0xdaxj80jaigx167-spc-pool-0.1.0`. Its derivation's
actual cargo vendor output is
`/nix/store/iynjyag3py8bqm5n33824dqki3kcc4j9-cargo-deps-vendor`; it contains
`source-registry-0/url-2.5.9` and `form_urlencoded-1.2.3`, and no 2.5.8/1.2.2
directories. `cargo tree --locked -i url` shows `url v2.5.9` in active
sqlx-core, redis and spc-agent paths.

Fresh audits were run as `nix develop --no-write-lock-file -c cargo audit`
and `nix develop --no-write-lock-file -c bash -c 'cd spc_ark_e2e && cargo
audit'`. Root reported the expected three vulnerabilities and two
unmaintained warnings; e2e reported nine vulnerabilities (including six zip)
and three warnings. `RUSTSEC-2026-0592` is absent in both. The sqlite and rsa
findings were not hidden or allowlisted.

For SQLx I archived the current manifests/locks into
`/tmp/opencode/upgrade-review/sqlx-work` and ran `cargo update -p sqlx
--precise VERSION` for 0.8.1 through 0.8.6. Versions 0.8.1, 0.8.2, 0.8.3,
0.8.5 and 0.8.6 all failed resolution because `sqlx-sqlite` requires
`libsqlite3-sys ^0.30.1`, whose `sqlite3` link conflicts with rusqlite
0.31.0's `libsqlite3-sys 0.28.0`. Version 0.8.4 is yanked and cannot be
selected; its independently downloaded crates.io manifest also specifies
`libsqlite3-sys version = "0.30.1"`.

I then removed only the inactive `sqlx-sqlite` package block from the copied
lock and retried the 0.8.6 precise update. Cargo re-resolved `sqlx-sqlite
v0.8.6` and failed with the same native-link conflict, independently proving
that deleting the orphan entry does not fix the graph.

Finally:

- `cargo tree --locked --all-features --target all -i rsa` in both workspaces
  returned `warning: nothing to print.`
- `cargo tree --locked --all-features --target all -i libsqlite3-sys@0.28.0`
  showed rusqlite 0.31.0 and the bark-wallet/rusqlite paths in both graphs.

## F. Final merged gates and cleanup

```sh
nix flake check --no-write-lock-file --print-build-logs
```

completed with exit 0 on this merged tree, running all seven configured
checks. (An initial 120-second reviewer invocation was terminated by its
command timeout; the full rerun was allowed to finish.) The only systems
message was Nix's standard incompatible-system omission warning.

I also built
`.#nixosConfigurations.spc-testnet5-host.config.system.build.toplevel`; it
produced `/nix/store/2pykdjmlj4hdvq6iv2zmhisk11q2fhrq-nixos-system-spc-testnet5-26.11.20261101.0bb2eed`,
whose closure contains the exact `l98h8...` 0.10.0 node artifact used above.
The DB-gated before/after comparison is described under residual risk 5; I
relied on those convincing paired logs rather than repeating another full
before/after DB allocation.

After the tests, a process/listener check found no review node, captaind,
Bark, explorer, Postgres or Redis process/listener on any review port. Kept
logs/datadirs are files only; no service remains running.

## Not independently verified

- Full upstream rbitcoin consensus suites, upstream mutation testing, or
  same-source two-build byte reproducibility.
- Public Testnet5 IBD, tip agreement, funded public Ark operation, public pool
  startup, production migration, rollback on a real host, or deployment.
- Personal reruns of the reorg e2e, the old-binary companion pool e2e, the
  standalone `testnet5-validate-node` live invocation, the independent
  Core-32.1 `spc_ark_e2e`, or a funded Bark send/receive/refresh/offboard
  lifecycle. Raw final evidence was inspected where applicable; independent
  old/new differential and direct new-rbitcoin captaind/Bark runs supplied the
  selected substitute evidence.
- A fresh before/after direct DB test allocation. The supplied paired logs
  were compared as described above; the final merged Nix test gate was rerun.
