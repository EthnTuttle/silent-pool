# rbitcoin simulation-lab node: feature specification and re-pin recipe

Status: 2026-12-09. This is the authoritative reapply guide for the
`EthnTuttle/rbitcoin` simulation-lab node. It replaces the old opaque
snapshot model. The old commits/manifests below are evidence, not package
inputs. The live pin is `silent-pool-lab-profile-facts-v0.10.2` at
`5e0acd9c2c503f0323dc5d79861a177976e4688f`.

## 1. Current source binding

| Item | Value |
|---|---|
| Upstream release | `v0.10.2`, annotated tag object `e597aad81d0a8047789a1fa60a6ef9f33d51f781` |
| Upstream peeled commit | `b4f5fa1e6d2a1824a049a64da9fa002ebb04ee12` |
| Fork branch | `silent-pool-lab-profile-facts-v0.10.2` |
| Fork head | `5e0acd9c2c503f0323dc5d79861a177976e4688f` |
| Fork tree | `8b030cc0cc6763660078b31e67a461bb47f5ed0b` |
| Source NAR | `sha256-EfAfTMctAmS5E4Ir4jqNCjatP48NRwVmU4wdwaVqnJY=` |
| Source census | 1375 files, 25,915,383 bytes (sum of file sizes; corpus gitlink unpopulated) |
| Cargo.lock | SHA256 `b7eccdcecb8933d106249b3874ce4878ecdcc67a0192a8be92e29f33689531f0`, byte-identical to v0.10.2 |
| Fetch | Git, `ref = "refs/heads/silent-pool-lab-profile-facts-v0.10.2"`, `shallow = true`, `submodules = false` |

The branch is three clean commits on the release tag:

```
5e0acd9c2 docs: describe lab profile and consensus facts
fdac878eb rpc: expose effective consensus profile facts
8801e91a9 rpc: add named bark-v31 compatibility profile
b4f5fa1e6 (v0.10.2) Merge pull request #2387 ...
```

## 2. Stock versus custom inventory

| Capability | Status on v0.10.2 | Lab action |
|---|---|---|
| `--regtest-pow-bits` fixed regtest overlay | Stock (already in the old `e8cf9c9d6` baseline too) | Keep; no fork code |
| `--regtest-block-time`, `--regtest-retarget-interval` | Stock v0.10.2 | Use instead of the retired custom `--retarget-regtest` |
| Native retarget ceiling/floor and first-period start | Stock v0.10.2 | Describe through `consensus`; do not carry the old floor overlay |
| `--rpc-client-version` / `rpc_client_version=` | Stock v0.10.2 | Use for the 310000 claim |
| `RBITCOIN_RPC_PACKAGE_DIALECT` / Core `IsChildWithParents` | Stock v0.10.2 | Reuse, do not reimplement |
| `getblockchaininfo.consensus` | **Custom feature 1** | Reapply `consensus_info` + `EffectiveProfile` |
| `--rpc-compat-profile bark-v31`, `rbitcoin_compat`, profile/dialect conflict policy | **Custom feature 2** | Reapply the named profile and policy path |
| `/rbitcoin:0.10.2/` user agent | Stock version identity | Update `spc-lab-txd` expected subversion; do not spoof it |
| P2P protocol 70016, service mask `0x809`, BIP324 | Stock | No fork code |
| Bundled Bitcoin corpus | Upstream gitlink | Not a product input; never copy the old expanded corpus |

## 3. Feature 1: effective consensus profile facts

### Exact behavior

`getblockchaininfo` adds a `consensus` object. It is not a Bitcoin Core
field. Values come from the same `ChainHub.params` used for validation; a
context without a hub uses `ChainParams::for_network`.

Required fields:

- `network`, `consensus_profile_id`, `profile_fingerprint`,
  `initial_target_bits`, `subsidy_initial_sats` (decimal string),
  `genesis_hash`;
- `pow_limit_bits` / `pow_limit_target`;
- `retarget_floor_bits` / `retarget_floor_target` (the easiest target a
  retarget may reach: `max_attainable_target`, which is the native retarget
  ceiling);
- `pow_target_spacing`, `pow_target_timespan`,
  `difficulty_adjustment_interval`, `no_pow_retargeting`,
  `allow_min_difficulty_blocks`, `enforce_bip94`;
- `regtest_pow_bits_overlay` (effective first-period overlay, hex string);
- `subsidy_halving_interval`, `coinbase_maturity`, and
  `activation_heights` (`bip34`, `bip66`, `bip65`, `csv`, `segwit`,
  `taproot`).

`consensus_profile_id` is `rbitcoin-consensus/1/<network>/<variant>`:
regtest is `fixed` or `retarget`; other networks are `chain`. Testnet5 is
named from `ChainParams::testnet5`, even though its rust-bitcoin network is
Testnet4.

`initial_target_bits` is the effective first-period target. For native
retarget it is `RegtestRetarget.start_bits`; for fixed regtest it is the
overlay; otherwise genesis bits. `regtest_pow_bits_overlay` reports the
same effective first-period value for native retarget, including when
`--regtest-pow-bits` was not given. This matters because the lab's closed
`consensus_facts` consumer requires a string, not null.

`profile_fingerprint` is lowercase SHA-256 of the typed v1 preimage from
the old feature, with one compatibility rule: v0.10-only fields
(`enforce_bip54`, `testnet5`, native retarget start/ceiling/floor) are
appended only when active. Thus a fixed regtest profile keeps the old
field encoding, while a native retarget profile binds its extra fields.
The old digest is not expected to match a v0.10.2 fixed profile because
upstream values changed (for example regtest's Core-style 144-block
period). RPC runtime state and `bark-v31` do not enter the fingerprint.

#### Fingerprint v1 encoding (complete reapply recipe)

Hash the following bytes once with SHA-256 (not double-SHA256 and not a
Bitcoin tagged hash); print the digest in forward lowercase hex. The
prefix is ASCII `rbitcoin-consensus-facts/1` followed by one NUL. All
integers are unsigned big-endian. `bool` is one byte. `blob` is a u32
length followed by bytes. `optional blob` is 0 for absent, or 1 followed
by a blob for present. Hashes are 32 bytes in internal/wire order
(reverse of display hex). Targets are exact 32-byte big-endian integers,
not compact or display-target renderings.

The ordered fields after the prefix are:

| Order | Type | Value |
|---|---|---|
| 1 | blob ASCII | `consensus_profile_id` |
| 2 | blob ASCII | network name: `main`, `test`, `testnet4`, `testnet5`, `signet`, `regtest` |
| 3 | bytes32 | `cp.genesis_hash` |
| 4 | bytes32 | `cp.genesis_coinbase_txid` |
| 5 | u32 | `initial_target_bits` |
| 6 | optional blob of 4 bytes | raw `cp.regtest_pow_bits_overlay`, as u32 bits |
| 7 | bytes32 | exact `cp.pow_limit` |
| 8 | bytes32 | exact `cp.btc.max_attainable_target` |
| 9 | u64 | `cp.btc.pow_target_spacing` |
| 10 | u64 | `cp.btc.pow_target_timespan` |
| 11 | u32 | `cp.difficulty_adjustment_interval()` |
| 12-14 | bool each | `no_pow_retargeting()`, `allow_min_difficulty_blocks()`, `enforce_bip94` |
| 15 | u64 | `subsidy_initial_sats` |
| 16-17 | u32 each | `subsidy_halving_interval()`, `coinbase_maturity()` |
| 18 | u32 | `cp.btc.bip16_time` |
| 19-21 | u32 each | `cp.btc.bip34_height`, `bip66_height`, `bip65_height` |
| 22-24 | u32 each | `csv_height()`, `segwit_height()`, `taproot_height()` |
| 25-26 | u32 each | `rule_change_activation_threshold`, `miner_confirmation_window` |
| 27 | optional blob of bytes32 | `cp.bip34_hash` |
| 28 | optional blob | `cp.signet_challenge` raw script |
| 29 | option deployment | 0 if `testdummy` absent; otherwise 1, bit u8, period u32, threshold u32 |

Append the v0.10 extension only when `enforce_bip54`, `testnet5`, or
`regtest_retarget` is active: ASCII
`rbitcoin-consensus-facts/1/ext/v0.10` plus one NUL, then
`enforce_bip54` bool, `testnet5` bool, and either 0 (no native retarget)
or 1 followed by native `start_bits` u32, exact `ceiling` bytes32, and
exact `floor` bytes32. Thus field 6 stays the raw configured overlay
(absent when only the native ceiling starts the first period), while the
extension binds the effective native start/ceiling/floor.

### Why the lab needs it

`crates/spc-lab/src/adapters.rs`, `traffic/runtime.rs`, and
`engine/traffic_runtime.rs` consume the object fail-closed. They bind launch
profiles, consensus policy, replay, and evidence to the actual node
parameters. A version string alone is not a consensus identity.

### Files/symbols to reapply

- `crates/rbitcoin-rpc/src/methods/chain.rs`:
  `consensus_info`, `getblockchaininfo` call site, `target_hex`,
  `chainwork_hex` comment.
- `crates/rbitcoin-rpc/src/methods/chain/consensus_profile.rs` (new):
  `EffectiveProfile::{new,preimage}`, `network_name`, `variable_bytes`,
  `optional_bytes`.
- `crates/rbitcoin-rpc/src/methods/mod.rs`: `getblockchaininfo` help text.
- Tests: `getblockchaininfo_names_the_effective_consensus_profile`,
  `getblockchaininfo_tracks_native_regtest_retarget`,
  `getblockchaininfo_fingerprint_binds_consensus_not_rpc_runtime`.

### Reapply to a new base

1. Add `consensus_info` and call it from `getblockchaininfo`.
2. Port `EffectiveProfile`, adapting any new `ChainParams` fields. Preserve
   the v1 preimage for already-covered fields; append new fields only when
   active, with a versioned extension marker.
3. Use `regtest_retarget.start_bits` for the effective first-period
   overlay, not the raw optional overlay field.
4. Keep `retarget_floor_bits` tied to `max_attainable_target` (the easiest
   target), not the native `RegtestRetarget.floor` (the hardest clamp).
5. Port the tests. Assert exact field values on both fixed and native
   retarget profiles.

### v0.10.2 equivalent?

No. v0.10.2 has native retarget/overlay controls, but no
`getblockchaininfo.consensus` object and no profile fingerprint.

## 4. Feature 2: named `bark-v31` RPC compatibility profile

### Exact behavior

`--rpc-compat-profile bark-v31` (conf `rpc_compat_profile=bark-v31`) is
regtest-only, CLI/conf-only, and off by default. It is not a free-form
version knob and has no `RBITCOIN_RPC_COMPAT_PROFILE` env form.

While active:

- `getnetworkinfo.version` reports 310000 through the stock
  `RpcOpts.client_version` field. `subversion` remains the real
  `/rbitcoin:<semver>/` identity and `protocolversion` stays 70016.
- `getnetworkinfo` appends exactly:
  `{"profile":"bark-v31","claimed_version":310000,"package_dialect":"core-is-child-with-parents"}`.
- The profile selects the existing Core `IsChildWithParents`
  `submitpackage` dialect. It does not add a new package implementation.
- Startup logs
  `rpc_compat_profile=bark-v31 claimed_version=310000 software=rbitcoin software_version=<real>`.

Fail-closed rules in `NodeConfig::resolve_rpc_env`:

- explicit `RBITCOIN_RPC_PACKAGE_DIALECT=0` plus the profile is a config
  error; unset/on is accepted;
- a different explicit `--rpc-client-version` is a config error, while the
  default 190000 or the same 310000 is accepted;
- non-regtest fails `validate()` before the store opens;
- unknown profile names fail parsing.

### Why the lab needs it

Stock Bark `c419159` gates the server on `getnetworkinfo.version >=
310000`, and the Ark path uses Core-style package submission. The profile
makes the claim explicit and machine-readable without hiding the real
software identity or changing default RPC behavior.

### Files/symbols to reapply

- `crates/rbitcoin-rpc/src/methods/net.rs`: `RpcCompatProfile`, its
  `name`/`claimed_version`/`package_dialect`/`parse` methods,
  `getnetworkinfo`.
- `crates/rbitcoin-rpc/src/methods/mod.rs`: export, `RpcContext` field.
- `crates/rbitcoin-rpc/src/server.rs`: `RpcConfig`/`RpcContext` wiring.
- `crates/rbitcoin-node/src/config.rs`: `RpcOpts.compat_profile`,
  tri-state `NodeEnv.rpc_package_dialect`, `resolve_rpc_env`, `apply_kv`
  key, regtest-only `validate`.
- `crates/rbitcoin-node/src/cli.rs`: `finish_operator_config` resolves
  policy; usage text.
- `crates/rbitcoin-node/src/run.rs`: RPC config wiring and startup banner.
- Tests: `rpc_compat_profile_is_bark_v31_regtest_cli_only`,
  `rpc_compat_profile_env_is_not_a_knob`,
  `getnetworkinfo_compat_profile_reports_claim_not_identity`,
  `chain_ops_compat_profile_bark_v31_claim_and_dialect`.

### Reapply to a new base

1. Keep the version claim on the stock `--rpc-client-version` field. Do not
   add a second version knob.
2. Add the named profile and `rbitcoin_compat` object; keep `subversion`
   truthful.
3. Resolve profile, client version, and tri-state package-dialect env in one
   policy function called after CLI/conf/env merge.
4. Reuse the existing `submitpackage` dialect path.
5. Port the fail-closed CLI/conf/env tests and the actual `submitpackage`
   topology test.

### v0.10.2 equivalent?

Partly. Stock has `--rpc-client-version` and the package dialect, but no
named profile, no `rbitcoin_compat`, and no fail-closed coupling. The
custom delta is only the profile/policy layer.

## 5. Retargeting: use stock flags, retire the custom overlay

The old `--retarget-regtest` patch forced a 10 s / 240 s / 24-block
schedule with a `0x1e7fffff` floor. v0.10.2 supplies the same schedule
controls natively:

```
--regtest-block-time 10 --regtest-retarget-interval 24
```

This is **not bit-identical** to the old floor. The native ceiling for
timespan 240 is `0x1f444444` (about 2^10 hashes/block), which is also the
first-period start/overlay and the easiest retarget target. The old
`0x1e7fffff` floor was about 2^17 hashes/block and was a custom clamp, not
a native `retarget_ceiling`. The lab's retarget requirement is a real
10 s / 24-block self-adjusting schedule with independently checked
boundaries, so the native profile is accepted and the custom overlay is
dropped to stay close to upstream. The current lab scripts use
`NATIVE_RETARGET_BITS = "0x1f444444"` and omit `--regtest-pow-bits` in
retarget mode. If a future requirement demands the old exact floor, that
is a new custom-consensus decision, not a silent reuse of this profile.

Updated consumers:

- `testing/regtest-lab-v2-e2e.py`: require native flags, launch with them,
  and assert the native ceiling in `validate_retarget_profile` and the
  final profile fingerprint check.
- `testing/lab-live/retarget.json`: `pow_bits` is the native ceiling.

Upstream's own `rpc_regtest_retarget_journey`,
`regtest_retarget_from_argv_and_conf`, and regtest retarget consensus tests
cover the native mechanism. The old custom `retarget_regtest_node_journey`
and its fixed-floor assertions are not carried forward.

`testing/lab-release/*` is historical v0.9 release evidence. It still names
the retired flag and old floor; it is not a v0.10.2 qualification input.

## 6. Identity and the AP5 reviewed tuple

v0.10.2's real user agent is `/rbitcoin:0.10.2/`. Update
`crates/spc-lab-txd/src/net_readiness.rs` (`EXPECTED_SUBVER`) and the
comments, and prove the P2P handshake. Do not change the node's version to
keep the old 0.8.99 string.

`crates/spc-lab-txd/src/send_outcome.rs` still binds the old
`REVIEWED_SOURCE` / `REVIEWED_BINARY` / `REVIEWED_CONSENSUS` tuple. That is
intentional: the new binary/source/profile has not completed AP5 review.
`reviewed_binding` therefore returns no exact row for the new node, and
definitive version-rejection classification stays disabled for it. Do not
replace those constants just to make a test green.

The AP5 committed source contract and
`testing/lab-ark-funded/readiness_proof.py` still contain old source hashes
and `/rbitcoin:0.8.99/`. They are stale for this pin and are deliberately
not regenerated in this change. AP5 must:

1. update the expected subversion and source bindings;
2. regenerate `testing/lab-ark-funded/source-contract.json` with
   `portable.py source-contract` only after the intended source set is
   final;
3. rerun the gate plan and funded/readiness qualification;
4. rebind `REVIEWED_SOURCE` / `REVIEWED_BINARY` / `REVIEWED_CONSENSUS`
   only after that review.

## 7. Old provenance (evidence only, NOT package inputs)

| Old item | Hash / value | Role |
|---|---|---|
| `c150577` commit | `c1505776117b1d4d42489f309af33978bbe124cc` | Published old snapshot; parent `e8cf9c9d61f7c63ae59cc11ab1179cace50ca142` |
| Old snapshot tree | `8583c44dcaf65bd0d3a4dc95cc88676c53ac58ad` | Evidence only |
| Old full source manifest | `f1592c935e29b0b1fdf6429ad1b84e9ae925e9a9fcccd66b04f3d090680ff20f` | Evidence only |
| Old code manifest | `9cbcb2a2051bd5da645872cc24d44b98048ce2b5892398d3f9b18f9611ad556d` | Evidence only |
| Old AP1b manifest | `da21f56dd6ab581e0d8353fe7431cc44efa9eb29bffb998459cbd7ac29105a9e` | Evidence only |
| Old metadata patch | `f54df78cb69b6417e4ee9d07e0cfb175faf249a336d82a109ead929aebe25e7c` | Evidence only |
| Old source NAR | `sha256-t6LQYTA738Uzstg5AsakWCJS4yGanDBTn4FSpUmhiIU=` | Evidence only |
| AP1b patch | `97f84755b8ca470a3cc64145649eafae732913c2e2a02a116abfbe855fbb2a95` | Historical reviewed patch |
| AP1b integrated binary | `b75dad84bdd6663673a29c07352d10c4f78d2dcd14e885f62ad3209d214443e4` | Historical evidence only |
| Bundled corpus | `bitcoin/bitcoin@f0de87f040621468b956f01f526a43a010310501` | Not a product input; never copy into the new branch |
| `lab-retarget-profile` ref | `e8cf9c9d61f7c63ae59cc11ab1179cace50ca142` | No later commits; the feature work landed in c150577 |
| Old upstream reference | `7736c8e779d9271b6a0c538881f9758527bc3165` | Harness reference only; not the lab build base |

Archaeology: `c150577` is one snapshot commit on `e8cf9c9d6`. Excluding
`third_party`, its real product delta is the two features above plus the
custom retarget overlay and documentation/tests. The hundreds of
`third_party` additions are the expanded Bitcoin corpus, not product code.
No separate later `lab-retarget-profile` commit exists; that ref still
points at `e8cf9c9d6`, and c150577 already contains the retarget/profile
work.

## 8. Re-pin / re-apply recipe for the next upstream release

1. Fetch the upstream release tag and verify both the annotated tag object
   and peeled commit. Create a new branch from the peeled commit; never
   merge or rebase the old snapshot branch.
2. Reapply feature 1 (`consensus_info` + `EffectiveProfile`) and feature 2
   (`RpcCompatProfile` + policy path) as separate commits, citing this
   document's sections. Adapt to upstream `ChainParams`/RPC changes.
3. Prefer upstream flags over custom code. If the new release changes the
   native retarget ceiling, update the lab's expected value from
   `getblockchaininfo.consensus`; do not restore the old floor overlay.
4. Update `EXPECTED_SUBVER` to the new real workspace version. Leave the
   AP5 reviewed tuple and source contract untouched until AP5 requalifies.
5. Run targeted upstream tests (rpc, node, consensus), a real node RPC
   check, native retarget boundary checks, `cargo fmt`, and the lab
   wrapper smoke. Record block/share/booking evidence.
6. Push the new fork branch first (never force-push or delete an existing
   branch). Compute the Git-tree NAR with `builtins.fetchTree` and verify
   it against the pushed commit.
7. In one silent-pool change, update `nix/lab/ark-node.nix` (rev, ref,
   NAR, version, provenance JSON), `UPSTREAM_DEPS.md`, this document, and
   a `docs/changelog/` fragment. Do not edit `docs/SPEC.md` frontmatter or
   `docs/STATUS.md` from a packet.
8. Run `nix build` for the node and `spc-lab`, the relevant Cargo tests,
   and `nix flake check` when feasible. Keep the old pin if any gate is
   red; write a candidate handoff instead of claiming adoption.
9. AP5 requalification is a separate gate. A new node pin does not make an
   old source contract, reviewed tuple, or funded evidence valid.

## 9. Validation evidence

- Upstream: `cargo test -p rbitcoin-rpc --test suite` 295/295;
  `cargo test -p rbitcoin-node --test suite` 196/196;
  `cargo test -p rbitcoin-consensus` 378/378 plus model test;
  `cargo fmt --all -- --check` after formatting.
- Real RPC: `getnetworkinfo` reported 310000, the exact `rbitcoin_compat`
  object, real `/rbitcoin:0.10.2/`, protocol 70016; `getblockchaininfo`
  reported fixed-profile facts for `--regtest-pow-bits 200fffff`.
- Native retarget: `--regtest-block-time 10
  --regtest-retarget-interval 24` reported schedule 10/240/24,
  `no_pow_retargeting=false`, `allow_min_difficulty_blocks=false`, and
  ceiling/start/overlay `1f444444`.
- Nix: `nix build .#rbitcoin-node-ark-lab` produced source build
  `/nix/store/rlhh4h5j3p7av4vfqg6l06y6gs7y6q5i-rbitcoin-node-ark-lab-0.10.2-lab-profile-facts`
  and provenance `/nix/store/8ilzmayfp253mbvg4rrn2ckxx44c2b7y-rbitcoin-node-ark-lab-provenance`;
  installed binary SHA256
  `6d93ff7eacbee77c8f1442f59332df66e3009af5de863f669d0e2b857aa40d82`.
  `nix build .#spc-lab` produced
  `/nix/store/0qgb77c60sxycn7cw40k2zd1lv3429qn-spc-lab-0.1.0`.
  `nix flake check --max-jobs 1` passed all seven checks (fmt, clippy,
  doc, workspace tests, UI, wallet-native-joint, Ark feature tests). The
  first parallel attempt hit the known timing-sensitive
  `spc-cpu-miner` lifecycle test; it passed immediately in isolation and
  the serial full-flake rerun was green.
- Live lab smoke: `~/.spc-lab/lab-v102-2135`, using the new node through
  `spc-lab-self-hosted-ark`. The node ran 311.9 s (over five minutes), found
  8 blocks, accepted 64 accounted shares with 0 inconsistencies, and booked
  3 confirmed blocks in pool A (`economic_block`: 3 `booked`, 4
  `unbooked`; `block_found`: 3 `confirmed`). No slot-cap, settlement or
  startup error was logged. Residual non-fatal Ark funding retries
  (`vtxopool` has no funds yet) and the known Ark-metrics Redis ACL warning
  are unrelated to the node profile. The runtime stopped cleanly on its
  duration; the outer quickstart wrapper was killed after the known
  stop/exit hang and left no lab processes.