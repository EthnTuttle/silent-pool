# Testnet5 v0.10.1 adversarial review (2026-12-07)

Verdict: APPROVE

No material defect was found in the v0.10.1 node re-pin, the bounded lockfile
refresh, or the claimed gates. I independently fetched and peeled the release,
recomputed the source census and hashes, rebuilt the node and vendor inputs,
reran the old/new differential, the native SV2-TP harness, the disposable
migration refusal and the direct captaind/Bark/Esplora/explorer smoke, and ran
a fresh audit pair and final `nix flake check` on the merged tree. Findings
below are non-blocking documentation/evidence limits.

Review base: `86b12981e731514d332b9a80dfea4b3b86ab4145`; merged HEAD:
`d3cfc161b6e0f1b6b3a0a0bf337a12f81f765cd3` on
`wp-testnet5-v0_10_1-review`. Commands ran in this worktree unless stated
otherwise. Fresh evidence is under `/tmp/opencode/review2-v0_10_1/`;
implementer logs under `/tmp/opencode/testnet5-v0_10_1/` were inspected but
not trusted without the checks below. No production source was changed and no
existing lab/deploy datadir was opened.

## Findings, ordered by severity

### Blocker / critical / high / medium

None.

### Low

1. **The live status board still names the old node.** `docs/STATUS.md:8` is a
   dated 2026-11-30 board entry saying the Testnet5 dev/deploy node is v0.10.0
   at `c04e9fc`. The file is merge-session-owned and the changelog explicitly
   says STATUS was unchanged, so this is not a false packaging claim or a
   deployment-path reference. It is nevertheless stale after this merge and
   should be refreshed at the next board update. No old version, NAR,
   Cargo.lock hash or source revision remains in `nix/dev`, `nix/modules`,
   `flake.nix`, `flake.lock` or `docs/DEPLOY-TESTNET5.md`.
2. **Public evidence is connectivity plus partial IBD, not completed IBD.**
   The retained public smoke moved from 0 blocks/0 headers to 16 blocks/2000
   headers with `initialblockdownload=true`, one explicit outbound-full-relay
   peer `175.45.182.145:18353` (`/Satoshi:32.99.0/`). This proves peer
   connectivity and IBD progress only. It does not prove tip agreement,
   completed IBD, funded public Ark operation or deployment readiness. The
   changelog's "not IBD" wording should be read as "not completed IBD"; the
   offline validator also correctly reports `deployment_ready=false` and
   `full_consensus_validation_proven=false`.

### Residual risks

1. Root `cargo audit` still exits 1 for `libsqlite3-sys` (RUSTSEC-2026-0459),
   `rsa` (RUSTSEC-2023-0071) and `sqlx` (RUSTSEC-2024-0363), with unmaintained
   `chrono` and `paste`. The standalone e2e workspace additionally retains six
   dev-only `zip` advisories and the `humantime` warning. These are disclosed,
   not allowlisted. The SQLx native-link blocker was not reopened here.
2. The differential is an RPC/contract test, not a consensus suite. It uses
   independent old/new processes and fresh datadirs, checks cookie negative
   controls, GBT fields and transaction decoding, independently parses raw
   transactions/blocks (txid, Merkle root, compact-target PoW, BIP141 witness
   commitment), checks 50 BTC subsidy and 1000-sat fee, submits an unknown
   valid block, and exercises invalidate/competing-branch reorg. Its
   old-versus-new cross-comparison is deliberately limited to genesis,
   subsidy/fee and witness-verification flags; the Testnet5 BIP54 check is the
   GBT `!consensuscleanup` marker, not every BIP54 rejection.
3. The retained reorg evidence is the third run. `reorg-e2e.log` failed in the
   miner leg and `reorg-e2e-run2.log` failed to start Postgres; the final
   `reorg-e2e-run3.log` ends `OK: rbitcoin regtest reorg e2e passed` and its
   node log is v0.10.1. I inspected that final evidence but did not personally
   rerun the reorg harness. The retained rbitcoin e2e log also ends in final
   OK on v0.10.1; I did not rerun that exact harness, but my fresh TP rerun
   below exercises the same node/pool/scan/settlement path plus SV2-TP.
4. The retained e2e/TP/reorg logs predate the final serde_json lock refresh.
   My TP rerun and final `nix flake check` ran on the merged tree with
   serde_json 1.0.157, so the final lock state was exercised, but I did not
   rerun every live harness after that last lock-only change.
5. crates.io API/sparse-index requests for the `pin-project-lite` yank
   metadata failed from this host. I did not independently confirm that
   0.2.17/0.2.18 are yanked; the lock, source build and audit results do not
   depend on that assertion.

## A. Pin, source identity, artifact and stale references

### Independent tag fetch and source census

```sh
git init /tmp/opencode/review2-v0_10_1/rbitcoin-fetch
git -C /tmp/opencode/review2-v0_10_1/rbitcoin-fetch fetch --depth=1 \
  https://github.com/rbitcoin-org/rbitcoin.git refs/tags/v0.10.1
git -C /tmp/opencode/review2-v0_10_1/rbitcoin-fetch rev-parse FETCH_HEAD
git -C /tmp/opencode/review2-v0_10_1/rbitcoin-fetch rev-parse 'FETCH_HEAD^{}'
git -C /tmp/opencode/review2-v0_10_1/rbitcoin-fetch cat-file -t FETCH_HEAD
git -C /tmp/opencode/review2-v0_10_1/rbitcoin-fetch cat-file -t 'FETCH_HEAD^{}'
```

Results: tag object `427826fc158ff4aa27a97d4633158d741a801ce8`, peeled commit
`221e8d2039bae2e9058591754f0d1e5129978978`, types `tag` and `commit`,
commit timestamp `2026-12-02 21:50:09 -0800`. GitHub's compare API reports
`ahead_by=15`, `behind_by=0`, `total_commits=15` for
`c04e9fc...221e8d2`, independently confirming the 15-commit claim.

From the peeled tree:

```sh
git ls-tree -r -l 'FETCH_HEAD^{}' | awk '$2=="blob"{n++; s+=$4} END{print "blobs="n, "bytes="s}'
# blobs=1370 bytes=25397086
git ls-tree -r 'FETCH_HEAD^{}' | awk '$2=="commit"{print}'
# 160000 commit e211dd0186e9646167d063a16f0da88e5f72e05f third_party/bitcoin
git show 'FETCH_HEAD^{}:Cargo.lock' | sha256sum
# 60b28e18cbe4c0e746c8179fb36e7564d2e17bca66a7745f88b1024559637890
git show 'FETCH_HEAD^{}:rust-toolchain.toml'
# channel = "1.95.0"
git show 'FETCH_HEAD^{}:Cargo.toml' | grep -m1 '^version = '
# version = "0.10.1"
```

The Nix source store path itself also has exactly 1370 files and 25,397,086
bytes, with `third_party/bitcoin` present as an empty gitlink directory.

```sh
nix flake prefetch --json \
  'git+https://github.com/rbitcoin-org/rbitcoin.git?rev=221e8d2039bae2e9058591754f0d1e5129978978&shallow=1'
```

returned NAR `sha256-sp4aLtSZcWh4NbOG71nblir4R9wXbxFUebLSYp+sw4Q=`,
`lastModified=1796277009`, the same revision, and
`/nix/store/q1yj6vya6f42pbbciszynpzrfk8y3m5f-source`. All values match
`source.json`, `flake.lock` and the changelog.

### Source checker and old-source negative control

```sh
python3 nix/dev/testnet5/check-source.py \
  --source /nix/store/q1yj6vya6f42pbbciszynpzrfk8y3m5f-source
# exit 0, "passed": true

nix flake prefetch --json \
  'git+https://github.com/rbitcoin-org/rbitcoin.git?rev=c04e9fc7c213e6549691252d53086ecce8fa8265&shallow=1'
# NAR sha256-lWajvB0BozA+ww28sB38ov0vAyxR1ocLlJu90u9JBas=,
# /nix/store/vp63jwxrdrg5p1nrjd8pa84hhxzjfmq6-source (workspace 0.10.0)
python3 nix/dev/testnet5/check-source.py \
  --source /nix/store/vp63jwxrdrg5p1nrjd8pa84hhxzjfmq6-source
# exit 1: ValueError: wrong pinned source bytes: Cargo.lock
```

The checker therefore rejects the actual v0.10.0 source, not merely an
arbitrary malformed directory.

### Build and installed artifact

```sh
nix build --no-link --no-write-lock-file --print-out-paths \
  .#rbitcoin-node-testnet5-dev
# /nix/store/ydpmq5kcmbg745hycxp07h5zhy12m1xw-rbitcoin-node-testnet5-dev-0.10.1-221e8d2
```

`rbitcoin-node --version` and `rbitcoin-cli --version` both report `0.10.1`;
`sha256sum -c share/testnet5-dev/binaries.sha256` passes for both installed
binaries; installed `Cargo.lock` hashes to `60b28e18...`; installed
`source.json` matches this tree. The offline checks also pass:

```sh
python3 nix/dev/testnet5/test-validator.py
# Ran 6 tests ... OK
python3 nix/dev/testnet5/validate-node.py --capture nix/dev/testnet5/rpc-fixture.json
# exit 0; network_identity_verified=true, deployment_ready=false,
# full_consensus_validation_proven=false, subversion /rbitcoin:0.10.1/
```

The lab/AP5 node was built separately and remains `rbitcoin-node 0.8.99`
(`/nix/store/lbpv9zs0mdp36f912k63a31pg9qrzi54-rbitcoin-node-ark-lab-provenance`).
`git diff 86b1298..HEAD -- nix/lab` is empty, and the explorer diff is only
the human-readable node-pin reference, not its revision.

## B. Lockfile scope, crate identity and vendor graph

I parsed both lockfiles at `86b1298` and HEAD into package
`(name, version, source)` records and diffed package sets, checksums and
dependency edges. In each workspace the complete semantic delta is:

- removed `bdk_wallet 3.2.0`, `pin-project-lite 0.2.17`, `serde_json 1.0.154`,
  and registry `bitcoin_hashes 0.14.101`;
- added `bdk_wallet 3.2.1`
  (`a15477ebc2798b7715aa03051e08d715e1f71f6dbcfdf9c065d1c7f0194ed8d4`),
  `pin-project-lite 0.2.19`
  (`f120c8d5021b34abd2f2ffd7ee96687cbcd6c54a3e68d86b6169f4a5cd480ffe`),
  and `serde_json 1.0.157`
  (`debc07d7854b58dfc9e9b75c1ed833dbc8fa7e5a1458fc0c7e33d217567eb9cc`);
- `bip39 2.2.2` and `secp256k1 0.29.1` now use registry
  `bitcoin_hashes 0.13.1`;
- `base58ck` and `bitcoin` now reference the sole remaining
  `bitcoin_hashes 0.14.101`, which is the git crate from
  `EthnTuttle/rust-bitcoin?rev=cf4d11ca778fd86698ec7cc00bd081c15b12a2de`;
- `tempfile 3.27.0` now uses already-locked `getrandom 0.3.4` instead of
  `0.4.3`.

No manifest changed, no Bark crate source/revision changed, and no
rust-bitcoin fork source/revision changed. `cargo metadata --locked
--format-version 1` exited 0 in both the root workspace and `spc_ark_e2e`.
The root all-features graph was also queried because `bdk_wallet` is optional
there:

```sh
cargo tree --locked --all-features -i serde_json     # serde_json v1.0.157
cargo tree --locked --all-features -i pin-project-lite # v0.2.19
cargo tree --locked --all-features -i bdk_wallet      # v3.2.1
```

`cargo metadata --locked` in `spc_ark_e2e` directly reports `bdk_wallet
3.2.1`, `serde_json 1.0.157`, `pin-project-lite 0.2.19`, both
`bitcoin_hashes` identities (registry 0.13.1 and git 0.14.101), and
`tempfile 3.27.0 -> getrandom 0.3.4`.

The flake's declared vendor hash is on the staging FOD. Its derivation records
`outputHash="sha256-WGcH19yagTmBgAsxBJFFAF20cmPcKJzt8VUS3a1CxSk="` and
`outputHashMode="recursive"`; the staging output's `narHash` is the same SRI.
I forced a rebuild of that FOD:

```sh
nix build --rebuild --no-link --no-write-lock-file \
  /nix/store/w2sl86sx0gad2b9wcm47ckjmvlpbhcvx-cargo-deps-vendor-staging.drv
# exit 0
```

The resulting final vendor directory
`/nix/store/hb91rhnz31sa6qcx52hwg1g8frsipm8n-cargo-deps-vendor` contains
`bdk_wallet-3.2.1`, `pin-project-lite-0.2.19`, `serde_json-1.0.157`,
`bitcoin_hashes-0.13.1`, `tempfile-3.27.0`, and both `getrandom` 0.3.4 and
0.4.3. It contains no `bdk_wallet-3.2.0`, `pin-project-lite-0.2.17`,
`serde_json-1.0.154`, or registry `bitcoin_hashes-0.14.101`. The
`spc-pool` build through this vendor input also succeeded.

## C. Differential, TP and reorg evidence

### Differential rerun

```sh
python3 testing/regtest-rbitcoin-differential.py \
  --old-node /nix/store/l98h8lh2k9qr4mcg3ygi682qr21b3av8-rbitcoin-node-testnet5-dev-0.10.0-c04e9fc/bin/rbitcoin-node \
  --new-node /nix/store/ydpmq5kcmbg745hycxp07h5zhy12m1xw-rbitcoin-node-testnet5-dev-0.10.1-221e8d2/bin/rbitcoin-node \
  --work-dir /tmp/opencode/review2-v0_10_1/differential
# {"new": "rbitcoin-node 0.10.1", "old": "rbitcoin-node 0.10.0", "passed": true, ...}
```

The report contains independent old/new regtest and Testnet5 observations,
including cookie negative controls, raw witness-block verification,
unknown-valid-block `submitblock`, a competing reorg, and Testnet5 BIP54 GBT
markers. There is no fallback binary or self-only success path: both binaries
are explicit required arguments and every contract assertion runs against
each process.

### Native SV2-TP rerun on the merged tree

```sh
nix develop --no-write-lock-file -c bash -c '
  export RBITCOIN_NODE=/nix/store/ydpmq5kcmbg745hycxp07h5zhy12m1xw-rbitcoin-node-testnet5-dev-0.10.1-221e8d2/bin/rbitcoin-node
  export RBITCOIN_CLI=/nix/store/ydpmq5kcmbg745hycxp07h5zhy12m1xw-rbitcoin-node-testnet5-dev-0.10.1-221e8d2/bin/rbitcoin-cli
  export KEEP=1 TMPDIR=/tmp/opencode/review2-v0_10_1/tp-tmp
  bash testing/regtest-rbitcoin-tp-e2e.sh'
# exit 0
```

Final lines include `blocks: 101 -> 103`, 990 scanned outputs, two confirmed
pool blocks, `confirmed blocks: 2, liability=0`, and
`OK: rbitcoin SV2-TP full-stack regtest e2e passed`. The retained pool log
contains the two required acceptance lines:

```text
sv2-tp: SubmitSolution accepted by the TP template_id=1 height=102
sv2-tp: SubmitSolution accepted by the TP template_id=2 height=103
```

### Reorg and rbitcoin e2e inspection

`reorg-e2e-run3.log` contains the complete final sequence: settlement at
height 103, invalidation and a competing branch, one orphan booked without a
ledger row, continued production on the competing branch (`107 -> 109`), and
`OK: rbitcoin regtest reorg e2e passed`. `reorg-node.log` starts
`version=0.10.1`. The earlier failed attempts are visible in the evidence and
are not a hidden pass. The separate `e2e.log` ends
`OK: rbitcoin regtest e2e passed` with blocks `101 -> 103`; `e2e-node.log`
starts `version=0.10.1`.

## D. Migration, direct captaind/Bark/Esplora/explorer, public limits

### Disposable migration refusal rerun

I ran a copy of the disposable harness with only `ROOT` changed to
`/tmp/opencode/review2-v0_10_1/migration`, using the 0.9.99 binary to create a
two-block datadir, copying it to original/backup/migrated, opening only the
migrated copy with 0.10.1, then attempting the old binary. Result:

```json
{
  "new_height": 2,
  "new_version": "rbitcoin-node 0.10.1",
  "old_version": "rbitcoin-node 0.9.99",
  "old_reopen_log": "2026-12-08T04:16:53.422Z ERROR unsupported schema version 31",
  "old_reopen_status": 1,
  "original_and_backup_unchanged": true,
  "passed": true,
  "peers_header": "rbitcoin-peers-v3",
  "schema": 31,
  "store_meta_hex": "524254311f00"
}
```

This confirms the runbook's irreversible schema-31 statement. No run, lab or
deploy datadir was used.

### Direct smoke rerun

I ran a path-adjusted copy of `regtest-smoke.sh` with a fresh
`/tmp/opencode/review2-v0_10_1/regtest-smoke` root, the built 0.10.1 node,
the forked captaind/Bark `8c38e07` packages and the pinned explorer. It
passed:

- `rpc_client_version=310000` with real subversion `/rbitcoin:0.10.1/`;
- `captaind check-config` (`Captaind config is valid`), wallet creation and
  startup;
- Bark `ark-info`, Ark balance and on-chain balance through the local server;
- Esplora genesis/tip and Electrum `server.version` (`rbitcoin-electrs 0.10.1
  electrumx`);
- explorer HTML and proxied tip;
- node/Esplora/explorer tip agreement
  (`05b3406c589220246576dbafdf0309b9b727b0cec4589c4ae64c0ba5209475c3`).

Final line: `REGTEST DIRECT SMOKE PASSED: captaind, bark Esplora,
Esplora/Electrum, explorer, rpc-client-version=310000`.

### What `spc_ark_e2e` does and does not prove

`spc_ark_e2e/run_e2e.sh` requires `BITCOIND_EXEC` (Bitcoin Core v31+) and a
stock captaind built from unmodified Bark `c419159`. The retained log shows
the Core `bitcoind` daemon and
`/nix/store/4mnskprw4qigq8i8xqf4pps7iak1bnly-captaind-0.7.1-c419159/bin/captaind`,
and ends:

```text
e2e ok: boarded 1000000 sats, paid 500000 sats, receipt verified
test spc_pool_ark_role_boards_and_pays_over_stock_captaind ... ok
```

This is Core-bitcoind/stock-captaind interoperability evidence. It is not an
rbitcoin validation and must not be cited as one. I did not rerun it.

### Public evidence

`public-smoke/chaininfo-start.json` is 0/0; `chaininfo-final.json` is 16
blocks/2000 headers with `initialblockdownload=true` and
`verificationprogress=0.008`. `peerinfo.json` shows the single explicit
`outbound-full-relay` peer. The smoke's `passed.txt` claims only the explicit
peer, genesis, captaind, Bark/Esplora, Electrum and explorer checks. No
deployment-readiness claim is supported by this evidence.

## E. Audits, timing-sensitive test and final gates

### Fresh audits

```sh
nix develop --no-write-lock-file -c cargo audit
# exit 1: RUSTSEC-2026-0459, RUSTSEC-2023-0071, RUSTSEC-2024-0363
# warnings: RUSTSEC-2026-0543 (chrono), RUSTSEC-2024-0436 (paste)

nix develop --no-write-lock-file -c bash -c 'cd spc_ark_e2e && cargo audit'
# exit 1: the same three plus zip RUSTSEC-2026-0545/0367/0369/0368/0429/0548
# warnings: chrono, humantime (RUSTSEC-2026-0542), paste
```

Comparing advisory ID sets against the retained pre-serde logs shows exactly
`RUSTSEC-2026-0649` and `RUSTSEC-2026-0650` cleared in each workspace, with no
added IDs and no difference between my fresh runs and the reported post-fix
sets. No `audit.toml`, `.cargo-audit.toml` or RUSTSEC ignore entry exists in
the tree.

### CPU-miner timing flake

The implementer's first flake-check log fails
`connection::lifecycle_tests::stop_all_fences_later_workers_before_first_blocked_close_finishes`
at `lifecycle_tests.rs:113` after 30.11 s. That line is a 30-second deadlock
guard around observing a partial write under full parallel workspace load.
The focused retry passed in 0.59 s. My independent focused run also passed:

```sh
nix develop --no-write-lock-file -c cargo test -p spc-cpu-miner --lib \
  connection::lifecycle_tests::stop_all_fences_later_workers_before_first_blocked_close_finishes -- --exact
# test result: ok. 1 passed; 0 failed; finished in 0.59s
```

### Final merged gates

```sh
nix build --no-link --no-write-lock-file --print-out-paths \
  .#nixosConfigurations.spc-testnet5-host.config.system.build.toplevel
# /nix/store/hdzbmrqwyxnig8vm1vygwi6q22dkp06g-nixos-system-spc-testnet5-26.11.20261101.0bb2eed
```

Its closure contains
`ydpmq5kcmbg745hycxp07h5zhy12m1xw-rbitcoin-node-testnet5-dev-0.10.1-221e8d2`
(and forked captaind `8c38e07`), so the deploy host uses the reviewed node.

Finally, on this merged tree:

```sh
nix flake check --no-write-lock-file --print-build-logs
# exit 0
```

The CPU-miner test is `ok` in this run and no `FAILED`/`test result: FAILED`
line occurs. The only message is Nix's standard incompatible-system omission
warning.

## Not independently verified

- Full upstream rbitcoin consensus suites, upstream mutation testing, or
  same-source two-build byte reproducibility.
- Public Testnet5 IBD completion, independent tip correctness, funded public
  Ark operation, public pool startup, production migration/rollback or any
  deployment-readiness claim.
- A funded Bark send/receive/refresh/offboard lifecycle, or a fresh
  Core-bitcoind `spc_ark_e2e` run. The retained Core/stock-captaind evidence
  was inspected as described above.
- Personal reruns of the reorg harness and the standalone rbitcoin e2e; their
  final v0.10.1 logs were inspected, while the differential, TP, migration,
  direct-smoke, audit and flake-check gates were rerun independently.
- crates.io yank metadata for `pin-project-lite` 0.2.17/0.2.18.

## Cleanup

All nodes, pools, captaind, Postgres, Redis, Bark and explorer processes
started by these checks were stopped by their harness traps. A final process
and listener check found none of the review ports or binaries active. The
only repository addition is this report.