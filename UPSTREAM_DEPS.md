# Upstream dependency pins

Pin SHAs, never branches. Each row says what the pin guarantees and what is excluded. Last reviewed 2026-12-09.

Pins guarantee reproducibility and a known-good starting point; nothing here gates on upstream merges — deviations are handled in-tree (decision 2026-10-14-upstream-own-suite.md).

| Repo | Ref | Why |
|---|---|---|
| `stratum-mining/sv2-spec` | `47dbedd8cd5ecd6d7a2f323bccfe51873e31bef6` | PR #203 head and only commit (2026-09-10T14:37:13Z); the 0x0003 text every implementation (warioishere/stratum#1, sv2-apps#3) targets. Replaces the 'as of 2026-09-15' date pin (that date was a comment edit). Files: 09-Extensions.md, extensions/0x0003-coinbase-transaction-payouts.md (219 lines). |
| `stratum-mining/sv2-spec` | `d8bf5b8` | Existing base pin for 05-Mining-Protocol.md, 0x0001 extensions negotiation and 07-Template-Distribution-Protocol.md (L82: TP MUST reserve 1168 + 4*coinbase_output_max_additional_size WU — the formula bitcoin_core_sv2 must be checked against). |
| `warioishere/stratum` | `9be402341d63b674160c07e37ef9f9206f39ebcc` | PR #1 head (OPEN, 4 commits ahead / 0 behind stratum-mining/stratum main): extensions_sv2 0.3.1 with SetPayoutDistribution, DistributionId TLV (parsers_sv2), compute_payout_amounts(template_revenue, pool_weight, weights, dust_limits, fixed_amounts), and the breaking handlers_sv2 trait method handle_set_payout_distribution. MIT OR Apache-2.0. No upstream PR, no CI; parsers_sv2/handlers_sv2 stay 0.7.0 despite breaking additions. Required by sv2-apps@90b3e3d (its stratum-apps/Cargo.toml pins this by branch; Cargo.lock locks this SHA). |
| `warioishere/sv2-apps` | `90b3e3d8aef86610fae1085d7a4e54e986a5655a` | PR #3 head (OPEN; merge-base with stratum-mining/sv2-apps = 9be9d0ff8f84fa1a88031f1be35a79b405dd1dc8, 10 ahead): the only 0x0003 JDC (jd-client), opt-in via coinbase_transaction_payouts = true per [[upstreams]]. Stacks PR #1 (36dd85c, 8e3f907) and PR #2 as cherry-pick 4e526de. Fork base for spc-jdc; carries both bug fixes. |
| `warioishere/sv2-apps` | `ec35ac81c08cccf7dd766255bd07d62dee0fabbd` | PR #2 head (OPEN): bitcoin-core-sv2 block_reserved_weight(size) = max(1168 + 4*size, 2000) in unix_capnp/mod.rs, applied to both v30x and v31x bootstrap_template_ipc_client_from_coinbase_output_constraints. Minimum fix spc-pool needs if it does not take the whole #3 chain. Not in #3's history (there as 4e526de). |
| `warioishere/sv2-apps` | `8e3f907944c109e8a4ab84d3a36a7267da917be3` | PR #1 head (OPEN): coinbase-only JDC fix — coinbase_outputs_for_template(&template) routes all 7 custom-job build sites (0-sat pool output → InvalidCoinbaseOutputsSum swallowed) and keeps the job token until an upstream channel exists. Included in 90b3e3d; listed so cherry-picking is possible without the 0x0003 code. |
| `stratum-mining/sv2-apps` | `56a916ac30913958edff19bb898d59a2f61ea920 (main, 2026-10-12) and v0.8.0 = 7f49074357e54da4f5b13acfcc29dc3cbb9e541f` | EXCLUSION pins: both still reserve coinbase_weight.max(MIN_BLOCK_RESERVED_WEIGHT) (v31x mod.rs:547-549, v30x:530-532) and lack the chain-tip fix; Blitzpool pins v0.8.0 (Cargo.toml:174) and is immune only via its ceil(budget/4)+256 over-declaration. |
| `warioishere/blitzpool-server-rust` | `b48998f40c1a9ef573ef25a5cf2d6383664fc9e8` | origin/main, release 2.4.1 (2026-10-11): the deployed 0x0003 JDS the comment's mainnet claim refers to. Reading reference for the spc-jds module in `front` (jdp/payout_distribution.rs validator, bridge.rs DistributionSlot grace, jdp_server.rs publisher, booking-time settle). AGPL-3.0-or-later; read, not ported. Note: rejects non-zero additional_outputs and has no F term (pre-2026-09-09 reading); always sends additional_outputs = vec![]. Frontmatter provenance pin 7815884 for the ported bp-pplns math is unchanged. |
| `demand-open-source/share-accounting-ext` | `c661e93` | Existing pin (extension.md, crate v0.0.13); unchanged. |
| `bitcoin/bips` | `60f5b33` | Existing pin (bip-0352.mediawiki v1.1.1, bip-0323); unchanged. |
| `stratum-mining/stratum` (`stratum-core`) | `0.6.0` (crates.io) | **Implementation baseline (2026-11-02).** Codec/messages/Noise/SV1 baseline for `spc-pool`, `spc-agent`, `spc-share-ext`; behaviour is checked against the SHA pins above. Project `0x0003`/`0x5350` codecs live in `spc-ext`, so no fork of `extensions_sv2` is required. See `docs/decisions/2026-11-02-native-sv1-nix-and-protocol-baseline.md`. |
| `stratum-mining/stratum` (`stratum-apps`) | `0.8.0` (crates.io), `network` + `core` features | SV2 Noise accept/connect helpers used by `spc-pool`/`spc-agent`. It pins `secp256k1` 0.28 for its authority key type; the workspace aliases that as `secp256k1_legacy` and keeps 0.29 for `bitcoin` values. Only wire bytes cross the boundary. See `docs/decisions/2026-11-02-slice-stream-and-regtest-baseline.md`. |
| `EthnTuttle/rbitcoin` | `net/testnet4` @ `7736c8e779d9271b6a0c538881f9758527bc3165` (harnesses validated against the local upstream-master build `e8cf9c9d6`, which includes PR #1385) | **rbitcoin regtest node (2026-11-04), reference point, NOT a build gate.** The Rust full node `testing/regtest-rbitcoin-e2e.sh` and `testing/regtest-rbitcoin-reorg-e2e.sh` run against: regtest PoW overlay (`--regtest-pow-bits`), cookie-authed Core-compatible JSON-RPC (`getblocktemplate`, `submitblock`, `invalidateblock`, `generatetoaddress`, `getblock`/`getblockhash`/`getblockstats`/`getblockcount`) and the SV2 Template Provider. No Cargo dependency: the harness consumes the binary's RPC, so the pin records only which upstream line the harness was validated against; drift is absorbed in-tree per decision `2026-10-14-upstream-own-suite.md`. |
| `EthnTuttle/rbitcoin` | `silent-pool-lab-profile-facts-v0.10.2` @ `5e0acd9c2c503f0323dc5d79861a177976e4688f` | **Published simulation-lab build input (2026-12-09), replacing the c150577 snapshot.** Built from the actual upstream v0.10.2 release tag object `e597aad81d0a8047789a1fa60a6ef9f33d51f781`, peeled commit `b4f5fa1e6d2a1824a049a64da9fa002ebb04ee12`; 3 clean feature commits (RPC compat profile, consensus facts, docs) on that base. Git tree `8b030cc0cc6763660078b31e67a461bb47f5ed0b`, NAR `sha256-EfAfTMctAmS5E4Ir4jqNCjatP48NRwVmU4wdwaVqnJY=`, 1375 files / 25,915,383 bytes (sum of file sizes), Cargo.lock SHA256 `b7eccdcecb8933d106249b3874ce4878ecdcc67a0192a8be92e29f33689531f0` (byte-identical to upstream v0.10.2). Fetch as Git from `https://github.com/EthnTuttle/rbitcoin.git` with this immutable revision, `ref = "refs/heads/silent-pool-lab-profile-facts-v0.10.2"`, `shallow = true`, `submodules = false`; the Bitcoin corpus remains a gitlink and is not a product input. v0.10.2 stock supplies `--regtest-pow-bits`, `--regtest-block-time`, `--regtest-retarget-interval`, and `--rpc-client-version`; the custom delta is limited to `getblockchaininfo.consensus` facts and the named `bark-v31` profile (`rbitcoin_compat` + package-dialect coupling). The old c150577 / manifest `f1592c93...` / NAR `sha256-t6LQ...` remain historical evidence only, not package inputs. AP5's committed source contract predates this pin and is stale; requalification is required. See `docs/patches/rbitcoin-lab-node.md`. |
| `ark-bitcoin/bark` | `c419159fa54085572f8ca72d2ba1716556a9d3eb` (base); **built from the adopted fork `EthnTuttle/bark` @ `8c38e07ee70b046529a416b170f1ae5c77cc66a0` since 2026-11-17** | **Ark rail (2026-11-02; fork adoption 2026-11-17).** `c419159` is the stock base the prototypes pin and the fork's parent; the workspace and `spc_ark_e2e` lockfiles resolve the fork SHA (see "Adopted forks (2026-11-17)" below - network-identity-only testnet5 support, zero behavior change on existing networks). Covers `ark-lib` (address/mailbox/policy formats and the blinding formula of SPEC §11.8), `bark-server-rpc` (public gRPC surface) and `bark-wallet` (send/board/refresh semantics). The pool (`spc-pool`, feature `ark`) uses stock `bark-wallet` + `ark-lib`; the agent (`spc-agent`) uses `ark-lib` + `bark-server-rpc` via an in-tree thin wallet (SPEC §10 O13 resolved). Excluded from the pin's guarantee: server configuration defaults (`vtxo_lifetime`, fee schedule, `max_arkoor_amount`), discovered per server via `ArkInfo` at startup, never assumed. `bark-server` (`captaind`) is a dev-dependency for regtest runs only. The workspace keeps the `[patch.crates-io] ark-lib` -> git-rev mapping so `spc-crypto`'s `ark-lib = "0.7.1"` and the pinned git crate stay one package (crate identity is load-bearing: `Address`, `Vtxo` and `Keypair` types cross between `spc-crypto`, the adapter and the RPC bindings). The prototype workspaces (`spc_ark/`, `spc_ark_mailbox/`, `spc_ark_client/`) and the lab's stock-interop Nix build (`nix/lab/ark.nix`) stay at stock `c419159`. See `docs/decisions/2026-11-02-bark-adapter.md` and `docs/decisions/2026-11-17-bark-testnet5-fork.md`. |
| `smolcars/rbitcoin-space` | `77892d714387a2c8b1248f2c47b070489c4f2f12` (master, 2026-11-17) | **Testnet5 explorer, opt-in dev tooling (2026-11-18), NOT a build gate.** The rbitcoin.space explorer (MIT): one Rust server (`rbitcoin-space`, workspace 0.3.0, Rust 1.99.1, registry-only Cargo.lock) plus a Solid/Vite frontend built from the pinned `web/bun.lock`. Pinned in `nix/dev/testnet5/explorer-source.json` (fetchFromGitHub `sha256-E+fGPYsv5Vif6in9DBxdmDaHDPqtRcyeCJ38YevIQ0g=`; frozen bun node_modules FOD `sha256-cNYiP2OxaW6TcThds1gxRhv4RBktAiriAdBNYFh4GTY=`) and built by the opt-in `rbitcoin-space-testnet5` package (`nix/dev/testnet5-explorer.nix`). The pin guarantees: native Testnet5 support (`TESTNET5_*` env, served under `/testnet5`, `data-network` set by `web/public/boot.js` from the path) against an rbitcoin containing `94dce31b` (the dev-node pin `b4f5fa1` qualifies, verified ancestor), and an Esplora-compatible `/api` for the networks it fronts. Excluded: Lightning on testnet5 (LDK has no Testnet5), the public rbitcoin.space deployment's own configuration, and any service/launcher posture - the package ships a loopback `run-testnet5-explorer` only. Provenance: discovered from the live site's same-origin bundle (`github.com/smolcars/rbitcoin-space` in `/assets/app-o0NPwaJl.js`, 2026-11-18); evidence in `docs/analysis/2026-11-18-rbitcoin-space-testnet5.md`. Drift absorbed in-tree per decision `2026-10-14-upstream-own-suite.md`. |

## Simulation lab node v0.10.2 re-pin (2026-12-09)

The lab node is now a clean 3-commit feature branch on the actual upstream
v0.10.2 tag, not an opaque snapshot. The old `c150577` tree, its manifest and
NAR, the AP1b patch, and the bundled corpus hashes are evidence only; they are
not inputs to this build. The branch intentionally carries no `third_party`
corpus content, build artifacts, or lockfile edits.

Stock v0.10.2 already provides the regtest PoW overlay, native retargeting
(`--regtest-block-time`, `--regtest-retarget-interval`) and the RPC
client-version knob. The lab's former `--retarget-regtest` overlay is retired:
for the 10 s / 24-block lab schedule, use `--regtest-block-time 10
--regtest-retarget-interval 24`; the native ceiling is `0x1f444444` and is
also the effective first-period start/overlay reported in
`getblockchaininfo.consensus`. The old `0x1e7fffff` overlay is harder, not
easier, than that ceiling: a native-retarget node still accepts it as a valid
first-period overlay, but `regtest_pow_bits_overlay` then differs from the
native ceiling and does not reproduce it. Do not pass it expecting the old
custom schedule.

The exact `getnetworkinfo` user agent is now `/rbitcoin:0.10.2/`.
`crates/spc-lab-txd/src/net_readiness.rs` is updated accordingly. The old
`REVIEWED_SOURCE` / `REVIEWED_BINARY` / `REVIEWED_CONSENSUS` tuple in
`crates/spc-lab-txd/src/send_outcome.rs` is deliberately NOT rebound: the new
binary/source/profile have not completed AP5 review, so exact-version
definitive rejection remains disabled for this node. The AP5 committed
source contract and `testing/lab-ark-funded/readiness_proof.py` still carry
old source/subversion expectations and must be regenerated and requalified
before AP5 uses this pin; they were not silently updated.

Validation evidence: node provenance build
`/nix/store/8ilzmayfp253mbvg4rrn2ckxx44c2b7y-rbitcoin-node-ark-lab-provenance`
(binary SHA256
`6d93ff7eacbee77c8f1442f59332df66e3009af5de863f669d0e2b857aa40d82`),
successful `nix build .#spc-lab .#spc-lab-txd` on the final source,
and the `~/.spc-lab/lab-v102-2135` smoke: 311.9 s, 8 blocks, 64 accounted
shares with zero inconsistencies, and 3 confirmed bookings in pool A. No
slot-cap, settlement or startup errors. Residual unfunded-Ark VTXO-pool
retries and the known Ark-metrics Redis ACL warning are not node-profile
failures. `nix flake check --max-jobs 1` passes all seven checks; the
first parallel attempt hit the known timing-sensitive `spc-cpu-miner`
lifecycle test, which passed in isolation and in the serial rerun.
Verification recipe and feature-by-feature reapply instructions:
`docs/patches/rbitcoin-lab-node.md`.

## Independent future Testnet5 development node (2026-11-16; v0.10.2 re-pin 2026-12-09)


`rbitcoin-org/rbitcoin @ b4f5fa1e6d2a1824a049a64da9fa002ebb04ee12`
(release v0.10.2, verified annotated tag object
`e597aad81d0a8047789a1fa60a6ef9f33d51f781`) is the separate
`testnet5-node-src` non-flake Git input in `flake.lock`.
NAR: `sha256-blgRST8Q/HkdwHSfv/sRcJY2Xnc5qOuSgEjhdetnlTA=`;
upstream Cargo.lock SHA256:
`b7eccdcecb8933d106249b3874ce4878ecdcc67a0192a8be92e29f33689531f0`.
The opt-in `rbitcoin-node-testnet5-dev` package in `nix/dev/testnet5-node.nix`
uses Rust 1.95.0 and source version 0.10.2. Fetch via Git, shallow and without
submodules, never an export-subst archive. The 1372 source blobs total
25878256 bytes before filtering; the excluded Bitcoin corpus gitlink is
`e211dd0186e9646167d063a16f0da88e5f72e05f` and is not required by the product.

This source implements BIP95's public Testnet5 genesis
`00000000000008c1637e7d3252dc1c333d4546fd6fff6a474b200d674a91d497`,
wire magic `46495645`, P2P 18353/RPC 18352, BIP54 from block 1, and ordinary
retargeting without the 20-minute difficulty exception. No DNS/fixed seeds
are shipped at this pin. `nix/dev/testnet5/network.json` binds these facts;
the private node-only config is a fixture, not an installed service.

The 2026-12-09 re-pin is the 23-commit v0.10.2 bugfix/security release
(untrusted JSON `Value` stack-overflow fix, P2P handshake rate window,
`addrv2` relay gates, large `inv`/`getdata` off network threads,
empty-`headers` IBD fix, Esplora history bounds, chain-pinned
block/`gettxout` reads, post-reorg mempool finality/BIP68/coinbase-maturity
rechecks, and effective-feerate reporting). It keeps Rust 1.95 and
Testnet5/BIP54. It has build and live-node validation evidence, but formal
qualification remains subject to independent review and does not claim the
full upstream consensus suite. The package is Nix-store-linked glibc, not the
upstream portable static release. Stock Bark c419159 lacks Testnet5
support (addressed for this project by "Adopted forks (2026-11-17)" below).
This input does not replace the lab pin
(`5e0acd9c2c503f0323dc5d79861a177976e4688f`) and does not authorize a
deployment. Adopt this entry, the package files, root flake wiring and its
new lock node atomically. Future repins update the source record and lock
together. Validation recipe: `nix/dev/testnet5/README.md`.

2026-11-18: the pin's `rbitcoin-node` embeds the Esplora and Electrum servers
(`--esplora-listen`/`--electrum-listen`/`--sh-index`; off by default, no extra
binary). Validated on a fresh genesis-only testnet5 datadir against the bark
fork's whole chain-source surface; see the `smolcars/rbitcoin-space` pin row
and `docs/analysis/2026-11-18-rbitcoin-space-testnet5.md`.

## Adopted forks (2026-11-17)

User-directed adoption so silent-pool runs end to end on public BIP95
Testnet5; see `docs/decisions/2026-11-17-bark-testnet5-fork.md`. Both forks
are project-owned, network-identity-only, and validated before adoption.

**`github.com/EthnTuttle/rust-bitcoin`, branch `testnet5-0.32` @
`cf4d11ca778fd86698ec7cc00bd081c15b12a2de`.** Base: released `bitcoin`
0.32.102 (the version the workspace lock already resolved). Adds
`Network::Testnet5` ported from open upstream PR #7160 (genesis
`00000000000008c1637e7d3252dc1c333d4546fd6fff6a474b200d674a91d497`, wire
magic `0x46495645` "FIVE", HRP `tb`, core-arg/FromStr/serde name exactly
`testnet5`). The full rust-bitcoin workspace test suite passes on the fork.
`Network` on the 0.32 line is an exhaustive enum, so consumers that match it
exhaustively need `Testnet5` arms (in-tree: `crates/spc-lab-txd`
`network_string`). Wired as workspace and `spc_ark_e2e`
`[patch.crates-io] bitcoin = { git, rev }` - rev-pinned, immutable.

**`github.com/EthnTuttle/bark`, branch `testnet5` @
`8c38e07ee70b046529a416b170f1ae5c77cc66a0`.** Base: stock
`c419159fa54085572f8ca72d2ba1716556a9d3eb` (the existing Ark-rail pin).
Three commits on top: `[patch.crates-io] bitcoin` -> the rust-bitcoin fork;
network-identity-only testnet5 support in bark/captaind/barkd/bark-json/
lightning; regenerated lock. 705 unit + 48 regtest round/arkoor/board + 14
mailbox/registration integration tests green on the fork; zero SPc-specific
logic and zero behavior change on existing networks. bark CLI gains
`--testnet5` with no default endpoints (like regtest); captaind parses and
validates `network = "testnet5"`. All bark git dependencies (root
`ark-lib` patch; `bark-wallet`/`server_rpc` in `bins/spc-pool` and
`bins/spc-agent`; `ark-testing`/`bark-wallet`/`ark-lib` in `spc_ark_e2e`)
moved to this SHA together, preserving `ark-lib` crate identity. The
prototype workspaces and `nix/lab/ark.nix` (`arkPackages`: the lab's
stock-server interop evidence) stay at stock `c419159`; the forked build is
the separate opt-in `captaind-testnet5`/`bark-testnet5` packages
(`nix/lab/ark-testnet5.nix`).

**v0.9.0 candidate (2026-12-09, NOT adopted).** A fresh
network-identity-only candidate exists at `EthnTuttle/bark` branch
`testnet5-0.9` @ `a0c5aa3fcbbbc40000b8cd31298c8ad6036db47c` on peeled
`bark-0.9.0` (`c84367fecb63dc122125dcb685ab86475698124a`, tag object
`cf54e270c0653163bceec4519c2e4da1768174c0`). It is not the pin: upstream
v0.9.0's exact `bdk_wallet = "=3.2.0"` predates the 3.2.1
security/correctness fixes, and the required `=3.2.1` override fails
`server::wallet::builder_test::evict_spenders_frees_the_replaced_cpfp_input`
(`server/src/wallet/mod.rs:1115`, deterministic). The override was
reverted, no fourth commit was pushed, and silent-pool stays on the
adopted `testnet5` @ `8c38e07ee` pin, whose lock resolves bdk_wallet
3.2.1. See `docs/patches/bark-testnet5.md` F8 and
`docs/decisions/2026-12-09-bark-v0_9-testnet5-fork.md`.

**Re-convergence plan.** These forks are a bridge, not a divergence: when
rust-bitcoin merges #7160 (or a successor) and releases a `bitcoin` with
`Network::Testnet5`, and bark follows with a release consuming it, drop the
`bitcoin` patch and re-pin bark upstream in one change (pins, both
lockfiles, this file, and a decision record together, per the Rules
section). Until then, absorb upstream drift in-tree per decision
2026-10-14-upstream-own-suite.md; never rebase the fork branches silently -
any fork head change is a re-pin.

## bark testnet5 tracking (2026-11-17)

Status check for the blocker "Stock bark c419159 still cannot represent
Testnet5" (decision 2026-11-15-testnet5-chain-identity.md item 8).
**RESOLVED for this project on 2026-11-17 by the adopted forks above**
(decision 2026-11-17-bark-testnet5-fork.md); the paragraphs below record
the upstream state that forced the fork and remain the watch list for
re-convergence. Upstream itself is unchanged: no bark testnet5 refs, and
rust-bitcoin #7160 is still open.

**Canonical home and mirrors (verified 2026-11-17).**
Canonical: `https://gitlab.com/ark-bitcoin/bark` - second.tech links it as
"View bark on GitLab" / "bark repo" and its footer links the
`gitlab.com/ark-bitcoin` group. GitHub mirror: `https://github.com/ark-bitcoin/bark`
exists and its `master` is the same SHA as GitLab `master`
(`34c532e6a358a7434b4c20e0060b25e3a36d7dc8` on both, 2026-11-17), but it is
partial: 43 refs (11 branches, stale `refs/pull/1..36`) versus 2762 refs on
GitLab. Treat GitLab as the only source of truth for branches/MRs.
`github.com/second-tech/bark` does not exist (repository not found).

**bark testnet5/BIP95 support: NONE upstream (2026-11-17).** Evidence:

- `git ls-remote https://gitlab.com/ark-bitcoin/bark.git` (2762 refs) and
  `git ls-remote https://github.com/ark-bitcoin/bark.git` (43 refs): zero
  refs matching `testnet|bip95|bip-95` (case-insensitive).
- GitLab API MR search (`/projects/ark-bitcoin%2Fbark/merge_requests?search=`)
  for `testnet5` and `bip95`: empty. Same for issues (`/issues?search=`).
  MR search `testnet&state=all` returns only !2802 (board lifetime,
  unrelated).
- Shallow clone of `master` @ `34c532e6a358a7434b4c20e0060b25e3a36d7dc8`:
  `grep -riE 'testnet5|bip95'` over the whole tree matches nothing
  (changelogs included).
- bark `master` still depends on the rust-bitcoin 0.32 line:
  `Cargo.toml` `bitcoin = "0.32.7"`, `Cargo.lock` resolves 0.32.9. Neither
  has a Testnet5 variant.

**rust-bitcoin situation (the actual gate).** No released `bitcoin` crate
supports Testnet5: latest stable 0.32.102 (2026-09-27; what the silent-pool
workspace Cargo.lock resolves) has `Network = {Bitcoin, Testnet, Testnet4,
Signet, Regtest}`, and 0.33.0-beta predates BIP95 work (2026-07-22). One
open PR exists: `rust-bitcoin/rust-bitcoin#7160` "Support Testnet5 (BIP95)
network" (opened 2026-11-04 by polespinasa, open as of 2026-11-17; head
`polespinasa/rust-bitcoin` branch `2026-11-04-addtestnet5` @
`0b6d7bc4cf174dbbf26174040dbd53c6b141e42a`, 2 commits, +187/-11 over 9
files, base master @ `271f662a6890db459e5ab9088f2b09a3598a43ec`;
force-pushed 2026-11-16 to add the live genesis data). Constants-only
change checked against Core PR #35861; collaborator feedback is mildly
positive but unreviewed in detail. It targets `master` (the post-0.33
line), and `Network` is an exhaustive enum, so Testnet5 cannot arrive as a
0.32.x patch release; no 0.32-branch backport PR exists (GitHub issue
search in the repo for `testnet5`/`bip95` returns only #7160). bark can
therefore only gain Testnet5 after (a) #7160 or a successor merges, (b) a
rust-bitcoin release ships it, and (c) bark bumps its `bitcoin` major -
none of which has started upstream.

**Adoption path when an upstream bark branch/MR appears.** Record its ref +
head SHA here, then re-pin per the Rules/Verification sections and the
re-convergence plan in "Adopted forks (2026-11-17)": the new bark SHA,
`UPSTREAM_DEPS.md`, and every affected lockfile (workspace `Cargo.lock`,
`spc_ark_e2e/Cargo.lock`, `spc_ark_client/Cargo.lock` if touched) move in
one change citing a decision document. Crate identity of `ark-lib` across
`spc-crypto`, the adapter and RPC bindings (row `c419159`) must be
preserved by the same change. The 2026-11-15 item 8 agent-side refusal was
lifted by decision 2026-11-17-bark-testnet5-fork.md together with the
chain-exact WalletKeys adapter.

**Re-check procedure (run and date-stamp a new paragraph here):**

```
git ls-remote https://gitlab.com/ark-bitcoin/bark.git | grep -iE 'testnet5|bip95' # expect empty
git ls-remote https://github.com/ark-bitcoin/bark.git | grep -iE 'testnet5|bip95' # expect empty
curl -s 'https://gitlab.com/api/v4/projects/ark-bitcoin%2Fbark/merge_requests?search=testnet5&state=all'  # expect []
curl -s 'https://gitlab.com/api/v4/projects/ark-bitcoin%2Fbark/issues?search=testnet5&state=all'          # expect []
curl -s https://api.github.com/repos/rust-bitcoin/rust-bitcoin/pulls/7160 | jq '{state, merged_at, head: .head.sha}'
curl -s https://crates.io/api/v1/crates/bitcoin | jq '.crate.max_stable_version'  # 0.32.102 as of 2026-11-17
```

Watch points: rust-bitcoin PR #7160 (merge/close/successor), a Testnet5
variant in a released `bitcoin` crate, bark's `bitcoin` dependency major
bump, and the bark MR tracker (`gitlab.com/ark-bitcoin/bark/-/merge_requests`)
for `testnet5`/`bip95`.

## Project-owned canonical lab probe (2026-11-12)

The Python canonical probe is maintained in `testing/ark-rpc`, not in an
external fork or a developer-local source tree. `nix/lab/ark-probe.nix` filters
the repository-owned 14 canonical files and public test fixtures. Its contract
hash stays `754e1e6131955f9e5bbce7ef81b6f9aabaa2f1379ec6409f1c3a7a9e88be91f9`;
build output supplies fresh whole-source and native Python/script bindings.
The old thin-entry hash alone does not identify a deployment. No upstream SHA
or lockfile changes are required. See
`docs/decisions/2026-11-12-portable-canonical-probe.md`.

## Rules

- `bitcoin_core_sv2` MUST include the `block_reserved_weight(size) = max(1168 + 4·size, 2000)` fix (`warioishere/sv2-apps` `ec35ac8`, carried as `4e526de` in PR #3) in both `spc-pool` (`[template] source = "ipc"`) and `spc-agent`. Upstream `stratum-mining/sv2-apps` `main` and `v0.8.0` are excluded until it lands.
- `sv2-spec` PR #203 is tracked by `headRefOid`, not `updatedAt` (comments bump `updatedAt`).
- `warioishere/blitzpool-server-rust @ b48998f` is a reading reference for the `0x0003` JDS; `7815884` remains the provenance of the ported `bp-pplns` math (see `docs/SPEC.md` §7.6).
- If `spc-jdc` is forked from `warioishere/sv2-apps@90b3e3d`, re-pin its `stratum-core` dependency by SHA (`warioishere/stratum@9be4023`); PR #3's `Cargo.toml` pins it by branch.

## Verification

**SHA pin verification.** Each row's expected SHA is normative. Verification method per entry type:

- **Source-code checkout**: `git -C <checkout> rev-parse HEAD` must equal pinned SHA. If vendored, vendor directory's `.git` has the same meaning.
- **Cargo git dependency in Cargo.lock**: `cargo tree -p <pkg> --prefix none` or grepping Cargo.lock's `[[package]]` `source` field — the `rev` there must match pinned SHA.
- **Submodule**: `git submodule status` at the pinned SHA.
- **Spec text SHA**: git-object ID of the file (`git rev-parse HEAD:<path>`).

Pins are **re-pinned only** via a change that updates `UPSTREAM_DEPS.md`, the lockfile/repo checkout together, and cites the relevant decision document (e.g., `docs/decisions/2026-10-14-upstream-own-suite.md`).
