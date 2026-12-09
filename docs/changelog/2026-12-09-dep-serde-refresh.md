# Yanked serde family refresh (2026-12-09)

Non-normative dependency maintenance. No SPEC changelog bullet is required:
there is no protocol, derivation, tier, Ark-delivery or lab behavior change.
`UPSTREAM_DEPS.md`, `docs/STATUS.md`, Testnet5 node files and the deployment
runbook are intentionally untouched.

## Applied

- Replaced the yanked crates.io releases `serde`, `serde_core` and
  `serde_derive` 1.0.229 with 1.0.230 in both the root workspace `Cargo.lock`
  and standalone `spc_ark_e2e/Cargo.lock`.
- Used the targeted command `cargo update -p serde --precise 1.0.230` in each
  workspace, then inspected the complete lock diff. Cargo moved exactly the
  three serde-family package entries in each lock; no manifest, git source,
  feature, dependency edge or unrelated package changed.
- The exact lock changes, identical in both workspaces, are:

  | package | old version | old checksum | new version | new checksum |
  |---|---|---|---|---|
  | `serde` | 1.0.229 | `4148590afebada386688f18773da617792bf2ef03ffc1e4cbd2b1d45b023e0ba` | 1.0.230 | `8437a8b4601ee770ce0c773480d21c760ee62f8fd64acfa662c4ab70a984f7a9` |
  | `serde_core` | 1.0.229 | `67dca2c9c51e58a4791a4b1ed58308b39c64224d349a935ab5039aa360942a48` | 1.0.230 | `10d1b8f4d9b0d838d1d99669695e4f1624eee663c864b8082bf19e9ee97d9d28` |
  | `serde_derive` | 1.0.229 | `e7a5d71263a5a7d47b41f6b3f06ba276f10cc18b0931f1799f710578e2309348` | 1.0.230 | `b0ae7ca74a3d1f19b1f0505dd53c9be96d8f4b54175516764124da7422cfb85e` |

## Yank verification and compatibility

The crates.io API was queried before editing either lock, on 2026-12-09:

- `serde`, `serde_core` and `serde_derive` 1.0.229 all returned
  `"yanked":true`; their version records were last updated respectively at
  `2026-12-08T22:55:19.936106Z`, `2026-12-08T22:55:22.282458Z` and
  `2026-12-08T22:55:23.712188Z`. The API exposed no yank reason.
- All three 1.0.230 records returned `"yanked":false`. They were published on
  2026-12-08 at `22:29:31Z` (`serde`), `22:29:27Z` (`serde_core`) and
  `22:29:05Z` (`serde_derive`), with the checksums now in the locks.
- The 1.0.230 manifests explain the lockstep move: `serde` requires
  `serde_core = "=1.0.230"`, and `serde_core` requires
  `serde_derive = "=1.0.230"`. `serde` also has an optional
  `serde_derive "^1"` edge. `serde_derive` 1.0.230 keeps compatible
  `proc-macro2 "^1.0.74"`, `quote "^1.0.35"` and `syn "^3"` requirements,
  already satisfied without another lock change.
- All three 1.0.230 crates declare Rust 1.71, within the workspace's Rust
  1.93 baseline. The targeted dry run in each workspace explicitly resolved
  all three 1.0.229 -> 1.0.230 before the real update.

## Bounded update check

`cargo update --workspace --dry-run` reported `Locking 0 packages to latest
compatible versions` in both workspaces. Separate targeted dry runs for
`bdk_wallet`, `pin-project-lite`, `serde_json` and `url` also selected no newer
compatible release. Master's current versions were therefore retained:

| package | version in both locks | result |
|---|---|---|
| `bdk_wallet` | 3.2.1 | no new compatible patch |
| `pin-project-lite` | 0.2.19 | no new compatible patch |
| `serde_json` | 1.0.157 | no new compatible patch |
| `url` | 2.5.9 | no new compatible patch |

No broad update or major/minor migration was made.

## Vendor hash

The flake `fetchCargoVendor` fixed-output hash changed from
`sha256-WGcH19yagTmBgAsxBJFFAF20cmPcKJzt8VUS3a1CxSk=` to
`sha256-+8Ol5s6U9sqs8237NfxunTZgLIZ3CWj83WebWbl3hqQ=`. The new value is the
`got:` hash from the actual fixed-output vendor build with the updated lock,
not a value copied from another checkout. The realized vendor directory is
`/nix/store/4zhmxfg7p3l93w51gxw0586jri58jbbp-cargo-deps-vendor`; it contains
`serde`, `serde_core` and `serde_derive` 1.0.230 and no 1.0.229 directories.
The Nix `spc-pool` build then succeeded as
`/nix/store/48ia33xismrwypxqfddhcj7aagzk0j2r-spc-pool-0.1.0`.

## Audit findings left visible

`cargo audit` was run before and after the lock edit in both workspaces with
the same advisory database snapshot (`94bf588e60c2b4779286058de56a44d65725d6ec`,
1630 advisories). Both still exit 1 for pre-existing vulnerabilities. The
only before/after difference is removal of the three yanked warnings for
`serde`, `serde_core` and `serde_derive` 1.0.229:

- Root: three vulnerabilities remain: `libsqlite3-sys` 0.28.0
  (RUSTSEC-2026-0459), `rsa` 0.9.10 (RUSTSEC-2023-0071) and `sqlx` 0.8.0
  (RUSTSEC-2024-0363). Unmaintained warnings remain `chrono` 0.4.45
  (RUSTSEC-2026-0543) and `paste` 1.0.15 (RUSTSEC-2024-0436).
- `spc_ark_e2e`: the same three vulnerabilities plus six dev-only `zip` 3.0.0
  advisories (RUSTSEC-2026-0367, RUSTSEC-2026-0368, RUSTSEC-2026-0369,
  RUSTSEC-2026-0429, RUSTSEC-2026-0545 and RUSTSEC-2026-0548). Unmaintained
  warnings remain `chrono` 0.4.45, `humantime` 2.4.0 (RUSTSEC-2026-0542) and
  `paste` 1.0.15.

No new vulnerability was introduced and nothing was allowlisted. The SQLx fix
remains blocked by the previously documented rusqlite/bark native-link
conflict; the `rsa` lock entry still has no active inverse dependency path.

## Validation

- `cargo metadata --locked --format-version 1` in both workspaces: pass;
  resolution contains exactly `serde`, `serde_core` and `serde_derive` 1.0.230.
- `cargo fmt --all -- --check`: pass.
- `cargo test --workspace --all-targets --features spc-pool/rpc -- --skip
  main_sv2_real_front_outcome_distinguishes_non_block_and_block`: pass, 1283
  passed / 0 failed / 25 ignored. That one integration test requires a
  disposable Redis at `127.0.0.1:6379`; the host port belongs to a concurrent
  packet, so the test was also run separately against its own loopback Redis
  in a private network namespace: pass, 1 passed / 0 failed. The initial
  direct full-suite attempt reached and failed only that test (15-second
  listener timeout) because of the shared Redis state.
- `cargo clippy --workspace --all-targets --features spc-pool/rpc -- -D
  warnings`: pass.
- Nix `spc-pool` build with the refreshed fixed-output vendor hash: pass.
- Final `nix flake check --no-write-lock-file --print-build-logs`: pass (all
  configured x86_64-linux checks, including the sandboxed workspace test
  derivation with its own disposable Redis).
- No lab run and no `spc_ark_e2e` runtime lifecycle were performed.