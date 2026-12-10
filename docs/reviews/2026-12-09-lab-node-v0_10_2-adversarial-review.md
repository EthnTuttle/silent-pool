# Review: simulation lab node v0.10.2 rebuild (2026-12-09)

Verdict: **APPROVE**

Reviewer: independent agent cross-review of `wp-lab-node-v0_10_2` and the
new `EthnTuttle/rbitcoin` branch. Production code was not changed by the
reviewer.

## Scope verified

- Old branch remains `c1505776117b1d4d42489f309af33978bbe124cc`, parent
  `e8cf9c9d61f7c63ae59cc11ab1179cace50ca142`.
- New branch `5e0acd9c2c503f0323dc5d79861a177976e4688f` has exactly three
  single-parent commits on v0.10.2 peeled `b4f5fa1e6d2a1824a049a64da9fa002ebb04ee12`,
  no merge commits, tree `8b030cc0cc6763660078b31e67a461bb47f5ed0b`, and no
  `third_party` corpus or build artifacts. The old 798-file snapshot is not
  an ancestor.
- `git diff --stat b4f5fa1..5e0acd9` is 17 files, 842 insertions, 24
  deletions: only the two custom features and their docs/tests.
- Fetching the immutable new revision returns NAR
  `sha256-EfAfTMctAmS5E4Ir4jqNCjatP48NRwVmU4wdwaVqnJY=`, 1375 files /
  25,915,383 bytes, and Cargo.lock SHA256
  `b7eccdcecb8933d106249b3874ce4878ecdcc67a0192a8be92e29f33689531f0`.
  `nix/lab/ark.nix`, prototypes and their stock pins are untouched.
- `docs/patches/rbitcoin-lab-node.md` is a complete reapply recipe:
  fingerprint byte encoding, field semantics, file/symbol map, fail-closed
  policy, native-retarget differences, old provenance and re-pin procedure.

## Behavior verified

- Old `bark-v31`: version 310000, `/rbitcoin:0.8.99/`, protocol 70016,
  exact `rbitcoin_compat` and Core package dialect, schedule 10/240/24 and
  `1e7fffff` start/floor/overlay.
- New native retarget: version 310000, `/rbitcoin:0.10.2/`, the same compat
  object, schedule 10/240/24, but native `initial_target_bits`,
  `retarget_floor_bits` and effective overlay are all `1f444444`;
  fingerprint `9b19f100...`.
- Stock `--rpc-client-version 310000` alone has no compat object;
  `RBITCOIN_RPC_COMPAT_PROFILE=bark-v31` without the custom profile is
  inert. Unknown profile, non-regtest use, explicit
  `RBITCOIN_RPC_PACKAGE_DIALECT=0`, or a conflicting RPC version fail
  closed.
- New fixed profile differs from the old one only in the disclosed
  Core-style 144-block difficulty period, 86400-second timespan and
  fingerprint. The old `0x1e7fffff` is harder, not easier, than the native
  `0x1f444444` ceiling; the UPSTREAM_DEPS wording was corrected at merge.
- Targeted upstream tests prove the compat profile's package-dialect claim
  reaches the `submitpackage` topology gate. The lab retarget self-tests
  and Nix build tests passed.

## Lab smoke verified from disk

Run `~/.spc-lab/lab-v102-2135`:

- Node height 8, no node ERROR/panic/fatal.
- 64 accounted records, 64 consistent, 0 inconsistent, 0 credit/target
  mismatches.
- Pool-A Postgres copy: `economic_block` 3 `booked`, 4 `unbooked`;
  `block_found` 3 `confirmed`.
- No slot-cap, settlement or startup errors. One benign stale-share race
  and accounting-retry warnings remain. Manifest binds node binary SHA256
  `6d93ff7eacbee77c8f1442f59332df66e3009af5de863f669d0e2b857aa40d82`.
- No lab processes remained after the run; the reviewer stopped its own
  Postgres copy.

## Residual risks / limits

- AP5's committed source contract, readiness proof and reviewed
  source/binary/consensus tuple are intentionally stale. No funded AP5
  campaign was run or claimed. AP5 must be regenerated and requalified
  before using the new pin.
- The old `0x1e7fffff` behavior is not bit-identical. Native retargeting
  uses `1f444444` and a 144-block period; this is disclosed.
- Full `nix flake check` was not rerun by the reviewer, and no 24/48/72
  boundary native-retarget mining campaign was run. The implementation
  reports a serial flake check pass and the relevant upstream retarget
  tests are built.
