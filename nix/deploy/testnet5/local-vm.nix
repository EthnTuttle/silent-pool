# LOCAL-ONLY disposable VM rehearsal target. NEVER deploy this file.
#
# nixosConfigurations.spc-testnet5-local-vm imports the SAME production
# modules as spc-testnet5-host (spc-testnet5-stack + host-example.nix),
# then adds qemu-vm.nix and this file. Keep production settings out of
# here: this overlay is only VM mechanics and a throwaway login.
{ lib, pkgs, ... }:
{
  networking.hostName = lib.mkForce "spc-testnet5-local-vm";

  virtualisation = {
    memorySize = 4096;
    cores = 4;
    diskSize = 20480; # MiB -> 20 GiB
    graphics = false;
    # Created in the directory the VM is launched from; delete to reset.
    diskImage = "./spc-testnet5-local-vm.qcow2";

    # Loopback-only host forwards. Nothing is exposed on a public host
    # interface; the guest still has outbound NAT for optional P2P sync.
    forwardPorts = [
      { from = "host"; host.address = "127.0.0.1"; host.port = 2222; guest.port = 22; }
      { from = "host"; host.address = "127.0.0.1"; host.port = 18081; guest.port = 80; }
    ];
  };

  # Test-only credential, documented in docs/DEPLOY-TESTNET5.md. It is
  # public knowledge: never put real secrets in a VM using this overlay.
  users.users.root.initialPassword = "spc-local-only";
  services.openssh.settings.PasswordAuthentication = lib.mkForce true;
  services.openssh.settings.PermitRootLogin = lib.mkForce "yes";

  # Runbook tooling inside the guest (keygen, API/DB/Redis checks).
  environment.systemPackages = with pkgs; [
    python3
    curl
    jq
    postgresql
    redis
  ];
}