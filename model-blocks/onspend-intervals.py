#!/usr/bin/env python3
"""Extension of onspend-check.py: ON-SPEND TIMING at shorter block intervals.
Bounty: "Benchmark bigger blocks vs shorter block intervals for a SHRINCS-era
Bitcoin (Pathways case tradeoffs)", AIBTC mxgw3doj4cfdb83c3a4a.

This file REUSES the verified derivation in ../onspend-check.py (do not
overwrite that file): arXiv:2612.13694 (Khattar et al., 8 Dec 2026), Table 1
model P = exp(-t/T) with t = post-key attack latency (21 s new, 292 s prior
best) and T = mean block interval. Sections (1)-(3) below are a verbatim
reproduction of the original script's core numbers (re-run, not re-typed);
sections (4)-(7) are the new extension: second-block confirmation, the
Jakob-post figure check, and the LTC/DOGE cross-check.

DERIVATION -- second-block confirmation (new, own work):
  Block arrivals are a Poisson process with rate 1/T. Let N(t) be the number
  of blocks arriving in the interval [0, t] after the victim tx is broadcast.
  The attacker wins iff the key is recovered before the block that confirms
  the victim tx is mined.
  - Next-block confirmation: deadline = arrival time of the 1st block.
    P(win) = P(N(t) = 0) = exp(-t/T).  (the paper's model)
  - Second-block confirmation: the tx is NOT in the next block (e.g. it
    arrives just after a block, or pays a fee that only clears in the
    following block), so the deadline is the arrival time of the 2nd block.
    P(win) = P(N(t) <= 1) = P(N=0) + P(N=1)
           = exp(-lambda) + lambda*exp(-lambda) = exp(-lambda)*(1+lambda),
    with lambda = t/T.  (Poisson pmf: P(N=k) = lambda^k exp(-lambda)/k!)
  Note the second-block figure is an UPPER bound on attacker success for a
  tx that confirms in the second block: it assumes the attacker keeps the
  full window (no fee-bump race, no inclusion friction -- same caveats as
  in on-spend-quantum-check.md section b).
"""
import math

# --- (1)-(3): reproduction of onspend-check.py core numbers -----------------
print("=== (1) WPA cost and latency (reproduced from onspend-check.py) ===")
C_PA = 1.20e6
C_WPA = 3 * 2**16 + C_PA
t_wpa = C_WPA * 15e-6
print(f"C_WPA = 3*2^16 + 1.20e6 = {C_WPA:,.0f} Toffoli; "
      f"t_WPA = {t_wpa:.2f} s (paper: ~21 s)")
print(f"prior best: 14 WPAs x {t_wpa:.2f} = {14*t_wpa:.1f} s (paper: 292 s)")

print("\n=== (2) Table 1 reproduction at T=600 s (paper's model) ===")
for t in (292, 292 / 14, 21):
    print(f"t={t:7.2f}s  P(next block) = {math.exp(-t/600)*100:5.1f}%   "
          f"(paper: t=292 -> 61.4%, t=21 -> 96.6%)")

print("\n=== (3) Sensitivity, BTC T=600 s (paper's model) ===")
for t in (21, 60, 120, 272, 292, 600, 1200, 2100):
    print(f"t={t:5d} s: P = {math.exp(-t/600)*100:5.1f}%")

# --- (4): the new tables -----------------------------------------------------
def p_next(t, T):
    return math.exp(-t / T)

def p_second(t, T):
    lam = t / T
    return math.exp(-lam) * (1 + lam)

INTERVALS = (600, 300, 120, 60)
ATTACKS = (21, 292)

print("\n=== (4) NEXT-BLOCK vs SECOND-BLOCK confirmation, all intervals ===")
print("P_next   = exp(-t/T)                 (paper's model)")
print("P_second = exp(-t/T)*(1 + t/T)      (derived above: P(N(t) <= 1))")
for t in ATTACKS:
    print(f"-- attack latency t = {t} s --")
    for T in INTERVALS:
        print(f"  T={T:3d}s ({T//60:2d} min): P_next   = {p_next(t, T)*100:6.2f}%  "
              f"| P_second = {p_second(t, T)*100:6.2f}%")
print("Reading: at 10-min blocks the new 21 s attack already wins 96.6% of")
print("next-block races; shortening the interval to 1 min cuts that to")
print("70.5% -- but if the tx only confirms in the SECOND block, the attacker")
print("is back to 95.1% even at 1-min intervals. Shorter intervals help only")
print("txs that confirm in the very next block.")

print("\n=== (5) CHECK: Jakob post figures 70.5% and 95.1% at 1-min blocks ===")
print("Hypothesis H1: 70.5% = P_next(t=21, T=60) = exp(-21/60).")
print(f"  exp(-21/60) = {math.exp(-21/60)*100:.2f}%  -> "
      f"{'MATCHES 70.5%' if abs(math.exp(-21/60)*100 - 70.5) < 0.05 else 'no match'}")
print("Hypothesis H2: 95.1% = P_second(t=21, T=60) = exp(-21/60)*(1+21/60).")
print(f"  exp(-0.35)*1.35 = {p_second(21, 60)*100:.2f}%  -> "
      f"{'MATCHES 95.1%' if abs(p_second(21, 60)*100 - 95.1) < 0.05 else 'no match'}")
print("Exhaustive check: every (t, T, model) combination vs both figures:")
targets = (70.5, 95.1)
found = []
for t in (21, 292):
    for T in INTERVALS:
        for name, fn in (("next", p_next), ("second", p_second)):
            v = fn(t, T) * 100
            for tgt in targets:
                if abs(v - tgt) < 0.05:
                    found.append((tgt, t, T, name, v))
                    print(f"  {tgt}% = t={t}s, T={T}s, {name}-block model "
                          f"({v:.2f}%)")
print("Other near-misses (within 1 pp) for 95.1%:")
for t in (21, 292):
    for T in INTERVALS:
        for name, fn in (("next", p_next), ("second", p_second)):
            v = fn(t, T) * 100
            if abs(v - 95.1) < 1.0 and (95.1, t, T, name, v) not in [
                    (a, b, c, d, e) for (a, b, c, d, e) in found]:
                print(f"  t={t}s, T={T}s, {name}: {v:.2f}%")
print("VERDICT: both post figures REPRODUCE exactly under one consistent")
print("reading -- t = 21 s (the paper's new latency), T = 60 s (1-min blocks):")
print("70.5% is the NEXT-block figure and 95.1% is the SECOND-block figure.")
print("Note: 70.5% is also the paper's own DOGE row (T=60 s, t=21 s, Table 1:")
print("70.6% with the paper's truncation) -- the post's 'one-minute blocks'")
print("number is the same arithmetic as DOGE's row. No other (t, T, model)")
print("combination in the table yields either figure.")

print("\n=== (6) Same tables for the paper's other chains (cross-check) ===")
print("LTC T=150 s, DOGE T=60 s (paper Table 1 rows, extended to 2nd block):")
for name, T in (("LTC", 150), ("DOGE", 60)):
    for t in ATTACKS:
        print(f"  {name} T={T:3d}s t={t:3d}s: P_next = {p_next(t, T)*100:6.2f}% "
              f"| P_second = {p_second(t, T)*100:6.2f}%")
print("Paper Table 1 check: LTC t=292 -> 14.2% (recomputed "
      f"{p_next(292, 150)*100:.1f}%), t=21 -> 87.0% (recomputed "
      f"{p_next(21, 150)*100:.1f}%); DOGE t=292 -> 0.8% (recomputed "
      f"{p_next(292, 60)*100:.1f}%), t=21 -> 70.6% (recomputed "
      f"{p_next(21, 60)*100:.1f}%). All reproduce to <=0.1 pp.")

print("\n=== (7) What shortening the interval buys, and what it does not ===")
print("Attacker success (next-block, t=21 s): 600 s 96.6% -> 300 s 93.2% ->")
print(f"120 s {p_next(21,120)*100:.1f}% -> 60 s {p_next(21,60)*100:.1f}%. "
      "Halving the interval from 10 to 5 min buys only 3.4 pp; going to")
print("1 min buys 26 pp -- but ONLY for next-block txs. For second-block txs")
print(f"the 1-min figure is still {p_second(21,60)*100:.1f}%. And for the prior")
print(f"292 s attack, 1-min next-block success is {p_next(292,60)*100:.2f}% --")
print("shorter intervals DO crush the slow attack. The policy conclusion is")
print("asymmetric: interval shortening defends against slow attackers and")
print("barely dents a 21 s attacker unless confirmation is next-block.")
print("Caveats (from on-spend-quantum-check.md): the model assumes the victim")
print("tx is next-block-includable (fee high enough); a low-fee tx that waits")
print("D seconds hands the attacker P ~= 1 for t <= D. Post-processing")
print("success >=99% multiplies every figure by ~0.99 (immaterial).")
