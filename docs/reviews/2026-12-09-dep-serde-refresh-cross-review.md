# Review: serde 1.0.230 refresh cross-review (2026-12-09)

Verdict: **APPROVE**

Reviewer: independent agent cross-review of `wp-dep-serde-refresh` after
implementation. Production code was not changed by the reviewer.

## Scope verified

- crates.io and the sparse index report `serde`, `serde_core` and
  `serde_derive` 1.0.229 as yanked and 1.0.230 as valid. Published 1.0.230
  checksums match both lockfiles.
- Parsed the old and new lockfiles in both workspaces: exactly three package
  identities changed in each (`serde`, `serde_core`, `serde_derive`), with no
  dependency-edge, git-source or other package changes. All git package
  identities remain identical, including Bark
  `8c38e07ee70b046529a416b170f1ae5c77cc66a0` and rust-bitcoin
  `cf4d11ca778fd86698ec7cc00bd081c15b12a2de`.
- `cargo metadata --locked` passes in both workspaces and resolves exactly
  the 1.0.230 serde family.
- The vendor staging derivation records recursive hash
  `sha256-+8Ol5s6U9sqs8237NfxunTZgLIZ3CWj83WebWbl3hqQ=`. Its realized
  directory contains only the three 1.0.230 sources and no 1.0.229
  directories; the `spc-pool` build consumes that derivation.
- Fresh old/new `cargo audit --file` comparisons in both workspaces show
  only the three serde yanked warnings disappearing. Vulnerability ID sets
  are unchanged, including the known sqlx/sqlite/rsa findings and the
  dev-only e2e zip findings. Nothing was allowlisted.
- `git merge-tree --write-tree wp-rbitcoin-v0_10_2 wp-dep-serde-refresh`
  merges cleanly with lockfiles identical to this branch, so its vendor hash
  remains valid on the merged tree.

## Residual risks

- Pre-existing vulnerabilities remain and `cargo audit` still exits 1.
- The implementation's direct full workspace test hit the known shared-Redis
  test; the suite excluding that test passed, the test passed with a private
  loopback Redis in a network namespace, and the final Nix sandbox check
  passed. The reviewer did not rerun the full flake check.
- No lab run or Ark runtime lifecycle was performed for this lock-only
  refresh.
