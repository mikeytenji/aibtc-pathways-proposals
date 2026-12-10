#!/usr/bin/env python3
"""SHRINCS verification benchmark — official Python reference implementation.

Source: https://github.com/SHRINCS/shrincs-bip (impl/shrincs.py)
Commit: 5a6878a03bb9e7be713b310f3d7ca31d8a05ec14 (cloned 2026-12-10)
The reference implementation is explicitly naive/unoptimized Python
("naive, highly inefficient, and non-constant-time" per its header), so
these timings are REAL measurements of the reference code, NOT of an
optimized C verifier. A SHA-256-compression-count model calibrated
against measured hashlib throughput on this machine is reported
alongside, as the honest bridge to what a C verifier would cost.

Method:
  * Fresh keypair from os.urandom(48) seed, FXMSS structure
    bytes([0, 255]) = UNBALANCED shape, depth 255 (max budget).
  * Message: fixed 32-byte value (Bitcoin sighash-sized), ctx = b"".
  * Stateful min: state_ctr=0  -> leaf depth 1, sig 548 B.
  * Stateful max: state_ctr=255 -> leaf depth 255, sig 4619 B.
  * Stateless:   state_ctr=None -> sig 5777 B.
  * Verify timed with time.perf_counter_ns, single-threaded.
    Median/mean/min/p10/p90 reported; N per case below.
  * SHA-256 compressions per verify are COUNTED by wrapping
    hashlib.sha256 (every hash in the impl goes through it, single-shot)
    and applying the spec's own formula from impl/meta/common.py:
    compressions(n) = n//64 + (1 if n%64 < 56 else 2).
  * SHA-256 throughput calibration (hashlib, this machine) is measured
    in the same process at the end.

Usage: python3 bench_shrincs.py   (run from the shrincs-bip checkout root,
or set SHRINCS_BIP_DIR)
"""
import hashlib
import json
import os
import statistics
import sys
import time

SHRINCS_BIP_DIR = os.environ.get("SHRINCS_BIP_DIR", "/tmp/shrincs-bip")
sys.path.insert(0, SHRINCS_BIP_DIR)

# ---- SHA-256 compression counter -------------------------------------
_orig_sha256 = hashlib.sha256
_counter = {"calls": 0, "compr": 0}


def _counting_sha256(data=b"", **kw):
    n = len(data)
    _counter["calls"] += 1
    _counter["compr"] += n // 64 + (1 if n % 64 < 56 else 2)
    return _orig_sha256(data, **kw)


hashlib.sha256 = _counting_sha256


def reset_counter():
    _counter["calls"] = 0
    _counter["compr"] = 0


def read_counter():
    return dict(_counter)


# ---- import the reference implementation (after the patch: it looks
# ---- hashlib.sha256 up at call time, so the wrapper applies) ---------
from impl.shrincs import (  # noqa: E402
    FXMSS_SHAPE_UNBALANCED,
    Err,
    shrincs_keygen,
    shrincs_sign,
    shrincs_verify,
)
from impl import meta  # noqa: E402

MESSAGE = bytes.fromhex(
    "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
)  # 32-byte sighash-sized message
CTX = b""


def bench_verify(pk, msg, sig, ctx, n, label):
    assert shrincs_verify(msg, sig, ctx, pk) is True, f"{label}: sig did not verify"
    # tamper check: flipping a bit must fail
    bad = bytearray(sig)
    bad[-1] ^= 0x01
    assert shrincs_verify(msg, bytes(bad), ctx, pk) is False, f"{label}: tampered sig verified!"
    # warmup
    for _ in range(3):
        assert shrincs_verify(msg, sig, ctx, pk) is True
    reset_counter()
    times_ns = []
    for _ in range(n):
        t0 = time.perf_counter_ns()
        ok = shrincs_verify(msg, sig, ctx, pk)
        t1 = time.perf_counter_ns()
        assert ok
        times_ns.append(t1 - t0)
    cnt = read_counter()
    times_ns.sort()
    med = statistics.median(times_ns)
    mean = statistics.mean(times_ns)
    p10 = times_ns[int(0.10 * n)]
    p90 = times_ns[int(0.90 * n)]
    compr_per_verify = cnt["compr"] / n
    calls_per_verify = cnt["calls"] / n
    sig_len = len(sig)
    print(f"[{label}] sig_len={sig_len} B  n={n}")
    print(f"  median={med/1e6:.3f} ms  mean={mean/1e6:.3f} ms  "
          f"min={times_ns[0]/1e6:.3f} ms  p10={p10/1e6:.3f} ms  p90={p90/1e6:.3f} ms")
    print(f"  median ns/byte = {med/sig_len:.1f}  mean ns/byte = {mean/sig_len:.1f}")
    print(f"  sha256 calls/verify = {calls_per_verify:.1f}  "
          f"compressions/verify = {compr_per_verify:.1f}")
    print(f"  spec-model compressions for this case: see meta (stateful 255..509, stateless <=2792)")
    return {
        "label": label, "sig_len": sig_len, "n": n,
        "median_ns": med, "mean_ns": mean, "min_ns": times_ns[0],
        "p10_ns": p10, "p90_ns": p90,
        "median_ns_per_byte": med / sig_len,
        "mean_ns_per_byte": mean / sig_len,
        "sha256_calls_per_verify": calls_per_verify,
        "compressions_per_verify": compr_per_verify,
    }


def main():
    print("== environment ==")
    print("python:", sys.version.split()[0])
    print("hashlib.sha256 backend: OpenSSL", hashlib.openssl_md_meth_names if hasattr(hashlib, "openssl_md_meth_names") else "?")
    print("shrincs-bip dir:", SHRINCS_BIP_DIR)
    print("meta STATEFUL verify compressions min/max:",
          meta.STATEFUL.verify_compressions_min(), meta.STATEFUL.verify_compressions_max())
    print("meta STATELESS verify compressions min/max:",
          meta.STATELESS.verify_compressions_min(), meta.STATELESS.verify_compressions_max())
    print("meta STATEFUL sig size depth1/depth255:",
          meta.STATEFUL.signature_size(1), meta.STATEFUL.signature_size(255))
    print()

    seed = os.urandom(48)
    structure = bytes([FXMSS_SHAPE_UNBALANCED, 255])
    t0 = time.perf_counter()
    kp = shrincs_keygen(seed, structure)
    t1 = time.perf_counter()
    assert not isinstance(kp, Err), kp
    sk, pk = kp
    print(f"keygen (fresh os.urandom seed, UXMSS depth 255): {t1-t0:.1f} s  "
          f"sk={len(sk)} B pk={len(pk)} B")
    print()

    results = {}

    # --- stateful, smallest (depth 1) ---
    t0 = time.perf_counter()
    sig = shrincs_sign(MESSAGE, CTX, sk, 0, None)
    t1 = time.perf_counter()
    assert not isinstance(sig, Err), sig
    print(f"stateful sign state_ctr=0: {t1-t0:.2f} s  sig_len={len(sig)} B (expect 548)")
    assert len(sig) == 548, len(sig)
    results["stateful_min"] = bench_verify(pk, MESSAGE, sig, CTX, 200, "stateful-min depth1")
    print()

    # --- stateful, largest (depth 255) ---
    t0 = time.perf_counter()
    sig_max = shrincs_sign(MESSAGE, CTX, sk, 255, None)
    t1 = time.perf_counter()
    assert not isinstance(sig_max, Err), sig_max
    print(f"stateful sign state_ctr=255: {t1-t0:.2f} s  sig_len={len(sig_max)} B (expect 4619)")
    assert len(sig_max) == 4619, len(sig_max)
    results["stateful_max"] = bench_verify(pk, MESSAGE, sig_max, CTX, 50, "stateful-max depth255")
    print()

    # --- stateless (worst signer-chosen case: 5777 B) ---
    t0 = time.perf_counter()
    sig_sl = shrincs_sign(MESSAGE, CTX, sk, None, None)
    t1 = time.perf_counter()
    assert not isinstance(sig_sl, Err), sig_sl
    print(f"stateless sign state_ctr=None: {t1-t0:.2f} s  sig_len={len(sig_sl)} B (expect 5777)")
    assert len(sig_sl) == 5777, len(sig_sl)
    results["stateless"] = bench_verify(pk, MESSAGE, sig_sl, CTX, 100, "stateless")
    print()

    # --- SHA-256 throughput calibration (hashlib, this machine) ---
    print("== SHA-256 throughput calibration (hashlib / OpenSSL, single thread) ==")
    calib = {}
    for size, iters in ((64, 200_000), (128, 200_000), (1024, 20_000)):
        data = os.urandom(size)
        t0 = time.perf_counter_ns()
        for _ in range(iters):
            hashlib.sha256(data).digest()
        t1 = time.perf_counter_ns()
        ns_per_call = (t1 - t0) / iters
        compr = size // 64 + (1 if size % 64 < 56 else 2)
        print(f"  input {size:5d} B: {ns_per_call:8.1f} ns/call "
              f"({compr} compression(s)) -> {ns_per_call/compr:7.1f} ns/compression")
        calib[f"input_{size}B_ns_per_call"] = ns_per_call
        calib[f"input_{size}B_ns_per_compression"] = ns_per_call / compr
    big = os.urandom(1 << 20)
    t0 = time.perf_counter()
    reps = 200
    for _ in range(reps):
        hashlib.sha256(big).digest()
    t1 = time.perf_counter()
    gbps = reps * (1 << 20) / (t1 - t0) / 1e9
    print(f"  1 MiB blocks: {gbps:.2f} GB/s  ({(t1-t0)/reps*1e3:.2f} ms per 1 MiB)")
    calib["large_block_GB_per_s"] = gbps
    print()

    out = {"results": results, "calibration": calib}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "bench_shrincs_results.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("wrote bench_shrincs_results.json")
    print("DONE")


if __name__ == "__main__":
    main()
