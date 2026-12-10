# Review: Bark v0.9.0 Testnet5 candidate (2026-12-09)

Verdict: **REQUEST_CHANGES; candidate HELD, old pin retained**

Reviewer: independent agent cross-review of `wp-bark-v09-testnet5` and the
new upstream-v0.9.0 fork candidate.

## Findings

1. **Medium: upstream v0.9.0's exact `bdk_wallet =3.2.0` pin would drop the
   3.2.1 security/signing fixes.** The candidate was not adopted. The
   following fixes are present in bdk_wallet 3.2.1 but absent from 3.2.0:
   wallet-owned input signature verification before accepting unconfirmed
   transactions, wildcard xprv derivation-hardness validation, foreign
   prevout/witness-UTXO checks, mixed taproot/non-taproot signing fixes, and
   keychain `mark_used`/`unmark_used` correction. Upstream Bark pins 3.2.0,
   so accepting v0.9.0 without a working override would regress our wallet.
2. **Low: board funding adapter cold-connect behavior differs.** The
   candidate adapter used `wallet.ark_info()` rather than the old lazy
   `require_server()` path. Production calls `require_ark_info()` first, but
   a direct cold caller would now get "ark info unavailable". The fix for a
   future attempt is `wallet.require_ark_info().await`.

## Disposition and evidence

- A dependency-only `=3.2.1` override in the v0.9.0 candidate resolved one
  bdk_wallet version and passed `cargo check --workspace --all-targets`.
- The full Bark unit suite then failed deterministically:
  `server::wallet::builder_test::evict_spenders_frees_the_replaced_cpfp_input`
  at `server/src/wallet/mod.rs:1115`:
  `assertion failed: !unspent(&wallet).contains(&coins[0])`. It reproduced
  when run alone. This is a CPFP spender-eviction behavior change.
- The override was reverted. No fourth commit was pushed; candidate
  `testnet5-0.9` remains `a0c5aa3fcbbbc40000b8cd31298c8ad6036db47c` for
  future reference only. The adopted `testnet5` branch remains
  `8c38e07ee70b046529a416b170f1ae5c77cc66a0` with bdk_wallet 3.2.1.
- The old pin is not weakened: both current lockfiles retain exactly one
  bdk_wallet 3.2.1. The cold-connect adapter change was not applied because
  all v0.9 adapter changes are held.
- Retained documentation: `docs/patches/bark-testnet5.md` (portable feature
  spec plus the blocked F8 bdk experiment),
  `docs/decisions/2026-12-09-bark-v0_9-testnet5-fork.md` (hold decision),
  and the candidate changelog fragment.

## Other review observations

- The fork candidate itself is topologically clean: release plus three
  commits, no old-branch merge, old `testnet5` untouched, and a portable
  network-identity patch specification.
- Crate identity was verified under the candidate: one ark-lib 0.9.0 from
  the fork, no 0.7.1 duplicate. Candidate API adaptations were mostly
  mechanical, and empty round/forfeit attestations fail closed if the
  server requires attestations.
- No unmodified v0.9.0 captaind interoperability run was performed; the
  e2e evidence uses the fork. This does not justify adoption while the bdk
  regression is unresolved.

## Residual risk

A future Bark release or a bdk_wallet version containing the 3.2.1 fixes
must also pass Bark's CPFP eviction test before the v0.9 candidate can be
reconsidered. No such pin exists in this change.
