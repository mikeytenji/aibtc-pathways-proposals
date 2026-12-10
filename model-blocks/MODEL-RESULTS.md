# Bigger blocks vs shorter intervals for a SHRINCS-era Bitcoin — quantitative models

Bounty: "Benchmark bigger blocks vs shorter block intervals for a SHRINCS-era
Bitcoin (Pathways case tradeoffs)", AIBTC `mxgw3doj4cfdb83c3a4a`.
Modeling worker output only. No Lead filed, nothing signed or submitted.
All numbers are reproduced by the three scripts in this directory; run them
to regenerate `model-output.txt` (raw combined console output).

- `model-blocks.py` — model (b), bigger blocks.
- `model-intervals.py` — model (c), shorter intervals.
- `onspend-intervals.py` — model (d), on-spend timing (extends
  `../onspend-check.py`, which is not modified).

House inputs (from `../research/RESEARCH-BASE.md` and
`../proposals/tradeoffs.md` A10): block weight limit 4,000,000 WU; witness
1 WU/B, non-witness 4 WU/B; SHRINCS stateful sig 548 B / stateless 5,777 B;
SHRINCS verify 255–509 SHA-256 compressions (stateful), up to 2,792
(stateless); mailing-list per-input figures 948 WU stateful / 6,177 WU
stateless. The companion benchmark worker had **not** written
`bench-shrincs/BENCH-RESULTS.md` at the time of this work, so no measured
SHRINCS verify rate is used anywhere below — see "Estimated vs measured".

## 0. The two tx models, reconciled (read first)

| Spend (1 input) | 1-in/1-out (tradeoffs.md) | 1-in/2-out (this work, primary) | Jakob post (1-in/2-out) |
|---|---|---|---|
| P2TR key-path | 442 WU / 110.5 vB | **614 WU / 153.5 vB** | ~154 vB |
| P2MR + SHRINCS stateful | 1,160 WU / 290 vB | **1,332 WU / 333 vB** | ~298 vB |
| P2MR + ML-DSA-44 | 4,144 WU / 1,036 vB | **4,316 WU / 1,079 vB** | — |
| P2MR + SHRINCS stateless | 6,389 WU / 1,597 vB | **6,561 WU / 1,640 vB** | ~1,605 vB |
| P2MR + SLH-DSA-128s | 8,300 WU / 2,075 vB | 8,472 WU / 2,118 vB | — |

Arithmetic (shown byte-by-byte in the script): fixed non-witness 10 B
(version 4 + counts 2 + locktime 4) = 40 WU; input 41 B = 164 WU; output
43 B = 172 WU; P2TR key-path witness 66 B. The 1-in/1-out column reproduces
tradeoffs.md A10 **exactly** for all five rows. The post's P2TR figure
(~154 vB) also reproduces exactly. The post's SHRINCS figures are ~35 vB
(~140 WU) lower than the mailing-list model in *both* SHRINCS paths — a
script/control-block assumption difference, not an arithmetic error (a
minimal bottom-up witness count is ~147 WU below the mailing-list figure in
both paths; the residual is unexplained witness bytes in that model). All
capacity tables below use the mailing-list figures (conservative = larger);
using the post's figures would raise SHRINCS throughput ~10% (stateful) /
~2% (stateless). Nothing in the conclusions depends on which is used.

## (b) Bigger blocks

Payments are 1-in/2-out (payment + change); 1-in/1-out shown for cross-check.

### Payments per block / per second (600 s interval)

| Weight limit | All-stateful | All-stateless | 50/50 mix |
|---|---|---|---|
| 4M WU (today) | 3,003 / 5.00 tx/s | 609 / 1.01 tx/s | 1,013 / 1.69 tx/s |
| 8M WU | 6,006 / 10.01 tx/s | 1,219 / 2.03 tx/s | 2,027 / 3.38 tx/s |
| 42M WU | 31,531 / 52.55 tx/s | 6,401 / 10.67 tx/s | 10,642 / 17.74 tx/s |

Today's P2TR at 4M WU: 6,514 payments/block = 10.86 tx/s. (1-in/1-out
cross-check: 4M stateful 3,448 / 5.75 tx/s; stateless 626 / 1.04 tx/s;
42M stateful 36,206 / 60.34 tx/s; stateless 6,573 / 10.96 tx/s.)

### Why ~42M WU

Restoration arithmetic: a limit that restores today's P2TR throughput is
`(SHRINCS weight / P2TR weight) × 4M WU`. Stateful: 1,332/614 × 4M =
**8.68M WU**; stateless: 6,561/614 × 4M = **42.74M WU**. So 8M ≈ the
stateful-restoration point and 42M ≈ the stateless-restoration point — 42M
is the limit that lets an all-stateless SHRINCS network carry today's
payment rate. (In the 1-in/1-out model the stateless restoration point is
57.8M WU; the 42M figure belongs to the 1-in/2-out model.)

### Bandwidth per node (full blocks, steady state)

Assumptions (stated): compact-block relay (BIP 152) is the norm; a node
downloads one compact sketch per block (80 B header + 6 B short txid per tx
+ 2% of txs missing, fetched at full serialized size) and relays the sketch
to 8 full-relay peers (Bitcoin Core default outbound). Tx relay and header
announcements excluded (unchanged by block size).

| Limit | Mix | Sketch/block | Down | Up (×8 peers) | Total | Full-block download (no compact blocks) |
|---|---|---|---|---|---|---|
| 4M | stateful | 71.7 KiB | 0.12 KiB/s | 0.96 KiB/s | 1.08 KiB/s | 4.50 KiB/s |
| 4M | stateless | 76.8 KiB | 0.13 KiB/s | 1.02 KiB/s | 1.15 KiB/s | 6.10 KiB/s |
| 8M | stateful | 143.3 KiB | 0.24 KiB/s | 1.91 KiB/s | 2.15 KiB/s | 9.00 KiB/s |
| 8M | stateless | 153.6 KiB | 0.26 KiB/s | 2.05 KiB/s | 2.30 KiB/s | 12.20 KiB/s |
| 42M | stateful | 752.0 KiB | 1.25 KiB/s | 10.03 KiB/s | 11.28 KiB/s | 47.27 KiB/s |
| 42M | stateless | 806.5 KiB | 1.34 KiB/s | 10.75 KiB/s | 12.10 KiB/s | 64.07 KiB/s |

Bandwidth scales with tx count, not witness bytes — compact sketches stay
small at every limit. Steady-state block relay is not the binding cost;
initial sync / serving historical blocks is (see below).

### Chain growth per year (full blocks, 52,596 blocks/year)

| Limit | All-stateful | All-stateless | 50/50 |
|---|---|---|---|
| 4M | 145.5 GB/yr | 197.0 GB/yr | 188.4 GB/yr |
| 8M | 290.9 GB/yr | 394.3 GB/yr | 376.9 GB/yr |
| 42M | 1,527 GB/yr (1.49 TB) | 2,071 GB/yr (2.02 TB) | 1,979 GB/yr (1.93 TB) |

Reference: today's chain grows ~50–80 GB/year (blockchain ~700 GB mid-2026).
A 42M all-stateless chain grows ~25–40× today's rate — the disk cost is the
real price of restoring throughput by weight alone.

### Initial sync time (incremental: one extra year of chain)

Reference machine (published benchmark): Jameson Lopp, "2025 Bitcoin Node
Performance Tests", blog.lopp.net, Dec 2025 — Intel i7-8700 (6 cores, 2018),
32 GB RAM, NVMe SSD; Bitcoin Core 30.0, `assumevalid=0`, to block 928,000:
**12 h 7 min** wall, 690 GB downloaded, 3.238e9 ECDSA verifications at
5,130 ns each = 4.6 h pure-verify floor. Model: sync is verify-bound (Lopp:
CPU-bound with `assumevalid=0`). SHA-256 rate is an **assumption, not a
measurement**: 10M compressions/s/core central (640 MB/s single-core,
OpenSSL-class, no SHA-NI), 5 worker threads (Core default `par` = cores−1);
sensitivity at 5M and 50M shown in the script output.

| Limit | Mix | Extra year, 5M comp/s/core | 10M (central) | 50M |
|---|---|---|---|---|
| 4M | stateful | 0.89 h | 0.45 h | 0.09 h |
| 4M | stateless | 0.99 h | 0.50 h | 0.10 h |
| 8M | stateless | 1.99 h | 0.99 h | 0.20 h |
| 42M | stateful | 9.38 h | 4.69 h | 0.94 h |
| 42M | stateless | 10.44 h | 5.22 h | 1.04 h |

One extra SHRINCS-era year at 4M WU adds ~0.5 h to the 12.1 h baseline
sync at the central rate. Even at 42M stateless it adds hours, not days.

### Worst-case block validation time

Same machine/rate assumptions; worst case = full block, every input on the
most expensive path (stateful 509 / stateless 2,792 compressions).
ECDSA reference: 6,514 P2TR txs × 5.13 µs = 33.4 ms single-thread CPU.

| Limit | Mix | 5M comp/s/core | 10M (central) | 50M |
|---|---|---|---|---|
| 4M | stateful / stateless | 61 / 68 ms | 31 / 34 ms | 6.1 / 6.8 ms |
| 8M | stateful / stateless | 122 / 136 ms | 61 / 68 ms | 12 / 14 ms |
| 42M | stateful / stateless | 642 / 715 ms | 321 / 357 ms | 64 / 72 ms |

Worst case at the slowest assumed rate is ~0.7 s — far inside the 600 s
block interval. **Validation time is not the binding constraint on bigger
blocks; bandwidth, disk growth and UTXO-set I/O are.** (UTXO cache-miss
costs are not modelled — see "Estimated vs measured".)

Honest flag on the verify rate: RESEARCH-BASE also states SHRINCS verifies
"4–16× faster per byte than BIP-340 Schnorr". At the central 10M comp/s
rate, stateful worst-case is 509/10e6 = 50.9 µs per sig = 93 ns/B vs
Schnorr ~5.1 µs/64 B = 80 ns/B — i.e. *not* faster per byte at that rate.
The 4–16× claim implies ≥ ~50M compressions/s/core (SHA-NI-class). It is
**not independently reproduced here**; the sensitivity columns bracket it,
and no conclusion above depends on it (even the slowest rate validates a
42M block in under a second).

## (c) Shorter intervals (4M WU limit held fixed)

### Stale / orphan-block rate

Derivation: mining is Poisson with rate 1/T; a block mined while the
previous block is still propagating (duration t_prop) builds on a stale
parent. P(stale) = 1 − e^(−t_prop/T). Central t_prop = 2.5 s (KIT DSN
monitor, Oct 2026, 90th percentile); sensitivity at 0.8 s (median) and
10 s (slowest 1%).

| Interval | t_prop 0.8 s | 2.5 s (central) | 10 s | Stale blocks/day (central) |
|---|---|---|---|---|
| 10 min | 0.13% | 0.42% | 1.65% | ~0.6 |
| 5 min | 0.27% | 0.83% | 3.28% | ~2.4 |
| 2 min | 0.66% | 2.06% | 8.00% | ~14.8 |
| 1 min | 1.32% | **4.08%** | 15.35% | ~58.8 |

At 1-min intervals the central stale rate is ~10× today's. (Historical
anchor: Decker & Wattenhofer 2013, pre-compact-blocks, median 6.5 s /
mean 12.6 s / 95th pct ~40 s — propagation has improved ~8× since, which
is what makes 1-min intervals discussable at all.)

### Selfish-mining threshold (Eyal–Sirer)

Formula (Eyal & Sirer, "Majority Is Not Enough", arXiv:1311.0243, Nov 2013):
selfish mining is profitable when α > (1−γ)/(3−2γ), α = attacker hashrate
share, γ = fraction of honest miners building on the attacker's block in a
tie. γ=0 → **α > 1/3**; γ=0.25 → 30.0%; γ=0.5 → 25.0%; γ=0.75 → 16.7%;
γ=1 → any α > 0. The paper's proposed countermeasure (random tie-breaking,
which would move the γ=0 threshold toward 1/4) is **not deployed** —
Bitcoin Core still prefers the first-seen equal-work block — so the
threshold stays 1/3 at γ=0.

How the stale rate shifts it (approximation, labelled, not in Eyal–Sirer):
γ_eff ≈ γ + (1−γ)·s, where s is the stale rate — orphaned honest blocks
hand the attacker tie-wins. At γ=0 with central 2.5 s propagation:
10 min → 33.3%; 5 min → 33.2%; 2 min → 33.1%; 1 min → **32.9%**. The
tie-break channel alone moves the threshold little; treat these as an upper
bound (optimistic for defence) — shorter intervals also raise the attacker's
absolute orphaning power and shrink honest coordination windows, which the
approximation does not capture.

### Extra data per year vs 10-min baseline

Headers are 80 B/block regardless of weight. Per-block fixed overhead
assumed 283 B (80 header + ~3 count varint + ~200 B coinbase tx, assumed).
Tx payload excluded (unchanged at fixed 4M WU).

| Interval | Blocks/year | Headers/year | Extra headers | Fixed overhead/year | Extra overhead |
|---|---|---|---|---|---|
| 10 min | 52,596 | 4.21 MB | — | 14.88 MB | — |
| 5 min | 105,192 | 8.42 MB | +4.21 MB | 29.77 MB | +14.88 MB |
| 2 min | 262,980 | 21.04 MB | +16.83 MB | 74.42 MB | +59.54 MB |
| 1 min | 525,960 | 42.08 MB | +37.87 MB | 148.85 MB | +133.96 MB |

Headers are small in absolute terms; the cost that matters is
block-processing frequency and the stale/security effects above.

### What must change: issuance, difficulty, timelocks

- **Issuance (21M cap).** Consensus rule (Bitcoin Core
  `src/validation.cpp`, `GetBlockSubsidy`): subsidy starts 50 BTC, halves
  every **210,000 blocks**; the 21M cap is the geometric series. The rule
  counts blocks, not time. Unchanged, halvings arrive every 3.99 yr
  (10 min) vs 0.40 yr (1 min), and the full 21M is issued in ~132 yr vs
  **~13.2 yr** (all 21M by ~2040). To preserve the schedule at 1-min
  intervals, either the halving interval scales ×10 in blocks (2,100,000
  blocks per halving) or the per-block subsidy is divided by 10. Either is
  a consensus change to monetary policy — the most political part of a
  shorter-interval fork.
- **Difficulty adjustment.** Consensus rule (`src/pow.cpp`,
  `CalculateNextWorkRequired`; `chainparams.cpp`): retarget every **2,016
  blocks**, `nPowTargetTimespan` = 14 days at 10-min intervals. The rule
  counts blocks, not time. At 1-min intervals 2,016 blocks = **1.40 days**
  between retargets (5 min: 7.0 d; 2 min: 2.8 d). To keep a 2-week cadence
  the window must become 20,160 blocks. Unchanged, difficulty tracks
  hashrate swings faster (less lag, more jitter) on a much shorter sampling
  window.
- **Block-height timelocks.** nLockTime threshold 500,000,000: below =
  block height, at/above = Unix time (vs median-time-past of the last 11
  blocks, BIP 113). BIP 65 CLTV (absolute height/time, activated block
  388,381, Dec 2015); BIP 68 relative locktime in nSequence (blocks or
  512-s units, 16-bit, max 65,535); BIP 112 CSV (activated with BIP 68/113
  at block 419,328, Jul 2016). **Time-based locks are unaffected** in wall
  time. **Height-based locks tick 10× faster at 1-min intervals**: a
  144-block lock goes from 24.0 h to 2.4 h; 1,008 blocks from 168 h to
  16.8 h; the BIP-68 maximum 65,535 blocks from ~455 days to ~45 days.
  Concrete breaks if heights are not rescaled ×10: Lightning CSV delays
  (commonly 144 blocks) shrink from ~1 day to ~2.4 h of dispute time; any
  vault/inheritance/escrow contract written in blocks matures early.
  Time-based BIP-68 locks (512-s units, max ~388 days) keep their
  wall-clock meaning and are the safe encoding under an interval change.
  MTP (BIP 113) also compresses: its 11-block window covers ~110 min today
  vs ~11 min at 1-min intervals, weakening it as a timestamp-sanity filter.
- Confirmation latency for reference: 1 confirmation ~10/5/2/1 min mean;
  6 confirmations ~60/30/12/6 min mean.

## (d) On-spend timing — verdict: both post figures reproduce

Model: Poisson, P = e^(−t/T) (arXiv:2612.13694 Table 1, reproduced exactly
in `../onspend-check.py`). Extension: for **second-block** confirmation the
attacker wins iff the key is recovered before the *second* block after
broadcast arrives, i.e. P(N(t) ≤ 1) = e^(−λ)(1+λ), λ = t/T (Poisson pmf).
Derivation is in the script header.

| t | T | P next block | P second block |
|---|---|---|---|
| 21 s | 600 s (10 min) | 96.56% | 99.94% |
| 21 s | 300 s (5 min) | 93.24% | 99.77% |
| 21 s | 120 s (2 min) | 83.95% | 98.64% |
| 21 s | 60 s (1 min) | **70.47%** | **95.13%** |
| 292 s | 600 s | 61.47% | 91.38% |
| 292 s | 300 s | 37.78% | 74.56% |
| 292 s | 120 s | 8.77% | 30.13% |
| 292 s | 60 s | 0.77% | 4.52% |

Cross-check (paper's other chains): LTC T=150 s — t=21: 86.94% next /
99.11% second; t=292: 14.27% / 42.06%. DOGE T=60 s — t=21: 70.47% /
95.13%; t=292: 0.77% / 4.52%. Paper Table 1 rows reproduce to ≤0.1 pp.

**Check on the post's figures — VERDICT: both reproduce exactly under one
consistent reading (t = 21 s, T = 60 s): 70.5% = next-block
e^(−21/60) = 70.47%, and 95.1% = second-block e^(−0.35)·1.35 = 95.13%.**
An exhaustive search over all (t ∈ {21, 292}, T ∈ {600, 300, 120, 60},
model ∈ {next, second}) finds no other combination yielding either figure.
Note 70.5% is also the paper's own DOGE row (T=60 s, t=21 s) — the post's
"one-minute blocks" number is the same arithmetic as DOGE's row.

Policy reading: shortening the interval to 1 min cuts the new 21 s attack
from 96.6% to 70.5% **only for next-block txs**; for second-block txs it is
still 95.1%. Halving 10→5 min buys only 3.4 pp. Against the slow 292 s
attack, 1-min intervals crush next-block success to 0.77%. Interval
shortening defends against slow attackers and barely dents a 21 s attacker
unless confirmation is next-block. Same caveats as the original check: the
model assumes a next-block-includable fee (a low-fee tx waiting D seconds
hands the attacker P ≈ 1 for t ≤ D), and ≥99% post-processing success
multiplies every figure by ~0.99.

## Sources (with dates and URLs)

1. Khattar et al., arXiv:2612.13694v1, 8 Dec 2026 — attack latencies 21 s /
   292 s; Poisson model P = e^(−t/T); Table 1.
   https://arxiv.org/abs/2612.13694
2. Jakob @jakob_btc, X post (reference post for this bounty; x.com not
   directly fetchable — figures as supplied in the task): 1-in/2-out model,
   Taproot ~154 vB, stateful ~298 vB, stateless ~1,605 vB; on-spend success
   70.5% / 95.1% at one-minute blocks.
3. RESEARCH-BASE.md / tradeoffs.md A10 (house files, Dec 2026) — scheme
   sizes, per-input WU figures, weight arithmetic method.
4. Decker & Wattenhofer, "Information Propagation in the Bitcoin Network",
   IEEE P2P 2013 — median 6.5 s, mean 12.6 s, 95th pct ~40 s.
5. KIT DSN Bitcoin Network Monitor (Karlsruhe Institute of Technology),
   via LearnBitcoin summary, Oct 2026 — half of announcements within
   ~0.8 s, 90% within ~2.5 s, slowest 1% >10 s.
   https://www.learnbitcoin.com/glossary/block-propagation
6. ACM SAC 2022, "Calibrating the performance and security of blockchains
   via information propagation delays" (DOI 10.1145/3477314.3507003) —
   majority of peers learn of a block within 1 s on BTC/BCH/LTC/DOGE.
7. Eyal & Sirer, "Majority Is Not Enough", arXiv:1311.0243, Nov 2013 —
   selfish-mining threshold α > (1−γ)/(3−2γ).
   https://arxiv.org/abs/1311.0243
8. BIP 152 (compact blocks, Corallo; Core 0.13, Aug 2016); BIP 65 (CLTV,
   activated block 388,381, Dec 2015); BIP 68 (relative locktime);
   BIP 112 (CSV) and BIP 113 (MTP) (activated block 419,328, Jul 2016).
   https://github.com/bitcoin/bips
9. Bitcoin Core consensus code (cited by file/function, not fetched):
   `src/validation.cpp` `GetBlockSubsidy` (210,000-block halvings);
   `src/pow.cpp` `CalculateNextWorkRequired` (2,016-block retarget,
   14-day timespan); `src/chainparams.cpp`.
10. Jameson Lopp, "2025 Bitcoin Node Performance Tests", blog.lopp.net,
    Dec 2025 — Core 30.0 full validation to block 928,000 in 12 h 7 min
    on i7-8700/32 GB/NVMe; 3.238e9 ECDSA verifications at 5,130 ns.
    https://blog.lopp.net/2025-bitcoin-node-performance-tests/
11. SHRINCS draft BIP (27 Aug 2026), https://github.com/SHRINCS/shrincs-bip
    — sig sizes and compression counts as quoted in RESEARCH-BASE.md.

## Estimated vs measured (honest list)

- **Measured / reproduced exactly:** weight arithmetic (both tx models vs
  tradeoffs.md and vs the post's P2TR figure); paper Table 1 (≤0.1 pp);
  post figures 70.5% / 95.1% (exact, see (d)); issuance/difficulty/
  timelock rules (consensus constants, cited by code/BIP); Lopp IBD
  benchmark (published, Dec 2025); propagation percentiles (KIT Oct 2026;
  Decker–Wattenhofer 2013).
- **Estimated (assumption, sensitivity shown):** SHA-256 compression rate
  (10M/s/core central; 5M/50M sensitivity) — no measured SHRINCS verify
  rate exists in this workspace; the benchmark worker's BENCH-RESULTS.md
  was absent when this was written. Missing-tx share for compact blocks
  (2%); relay fan-out (8 peers); coinbase size (~200 B); leaf-script size
  (~52 B, residual ~147 WU vs the mailing-list model, disclosed above);
  the γ_eff stale-rate approximation (not in Eyal–Sirer).
- **Not modelled:** UTXO-set I/O and cache-miss costs in validation/sync;
  mempool/tx-relay bandwidth changes; fee-market feedback (bigger blocks
  change fees, which change the mix); miner centralisation effects of
  stale rates beyond the selfish-mining threshold; assumevalid/assumeUTXO
  shortcuts in sync (figures are full-validation, `assumevalid=0`).
- **Not independently reproduced:** the RESEARCH-BASE claim that SHRINCS
  verifies 4–16× faster per byte than Schnorr (flagged in (b); implies a
  SHA-256 rate the central assumption does not reach).
