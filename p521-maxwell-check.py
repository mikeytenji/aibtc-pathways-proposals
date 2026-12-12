#!/usr/bin/env python3
"""p521-maxwell-check.py — own arithmetic for AIBTC bounty mxjzxbv639c2ec9322c6.
Tests Gregory Maxwell's Hashcover claims (Delving t/3559 #12):
  P-521 ~2x secp256k1, hybrid ~3x, stateless SHRINCS ~29x P-521 / ~20x hybrid,
  "completing migration 20 times slower" without P-521.
Conventions (same as our shrincs-blocks-vs-intervals.md): witness 1 WU/B,
non-witness 4 WU/B; fixed tx overhead 10 B non-witness; input base 41 B;
P2MR output 43 B. P2MR leaf depth 1 (main leaf + fallback leaf):
control block 1 + 32 = 33 B. Raw fixed-size signatures (+1 sighash byte
for ECC schemes, as BIP-340); DER variant shown for P-521.
Sources: BIP-360 (P2MR), SHRINCS spec (548 / 4,619 / 5,777 B sigs, 48 B pk),
Galaxy Research 2026-12-04 (159.6M UTXOs, 17.1M >= 0.01 BTC = 99.6% of BTC,
~7.5 tx/s 90-day average), duncan0k census via Optech #434 (35.6% exposed).
"""
import math

# ---------- (a) sizes ----------
# scheme: (sig_bytes_on_wire_incl_sighash, pubkey_bytes_in_script)
SCHEMES = {
    "secp256k1 Schnorr":      (65,   32),   # 64 B sig + sighash; x-only key
    "P-521 (raw r||s)":       (133,  67),   # 132 B sig + sighash; compressed point
    "P-521 (DER, typical)":   (140,  67),   # ~139 B DER + sighash
    "P-521+k1 hybrid (raw)":  (198,  99),   # both sigs; both keys in script
    "SHRINCS stateful min":   (548,  48),
    "SHRINCS stateful max":   (4619, 48),
    "SHRINCS stateless":      (5777, 48),
}
def varint(n): return 1 if n < 253 else 3
def leaf_script(pk_bytes, hybrid=False):
    # <key> OP_CHECKSIG ; hybrid: <k1> OP_CHECKSIGVERIFY <p521> OP_CHECKSIG
    if hybrid: return (1+32+1) + (1+67+1)
    return varint(pk_bytes) + pk_bytes + 1
def witness_bytes(sig, pk, hybrid=False, depth=1):
    items = []
    if hybrid: items += [65, 133]          # two signature stack items
    else: items += [sig]
    items += [leaf_script(pk, hybrid), 1 + 32*depth]  # script, control block
    return 1 + sum(varint(i) + i for i in items)      # + item count byte
def spend_vb(sig, pk, hybrid=False, n_out=2):
    wu = 40 + 164 + n_out*172 + witness_bytes(sig, pk, hybrid)
    return wu / 4
def marginal_input_vb(sig, pk, hybrid=False):
    # cost of one more input in a batched tx (no tx overhead, no output)
    return (164 + witness_bytes(sig, pk, hybrid)) / 4

print("== (a) P2MR single-key leaf, depth 1 ==")
print(f"{'scheme':26s} {'sig+key B':>9s} {'wit B':>6s} {'1in1out vB':>10s} {'1in2out vB':>10s} {'marginal in vB':>14s}")
rows = {}
for name, (sig, pk) in SCHEMES.items():
    hyb = "hybrid" in name
    rows[name] = (spend_vb(sig, pk, hyb, 1), spend_vb(sig, pk, hyb, 2),
                  marginal_input_vb(sig, pk, hyb))
    print(f"{name:26s} {sig-1+pk:9d} {witness_bytes(sig,pk,hyb):6d} "
          f"{rows[name][0]:10.2f} {rows[name][1]:10.2f} {rows[name][2]:14.2f}")
k1, p521, hyb, stl = (rows["secp256k1 Schnorr"], rows["P-521 (raw r||s)"],
                      rows["P-521+k1 hybrid (raw)"], rows["SHRINCS stateless"])
print("\nMaxwell ratio check (sig+key bytes, his basis):")
print(f"  P-521/k1        = {(132+67)/(64+32):.2f}x   (claim ~2x)")
print(f"  hybrid/k1       = {(132+64+67+32)/(64+32):.2f}x   (claim ~3x)")
print(f"  stateless/P-521 = {(5777+48)/(132+67):.2f}x   (claim ~29x)")
print(f"  stateless/hyb   = {(5777+48)/(132+64+67+32):.2f}x   (claim ~20x)")
print("Same comparisons as 1-in-2-out spend vbytes (what blocks price):")
print(f"  P-521/k1 {p521[1]/k1[1]:.2f}x | hybrid/k1 {hyb[1]/k1[1]:.2f}x | "
      f"stateless/P-521 {stl[1]/p521[1]:.2f}x | stateless/hybrid {stl[1]/hyb[1]:.2f}x")
print("As marginal (batched) input vbytes:")
print(f"  stateless/P-521 {stl[2]/p521[2]:.2f}x | stateless/hybrid {stl[2]/hyb[2]:.2f}x | "
      f"stateless/k1 {stl[2]/k1[2]:.2f}x")

# ---------- (b) capacity ----------
print("\n== (b) capacity / migration ==")
VB_DAY = 144 * 1_000_000            # 4M WU/block -> 1M vB/block, 144/day
UTXO_ALL, UTXO_BIG = 159.6e6, 17.1e6   # Galaxy 2026-12-04
# first migration move: spent UTXO is pre-PQ (old key), new output 43 B.
# marginal old-key input (P2TR key-path): 164 WU base + witness (1 + 1+65)
old_in_vb = (164 + 67) / 4
mig_vb_per_utxo = old_in_vb + 43    # + one P2MR output
print(f"first-migration cost per UTXO (old-key input + P2MR output): {mig_vb_per_utxo:.2f} vB, leaf-independent")
for n, label in [(UTXO_ALL, "all 159.6M"), (UTXO_BIG, ">=0.01 BTC 17.1M")]:
    for share in (0.10, 0.25, 0.50, 1.00):
        days = n * mig_vb_per_utxo / (VB_DAY * share)
        print(f"  migrate {label:16s} at {share:4.0%} of block space: {days:8.1f} days")
# ongoing traffic: today's volume forced into each scheme
TX_DAY = 7.5 * 86400               # Galaxy 90-day avg tx/s
print(f"\nongoing traffic today ~{TX_DAY:,.0f} tx/day; if every payment were 1-in-2-out in scheme X:")
for name in ["secp256k1 Schnorr", "P-521 (raw r||s)", "P-521+k1 hybrid (raw)",
             "SHRINCS stateful min", "SHRINCS stateless"]:
    need = TX_DAY * rows[name][1] / VB_DAY
    print(f"  {name:26s} needs {need:6.2f}x ALL block space")
# crowding-out: ongoing payments keep k1-era count but pay scheme size;
# migration gets what is left. Ongoing = 500k payments/day (stated assumption).
print("\ncrowding-out: 500k ongoing payments/day (1-in-2-out) + migration of 159.6M UTXOs")
for name in ["P-521 (raw r||s)", "P-521+k1 hybrid (raw)", "SHRINCS stateful min", "SHRINCS stateless"]:
    ongoing = 500_000 * rows[name][1]
    left = VB_DAY - ongoing
    if left <= 0:
        print(f"  ongoing={name:26s} {ongoing/VB_DAY:.2f}x block space -> migration starves (fees ration both)")
    else:
        days = UTXO_ALL * mig_vb_per_utxo / left
        print(f"  ongoing={name:26s} {ongoing/VB_DAY:.2f}x block space -> migration done in {days:.0f} days")
# adoption crossover: what fraction f of ongoing payments stateless (rest P-521)
# makes total ongoing demand = 100% of block space at 500k payments/day?
a, b_ = rows["P-521 (raw r||s)"][1], rows["SHRINCS stateless"][1]
f = (VB_DAY/500_000 - a) / (b_ - a)
print(f"\nstateless share of 500k payments/day that saturates all block space (rest P-521): {f:.1%}")
# double migration: Hashcover first (stateless), P-521 later -> second hop
print("\ndouble migration (migrate to stateless now, re-migrate to P-521 later):")
extra = stl[2] - p521[2]
for n, label in [(UTXO_BIG, "17.1M >=0.01 BTC"), (UTXO_ALL, "159.6M all")]:
    print(f"  {label}: second hop costs {n*stl[2]/VB_DAY:.1f} full-block days "
          f"(extra vs having P-521 first time: {n*extra/VB_DAY:.1f} days)")

# ---------- (c) small outputs ----------
print("\n== (c) small outputs: fee > output value thresholds (sats) ==")
print(f"{'scheme':26s} " + " ".join(f"{r:>12s}" for r in
      ["10 sat/vB", "50 sat/vB", "200 sat/vB"]) + "   (1-in-1-out spend)")
for name in SCHEMES:
    v = rows[name][0]
    print(f"{name:26s} " + " ".join(f"{v*r:12,.0f}" for r in (10, 50, 200)))
print(f"{'':26s} " + " ".join(f"{r:>12s}" for r in
      ["10 sat/vB", "50 sat/vB", "200 sat/vB"]) + "   (marginal batched input)")
for name in SCHEMES:
    v = rows[name][2]
    print(f"{name:26s} " + " ".join(f"{v*r:12,.0f}" for r in (10, 50, 200)))
print("\nGalaxy buckets: 159.6M UTXOs; 17.1M hold >=0.01 BTC (1,000,000 sats) = 99.6% of BTC;")
print(f"so 142.5M UTXOs hold <0.01 BTC, together ~0.4% of ~20.1M BTC = ~{0.004*20.1e6:,.0f} BTC.")
print("Even stateless at 200 sat/vB (1-in-1-out) costs < 1,000,000 sats, so the >=0.01 BTC")
print("bucket is never stranded by fees alone; the stranded set lives inside the 142.5M.")
