# Review: local Testnet5 VM rehearsal target (2026-12-09)

Verdict: **APPROVE**

Reviewer: independent agent cross-review of `wp-local-deploy-test`. The
reviewer booted the VM and did not change production code.

## Production isolation

- `flake.nix` adds only `nixosConfigurations.spc-testnet5-local-vm`. The
  production `spc-testnet5-host` module list is unchanged and its evaluated
  stack config is equal to the local VM's.
- Production keeps `initialPassword: null`,
  `PasswordAuthentication: false`, and
  `PermitRootLogin: "prohibit-password"`. The test password and permissive
  SSH settings exist only in the local-only `local-vm.nix`. No private key
  is committed.
- `spc-local-only` appears only in that local overlay and its runbook text.
  The target is not in `packages.x86_64-linux` and is not a deployment
  package.
- Evaluated local VM resources/forwards match the docs: 4 GiB RAM, 4 vCPU,
  20 GiB qcow2, headless, `127.0.0.1:2222 -> guest:22`,
  `127.0.0.1:18081 -> guest:80`.
- The production toplevel store path changes only because the flake source
  hash changes. Comparing normalized toplevels yields zero differences
  across 23 top-level entries and 6224 `/etc` entries; the `spc-pool`
  binary is byte-identical.

## VM rehearsal

- Built `/nix/store/27mikhkzfica0js8w0d33ljj4wqfqxnw-nixos-vm` with launcher
  `bin/run-spc-testnet5-local-vm-vm`.
- Fresh boot: password SSH succeeded after 4 seconds, hostname
  `spc-testnet5-local-vm`, `systemctl is-system-running` = `running`.
- Pre-secret state matched the runbook: node, captaind and pool auto-restart
  while the cookie and `/etc/spc/pool.toml` are missing.
- Host listeners were only `127.0.0.1:2222` and `127.0.0.1:18081`. Port
  18081 returned the expected 502 before pool provisioning. `systemctl
  poweroff` stopped QEMU in 3 seconds; the scratch disk was removed and no
  listeners or QEMU processes remained.

## Residual risks

- The public local-only password becomes dangerous if forwards are ever
  changed to non-loopback or the target is deployed. The runbook forbids
  that; the production target is unaffected.
- Pre-secret nginx 502 is expected but not explicitly documented.
- This target proves local VM/service construction, not funded payout,
  public P2P readiness, ACME, or a production deployment.
