#!/usr/bin/env python3
"""Differentially exercise the rbitcoin RPC contract used by silent-pool.

Runs old and new binaries against independent fresh regtest datadirs, including
cookie authentication, GBT transaction decoding/target/time rules, raw block
and witness verification, submitblock, and invalidateblock/reorg. Also checks
Testnet5 genesis and BIP54 GBT rules on separate fresh datadirs. No existing
node data is opened. Run the rbitcoin SPc pool e2e against both binaries as the
companion proof that each accepts an actual pool-produced SPc block.
"""
import argparse
import base64
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "testing/lab-ark-funded"))
from raw_verify import parse_block, parse_tx  # noqa: E402

NETWORK = json.loads((ROOT / "nix/dev/testnet5/network.json").read_text())
REGTEST_GENESIS = "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206"
P2TR_SCRIPT = "5120a60869f0dbcf1dc659c9cecbaf8050135ea9e8cdc487053f1dc6880949dc684c"
ALT_P2TR_SCRIPT = "5120" + "11" * 32


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def compact_target(bits_hex):
    bits = int(bits_hex, 16)
    exponent, word = bits >> 24, bits & 0x7fffff
    require(word and not bits & 0x800000, "invalid compact target")
    value = word >> (8 * (3 - exponent)) if exponent <= 3 else word << (8 * (exponent - 3))
    require(0 < value < 2**256, "out-of-range compact target")
    return value.to_bytes(32, "big").hex()


def compact_size(value):
    require(value < 253, "harness only needs short CompactSize")
    return bytes([value])


class Node:
    def __init__(self, label, binary, network, root, port):
        self.label, self.binary, self.network, self.root, self.port = label, binary, network, root, port
        self.datadir = root / f"{label}-{network}-data"
        self.datadir.mkdir(parents=True)
        require(not any(self.datadir.iterdir()), f"datadir is not fresh: {self.datadir}")
        self.cookie = root / f"{label}-{network}.cookie"
        self.cookie.write_text(f"spc:{secrets.token_hex(16)}")
        self.cookie.chmod(0o600)
        self.log_path = root / f"{label}-{network}.log"
        self.log = self.log_path.open("wb")
        self.version = subprocess.check_output([binary, "--version"], text=True).strip()
        args = [binary, "--network", network, "--datadir", str(self.datadir),
                "--listen=0", "--max-inbound=0", "--no-discover", "--no-seeds",
                "--rpc", "--rpc-listen", f"127.0.0.1:{port}",
                "--rpc-cookie-file", str(self.cookie)]
        if network == "regtest":
            args += ["--regtest-pow-bits", "0x200fffff"]
        self.process = subprocess.Popen(args, stdout=self.log, stderr=subprocess.STDOUT)
        self.auth = base64.b64encode(self.cookie.read_bytes()).decode("ascii")
        self.url = f"http://127.0.0.1:{port}/"
        deadline = time.monotonic() + 30
        while True:
            if self.process.poll() is not None:
                raise RuntimeError(f"{label} {network} exited; see {self.log_path}")
            try:
                self.rpc("getblockcount")
                break
            except (OSError, urllib.error.URLError, RuntimeError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.1)

    def request(self, method, params, auth):
        body = json.dumps({"jsonrpc": "2.0", "id": method, "method": method,
                           "params": params}).encode()
        request = urllib.request.Request(self.url, body, {
            "Content-Type": "application/json", "Authorization": "Basic " + auth,
        })
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return opener.open(request, timeout=30)

    def rpc(self, method, params=None):
        with self.request(method, params or [], self.auth) as response:
            envelope = json.load(response)
        require(envelope.get("id") == method, f"RPC id mismatch for {method}")
        require(envelope.get("error") is None, f"RPC {method} failed: {envelope.get('error')}")
        return envelope["result"]

    def check_cookie_auth(self):
        for auth in ("", base64.b64encode(b"spc:wrong").decode("ascii")):
            try:
                with self.request("getblockcount", [], auth):
                    pass
            except urllib.error.HTTPError as error:
                require(error.code == 401, f"cookie failure returned HTTP {error.code}")
            else:
                raise AssertionError("missing/wrong cookie was accepted")
        require(self.rpc("getblockcount") == 0, "valid cookie failed")

    def stop(self):
        if self.process.poll() is None:
            try:
                self.rpc("stop")
            except (OSError, RuntimeError, urllib.error.URLError):
                pass
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
        self.log.close()


def check_gbt(node, expected_height, bip54):
    template = node.rpc("getblocktemplate", [{
        "mode": "template", "rules": ["segwit", "consensuscleanup"],
    }])
    for key in ("height", "previousblockhash", "version", "bits", "target", "curtime",
                "mintime", "rules", "coinbasevalue", "transactions"):
        require(key in template, f"GBT missing {key}")
    require(template["height"] == expected_height, "GBT height mismatch")
    require(template["target"] == compact_target(template["bits"]), "GBT target/nBits mismatch")
    require(isinstance(template["curtime"], int) and isinstance(template["mintime"], int),
            "GBT time is not integral")
    require(template["curtime"] >= template["mintime"], "GBT curtime precedes mintime")
    if "maxtime" in template:
        require(template["curtime"] <= template["maxtime"], "GBT curtime exceeds maxtime")
    require("!segwit" in template["rules"], "GBT did not activate segwit")
    require(("!consensuscleanup" in template["rules"]) == bip54,
            "GBT BIP54 activation marker mismatch")
    for transaction in template["transactions"]:
        decoded = parse_tx(transaction["data"])
        require(isinstance(transaction["fee"], int) and transaction["fee"] >= 0,
                "GBT transaction fee missing")
        require(decoded["txid"] == transaction["txid"], "GBT txid does not match raw transaction")
    return template


def make_op_true_spend(coinbase_txid, value):
    # The funding coinbase pays OP_TRUE. No wallet or signing RPC is involved.
    raw = (bytes.fromhex("02000000") + compact_size(1) + bytes.fromhex(coinbase_txid)[::-1]
           + bytes.fromhex("00000000") + compact_size(0) + bytes.fromhex("ffffffff")
           + compact_size(1) + (value - 1000).to_bytes(8, "little")
           + compact_size(len(bytes.fromhex(P2TR_SCRIPT))) + bytes.fromhex(P2TR_SCRIPT)
           + bytes.fromhex("00000000"))
    return raw.hex()


def unknown_submission_contract(label, binary, root, port):
    producer = Node(label + "-producer", binary, "regtest", root, port)
    try:
        block_hash = producer.rpc("generatetoaddress", [1, P2TR_SCRIPT])[0]
        raw_block = producer.rpc("getblock", [block_hash, 0])
    finally:
        producer.stop()
    target = Node(label + "-submit", binary, "regtest", root, port + 1)
    try:
        result = target.rpc("submitblock", [raw_block])
        require(result is None, f"submitblock rejected unknown valid block: {result}")
        require(target.rpc("getblockcount") == 1 and target.rpc("getbestblockhash") == block_hash,
                "submitblock did not activate unknown valid block")
        require(parse_block(raw_block)["hash"] == block_hash, "submitted raw witness block invalid")
        return {"result": result, "hash": block_hash, "raw": raw_block,
                "witness_commitment_verified": True}
    finally:
        target.stop()


def regtest_contract(label, binary, root, port):
    node = Node(label, binary, "regtest", root, port)
    try:
        node.check_cookie_auth()
        chain = node.rpc("getblockchaininfo")
        network = node.rpc("getnetworkinfo")
        require(chain["chain"] == "regtest" and chain["blocks"] == 0, "not fresh regtest")
        require(node.rpc("getblockhash", [0]) == REGTEST_GENESIS, "wrong regtest genesis")
        require(network["version"] > 0 and network["subversion"], "missing node identity")
        empty_gbt = check_gbt(node, 1, False)
        require(empty_gbt["previousblockhash"] == REGTEST_GENESIS, "GBT previous hash mismatch")
        require(empty_gbt["transactions"] == [], "fresh GBT unexpectedly has transactions")

        funding = node.rpc("generatetoaddress", [101, "51"])
        require(len(funding) == 101 and node.rpc("getblockcount") == 101, "funding failed")
        first = node.rpc("getblock", [funding[0], 1])
        coinbase = first["tx"][0]
        coinbase_txid = coinbase if isinstance(coinbase, str) else coinbase["txid"]
        spend_hex = make_op_true_spend(coinbase_txid, 5_000_000_000)
        spend_txid = node.rpc("sendrawtransaction", [spend_hex])
        require(spend_txid == parse_tx(spend_hex)["txid"], "broadcast txid mismatch")
        full_gbt = check_gbt(node, 102, False)
        require(len(full_gbt["transactions"]) == 1, "GBT omitted funded transaction")
        entry = full_gbt["transactions"][0]
        require(entry["data"] == spend_hex and entry["fee"] == 1000,
                "GBT transaction data/fee mismatch")

        mined_hash = node.rpc("generatetoaddress", [1, P2TR_SCRIPT])[0]
        require(node.rpc("getblockcount") == 102, "transaction block not mined")
        raw_block = node.rpc("getblock", [mined_hash, 0])
        parsed = parse_block(raw_block)  # checks Merkle, PoW and BIP141 witness commitment
        require(parsed["hash"] == mined_hash, "raw block hash mismatch")
        require(any(tx["raw"] == spend_hex for tx in parsed["transactions"]),
                "raw block omitted GBT transaction")
        block = node.rpc("getblock", [mined_hash, 1])
        header = node.rpc("getblockheader", [mined_hash, True])
        raw_header = node.rpc("getblockheader", [mined_hash, False])
        stats = node.rpc("getblockstats", [mined_hash])
        require(block["hash"] == mined_hash and len(block["tx"]) == 2, "getblock shape mismatch")
        require(header["hash"] == mined_hash and header["height"] == 102,
                "getblockheader mismatch")
        require(raw_header == raw_block[:160], "raw header differs from raw block")
        require(stats["subsidy"] == 5_000_000_000 and stats["totalfee"] == 1000,
                "getblockstats economics mismatch")

        require(node.rpc("invalidateblock", [mined_hash]) is None, "invalidateblock failed")
        require(node.rpc("getblockcount") == 101, "invalidateblock did not rewind")
        competitor = node.rpc("generatetoaddress", [1, ALT_P2TR_SCRIPT])[0]
        require(competitor != mined_hash and node.rpc("getblockcount") == 102,
                "competing reorg block was not accepted")
        require(node.rpc("getblockhash", [102]) == competitor, "reorg did not change active hash")
        submission = unknown_submission_contract(label, binary, root, port + 2)

        return {
            "binary": binary, "version": node.version, "network": network,
            "chain": chain, "genesis": REGTEST_GENESIS,
            "empty_gbt": empty_gbt, "full_gbt": full_gbt,
            "spend": {"txid": spend_txid, "raw": spend_hex, "fee": 1000},
            "raw_witness_block": {"hash": mined_hash, "raw": raw_block,
                                  "witness_commitment_verified": True},
            "block": block, "header": header, "stats": stats,
            "unknown_valid_submitblock": submission, "reorg_competitor": competitor,
            "cookie_auth_negative_controls": True,
        }
    finally:
        node.stop()


def testnet5_contract(label, binary, root, port):
    node = Node(label, binary, "testnet5", root, port)
    try:
        chain = node.rpc("getblockchaininfo")
        genesis = node.rpc("getblockhash", [0])
        raw_header = node.rpc("getblockheader", [genesis, False])
        require(chain["chain"] == "testnet5" and chain["blocks"] == 0, "not fresh Testnet5")
        require(genesis == NETWORK["genesis_hash"], "wrong BIP95 genesis")
        require(raw_header == NETWORK["genesis_header_hex"], "wrong BIP95 genesis header")
        template = check_gbt(node, 1, True)
        require(template["previousblockhash"] == genesis, "Testnet5 GBT previous hash mismatch")
        return {"binary": binary, "version": node.version, "genesis": genesis,
                "genesis_header": raw_header, "bip54_gbt": template}
    finally:
        node.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-node", required=True)
    parser.add_argument("--new-node", required=True)
    parser.add_argument("--work-dir", required=True, type=Path)
    args = parser.parse_args()
    root = args.work_dir.resolve()
    root.mkdir(parents=True, exist_ok=False)
    report = {"schema": "spc.rbitcoin-differential/1", "regtest": {}, "testnet5": {}}
    try:
        for index, (label, binary) in enumerate((("old", args.old_node), ("new", args.new_node))):
            report["regtest"][label] = regtest_contract(label, binary, root, 42443 + index * 10)
            report["testnet5"][label] = testnet5_contract(label, binary, root, 42444 + index * 10)
        old, new = report["regtest"]["old"], report["regtest"]["new"]
        require(old["genesis"] == new["genesis"], "old/new genesis contract differs")
        for key in ("subsidy", "totalfee"):
            require(old["stats"][key] == new["stats"][key], f"old/new stats.{key} differs")
        require(old["spend"]["fee"] == new["spend"]["fee"], "old/new fee contract differs")
        for side in (old, new):
            require(side["raw_witness_block"]["witness_commitment_verified"], "witness not verified")
        require(report["testnet5"]["old"]["genesis"] == report["testnet5"]["new"]["genesis"],
                "Testnet5 genesis differs")
        report["passed"] = True
        report["actual_spc_block_proof"] = (
            "companion: testing/regtest-rbitcoin-e2e.sh must pass against both explicit binaries"
        )
    except Exception as error:
        report["passed"] = False
        report["error"] = str(error)
        (root / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        raise
    (root / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"passed": True, "old": old["version"], "new": new["version"],
                      "report": str(root / "report.json")}, sort_keys=True))


if __name__ == "__main__":
    main()
