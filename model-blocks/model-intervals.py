#!/usr/bin/env python3
"""Model (c): SHORTER BLOCK INTERVALS for a SHRINCS-era Bitcoin.
Bounty: "Benchmark bigger blocks vs shorter block intervals for a SHRINCS-era
Bitcoin (Pathways case tradeoffs)", AIBTC mxgw3doj4cfdb83c3a4a.

Sources:
- Propagation: Decker & Wattenhofer, "Information Propagation in the Bitcoin
  Network" (IEEE P2P 2013): median 6.5 s, mean 12.6 s, 95th pct ~40 s
  (10,000+ blocks, pre-compact-blocks). KIT DSN Bitcoin Network Monitor
  (Karlsruhe Institute of Technology, via LearnBitcoin summary, Oct 2026):
  half of peer announcements within ~0.8 s of the first, 90% within ~2.5 s,
  slowest 1% >10 s. ACM SAC 2022 revisit (Decker-Wattenhofer methodology,
  DOI 10.1145/3477314.3507003): majority of peers learn of a block within
  1 s on BTC/BCH/LTC/DOGE. Compact blocks: BIP 152 (Corallo, Core 0.13,
  Aug 2016).
- Selfish mining: Eyal & Sirer, "Majority Is Not Enough: Bitcoin Mining Is
  Vulnerable" (arXiv:1311.0243, Nov 2013; FC 2014). Threshold
  alpha > (1-gamma)/(3-2*gamma); gamma = fraction of honest miners who
  build on the attacker's block in a tie.
- Issuance: Bitcoin Core src/validation.cpp GetBlockSubsidy (50 BTC genesis,
  halving every 210,000 blocks); 21M cap from the geometric series.
  Difficulty: src/pow.cpp CalculateNextWorkRequired, retarget every 2,016
  blocks, nPowTargetTimespan 14 days (chainparams.cpp).
- Timelocks: BIP 65 (CLTV, activated block 388,381, Dec 2015), BIP 68
  (relative locktime via nSequence, 512-s time units), BIP 112 (CSV),
  BIP 113 (median-time-past, activated block 419,328, Jul 2016);
  nLockTime threshold 500,000,000 (height vs Unix time).
"""
import math

INTERVALS = [600, 300, 120, 60]  # seconds
BLOCKS_YEAR = {T: 365.25 * 86400 / T for T in INTERVALS}

print("=== (1) STALE / ORPHAN-BLOCK RATE ===")
print("DERIVATION: mining is a Poisson process with rate 1/T blocks/s. A")
print("block mined while the previous block is still propagating (duration")
print("t_prop) builds on a stale parent and is orphaned. P(stale) = P(at")
print("least one block arrival in t_prop) = 1 - exp(-t_prop/T). This is the")
print("standard Decker-Wattenhofer approximation; it ignores topology and")
print("assumes a single global propagation delay. Central t_prop = 2.5 s")
print("(KIT Oct 2026 90th percentile); sensitivity at 0.8 s (KIT median) and")
print("10 s (KIT slowest 1%). Pre-compact-block 2013 median was 6.5 s.")
for T in INTERVALS:
    row = []
    for tp in (0.8, 2.5, 10.0):
        row.append(1 - math.exp(-tp / T))
    stale_central = row[1]
    stale_per_day = stale_central * (86400 / T)
    print(f"T={T:3d}s ({T//60} min): stale  t_prop=0.8s {row[0]*100:6.2f}% | "
          f"2.5s {row[1]*100:6.2f}% | 10s {row[2]*100:6.2f}%  -> "
          f"~{stale_per_day:6.1f} stale blocks/day at 2.5 s")
print("Reading: at 1-min intervals even the central 2.5 s propagation gives")
print("a ~4% stale rate -- ~10x today's ~0.4%; at 10 s propagation it is")
print("~15%. Stale rate, not validation, is the first cost of short intervals.")

print("\n=== (2) SELFISH-MINING PROFITABILITY THRESHOLD (Eyal-Sirer) ===")
print("Formula (Eyal & Sirer 2013, arXiv:1311.0243): selfish mining is")
print("profitable when alpha > (1-gamma)/(3-2*gamma), where alpha = attacker")
print("hashrate share, gamma = fraction of honest miners that mine on the")
print("attacker's block when a tie is announced. gamma=0: alpha > 1/3.")
print("gamma=1 (attacker always wins ties): profitable at any alpha > 0.")
print("The paper's countermeasure (random tie-breaking) would raise the")
print("gamma=0 threshold toward 1/4; Bitcoin Core still prefers first-seen,")
print("so it is NOT deployed -- threshold stays 1/3 at gamma=0.")
for gamma in (0.0, 0.25, 0.5, 0.75, 1.0):
    thr = (1 - gamma) / (3 - 2 * gamma) if gamma < 1 else 0.0
    print(f"  gamma={gamma:.2f}: threshold alpha > {thr*100:.1f}%")
print("How stale rate shifts it (APPROXIMATION, labelled, not in Eyal-Sirer):")
print("a stale rate s orphans honest blocks at rate s, which hands the")
print("attacker tie-wins it did not earn: gamma_eff ~= gamma + (1-gamma)*s.")
print("At gamma=0 with the central 2.5 s propagation:")
for T in INTERVALS:
    s = 1 - math.exp(-2.5 / T)
    gamma_eff = s  # gamma=0 -> gamma_eff = s
    thr = (1 - gamma_eff) / (3 - 2 * gamma_eff)
    print(f"  T={T:3d}s: stale {s*100:5.2f}% -> gamma_eff {gamma_eff:.4f} "
          f"-> threshold alpha > {thr*100:.1f}% (vs 33.3% at T=600 s, s~0)")
print("Note: this approximation only counts the tie-break channel. Shorter")
print("intervals ALSO raise the attacker's absolute orphaning power (more")
print("blocks per unit time to withhold) and shrink the window for honest")
print("coordination; the true threshold falls further. Treat the numbers")
print("above as an upper bound on the threshold, i.e. optimistic for defence.")

print("\n=== (3) EXTRA DATA PER YEAR vs 10-MIN BASELINE ===")
print("Headers are 80 B/block regardless of weight. Per-block fixed overhead")
print("assumed: 80 B header + ~3 B tx-count varint + ~200 B coinbase tx")
print("(ASSUMPTION: coinbase ~200 B serialized) = 283 B/block. Transaction")
print("payload is EXCLUDED here (unchanged at fixed 4M WU limit).")
base_blocks = BLOCKS_YEAR[600]
for T in INTERVALS:
    n = BLOCKS_YEAR[T]
    hdr = n * 80 / 1e6
    overhead = n * 283 / 1e6
    print(f"T={T:3d}s: {n:9.0f} blocks/year -> headers {hdr:7.2f} MB/year "
          f"(+{hdr - base_blocks*80/1e6:6.2f} vs baseline), fixed overhead "
          f"{overhead:7.2f} MB/year (+{overhead - base_blocks*283/1e6:6.2f})")
print("Headers alone: 4.2 MB/year at 10 min -> 42.1 MB/year at 1 min.")
print("That is small in absolute terms; the cost that matters is not bytes")
print("but block-processing frequency (validation, UTXO flushes, peer gossip)")
print("and the stale-rate / security effects in (1)-(2).")

print("\n=== (4) WHAT MUST CHANGE: ISSUANCE, DIFFICULTY, TIMELOCKS ===")
print("-- Issuance (21M cap, subsidy halving every 210,000 blocks) --")
print("Consensus rule (Bitcoin Core src/validation.cpp GetBlockSubsidy):")
print("subsidy starts 50 BTC, halves every 210,000 blocks; the 21M cap is")
print("the sum of the geometric series. The rule counts BLOCKS, not time.")
for T in INTERVALS:
    years_to_issue = 210_000 * 33 / (365.25 * 86400 / T) / 1  # ~33 halvings
    print(f"  T={T:3d}s: 210,000-block halvings arrive every "
          f"{210_000*T/86400/365.25:.2f} years; full 21M issued in "
          f"~{years_to_issue:.1f} years (vs ~132 years at 10 min)")
print("  To preserve the issuance SCHEDULE at 1-min intervals, EITHER the")
print("  halving interval must scale x10 in blocks (2,100,000 blocks per")
print("  halving) OR the per-block subsidy must be divided by 10. Either is")
print("  a consensus change to the monetary policy -- the most political part")
print("  of a shorter-interval fork. Doing nothing issues all 21M by ~2040.")
print("-- Difficulty adjustment (retarget every 2,016 blocks) --")
print("Consensus rule (src/pow.cpp CalculateNextWorkRequired, chainparams):")
print("difficulty retargets every 2,016 blocks; nPowTargetTimespan = 14 days")
print("at 10-min intervals. The rule counts BLOCKS, not time.")
for T in INTERVALS:
    print(f"  T={T:3d}s: 2,016 blocks = {2016*T/86400:.2f} days between "
          f"retargets (vs 14.0 days at 10 min)")
print("  To keep a 2-week retarget cadence at 1-min intervals the window")
print("  must become 20,160 blocks. Side effect of NOT changing it: the")
print("  network re-targets 10x more often, so difficulty tracks hashrate")
print("  swings faster (less lag, more jitter); the 2016-block window also")
print("  becomes a much shorter sampling window for the same hashrate noise.")
print("-- Block-height timelocks (BIP 65 / 68 / 112 / 113) --")
print("nLockTime threshold 500,000,000: values below are BLOCK HEIGHTS, at or")
print("above are Unix timestamps (compared against median-time-past of the")
print("last 11 blocks, BIP 113). BIP 65 CLTV: absolute height/time lock in")
print("script. BIP 68: relative lock in nSequence, in blocks OR in 512-s")
print("units (16-bit value, max 65,535). BIP 112 CSV: script-level relative")
print("lock enforcing the BIP 68 value.")
print("TIME-based locks are unaffected in wall-clock terms. HEIGHT-based locks")
print("tick 10x faster at 1-min intervals -- every existing height-locked")
print("contract unlocks 10x earlier in wall time than its author intended:")
for locks in (144, 1008, 65535):
    wall = {T: locks * T / 3600 for T in INTERVALS}
    print(f"  {locks:5d} blocks: " + " | ".join(
        f"T={T}s {wall[T]:7.2f} h" for T in INTERVALS) +
        ("  <- Lightning-style CSV delay (144 blocks ~1 day today)"
         if locks == 144 else
         "  <- BIP-68 maximum (65,535 blocks)" if locks == 65535 else ""))
print("  Concrete breaks if heights are not rescaled x10: Lightning channel")
print("  CSV delays (commonly 144 blocks) shrink from ~1 day to ~2.4 hours")
print("  of dispute time; BIP-68 max relative lock shrinks from ~455 days to")
print("  ~45 days; any vault / inheritance / escrow contract written in")
print("  blocks matures early. Time-based BIP-68 locks (512-s units, max")
print("  65,535 x 512 s = ~388 days) keep their wall-clock meaning and are")
print("  the safe encoding under an interval change. Median-time-past (BIP")
print("  113) also compresses: its 11-block window covers ~110 min today,")
print("  ~11 min at 1-min intervals, weakening MTP as a timestamp-sanity")
print("  filter (timewarp sensitivity rises).")
print("-- Confirmation latency (for reference) --")
for T in INTERVALS:
    print(f"  T={T:3d}s: 1 confirmation ~{T/60:.0f} min mean, "
          f"6 confirmations ~{6*T/60:.0f} min mean (vs 60 min at 10 min)")
