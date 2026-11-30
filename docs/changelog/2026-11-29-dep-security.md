# Bounded dependency security update (2026-11-29)

Non-normative dependency update; no SPEC changelog bullet is required.

## Applied

- RUSTSEC-2026-0592: `url` 2.5.8 -> 2.5.9 in both `Cargo.lock` and the
  standalone `spc_ark_e2e/Cargo.lock`. Cargo also moved `form_urlencoded`
  1.2.2 -> 1.2.3 in each lock because `url` 2.5.9 requires exactly
  `form_urlencoded` 1.2.3.

## Blocked in this bounded packet

- RUSTSEC-2024-0363 remains present on `sqlx` 0.8.0 in both locks. The
  requested targeted update to 0.8.6 does not resolve while `rusqlite` stays
  at 0.31.0: `sqlx-sqlite` 0.8.6 requires `libsqlite3-sys` ^0.30.1, whose
  `sqlite3` native-library link conflicts with `rusqlite` 0.31.0's
  `libsqlite3-sys` 0.28.0. Every fixed sqlx 0.8.x release has that same
  requirement. Removing the inactive `sqlx-sqlite` package entry does not
  help: Cargo reintroduces it during resolution. Fixing the conflict requires
  the expressly deferred rusqlite/bark migration, so no sqlx, rusqlite, bark,
  or manifest change was made. Independently, `sqlx` 0.9.1 is out of scope
  because it requires Rust 1.94 while this project pins Rust 1.93.

## Deferred findings

- RUSTSEC-2026-0459: `libsqlite3-sys` 0.28.0 through
  `bark-wallet`/`rusqlite` 0.31.0 remains deferred. The advisory requires
  `libsqlite3-sys` >=0.39.0, which needs a breaking rusqlite/bark migration.
- RUSTSEC-2023-0071: `rsa` 0.9.10 remains. `cargo tree --all-features
  --target all -i rsa` reports "warning: nothing to print." and exits
  successfully; there is no current inverse dependency path in either
  workspace graph. The lockfile retains an inactive optional reference through
  `sqlx-mysql`, so this is not a strictly unreferenced package entry and it
  was not deleted.
- The standalone `spc_ark_e2e` audit additionally reports six `zip` 3.0.0
  advisories (RUSTSEC-2026-0367, RUSTSEC-2026-0368, RUSTSEC-2026-0369,
  RUSTSEC-2026-0429, RUSTSEC-2026-0545, and RUSTSEC-2026-0548) through the
  dev-only `ark-testing` -> `bark-rest` -> `utoipa-swagger-ui` build
  dependency. They are outside this two-crate packet and were not changed.
- The audit database also reports the unmaintained warnings
  RUSTSEC-2026-0543 (`chrono` 0.4.45) and RUSTSEC-2024-0436 (`paste`
  1.0.15), plus RUSTSEC-2026-0542 (`humantime` 2.4.0) in the standalone
  workspace. They are not vulnerabilities and were not allowlisted or used
  to suppress audit output.
