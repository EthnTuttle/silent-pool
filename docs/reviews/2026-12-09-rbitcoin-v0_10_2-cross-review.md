# Review: Testnet5 rbitcoin v0.10.2 cross-review (2026-12-09)

Verdict: **APPROVE**

Reviewer: independent agent cross-review of `wp-rbitcoin-v0_10_2` after
implementation. Production code was not changed by the reviewer.

## Scope verified

- Peeled tag object `e597aad81d0a8047789a1fa60a6ef9f33d51f781` to commit
  `b4f5fa1e6d2a1824a049a64da9fa002ebb04ee12`; verified the 23-commit delta
  from v0.10.1, NAR
  `sha256-blgRST8Q/HkdwHSfv/sRcJY2Xnc5qOuSgEjhdetnlTA=`, 1372 blobs /
  25,878,256 bytes, excluded gitlink
  `e211dd0186e9646167d063a16f0da88e5f72e05f`, and upstream Cargo.lock
  SHA256 `b7eccdcecb8933d106249b3874ce4878ecdcc67a0192a8be92e29f33689531f0`.
- `check-source.py` passed on the new source and rejected the genuine
  v0.10.1 source with `wrong pinned source bytes: Cargo.lock`.
- The changed files stay inside the Testnet5 dev/deploy node boundary.
  Lab/AP5, explorer revision, Bark/rust-bitcoin pins and root Cargo locks
  were unchanged.
- Reran the old 0.10.1/new 0.10.2 differential with explicit binaries and
  fresh datadirs: `passed: true`.
- Independently measured the v0.10.2 `testmempoolaccept` and Esplora
  effective-feerate fix: a +5000 sat prioritization reports
  `0.00063829` BTC/kvB on v0.10.2 versus `0.00010638` on v0.10.1, while
  `maxfeerate` still checks the base fee. Upstream commit `adbff5f`
  confirms the implementation is not a harness artifact.
- Reran the disposable 0.9 -> 0.10.2 migration: schema 31,
  `rbitcoin-peers-v3`, old binary refuses with `unsupported schema
  version 31`, and original/backup manifests unchanged.
- Inspected logs rather than rerunning mining, reorg and TP: node logs show
  `version=0.10.2`; TP contains both `SubmitSolution accepted by the TP`
  lines at heights 102/103 and its final OK; reorg ends with its final OK
  and one orphan booking without ledger rows.

## Residual risks

- Public evidence is connectivity and partial IBD only, not completed IBD
  or deployment readiness.
- Migration is forward-only for the old binary. Recovery is restoring the
  unchanged pre-upgrade backup.
- The package remains Nix-store-linked glibc rather than the upstream
  portable static artifact. Full upstream consensus suites and byte-for-byte
  two-build reproducibility were not run.
