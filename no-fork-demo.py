#!/usr/bin/env python3
"""No-fork offline demo for AIBTC Pathways case no-fork (kuro-aibtc).

Pure stdlib (hashlib/hmac only). No node, no network, nothing broadcast.
Builds, byte-for-byte, three constructions and verifies them locally:
  A. P2WSH hash-lock vault: OP_SHA256 <H> OP_EQUAL (35-byte script).
  B. P2WSH fallback vault: OP_IF <hash branch> OP_ELSE <pk> OP_CHECKSIG OP_ENDIF,
     spent via the key branch with a real secp256k1 signature over a BIP-143 sighash.
  C. Commit-reveal: OP_RETURN SHA256(PQ-pubkey-stand-in || real ECDSA sig over it).

All keys/preimages are fixed demo strings. No value, no mainnet broadcast.
Run: python3 nofork_demo.py  -> prints values + writes nofork_demo_output.json
"""
import hashlib
import hmac
import json

# ---------------------------------------------------------------- helpers
def sha256(b): return hashlib.sha256(b).digest()
def sha256d(b): return hashlib.sha256(hashlib.sha256(b).digest()).digest()
def u32le(n): return n.to_bytes(4, "little")
def u64le(n): return n.to_bytes(8, "little")

def varint(n):
    if n < 0xfd: return bytes([n])
    if n <= 0xffff: return b"\xfd" + n.to_bytes(2, "little")
    if n <= 0xffffffff: return b"\xfe" + n.to_bytes(4, "little")
    return b"\xff" + n.to_bytes(8, "little")

# ---------------------------------------------------------------- bech32 (BIP-173)
CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

def _polymod(values):
    chk = 1
    gen = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    for v in values:
        b = chk >> 25
        chk = ((chk & 0x1ffffff) << 5) ^ v
        for i in range(5):
            chk ^= gen[i] if ((b >> i) & 1) else 0
    return chk

def _hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]

def _create_checksum(hrp, data):
    values = _hrp_expand(hrp) + data
    polymod = _polymod(values + [0, 0, 0, 0, 0, 0]) ^ 1
    return [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]

def bech32_encode(hrp, data):
    combined = data + _create_checksum(hrp, data)
    return hrp + "1" + "".join(CHARSET[d] for d in combined)

def _convertbits(data, frombits, tobits, pad=True):
    acc, bits, ret = 0, 0, []
    maxv = (1 << tobits) - 1
    for value in data:
        acc = (acc << frombits) | value
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append((acc >> bits) & maxv)
    if pad and bits:
        ret.append((acc << (tobits - bits)) & maxv)
    return ret

def segwit_addr(hrp, witver, witprog):
    return bech32_encode(hrp, [witver] + _convertbits(witprog, 8, 5))

# BIP-173 test vector: must reproduce exactly, else the bech32 code is wrong.
assert segwit_addr("bc", 0, bytes.fromhex("751e76e8199196d454941c45d1b3a323f1433bd6")) == \
    "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4", "bech32 self-test FAILED"

# ---------------------------------------------------------------- secp256k1 (pure python)
P = 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f
N = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
Gx = 0x79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798
Gy = 0x483ada7726a3c4655da4fbfc0e1108a8fd17b448a68554199c47d08ffb10d4b8
G = (Gx, Gy)

def _add(p, q):
    if p is None: return q
    if q is None: return p
    x1, y1 = p; x2, y2 = q
    if x1 == x2 and y1 != y2: return None
    if x1 == x2:
        lam = (3 * x1 * x1) * pow(2 * y1, P - 2, P) % P
    else:
        lam = (y2 - y1) * pow(x2 - x1, P - 2, P) % P
    x3 = (lam * lam - x1 - x2) % P
    return (x3, (lam * (x1 - x3) - y1) % P)

def _mul(k, point=G):
    r = None
    while k:
        if k & 1: r = _add(r, point)
        point = _add(point, point)
        k >>= 1
    return r

def priv_from_seed(label):
    return (int.from_bytes(sha256(label), "big") % (N - 1)) + 1

def pub_compressed(d):
    x, y = _mul(d)
    return bytes([0x02 | (y & 1)]) + x.to_bytes(32, "big")

def _rfc6979_k(d, z):
    bx = d.to_bytes(32, "big") + z.to_bytes(32, "big")
    v = b"\x01" * 32
    k = b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + bx, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + bx, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac.new(k, v, hashlib.sha256).digest()
        cand = int.from_bytes(v, "big")
        if 1 <= cand < N:
            return cand
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac.new(k, v, hashlib.sha256).digest()

def ecdsa_sign(d, z):
    k = _rfc6979_k(d, z)
    r = _mul(k)[0] % N
    s = (pow(k, N - 2, N) * (z + r * d)) % N
    if s > N // 2: s = N - s  # low-S
    return r, s

def ecdsa_verify(Q, z, r, s):
    if not (1 <= r < N and 1 <= s < N): return False
    w = pow(s, N - 2, N)
    pt = _add(_mul(z * w % N), _mul(r * w % N, Q))
    return pt is not None and pt[0] % N == r

def der_encode(r, s):
    def _int(x):
        b = x.to_bytes((x.bit_length() + 7) // 8, "big")
        return b"\x00" + b if b[0] & 0x80 else b
    rb, sb = _int(r), _int(s)
    return b"\x30" + bytes([len(rb) + len(sb) + 4]) + b"\x02" + bytes([len(rb)]) + rb + b"\x02" + bytes([len(sb)]) + sb

# self-tests: generator point vector + sign/verify round-trip + determinism
assert pub_compressed(1).hex() == "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
_d = priv_from_seed(b"kuro-aibtc-no-fork-demo-key")
_Q = _mul(_d)
_z = int.from_bytes(sha256(b"self-test"), "big")
_r, _s = ecdsa_sign(_d, _z)
assert ecdsa_verify(_Q, _z, _r, _s)
assert ecdsa_sign(_d, _z) == (_r, _s), "RFC6979 determinism FAILED"
assert not ecdsa_verify(_Q, _z + 1, _r, _s), "verify must reject wrong message"

# ---------------------------------------------------------------- tx building (BIP-141/143)
def ser_input(txid_internal, vout, script_sig, seq):
    return txid_internal + u32le(vout) + varint(len(script_sig)) + script_sig + u32le(seq)

def ser_output(value, spk):
    return u64le(value) + varint(len(spk)) + spk

def serialize_tx(version, inputs, outputs, witnesses, locktime):
    """inputs: (txid_internal, vout, script_sig, seq); outputs: (value, spk).
    witnesses: list per input of list of stack items (bytes)."""
    stripped = u32le(version) + varint(len(inputs)) + b"".join(
        ser_input(*i) for i in inputs) + varint(len(outputs)) + b"".join(
        ser_output(*o) for o in outputs) + u32le(locktime)
    wit = b"".join(varint(len(w)) + b"".join(varint(len(x)) + x for x in w)
                   for w in witnesses)
    total = u32le(version) + b"\x00\x01" + varint(len(inputs)) + b"".join(
        ser_input(*i) for i in inputs) + varint(len(outputs)) + b"".join(
        ser_output(*o) for o in outputs) + wit + u32le(locktime)
    weight = 3 * len(stripped) + len(total)
    return stripped, total, weight

def bip143_sighash(version, inputs, outputs, idx, script_code, amount, locktime, sighash_type=1):
    hash_prevouts = sha256d(b"".join(t + u32le(v) for t, v, _, _ in inputs))
    hash_sequence = sha256d(b"".join(u32le(s) for _, _, _, s in inputs))
    hash_outputs = sha256d(b"".join(ser_output(*o) for o in outputs))
    txid, vout, _, seq = inputs[idx]
    pre = (u32le(version) + hash_prevouts + hash_sequence + txid + u32le(vout)
           + varint(len(script_code)) + script_code + u64le(amount)
           + u32le(seq) + hash_outputs + u32le(locktime) + u32le(sighash_type))
    return sha256d(pre)

def vsize(weight):
    return (weight + 3) // 4

# ---------------------------------------------------------------- demo keys / scripts
D = priv_from_seed(b"kuro-aibtc-no-fork-demo-key")
Q = _mul(D)
PUB = pub_compressed(D)  # 33 bytes, demo only

PREIMAGE = b"kuro-aibtc-no-fork-demo:hash-lock-vault-01"
H = sha256(PREIMAGE)
# OP_SHA256 <H> OP_EQUAL
SCRIPT_A = b"\xa8" + b"\x20" + H + b"\x87"
assert len(SCRIPT_A) == 35
# OP_IF OP_SHA256 <H> OP_EQUAL OP_ELSE <pk> OP_CHECKSIG OP_ENDIF
SCRIPT_B = (b"\x63" + b"\xa8" + b"\x20" + H + b"\x87" + b"\x67"
            + b"\x21" + PUB + b"\xac" + b"\x68")
assert len(SCRIPT_B) == 73

def p2wsh_addr(script, hrp):
    return segwit_addr(hrp, 0, sha256(script))

ADDR_A_MAIN = p2wsh_addr(SCRIPT_A, "bc")
ADDR_A_TEST = p2wsh_addr(SCRIPT_A, "tb")
ADDR_B_MAIN = p2wsh_addr(SCRIPT_B, "bc")
ADDR_B_TEST = p2wsh_addr(SCRIPT_B, "tb")

# trivial anyone-can-spend P2WSH output used as the demo change destination:
# script OP_1 (0x51); no key material involved.
SCRIPT_CHANGE = b"\x51"
SPK_CHANGE = b"\x00\x20" + sha256(SCRIPT_CHANGE)

def make_funding(spk, value=100_000):
    """Synthetic funding tx, built locally, NEVER broadcast. Its only role is
    to give the spends below a deterministic prevout (txid)."""
    ins = [(b"\x00" * 32, 0, b"", 0xffffffff)]
    outs = [(value, spk)]
    stripped, total, w = serialize_tx(2, ins, outs, [[]], 0)
    return sha256d(stripped), stripped.hex()

SPK_A = b"\x00\x20" + sha256(SCRIPT_A)
SPK_B = b"\x00\x20" + sha256(SCRIPT_B)
FUND_A_TXID, FUND_A_HEX = make_funding(SPK_A)
FUND_B_TXID, FUND_B_HEX = make_funding(SPK_B)

# --- Demo A: spend the hash-lock vault (no EC operation anywhere) --------
ins_a = [(FUND_A_TXID, 0, b"", 0xffffffff)]
outs_a = [(99_000, SPK_CHANGE)]
wit_a = [[PREIMAGE, SCRIPT_A]]
_, tx_a, w_a = serialize_tx(2, ins_a, outs_a, wit_a, 0)
txid_a = sha256d(_).hex() if False else None
# txid = sha256d of stripped serialization:
stripped_a, _, _ = serialize_tx(2, ins_a, outs_a, wit_a, 0)
txid_a = sha256d(stripped_a)[::-1].hex()

def eval_hashlock(preimage, h):
    """Minimal stack eval of: <preimage> OP_SHA256 <H> OP_EQUAL."""
    return sha256(preimage) == h

assert eval_hashlock(PREIMAGE, H) is True
assert eval_hashlock(b"wrong preimage", H) is False

# --- Demo B: spend the fallback vault via the key branch -----------------
ins_b = [(FUND_B_TXID, 0, b"", 0xffffffff)]
outs_b = [(99_000, SPK_CHANGE)]
z_b = int.from_bytes(bip143_sighash(2, ins_b, outs_b, 0, SCRIPT_B, 100_000, 0), "big")
r_b, s_b = ecdsa_sign(D, z_b)
assert ecdsa_verify(Q, z_b, r_b, s_b), "BIP-143 signature self-verify FAILED"
sig_b = der_encode(r_b, s_b) + b"\x01"  # + SIGHASH_ALL
wit_b = [[sig_b, b"\x00", SCRIPT_B]]   # OP_0 selects the ELSE (key) branch
stripped_b, tx_b, w_b = serialize_tx(2, ins_b, outs_b, wit_b, 0)
txid_b = sha256d(stripped_b)[::-1].hex()

# hash-branch witness size for comparison (no signature needed there)
wit_b_hash = [[PREIMAGE, b"\x01", SCRIPT_B]]
_, _, w_b_hash = serialize_tx(2, ins_b, outs_b, wit_b_hash, 0)

# --- Demo C: commit-reveal ----------------------------------------------
PQ_PK_DEMO = sha256(b"kuro-aibtc demo ML-DSA-44 public key placeholder v1")
# 32-byte STAND-IN for a real ML-DSA-44 public key (1,312 B). The construction
# is scheme-agnostic; the stand-in only keeps the demo offline and small.
commit_msg = sha256(b"pq-commit" + PQ_PK_DEMO)
r_c, s_c = ecdsa_sign(D, int.from_bytes(commit_msg, "big"))
assert ecdsa_verify(Q, int.from_bytes(commit_msg, "big"), r_c, s_c)
COMMITMENT = sha256(PQ_PK_DEMO + der_encode(r_c, s_c))
# reveal check: recompute commitment + verify the ECDSA signature
assert sha256(PQ_PK_DEMO + der_encode(r_c, s_c)) == COMMITMENT
OP_RETURN_OUT = (0, b"\x6a" + b"\x20" + COMMITMENT)  # OP_RETURN <32-byte commitment>
ins_c = [(FUND_B_TXID, 0, b"", 0xffffffff)]  # same vault, independent what-if spend
outs_c = [(99_000, SPK_CHANGE), OP_RETURN_OUT]
z_c = int.from_bytes(bip143_sighash(2, ins_c, outs_c, 0, SCRIPT_B, 100_000, 0), "big")
r_c2, s_c2 = ecdsa_sign(D, z_c)
sig_c = der_encode(r_c2, s_c2) + b"\x01"
wit_c = [[sig_c, b"\x00", SCRIPT_B]]
stripped_c, tx_c, w_c = serialize_tx(2, ins_c, outs_c, wit_c, 0)
txid_c = sha256d(stripped_c)[::-1].hex()

out = {
    "note": "OFFLINE demo only. Nothing broadcast; no bitcoind on host; no txid below is on any chain.",
    "bech32_self_test": "PASS (BIP-173 vector bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4 reproduced)",
    "ecdsa_self_test": "PASS (d=1 generator vector + RFC6979 sign/verify round-trip)",
    "demo_key_pub_compressed": PUB.hex(),
    "demo_key_warning": "DEMO key derived from a public label. Never fund it. Never reuse it.",
    "A_hash_lock_vault": {
        "preimage_ascii": PREIMAGE.decode(),
        "preimage_hex": PREIMAGE.hex(),
        "commitment_H_sha256_preimage": H.hex(),
        "script": SCRIPT_A.hex(),
        "script_len_bytes": len(SCRIPT_A),
        "script_asm": "OP_SHA256 <H> OP_EQUAL",
        "p2wsh_mainnet": ADDR_A_MAIN,
        "p2wsh_testnet": ADDR_A_TEST,
        "funding_txid_synthetic": FUND_A_TXID[::-1].hex(),
        "spend_tx_hex": tx_a.hex(),
        "spend_txid_local_only": txid_a,
        "weight_WU": w_a,
        "vsize_vB": vsize(w_a),
        "eval_correct_preimage": True,
        "eval_wrong_preimage": False,
        "fee_at_1_sat_vB": vsize(w_a) * 1,
        "fee_at_3_sat_vB": vsize(w_a) * 3,
    },
    "B_fallback_vault": {
        "script": SCRIPT_B.hex(),
        "script_len_bytes": len(SCRIPT_B),
        "script_asm": "OP_IF OP_SHA256 <H> OP_EQUAL OP_ELSE <pubkey> OP_CHECKSIG OP_ENDIF",
        "p2wsh_mainnet": ADDR_B_MAIN,
        "p2wsh_testnet": ADDR_B_TEST,
        "funding_txid_synthetic": FUND_B_TXID[::-1].hex(),
        "bip143_sighash": bip143_sighash(2, ins_b, outs_b, 0, SCRIPT_B, 100_000, 0).hex(),
        "der_signature_plus_sighash_all": sig_b.hex(),
        "ecdsa_verify": True,
        "spend_tx_hex_key_branch": tx_b.hex(),
        "spend_txid_local_only": txid_b,
        "weight_WU_key_branch": w_b,
        "vsize_vB_key_branch": vsize(w_b),
        "weight_WU_hash_branch": w_b_hash,
        "vsize_vB_hash_branch": vsize(w_b_hash),
        "fee_key_branch_at_1_sat_vB": vsize(w_b) * 1,
        "fee_key_branch_at_3_sat_vB": vsize(w_b) * 3,
    },
    "C_commit_reveal": {
        "pq_pubkey_standin_32B_sha256": PQ_PK_DEMO.hex(),
        "pq_pubkey_standin_warning": "32-byte demo stand-in, NOT a real ML-DSA-44 key (1,312 B). Construction is scheme-agnostic.",
        "ecdsa_sig_over_pq_key_der": der_encode(r_c, s_c).hex(),
        "ecdsa_verify": True,
        "commitment_sha256_pqkey_plus_sig": COMMITMENT.hex(),
        "op_return_output_hex": (u64le(0) + varint(34) + b"\x6a\x20" + COMMITMENT).hex(),
        "commit_tx_hex": tx_c.hex(),
        "commit_txid_local_only": txid_c,
        "weight_WU": w_c,
        "vsize_vB": vsize(w_c),
        "fee_at_1_sat_vB": vsize(w_c) * 1,
        "fee_at_3_sat_vB": vsize(w_c) * 3,
    },
}
print(json.dumps(out, indent=2))
with open("/tmp/nofork_demo_output.json", "w") as f:
    json.dump(out, f, indent=2)
print("\nALL SELF-TESTS PASSED")
