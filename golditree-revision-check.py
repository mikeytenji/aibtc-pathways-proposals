#!/usr/bin/env python3
"""golditree-revision-check.py -- arithmetic for the 16 Dec 2026 revisions to
interactions.md, p521-maxwell-20x-check.md and secp384k1-hybrid.md.

New material priced here (both post-date every filing in this repo):
  * Golditree (Orlovsky, bitcoindev 2026-12-14): P2ST SegWit-v2 outputs
    (OP_2 <32-byte root>, "Replaces: 360"), Decaf448 Schnorr (56 B key,
    112 B sig, ~223-bit classical), LeafScript sigops 50/100, 520 B stack
    cap restored pre-decode, BIP-8 deployment (13 x 2016 signalling +
    26208-block minimum post-timeout wait), stage-2 "Hashgrind" ~2 KB
    stateless claim ~6 months later.
  * SHRINCS numbered BIP 363 (assigned 2026-12-15, PR bitcoin/bips#2407,
    spec v0.2.0 dated 2026-12-10): stateful sig max 4,615 B (was 4,619 B
    in the August draft this repo priced), stateless 5,777 B, pk 48 B.

Conventions identical to p521-maxwell-check.py: witness 1 WU/B,
non-witness 4 WU/B, tx overhead 10 B, input base 41 B, output 43 B
(P2MR and P2ST outputs are both OP_2 <32 B> = 34 B scriptPubKey,
43 B with value+length). ECC sigs carry +1 sighash byte (BIP-340 style);
Decaf448 LeafScript sighash byte is an assumption, stated in the docs --
dropping it moves every Decaf448 figure by 0.25 vB.
"""
import math

def varint(n):
    return 1 if n < 253 else 3

def witness(items):
    return 1 + sum(varint(i) + i for i in items)

def spend_vb(wit, n_out=2):
    return (40 + 164 + n_out * 172 + wit) / 4

def marginal_vb(wit):
    return (164 + wit) / 4

def p2mr_wit(sig, pk):
    # depth-1 leaf: [sig, <key> OP_CHECKSIG, control block 1+32]
    return witness([sig, varint(pk) + pk + 1, 33])

def p2st_wit(sig, pk):
    # single leaf: [sig, merkle_path (empty), <key> OP_CHECK448SIG]
    return witness([sig, 0, varint(pk) + pk + 1])

ROWS = [
    ("secp256k1 Schnorr, P2MR d1", p2mr_wit(65, 32)),
    ("Decaf448, P2ST single-leaf", p2st_wit(113, 56)),
    ("Decaf448, P2MR d1 (hypothetical leaf)", p2mr_wit(113, 56)),
    ("Finney-384, P2MR d1", p2mr_wit(97, 49)),
    ("P-521 raw, P2MR d1", p2mr_wit(133, 67)),
    ("SHRINCS stateful min 548, P2MR d1", p2mr_wit(548, 48)),
    ("SHRINCS stateful max 4615 (BIP363), P2MR d1", p2mr_wit(4615, 48)),
    ("SHRINCS stateful max 4619 (Aug draft), P2MR d1", p2mr_wit(4619, 48)),
    ("SHRINCS stateless 5777, P2MR d1", p2mr_wit(5777, 48)),
]
print("== spend sizes (1-in, witness 1 WU/B, non-witness 4 WU/B) ==")
vals = {}
for name, wit in ROWS:
    vals[name] = (wit, spend_vb(wit, 1), spend_vb(wit, 2), marginal_vb(wit))
    print(f"{name:46s} wit {wit:5d} B  1in1out {spend_vb(wit,1):8.2f} vB  "
          f"1in2out {spend_vb(wit,2):8.2f} vB  marginal {marginal_vb(wit):8.2f} vB")

k1 = vals["secp256k1 Schnorr, P2MR d1"]
decaf = vals["Decaf448, P2ST single-leaf"]
decaf_mr = vals["Decaf448, P2MR d1 (hypothetical leaf)"]
finney = vals["Finney-384, P2MR d1"]
p521 = vals["P-521 raw, P2MR d1"]
stl = vals["SHRINCS stateless 5777, P2MR d1"]
print("\n== ratios ==")
print(f"stateless / Decaf448-P2ST   spend {stl[2]/decaf[2]:.2f}x  marginal {stl[3]/decaf[3]:.2f}x")
print(f"stateless / P-521           spend {stl[2]/p521[2]:.2f}x  marginal {stl[3]/p521[3]:.2f}x")
print(f"Decaf448-P2ST / k1          spend {decaf[2]/k1[2]:.3f}x")
print(f"Decaf448-P2MR / Finney-384  spend {decaf_mr[2]/finney[2]:.3f}x  marginal {decaf_mr[3]/finney[3]:.3f}x")
print(f"P2ST single-leaf saving vs P2MR d1 (same Decaf448 leaf): "
      f"{decaf_mr[0]-decaf[0]} witness B = {(decaf_mr[0]-decaf[0])/4:.2f} vB")
print(f"BIP363 max correction 4619->4615: {vals['SHRINCS stateful max 4619 (Aug draft), P2MR d1'][2] - vals['SHRINCS stateful max 4615 (BIP363), P2MR d1'][2]:.2f} vB on a 1in2out spend")

print("\n== crowding-out at 500,000 ongoing payments/day (144M vB/day) ==")
VB_DAY = 144 * 1_000_000
for name, v in [("k1", k1), ("Decaf448-P2ST", decaf), ("P-521", p521), ("stateless", stl)]:
    print(f"all-{name:14s} {500_000*v[2]/1e6:7.1f}M vB/day = {500_000*v[2]/VB_DAY*100:5.1f}% of block space")
# stateless share s saturating: 500k*((1-s)*rest + s*stl) = 144M
# (p521 doc's 6.5% is rest=P-521; same formula, other rests shown)
for rest_name, rest in [("k1", k1), ("Decaf448-P2ST", decaf), ("P-521", p521)]:
    s = (VB_DAY/500_000 - rest[2]) / (stl[2] - rest[2])
    print(f"stateless share saturating (rest {rest_name}): {s*100:.1f}%")
# Hashgrind SLINKS ~2 KB claim sensitivity: sig 2000 B, pk 48 B assumed
slinks_wit = p2mr_wit(2000, 48)
slinks = spend_vb(slinks_wit, 2)
s = (VB_DAY/500_000 - decaf[2]) / (stl[2] - decaf[2])
s2 = (VB_DAY/500_000 - decaf[2]) / (slinks - decaf[2])
print(f"SLINKS ~2KB claim (assumed pk 48 B): spend {slinks:.2f} vB, "
      f"saturating share {s2*100:.1f}% (vs {s*100:.1f}% at 5,777 B, rest Decaf448)")

print("\n== Golditree deployment arithmetic (BIP-8 as specified) ==")
sig_window = 13 * 2016
min_activation = sig_window + 26208
print(f"signalling window {sig_window} blocks = {sig_window/144:.0f} days")
print(f"earliest activation startheight+{min_activation} blocks = {min_activation/144:.0f} days "
      f"({min_activation/144/365.25:.2f} years) after signalling starts, even if 95% locks in period 1")
print(f"+ stage-2 Hashgrind ~6 months later => first PQ opcode >= "
      f"{min_activation/144 + 182:.0f} days after signalling starts")

print("\n== classical security / Shor scaling (group order ~2^446 Decaf448) ==")
for name, bits, field in [("secp256k1", 128, 256), ("Finney-384", 192, 384),
                          ("Decaf448", 223, 448), ("P-521", 260, 521)]:
    print(f"{name:12s} classical ~2^{bits}  Shor gate scaling vs k1 ~(n/256)^3 = {(field/256)**3:.2f}x")
print("naive 256-bit BIP32 tweak cap (kangaroo, related keys): ~2^128 for ANY curve above k1;")
print("wide tweak needed: >= 2*223 = 446 bits for Decaf448, >= 520 bits for P-521.")
print("Golditree util specifies 112-byte wide expansion for hierarchical derivation;")
print("Dec 7 design specifies no P-521 derivation (see p521 doc item e).")

print("\n== 520 B cap vs BIP 363 ==")
print(f"SHRINCS stateless sig 5777 B / 520 B cap = {5777/520:.1f} stack items minimum if chunked;")
print(f"stateful min 548 B also exceeds 520 B by {548-520} B; Decaf448 sig+key fit easily.")
