#!/usr/bin/env python3
"""Generate SHRINCS fixtures from the official Python reference impl,
for cross-validation of the C verifier (bench_stateful_c.c).

Same keypair/message as bench_shrincs.py: fresh os.urandom(48) seed,
UXMSS depth 255, 32-byte message, empty ctx.
Outputs fixtures.json next to this script.
"""
import json
import os
import sys

sys.path.insert(0, os.environ.get("SHRINCS_BIP_DIR", "/tmp/shrincs-bip"))
from impl.shrincs import (  # noqa: E402
    FXMSS_SHAPE_UNBALANCED, Err, shrincs_keygen, shrincs_sign, shrincs_verify,
)

MESSAGE = bytes.fromhex(
    "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
)
CTX = b""

seed = os.urandom(48)
kp = shrincs_keygen(seed, bytes([FXMSS_SHAPE_UNBALANCED, 255]))
assert not isinstance(kp, Err), kp
sk, pk = kp

sig_min = shrincs_sign(MESSAGE, CTX, sk, 0, None)
assert not isinstance(sig_min, Err) and len(sig_min) == 548
sig_max = shrincs_sign(MESSAGE, CTX, sk, 255, None)
assert not isinstance(sig_max, Err) and len(sig_max) == 4619
sig_sl = shrincs_sign(MESSAGE, CTX, sk, None, None)
assert not isinstance(sig_sl, Err) and len(sig_sl) == 5777
assert shrincs_verify(MESSAGE, sig_min, CTX, pk) is True
assert shrincs_verify(MESSAGE, sig_max, CTX, pk) is True
assert shrincs_verify(MESSAGE, sig_sl, CTX, pk) is True

out = {
    "pk": pk.hex(),
    "message": MESSAGE.hex(),
    "ctx": CTX.hex(),
    "sig_stateful_min": sig_min.hex(),
    "sig_stateful_max": sig_max.hex(),
    "sig_stateless": sig_sl.hex(),
}
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures.json")
with open(path, "w") as f:
    json.dump(out, f, indent=2)
print("wrote", path)
print("pk:", pk.hex())
print("sig_min len:", len(sig_min), "sig_max len:", len(sig_max), "sig_sl len:", len(sig_sl))
