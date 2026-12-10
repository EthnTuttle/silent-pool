# Bark Testnet5 network-identity patch (portable specification)

Status: normative re-application recipe for the project-owned Bark fork.
This file is the source of truth for WHAT the fork changes and HOW to
re-apply it to a future Bark release. It is not a merge/rebase script:
every application starts a fresh branch on the target release commit and
replays the feature set below as small commits.

Binding context: `docs/decisions/2026-11-17-bark-testnet5-fork.md`,
`docs/decisions/2026-12-09-bark-v0_9-testnet5-fork.md`, UPSTREAM_DEPS.md
"Adopted forks". AGENTS.md permits a network-identity-only fork: it may
add a network upstream does not ship, must stay byte-identical to stock
behavior on existing networks, and carries no SPc-specific logic.

## 1. Pins and bases

| Item | Value |
|---|---|
| Stock base of the original fork | `c419159fa54085572f8ca72d2ba1716556a9d3eb` |
| Original fork head (branch `testnet5`) | `8c38e07ee70b046529a416b170f1ae5c77cc66a0` |
| rust-bitcoin fork | `EthnTuttle/rust-bitcoin`, branch `testnet5-0.32` @ `cf4d11ca778fd86698ec7cc00bd081c15b12a2de` |
| rust-bitcoin fork base | crates.io `bitcoin` 0.32.102 (tag `bitcoin-0.32.102`, `ff5dc044d`) plus a backport of rust-bitcoin PR #7160 |
| v0.9.0 release tag object | `cf54e270c0653163bceec4519c2e4da1768174c0` (`refs/tags/bark-0.9.0`) |
| v0.9.0 peeled release commit | `c84367fecb63dc122125dcb685ab86475698124a` (`refs/tags/bark-0.9.0^{}`) |
| v0.9.0 candidate branch | `testnet5-0.9` @ `a0c5aa3fcbbbc40000b8cd31298c8ad6036db47c`, based directly on the peeled release commit; **not adopted** (F8 blocker) |
| Adopted Bark fork (unchanged) | `testnet5` @ `8c38e07ee70b046529a416b170f1ae5c77cc66a0` |

The fork's only dependency change is `[patch.crates-io] bitcoin`. The
patch is required because upstream Bark v0.9.0 still declares
`bitcoin = { version = "0.32.7", ... }` and its `Cargo.lock` resolves
`bitcoin 0.32.9`. No released 0.32.x contains `Network::Testnet5`: the
`Network` enum on the 0.32 line is exhaustive, and Testnet5 support
(rust-bitcoin PR #7160) was developed against the post-0.33 `master`
line. PR #7160 merged to rust-bitcoin `master` on 2026-11-19
(`af60aa3e5b68a6ddda9f991d28f58dbc773744dc`), but that does not change
any 0.32.x release, and Bark v0.9.0 has not moved to the 0.33 line.
`[patch.crates-io]` is therefore still the only way to give Bark a
Testnet5-capable bitcoin crate. The patched crate is version 0.32.102,
which satisfies Bark's `0.32.7` requirement; it is byte-identical to
crates.io 0.32.102 except for the additive Testnet5 identity (params,
genesis, chain hash, magic `0x46495645`, HRP `tb`, core-arg/serde name
`testnet5`).

## 2. Feature inventory

Each feature lists behavior, exact files/functions, upstream APIs, test
evidence, and the re-application steps. "No change" items are behavior
that follows from the patched bitcoin crate and must be verified, not
re-implemented.

### F1. Workspace bitcoin patch and lockfile

Behavior: the whole Bark workspace resolves `bitcoin` (and its
intra-repository `units`/`io`/`hashes` crates) from the project-owned
0.32.102 fork. No other crate is patched.

Files:

- `Cargo.toml` (workspace root): append

  ```toml
  # Testnet5 (BIP95) support: rust-bitcoin 0.32.102 + backport of
  # rust-bitcoin/rust-bitcoin#7160 (constants aligned with Core PR #35861).
  # No released bitcoin 0.32.x has a Testnet5 variant, so the whole workspace
  # resolves to this patched crate. It is byte-identical to crates-io 0.32.102
  # apart from the additive Testnet5 network identity.
  [patch.crates-io]
  bitcoin = { git = "https://github.com/EthnTuttle/rust-bitcoin", branch = "testnet5-0.32" }
  ```

  The branch resolves to `cf4d11ca`; the lockfile records the immutable
  SHA. A `rev = "cf4d11ca778fd86698ec7cc00bd081c15b12a2de"` pin is
  equivalent and may be used when reproducing outside the fork.
- `Cargo.lock`: regenerated, not hand-edited.

Upstream APIs touched: Cargo source replacement only. The fork's
`bitcoin`, `base58ck`, `bitcoin-io`, `bitcoin-units`, `bitcoin_hashes`
packages replace the registry copies; `bitcoin-internals` 0.3.0 drops
out and the fork's internal package graph is used instead.

Test evidence: `cargo check --workspace --all-targets`; every unit and
integration test below. Lock inspection: the `bitcoin` package source is
`git+https://github.com/EthnTuttle/rust-bitcoin?branch=testnet5-0.32#cf4d11ca...`
and version `0.32.102`.

Re-apply:

1. Append the `[patch.crates-io]` block above to the target workspace
   root `Cargo.toml`.
2. Run `cargo update -p bitcoin@<locked-0.32-version>` (0.32.9 for both
   c419159 and bark-0.9.0). Do not hand-edit `Cargo.lock`.
3. Verify the lock's `bitcoin` entry is 0.32.102 from the fork at
   `cf4d11ca`, then run `cargo check --workspace --all-targets`.
4. Commit the lock separately from the source features; the patch-only
   commit is intentionally not buildable from a clean checkout until
   the lock is regenerated.

   Crate-identity warning for consumers: the git patch only replaces a
   crates.io dependency when the version requirement matches the fork's
   package version. At c419159 the fork's `ark-lib` was 0.7.1; at
   bark-0.9.0 it is 0.9.0. A consumer still declaring
   `ark-lib = "0.7.1"` silently keeps the registry crate alongside the
   git 0.9.0 crate, which breaks `Address`/`Vtxo`/`Keypair` identity.
   When re-applying, grep every `ark-lib = "` in the consuming workspace
   and set it to the target release's `lib/Cargo.toml` version, then
   verify the lock contains exactly one `ark-lib`, from the git source.

### F2. Bark client network enum and config defaults

Behavior: `BarkNetwork::Testnet5` is a first-class client network.
`as_bitcoin()` returns `bitcoin::Network::Testnet5`; `Display` is
`"testnet5"`. Because `Config::network_default` applies non-mainnet
defaults to every network except `Network::Bitcoin`, Testnet5 inherits
the signet/regtest defaults with no extra arm. There are deliberately
no default chain-source or Ark endpoints for Testnet5 (like regtest,
they must be configured explicitly).

Files/functions:

- `bark/src/config.rs`: `BarkNetwork` enum (add `Testnet5` after
  `Mutinynet`), `BarkNetwork::as_bitcoin`, `impl fmt::Display for
  BarkNetwork`.
- `bark/src/config.rs` `#[cfg(test)] mod test`:
  `testnet5_network_identity` asserts the enum mapping, string
  round-trip through `Network::from_str`, the BIP95 genesis hash
  `00000000000008c1637e7d3252dc1c333d4546fd6fff6a474b200d674a91d497`,
  and equality of non-mainnet defaults with signet.

Upstream APIs touched: `bitcoin::Network::Testnet5`,
`bitcoin::blockdata::constants::genesis_block`, `Config::network_default`.

Test evidence: `cargo test -p bark-wallet testnet5_network_identity`
(the `bark-wallet` package contains `bark/src/config.rs`).

Re-apply:

1. Find the client network enum by grepping `Mutinynet` in `bark/src`.
2. Add the `Testnet5` variant, the `as_bitcoin` arm and the `Display`
   arm. Do not add a `network_default` arm; the `network != Bitcoin`
   branch already covers it.
3. Add the test above and run it.

### F3. REST wire-format network

Behavior: `bark_json::web::BarkNetwork` gains `Testnet5`. With
`#[serde(rename_all = "kebab-case")]` the JSON string is exactly
`"testnet5"`, so REST clients can create a Testnet5 wallet.

Files/functions:

- `bark-json/src/web.rs`: `BarkNetwork` enum; test module
  `bark_network_serde_round_trip` (serde JSON round-trip for every
  network, including `"testnet5"`).

Upstream APIs touched: serde derives and, when the `utoipa` feature is
active, `ToSchema`.

Test evidence: `cargo test -p bark-json bark_network_serde_round_trip`.

Re-apply:

1. Grep `Mutinynet` in `bark-json/src`.
2. Add the variant and the serde round-trip test.
3. Check any REST/OpenAPI snapshot tests; regenerate only if the
   project's own checks require it.

### F4. CLI and barkd wallet-creation network selection

Behavior: `bark`/`bark-legacy` and `bark-cli` accept a mutually
exclusive `--testnet5` flag for wallet creation; `barkd` maps the REST
`BarkNetwork::Testnet5` to the same `CreateOpts` field. Exactly one
network flag must be supplied.

Files/functions:

- `bark-cli/src/wallet.rs`:
  - `CreateOpts`: add `pub testnet5: bool` with `#[arg(long)]`.
  - `create_wallet`: the network tuple becomes
    `(mainnet, signet, regtest, mutinynet, testnet5)` with a
    `Testnet5` arm; the error text lists `--testnet5`.
  - test helper `failing_create_opts`: add `testnet5: false`.
- `bark-cli/src/bin/barkd/main.rs`,
  `wallet_create_request_to_create_opts`: add
  `testnet5: req.network == BarkNetwork::Testnet5`.
- `bark-cli/src/bin/bark-cli/main.rs` (present since the v0.9.0
  bark-cli/barkd split; absent at c419159):
  - its own `CreateOpts`: add `testnet5: bool`.
  - `create_opts_to_request`: extend the tuple and map the fifth
    position to `models::BarkNetwork::Testnet5`.

Upstream APIs touched: clap `Args`, `bark_cli::wallet::CreateOpts`,
`bark_json::web::BarkNetwork` (re-exported to the thin client as
`models::BarkNetwork`), `barkd` `CreateWalletRequest`.

Test evidence: the workspace unit suite compiles and exercises the
`CreateOpts` literals; CLI/regtest wallet creation is covered by the
integration suite. `cargo check --workspace --all-targets` proves all
constructors were updated.

Re-apply:

1. Grep every `CreateOpts {` and every `mutinynet` in `bark-cli/src`.
   Add the field to all struct literals (including tests) and extend
   every network tuple to five elements.
2. For each binary that maps flags to a network (`bark-legacy` via
   `wallet.rs`, the thin `bark-cli` via `create_opts_to_request`, and
   `barkd` via `wallet_create_request_to_create_opts`), add the
   Testnet5 arm. New binaries may exist in future releases; grep for
   `BarkNetwork::` to find them all.
3. Keep the "exactly one network" error text and tuple arity in sync.

### F5. BOLT12 invoice chain mapping

Behavior: a BOLT12 invoice whose chain is BIP95 Testnet5 is recognized
as `Network::Testnet5` instead of being rejected/panicking.

Files/functions:

- `lib/src/lightning.rs`, `Invoice::network`: add
  `ChainHash::TESTNET5 => Network::Testnet5` at c419159. Since v0.9.0
  `Invoice::network` returns `Option<Network>` (upstream commit
  `d1ed8922c`), so the v0.9.0 arm is
  `ChainHash::TESTNET5 => Some(Network::Testnet5)`.

Upstream APIs touched:
`lightning::bitcoin::chain_hashes::ChainHash::TESTNET5`,
`bitcoin::Network::Testnet5`. In v0.9.0 the caller
`bark/src/actions/lightning/pay.rs` already matches
`Some(network)`/`None`; no caller change is needed.

Test evidence: workspace unit suite and `cargo check --all-targets`;
the arm is exercised by invoice tests when a Testnet5 chain is present.
The important compile-time evidence is that the exhaustive `ChainHash`
match includes the new variant.

Re-apply:

1. Grep `ChainHash::TESTNET4` in `lib/src`.
2. Add the Testnet5 arm in the same style as the surrounding arms
   (bare value or `Some(...)` depending on the current signature).
3. Check every other exhaustive `Network`/`ChainHash` match the
   compiler reports.

### F6. captaind/watchmand network parsing and validation

Behavior: no production code change. The server config field is a
`bitcoin::Network`, so `network = "testnet5"` parses through the patched
crate's serde/core-arg name and `Config::validate` accepts it exactly
like the other test networks.

Files/functions:

- `server/src/config.rs` `#[cfg(test)] mod test`:
  `captaind_config_accepts_testnet5` deserializes
  `network = "testnet5"`, loads `captaind.default.toml`, sets
  `cfg.network = Network::Testnet5`, supplies the mandatory cookie, and
  calls `cfg.validate()`.

Upstream APIs touched: `bitcoin::Network` serde, `server::config::Config::load`
and `Config::validate`.

Test evidence: `cargo test -p bark-server captaind_config_accepts_testnet5`.

Re-apply:

1. Do not add a server-side network enum or string special case.
2. Add the test above (adjusting the config loader path/API if the
   release moved it) and run it.

### F7. Behavior inherited from the patched bitcoin crate (verify only)

The following require no Bark source change. Verify them after every
re-application; a failure means the bitcoin patch, not Bark, is wrong.

- Chain-source genesis verification uses
  `bitcoin::blockdata::constants::genesis_block(Network::Testnet5)`.
- Persisted wallet network round-trips through
  `Network::to_string`/`from_str` as `"testnet5"`.
- Ark address testnet HRP selection uses `NetworkKind::Test` and yields
  `tark`.
- bitcoind `getblockchaininfo` chain-name parsing accepts `"testnet5"`
  through `Network::from_core_arg` in `bitcoind-async-client`.
- `bark-rest/src/web.rs` `wallet_config_response` maps known networks
  explicitly and falls back to `other.to_string()`, so Testnet5 is
  reported as `"testnet5"` without an edit.

### F8. bdk_wallet security/correctness patch (3.2.1)

Status: **BLOCKED - the v0.9.0 re-pin is held on the previous adopted
fork.** Upstream Bark v0.9.0 pins `bdk_wallet = "=3.2.0"`. That version
predates bdk_wallet's security/correctness fixes (signature verification
before accepting unconfirmed wallet inputs, wildcard derivation hardness
validation, foreign prevout/witness checks, mixed taproot signing, and
keychain mapping), so silently accepting it would regress silent-pool's
on-chain wallet path.

The required dependency-only override was attempted: workspace
`Cargo.toml` and both `bitcoin-ext/Cargo.toml` pins moved to `=3.2.1`,
`Cargo.lock` regenerated to a single `bdk_wallet` 3.2.1 (miniscript
12.3.8), and `cargo check --workspace --all-targets` passed. The full
unit suite then failed one test:

```
server::wallet::builder_test::evict_spenders_frees_the_replaced_cpfp_input
server/src/wallet/mod.rs:1115: assertion failed: !unspent(&wallet).contains(&coins[0])
```

The failure is deterministic (reproduced running the test alone) and is
a bdk_wallet 3.2.1 behavior change in CPFP spender eviction. Per the
fail-closed rule, the override was reverted, no fourth commit was pushed,
and the v0.9.0 candidate remains at `a0c5aa3fc` with upstream's 3.2.0
pin, **not adopted**. The previous adopted fork (`testnet5` @
`8c38e07ee`, whose lock resolves bdk_wallet 3.2.1) remains the
silent-pool pin.

Files a future attempt must change:

- `Cargo.toml` (workspace root): `bdk_wallet = { version = "=3.2.1" }`.
- `bitcoin-ext/Cargo.toml`: both the optional dependency (line ~45) and
  the dev-dependency (line ~54) must match; leaving either at `=3.2.0`
  makes Cargo fail to resolve the graph.
- `Cargo.lock`: regenerate and verify exactly one `bdk_wallet`.

Re-apply:

1. After applying F1-F7, grep every `bdk_wallet` pin. Choose a fixed
   version (>= 3.2.1) that is API-compatible with the target Bark
   release and passes its full test suite. Do not weaken or skip the
   failing test to force the bump.
2. Regenerate with `cargo update -p bdk_wallet --precise <version>` and
   verify one `bdk_wallet` remains.
3. Run `cargo check --workspace --all-targets`, the full unit suite, and
   the wallet/board integration tests. If the fixed version changes
   Bark behavior or fails any test, stop: keep the previous adopted
   fork and record the precise failure. A future Bark release that
   itself pins a fixed bdk_wallet, or an upstream fix for the CPFP
   eviction behavior, unblocks this feature.

## 3. Generic re-application procedure

1. Clone canonical `https://gitlab.com/ark-bitcoin/bark.git` fresh.
   Fetch the target release tag and its peeled commit
   (`refs/tags/<tag>` and `refs/tags/<tag>^{}`); verify both object IDs.
   Create a new branch from the peeled commit. Never merge or rebase the
   old fork branch.
2. Apply F1 (Cargo.toml patch) and F8 (bdk_wallet fixed-version
   override), then regenerate the lock.
3. Discover every network-identity site in the target release:

   ```sh
   grep -rn "Mutinynet" --include="*.rs" .
   grep -rn "BarkNetwork::" --include="*.rs" .
   grep -rn "ChainHash::TESTNET4\|Network::Testnet4" --include="*.rs" .
   grep -rn "Network::Signet" --include="*.rs" .
   grep -rn "CreateOpts {" --include="*.rs" .
   ```

   Add Testnet5 wherever another non-mainnet network is accepted. New
   crates/binaries in the target release (the v0.9.0 thin `bark-cli` was
   one) must be covered.
4. Add the F2/F3/F4/F5/F6 tests.
5. Format only the changed lines/files in the repository's style (Bark
   uses hard tabs and is not rustfmt-1.93-clean; `cargo fmt --all` will
   rewrite the whole tree, so run it only to inspect, then revert
   formatting-only churn). The real style gates are
   `contrib/prechecks.sh rust_no_spaces_for_indent` and
   `rust_no_whitespace_on_empty_lines`.
6. Run `cargo check --workspace --all-targets`, the unit suite, and the
   integration subsets below. Commit in the F1/F2-F6/lock order.
7. Only after full validation, push the new branch and re-pin
   silent-pool (root `Cargo.toml`, `spc_ark_e2e`, Nix packages,
   UPSTREAM_DEPS.md, decision + changelog) in one change.

## 4. History note: base, "three commits", and reality

The original fork is exactly `c419159` plus three commits, verified by
`git merge-base c419159 testnet5` and
`git rev-list --count c419159..testnet5` (both resolve to `c419159` /
`3`), and the reflog is linear:

```
8c38e07ee Regenerate Cargo.lock against the pushed testnet5-0.32 bitcoin fork
9c4727682 Add testnet5 (BIP95) network identity support
d48725541 Patch bitcoin to a Testnet5-enabled 0.32.102 fork
c419159fa (base)
```

There is no count or base discrepancy. The nuance that earlier prose
compressed is that only two of the three commits change source. The
first commit deliberately leaves `Cargo.lock` untouched because the git
patch URL only resolves once the fork branch is pushed, so that
intermediate commit is not independently buildable from a clean
checkout; the third commit is the lock regeneration and the validated
head. `c419159` itself is an upstream merge commit, which can make a
graph view look like extra fork history; it is the base, not a fork
commit. The v0.9.0 branch repeats the same three-commit shape (patch,
network identity, lock) directly on `c84367fe`, not a merge or rebase of
the old branch.

## 5. Validation evidence

Original fork (`8c38e07ee`, c419159 base), recorded in decision
2026-11-17 and the merge queue: 705 unit tests, 48 regtest
round/arkoor/board integration tests, and 14 mailbox/registration
integration tests (62 integration total), all green.

v0.9.0 fork (`testnet5-0.9`, head
`a0c5aa3fcbbbc40000b8cd31298c8ad6036db47c`, commits `19eb81c4f` patch,
`da918af09` network identity, `a0c5aa3fc` lock): `cargo check --workspace
--all-targets` passed; 882 unit tests passed (0 failed, 2 ignored); 90
regtest integration tests passed (21 round, 12 arkoor, 26 board, 9 compat
mailbox, 6 registration, 16 server mailbox). The integration filters are
supersets of the original 48 + 14 subsets; the v0.9.0 test layout has more
tests in the same categories. Lightning-dependent tests ran inside the
upstream Nix devshell (matching clightning 26.06.10 + hold/cln-grpc
plugins). Those results are for the candidate at upstream's `bdk_wallet
3.2.0` pin. The F8 security override to 3.2.1 was then attempted and
fails one bark-server unit test (see F8), so the candidate is **not
adopted**: silent-pool stays on `testnet5` @ `8c38e07ee` and its
3.2.1-resolved lock. The adapter adaptations that would be needed if a
future fixed-bdk candidate unblocks the re-pin are recorded in
`docs/decisions/2026-12-09-bark-v0_9-testnet5-fork.md`.

## 6. Re-convergence

When a Bark release consumes a released `bitcoin` with
`Network::Testnet5` (rust-bitcoin PR #7160 is now merged to `master`; a
release and a Bark major bump are still required), drop F1 and re-pin
Bark upstream in one change: pins, both lockfiles, UPSTREAM_DEPS.md, and
a decision record together. F2-F6 remain needed until upstream Bark
itself ships Testnet5 network identity; at that point this whole
patch set is dropped and the fork branches are retired.