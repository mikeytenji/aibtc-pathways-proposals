#!/usr/bin/env python3
"""SHA-256 call-size histogram for one SHRINCS verify per case.

Counts hashlib.sha256 calls bucketed by input length, plus total
compressions (spec formula). Used to calibrate the C cost model:
predicted C time = sum over buckets of calls * (measured C ns/call
for that input size). Validated against the directly measured C
stateful verifies; then applied to the stateless case (no C impl).
"""
import hashlib
import os
import sys
from collections import Counter

sys.path.insert(0, os.environ.get("SHRINCS_BIP_DIR", "/tmp/shrincs-bip"))

_orig = hashlib.sha256
_hist = Counter()
_ncalls = 0
_ncompr = 0


def _counting(data=b"", **kw):
    global _ncalls, _ncompr
    n = len(data)
    _ncalls += 1
    _ncompr += n // 64 + (1 if n % 64 < 56 else 2)
    _hist[n] += 1
    return _orig(data, **kw)


hashlib.sha256 = _counting

from impl.shrincs import (  # noqa: E402
    FXMSS_SHAPE_UNBALANCED, Err, shrincs_keygen, shrincs_sign, shrincs_verify,
)

MESSAGE = bytes.fromhex(
    "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
)
CTX = b""

seed = os.urandom(48)
sk, pk = shrincs_keygen(seed, bytes([FXMSS_SHAPE_UNBALANCED, 255]))
assert not isinstance(sk, Err)


def histogram(label, sig):
    global _ncalls, _ncompr
    assert shrincs_verify(MESSAGE, sig, CTX, pk) is True
    _hist.clear()
    _ncalls = 0
    _ncompr = 0
    assert shrincs_verify(MESSAGE, sig, CTX, pk) is True
    print(f"[{label}] sig_len={len(sig)} calls={_ncalls} compressions={_ncompr}")
    for size in sorted(_hist):
        compr = size // 64 + (1 if size % 64 < 56 else 2)
        print(f"  input {size:4d} B x {_hist[size]:5d}  ({compr} compr each)")
    print()


sig_min = shrincs_sign(MESSAGE, CTX, sk, 0, None)
sig_max = shrincs_sign(MESSAGE, CTX, sk, 255, None)
sig_sl = shrincs_sign(MESSAGE, CTX, sk, None, None)
histogram("stateful-min depth1", sig_min)
histogram("stateful-max depth255", sig_max)
histogram("stateless", sig_sl)
