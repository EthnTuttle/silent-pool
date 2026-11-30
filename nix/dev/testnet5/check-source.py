#!/usr/bin/env python3
"""Offline source/fixture binding check; source must already have been fetched."""
import argparse
import hashlib
import json
from pathlib import Path
import re

FILES = {
    "Cargo.lock": "421332a178bfe316cf4de3440438c8985fcf63c35f754685c13ec30e02494360",
    "Cargo.toml": "1f87ae7748302f57fdb9a49cf8b737c251cf252cc318cd96b288c0033ef70cb7",
    "rust-toolchain.toml": "12dc5d64dbd96c1b07be2943241d52d9f6127a79ba47a820455ba7b873fc896a",
    "nix/rbitcoin.nix": "2bb6f615e3a1401f84fd55da6bf0eb95f66eb5fec2f888571b2550f993450bb0",
    "crates/rbitcoin-primitives/src/lib.rs": "842588b40157d3796e01f336c5f5679aca31e0914b5758bfde8b7bac1000547a",
    "crates/rbitcoin-consensus/src/params.rs": "acf2a1d4fcf051369eff9cd9a1c59d0bcc676f702b9ce305ccb6010579764e6d",
    "crates/rbitcoin-net/src/seeds.rs": "9e1673e644329db82cf94828a3066157b1f10dbaf7e4daaac031494bb66a7767",
    "crates/rbitcoin-node/src/config.rs": "84b52fc8f0db1319b0800fa43a959bc7457b55b48c5fbfd65c0871c4b6cb9ea0",
    "crates/rbitcoin-rpc/src/methods/mine.rs": "b7fba5578921a4f09b7cc248d74c51481c28953a7fd71b0fa68a4d0a629680ea",
}


def check(source, root):
    for name, digest in FILES.items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != digest:
            raise ValueError("wrong pinned source bytes: " + name)
    pin = json.loads((root / "source.json").read_text())
    network = json.loads((root / "network.json").read_text())
    # These files have already passed byte-exact hashes above; these are
    # assertions over the reviewed format, not a general-purpose TOML parser.
    lock = (source / "Cargo.lock").read_text()
    if re.search(r'^source = "git\+', lock, re.MULTILINE):
        raise ValueError("unexpected Cargo Git dependency")
    toolchain = (source / "rust-toolchain.toml").read_text()
    if f'channel = "{pin["rust_toolchain"]}"' not in toolchain:
        raise ValueError("toolchain drift")
    params = (source / "crates/rbitcoin-consensus/src/params.rs").read_text()
    block_hex = params.split('const TESTNET5_GENESIS_HEX: &str = "', 1)[1].split('";', 1)[0]
    block_hex = re.sub(r"[^0-9a-f]", "", block_hex)
    header = bytes.fromhex(block_hex[:160])
    digest = hashlib.sha256(hashlib.sha256(header).digest()).digest()[::-1].hex()
    if digest != network["genesis_hash"] or header.hex() != network["genesis_header_hex"]:
        raise ValueError("network fixture differs from source genesis")
    primitive = (source / "crates/rbitcoin-primitives/src/lib.rs").read_text()
    for key in ("default_p2p_port", "default_rpc_port"):
        if f'Network::Testnet5 => {network[key]},' not in primitive:
            raise ValueError("network fixture differs from source port")
    service = (source / "crates/rbitcoin-net/src/service.rs").read_text()
    if 'Magic::from_bytes(*b"FIVE")' not in service or bytes.fromhex(network["magic_wire_hex"]) != b"FIVE":
        raise ValueError("network magic drift")
    seeds = (source / "crates/rbitcoin-net/src/seeds.rs").read_text()
    if 'Network::Testnet5 | Network::Regtest => &[]' not in seeds or 'Network::Testnet5 | Network::Regtest => ""' not in seeds:
        raise ValueError("source no-seed fact changed")
    config = (source / "crates/rbitcoin-node/src/config.rs").read_text()
    expected = {
        "network": "testnet5", "datadir": "@DATADIR@", "listen": "0", "max_inbound": "0",
        "no_discover": "1", "no_seeds": "1", "connect": "lapis.erisian.com.au:18353",
        "max_outbound": "8", "milestone": "0", "rpc_listen": "127.0.0.1:18352",
        "rpc_socket": "@DATADIR@/rpc.sock", "rpc_cookie_file": "@DATADIR@/.cookie",
        "rpc_cookie_perms": "owner", "log_level": "info",
    }
    actual = {}
    for line in (root / "node.conf.in").read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        key, value = line.split("=", 1)
        if key in actual or key not in expected or f'"{key}" =>' not in config:
            raise ValueError("unknown/duplicate/unimplemented fixture key: " + key)
        actual[key] = value
    if actual != expected:
        raise ValueError("node-only fixture policy changed")
    return {"schema": "spc.testnet5.source-fixture-check/1", "passed": True,
            "checked_source_files": FILES, "genesis_hash": digest,
            "config_key_source_review": True, "config_parsed_by_node": False,
            "compiled_or_live_node_validation": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.source, Path(__file__).parent), indent=2, sort_keys=True))
