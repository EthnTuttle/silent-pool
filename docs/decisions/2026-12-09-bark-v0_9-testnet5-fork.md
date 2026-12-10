# 2026-12-09 - Bark v0.9.0 Testnet5 candidate: re-pin HELD on bdk_wallet security regression

**Trigger.** User directive to move the adopted Bark base from stock
`c419159` to upstream release `v0.9.0` and to distill the Testnet5 patch
into a portable specification. A candidate was built and validated for
network identity, but independent review required preserving
bdk_wallet 3.2.1's security/correctness fixes. The fixed-bdk override
fails an upstream test, so the re-pin is held. The old adopted pin is
unchanged.

## Decision

1. **Candidate prepared, not adopted.** `github.com/EthnTuttle/bark`,
   branch `testnet5-0.9` @ `a0c5aa3fcbbbc40000b8cd31298c8ad6036db47c`,
   based directly on the peeled `bark-0.9.0` release commit
   `c84367fecb63dc122125dcb685ab86475698124a` (tag object
   `cf54e270c0653163bceec4519c2e4da1768174c0`). Three commits:
   `19eb81c4f` (bitcoin patch), `da918af09` (network identity),
   `a0c5aa3fc` (lock). It remains a pushed candidate only. The adopted
   fork stays `testnet5` @ `8c38e07ee70b046529a416b170f1ae5c77cc66a0`;
   it was not merged, rebased, force-pushed or deleted.

2. **Security disposition: bdk_wallet 3.2.0 is not acceptable.**
   Upstream v0.9.0 pins `bdk_wallet = "=3.2.0"`, which predates fixes for
   signature verification before accepting unconfirmed wallet inputs,
   wildcard derivation hardness validation, foreign prevout/witness
   checks, mixed taproot signing, and keychain mapping. A dependency-only
   override to `=3.2.1` was applied to the workspace root and both
   `bitcoin-ext/Cargo.toml` pins, and `Cargo.lock` regenerated to one
   `bdk_wallet` 3.2.1 (miniscript 12.3.8). `cargo check --workspace
   --all-targets` passed, but the full unit suite failed:

   ```
   server::wallet::builder_test::evict_spenders_frees_the_replaced_cpfp_input
   server/src/wallet/mod.rs:1115: assertion failed: !unspent(&wallet).contains(&coins[0])
   ```

   The failure is deterministic (reproduced running the test alone) and
   reflects changed CPFP spender-eviction behavior in 3.2.1. Per the
   fail-closed instruction, the override was reverted, no fourth commit
   was pushed, and the candidate keeps upstream's 3.2.0 pin. The
   silent-pool re-pin is therefore HELD: the old adopted fork and its
   lock, which already resolves bdk_wallet 3.2.1, remain in force.
   Future re-application must use a fixed bdk_wallet that passes Bark's
   full suite (or an upstream fix); it must not weaken the test or
   silently accept 3.2.0.

3. **Portable specification retained as the handoff.**
   `docs/patches/bark-testnet5.md` inventories F1-F7 (dependency patch,
   client/REST/CLI/lightning identity, captaind parsing, inherited
   bitcoin behavior) and F8 (the blocked bdk_wallet security override),
   with exact files/functions, upstream APIs, tests, and re-application
   steps. It also records the old-fork history precisely: `c419159` plus
   three commits, only two changing source, the first intentionally not
   independently buildable until the lock commit.

4. **Cold-connect correction identified for the next attempt.** The
   candidate adapter initially replaced lazy `require_server()`
   semantics with `wallet.ark_info().await?` plus an "ark info
   unavailable" error. The correct v0.9.0 adaptation is
   `wallet.require_ark_info().await` (`bark/src/lib.rs:1721`), which
   connects lazily like the old `board_funding_address`. A bounded
   cold-path check was designed for `spc_ark_e2e` (drop and re-open the
   existing wallet store, then call `board_funding_address` before any
   explicit server connection). It is not applied to the adopted tree
   because the v0.9.0 adapter changes are held with the re-pin; it is
   recorded here and in the spec's re-application notes.

5. **Adapter adaptations recorded for a future unblocked re-pin**
   (none applied to the adopted tree):
   - `ark-lib` requirements must move `0.7.1` -> `0.9.0` so the
     crates.io requirement and git patch remain one package.
   - `BoardBuilder::new` returns `Result`: use `.context(...)`/`unwrap()`.
   - Arkoor `*_with_checkpoints` constructors are deprecated; use
     `new_single_output` / `new_claim_all` (always-checkpoint successors).
   - Board funding uses `BoardFundingAddress`; preserve the cached
     keypair/caller-expiry binding via `legacy_board_funding_address`
     with localized `#[allow(deprecated)]`, and use
     `require_ark_info()` for cold callers.
   - `OffboardResult` has no `Display`: format `.txid`.
   - `RoundParticipationStatusRequest.attestation` and
     `ForfeitNoncesRequest.attestations` are required fields: empty
     values preserve pre-v0.9.0 behavior and are accepted while the
     server's attestation-required flags are false (shipped defaults).
   - `Invoice::network` returns `Option<Network>`; no silent-pool call
     site change was needed.

## Validation evidence

Candidate at upstream bdk_wallet 3.2.0 (`testnet5-0.9` @ `a0c5aa3fc`):
`cargo check --workspace --all-targets`; 882 unit tests (0 failed, 2
ignored); 90 regtest integration tests (21 round, 12 arkoor, 26 board, 9
compat mailbox, 6 registration, 16 server mailbox), all green. Lightning
tests ran in the upstream Nix devshell (clightning 26.06.10 + hold/cln-grpc
plugins).

Candidate with bdk_wallet 3.2.1: `cargo check --workspace --all-targets`
passed; the full unit suite failed the single CPFP eviction test above.
The override was reverted. No silent-pool pin, lock, Nix, or adapter
change from the candidate is adopted by this packet.

The previously recorded silent-pool v0.9.0 gate results (fmt, clippy,
workspace tests, spc_ark_e2e, nix builds/flake check) applied to the
candidate adapter tree and are superseded by this hold; they are not
evidence for the adopted old pin, which is unchanged from master.

## Preserved policies

Vanilla Ark interoperability, the §11.3 privacy boundary, fail-closed
parsing, chain/genesis binding, and the stock-`c419159` lab interop
evidence are unchanged. The old adopted fork remains network-identity-
only with no SPc-specific logic. `nix/lab/ark.nix` and the prototype
workspaces stay at stock `c419159`. No deployment or complete-suite
readiness claim.

## Sections

`docs/patches/bark-testnet5.md` added as the portable handoff;
`docs/changelog/2026-12-09-bark-v0_9-testnet5-fork.md` records the hold.
UPSTREAM_DEPS.md keeps the old adopted pin and gains a dated candidate
note. SPEC frontmatter, docs/STATUS.md, nix/lab/ark.nix, all pins,
locks, Nix hashes and adapter sources are unchanged by the final packet
state.

## References

- UPSTREAM_DEPS.md "Adopted forks", "bark testnet5 tracking".
- `docs/patches/bark-testnet5.md` F8.
- Decisions 2026-11-17-bark-testnet5-fork,
  2026-11-15-testnet5-chain-identity, 2026-11-02-bark-adapter,
  2026-10-14-upstream-own-suite.
- Upstream Bark `bark-0.9.0` CHANGELOG and `Cargo.toml` (`bdk_wallet
  = "=3.2.0"`).
- rust-bitcoin PR #7160 (merged to master 2026-11-19; no 0.32.x
  backport/release).