# Explicit lab artifact, not a replacement for the default L2/Testnet5 pin.
# Clean v0.10.2-based lab profile: stock release plus the two documented
# feature commits (RPC compat profile and consensus facts).
# Fetch Git blobs: the bundled Bitcoin corpus has export-subst attributes
# which alter two files in archive exports. Local overrides keep the same NAR.
{ pkgs, nodeSource ? null }:
let
  sourceHash = "sha256-EfAfTMctAmS5E4Ir4jqNCjatP48NRwVmU4wdwaVqnJY=";
  frozen = builtins.fetchTree (if nodeSource == null then {
    type = "git";
    url = "https://github.com/EthnTuttle/rbitcoin.git";
    ref = "refs/heads/silent-pool-lab-profile-facts-v0.10.2";
    rev = "5e0acd9c2c503f0323dc5d79861a177976e4688f";
    shallow = true;
    submodules = false;
    narHash = sourceHash;
  } else {
    type = "path";
    path = nodeSource;
    narHash = sourceHash;
  });
  src = pkgs.lib.cleanSourceWith {
    src = frozen.outPath;
    filter = path: type: !(builtins.elem (baseNameOf path)
      [ ".git" "target" "__pycache__" ".cache" "node_modules" ]);
  };
  rust = pkgs.rust-bin.stable."1.95.0".default;
  build = pkgs.rustPlatform.buildRustPackage {
  pname = "rbitcoin-node-ark-lab";
  version = "0.10.2-lab-profile-facts";
  inherit src;
  rustc = rust;
  cargo = rust;
  cargoLock = { lockFile = "${src}/Cargo.lock"; allowBuiltinFetchGit = true; };
  nativeBuildInputs = [ rust pkgs.pkg-config ];
  buildInputs = [ pkgs.openssl ];
  RUSTFLAGS = "--remap-path-prefix=/build/=/source/ -C debuginfo=0 -C strip=symbols";
  cargoBuildFlags = [ "-p" "rbitcoin-node" "--bin" "rbitcoin-node" ];
  doCheck = true;
  checkPhase = ''
    runHook preCheck
    # Upstream integration suites use debug-assertion-only fault hooks.
    # Keep the installed product release build separate from the test profile.
    cargo test --offline -p rbitcoin-rpc --test suite getblockchaininfo_
    cargo test --offline -p rbitcoin-node --test suite cli::
    runHook postCheck
  '';
  postInstall = ''
    mkdir -p $out/share/rbitcoin-lab
    cp Cargo.lock $out/share/rbitcoin-lab/Cargo.lock
    cat > $out/share/rbitcoin-lab/source.json <<'EOF'
    {"upstream_tag":"v0.10.2","upstream_commit":"b4f5fa1e6d2a1824a049a64da9fa002ebb04ee12","fork_branch":"silent-pool-lab-profile-facts-v0.10.2","fork_commit":"5e0acd9c2c503f0323dc5d79861a177976e4688f","source_tree":"8b030cc0cc6763660078b31e67a461bb47f5ed0b","cargo_lock_sha256":"b7eccdcecb8933d106249b3874ce4878ecdcc67a0192a8be92e29f33689531f0","source_nar":"${sourceHash}","source_files":1375,"source_bytes":25915383,"rpc_profile":"explicit bark-v31 at runtime","funded_e2e":false,"ap5_source_contract":"stale-requires-requalification"}
    EOF
    $out/bin/rbitcoin-node --version > $out/share/rbitcoin-lab/version
  '';
  meta.mainProgram = "rbitcoin-node";
  };
in pkgs.runCommand "rbitcoin-node-ark-lab-provenance" {
  passthru.sourceBuild = build;
  meta.mainProgram = "rbitcoin-node";
} ''
  mkdir -p $out
  ln -s ${build}/bin $out/bin
  cp -r ${build}/share $out/share
  chmod u+w $out/share/rbitcoin-lab/version
  # The native node prints --version on stderr. Keep the tested release
  # artifact unchanged and capture both streams in its provenance layer.
  ${build}/bin/rbitcoin-node --version > $out/share/rbitcoin-lab/version 2>&1
  test -s $out/share/rbitcoin-lab/version
''
