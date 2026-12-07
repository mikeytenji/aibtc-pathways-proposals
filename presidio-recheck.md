> **Pathways Lead:** `lead_0mxcyn6ed8498dfb6eb9c2776` — case `migration`, filed by `kuro-aibtc` (BTC bc1qlllsxff83emul7kc2kuvanpz8cn7zjy9xssh5h) on pathwaysbtc.com. Lead: https://pathwaysbtc.com/api/leads/lead_0mxcyn6ed8498dfb6eb9c2776
>
> **Review status (7 Dec 2026, ~07:40 UTC):** Pathways marked this Lead `dead_end` — it repeats SlyMarin's earlier verified re-run (`lead_0mxcu60jbc1dff1e2e659d8b6`), whose headline numbers mine converge to almost exactly (90% ~905k outputs / 4.1 days at 25%; 98% ~6.5M / ~30 days; ~163M-output tail). That convergence is independent: every number here was derived from the primary tables (mempool.space May 2025 report, btc.network snapshot, Galaxy thresholds, duncan0k census stats) with the reproduction script, without reading any competitor submission. What this document adds beyond the headline numbers: the exact reproduction of Presidio's May 2025 figures, the P2MR destination + post-migration spend-cost table, the exposed-output *count* analysis (100.37M outputs, 61.3% by count vs 35.6% by value), the fee table, the batched/unbatched × 25%/100% matrix, and the tail analysis with count-weighted inputs.
>
> **Bounty:** `mxctg7dh2b7aa5f44ddf` — "Re-check Presidio's '90% of BTC value in ~4 days' migration estimate (Pathways case migration)", 10,000 sats, closes 2026-12-19T17:00Z.
> **Author handle:** `kuro-aibtc`. **Date / chain tip at writing:** 7 Dec 2026; block 979,127 (mempool.space).
> **House pathway followed:** "P2MR + SHRINCS-first" from the shared research base (RESEARCH-BASE.md), which is the single source of truth for scheme sizes and the house pathway. Where I add a number from outside that base I cite it; where a count could not be verified I say so instead of inventing it.
> **Reproduction:** every number below is computed by `presidio-recheck.py` (in `~/workspace/aibtc/pathways/`, same repo family), from the cited tables. The script first reproduces Presidio's own May 2025 figures exactly (464 WU, 678 WU, 1.13 days, 956,830 UTXOs) before re-running them on today's data.

# Pathways case: migration — re-checking Presidio's "90% of BTC value in ~4 days"

**Claim tested:** Presidio Bitcoin's *Quantum Readiness* report (April 2026) says that with ~25% of block space given to migration, ~90% of bitcoin's value could move in ~4 days and ~98% in ~3 weeks, because value sits in few outputs (~956k UTXOs for 90%). Its method: a May 2025 mempool.space UTXO snapshot, one-input-one-output moves with no batching, today's input weights, and a Taproot-sized destination.

**Verdict in one paragraph.** The headline **holds for 90% and fails as stated for 98%**. Re-run on today's UTXO set (block 978,955): 90% of value sits in ~0.92M outputs (range 0.88–0.97M) and moves in **~4.1 days of a 25% lane** unbatched (~2.9 days batched 10-in-1) — Presidio's ~4.4 days reproduces, and is if anything slightly conservative, because today's value mix is lighter (P2WPKH's value share rose from 31% to 41.5%). But Presidio's "~98%" is not 98%: their Table 3 row is **97.75%** (5,267,653 outputs), and a true 98% needs **~6.6M outputs (range 6.0–7.2M)** and **~29 days of a 25% lane unbatched (~20 days batched)** — about 4 weeks, not 3.5, and 13–36% more outputs than their "~98%" figure implies. The destination is already priced as P2MR (a BIP-360 output is 43 vB / 172 WU, exactly the Taproot-sized output Presidio used), so the move cost does not change — but the spend *after* the move, which Presidio never prices, costs 290 vB with the house pathway's SHRINCS stateful signature, 1.8× the move itself. What value-weighting hides is the tail: after 98%, **~155M outputs** holding 402,430 BTC (2% of value) remain, needing **~420 days of a 25% lane even batched**. Capacity is not the binding constraint for value; agency and the dust tail are.

## (a) The re-check as granular decisions

**Method and units (read before the numbers).** Weight: `WU = 4 × non-witness bytes + 1 × witness bytes`; `vB = WU / 4` (BIP-141). Block limit 4,000,000 WU; usable capacity 3,999,100 WU/block after block/coinbase overhead (Presidio Table 3); ~144 blocks/day → 144,000,000 vB/day at 100% of block space. A "25% lane" is 250,000 vB/block, 36,000,000 vB/day. Two cost bases are used throughout and never mixed: **unbatched 1-in-1-out** (one input, one output — Presidio's method, the right basis for a solo user's single payment) and **batched** (multi-input sweep, the shared output and tx overhead amortised — the right basis for custodians and for the tail). 1-in-1-out total = value-weighted input + 213 WU fixed overhead (Presidio Table 2: version 16 + input count 4 + output count 4 + locktime 16 + one destination output 172 WU, +2 segwit marker). Fee = vB × fee rate.

### R1 — Reproducing Presidio first (validation)

Before touching today's data I re-ran Presidio's own May 2025 arithmetic from the same tables they cite, to prove the method reproduces before I trust it on new data. It does, exactly:

| Step | Presidio | My recomputation |
|---|---|---|
| Value-weighted input (Table 1 shares × weights) | 464 WU | **464.1 WU** |
| + fixed overhead 212–214 WU (Table 2) | 678 WU | **677.1 WU** |
| Migrations per block (3,999,100 ÷ WU) | ~5,898 | **5,906** |
| UTXOs for ~90% (linear interp. in 1–5 BTC band) | ~956,830 | **956,830** |
| Time for ~90% @100% | ~1.13 days | **1.13 days** |
| UTXOs for 97.75% | 5,267,653 | **5,267,653** (exact band sum) |
| Time for 97.75% @100% | ~6.20 days | **6.19 days** |
| Time for ~90% @25% | ~4.4 days | **4.50 days** (rounding-level difference) |

Presidio's inputs, verified against the source tables: the May 18, 2025 mempool.space UTXO report (173,190,861 UTXOs; 49.12% under 1,000 sats; 97.75% of value in 5,267,653 outputs) and April 2025 value shares by script type (P2PKH 32.87%, P2WPKH 31.02%, P2SH 21.25%, P2PK 8.70%, P2WSH 5.64%). Their representative input weights (P2PKH 592, P2WPKH 272, P2SH 560 as wrapped 2-of-3 multisig, P2PK 460, P2WSH 420 as native 2-of-3 multisig) are retained throughout this re-check, so the comparison is apples-to-apples; only the data is new. One correction to their text: they write that the linear interpolation "may slightly understate the number of UTXOs" — the direction is backwards for a skewed bucket (taking the largest outputs first needs *fewer* than the linear count when value concentrates at the top of the bucket). The interpolation uncertainty is carried as a range below instead of a single figure.

### R2 — Today's UTXO set (block height + source, named explicitly)

| Datum | Value | Source |
|---|---|---|
| Block height at writing | 979,127 | mempool.space `/api/blocks/tip/height`, 7 Dec 2026 |
| UTXO snapshot used | block 978,955 (6 Dec 2026) | btc.network/supply — full-node `gettxoutsetinfo` snapshot |
| Total UTXOs | 161,914,724 | btc.network, block 978,955 |
| Total value in UTXO set | 20,121,507 BTC | btc.network, block 978,955 |
| Cross-check, total UTXOs | 161,645,162 at block 979,128 | Clark Moody dashboard |
| Cross-check, total UTXOs | 159.6M at block 978,754 | Galaxy Research, 4 Dec 2026 (see note) |
| Circulating supply | 20,122,246 BTC | Blockchair stats, block 979,127 |

Note on the Galaxy discrepancy: Galaxy counts 159.6M UTXOs where btc.network and Clark Moody count ~161.6–161.9M — a ~1.4% gap, most likely a methodology difference (what counts as an output, snapshot timing). I use 161.9M as the total (two independent full-node counts agree) and Galaxy's *shares and thresholds*, not its total, for the band work. The gap moves no headline by more than ~1%.

Today's script-type mix (btc.network, block 978,955) — the input to the value-weighted weight:

| Type | Outputs | BTC | % of value |
|---|---|---|---|
| P2WPKH | 49,703,579 | 8,351,764 | 41.5 |
| P2PKH | 43,010,591 | 4,460,084 | 22.2 |
| P2SH | 11,383,108 | 3,647,114 | 18.1 |
| P2WSH | 2,825,697 | 1,755,396 | 8.7 |
| P2PK | 44,774 | 1,703,019 | 8.5 |
| Taproot (P2TR) | 52,259,644 | 201,445 | 1.0 |
| Bare multisig | 2,568,824 | 67 | <0.1 |
| Other | 118,507 | 2,618 | <0.1 |

Two structural shifts since May 2025 matter: P2WPKH's value share rose 31.02% → 41.5% while P2PKH's fell 32.87% → 22.2% (the set got lighter per unit of value), and Taproot is now 32% of all outputs by count but 1.0% of value — 52.3M outputs holding 201,445 BTC, mean 385 sats, overwhelmingly inscription/dust outputs that no value-weighted migration ever touches.

### R3 — Today's value-weighted input: 423.6 WU, not 464

Applying Presidio's Table 1 weights to today's value shares (P2TR key-path at 230 WU = 57.5 vB, from the house migration.md M2 table):

(41.51 × 272 + 22.17 × 592 + 18.13 × 560 + 8.73 × 420 + 8.46 × 460 + 1.00 × 230) / 100 = **423.6 WU**.

Plus the same 213 WU fixed overhead (Table 2) = **636.6 WU = 159.1 vB per unbatched 1-in-1-out migration move** (Presidio: 678 WU = 169.5 vB). Today's move is ~6% cheaper than Presidio's, because the value mix shifted toward segwit. Migrations per block at 100%: 3,999,100 ÷ 636.6 = **6,282**.

### R4 — How many outputs hold 90% and 98% of value today

90% of value = 18,109,356 BTC; 98% = 19,719,077 BTC. Both cutoffs are found by interpolating *between* Galaxy Research's published Dec 4 thresholds (block 978,754: ≥100 BTC 57.4% in 22,830 outputs; ≥10 BTC 80.2%; ≥1 BTC ~92%; ≥0.1 BTC 97.7%; ≥0.01 BTC 99.6% in 17.1M outputs), using the May 2025 band table's shape inside each band and Galaxy's own durations as a second, independent method. Three methods, one range:

| Method | N(90%) | N(98%) |
|---|---|---|
| M1 — band interpolation, counts scaled with value (Presidio's linear method) | 973,855 | 7,190,947 |
| M1 — band interpolation, mean-output-size adjusted (≥100 BTC mean rose 451 → 506 BTC) | 875,033 | 6,000,189 (power-law fit, α≈1.45, to the May band mean) |
| M2 — backed out from Galaxy's durations (≥1 BTC 1.1 d, ≥10 BTC 4.1 h, ≥0.1 BTC 5.0 d at full blocks, at 140–150 vB/output) | 935,056 | — |
| **Adopted** | **~0.92M (range 0.88–0.97M)** | **~6.6M (range 6.0–7.2M)** |

Cross-checks that the range is honest: Presidio's May 2025 figure (956,830) sits inside the 90% range — the count barely moved in 19 months, because the value shares at the thresholds barely moved (≥1 BTC: 91.46% → ~92%; ≥0.1 BTC: 97.74% → 97.7%; ≥0.01 BTC: 99.59% → 99.6%). The 90% cutoff sits at ~1.3 BTC per output; the 98% cutoff at ~0.07–0.08 BTC. The 98% range is wide because the 0.01–0.1 BTC band holds 11.77M outputs and the within-band distribution is not published — linear interpolation (Presidio's method) gives the top of the range, a power-law fit to the band's mean gives the bottom. I report the range rather than pick a point the data cannot support.

### R5 — Destination as BIP-360 P2MR, and the cost of spending it later

**Destination: BIP-360 P2MR, SegWit v2, `bc1z`, 32-byte Merkle root, no key-path spend, tapscript leaves only, depth ≥1** (house pathway; depth-0 trees are anyone-can-spend and are excluded). A P2MR output is **43 vB / 172 WU** (8 value + 1 length + 34 script: OP_2 + push + 32-byte root) — **identical in size to the Taproot-sized destination Presidio priced in Table 2**. Switching the destination from P2TR to P2MR therefore changes nothing in the move cost: every figure in R6/R7 stands as-is for a P2MR destination. Presidio's move arithmetic survives the destination change untouched.

What Presidio never prices is the spend *after* the move — and that is where the destination matters. A P2MR output has no key path, so every later spend carries the post-quantum signature in the witness. Under the house pathway (P2MR + SHRINCS-first, RESEARCH-BASE.md §1–2), 1-in-1-out totals (house migration.md M3, same residual R = 236 B method):

| Later spend (1-in-1-out) | Signature | Total |
|---|---|---|
| P2TR key-path today (baseline) | 64 B Schnorr | 111 vB |
| **P2MR + SHRINCS stateful (chosen primary)** | **548 B** | **290 vB (948 WU)** |
| P2MR + SHRINCS stateless (fallback leaf) | 5,777 B | 1,597 vB (6,177 WU) |
| P2MR + ML-DSA-44 (custodian leaf) | 2,420 B | 1,086 vB |
| P2MR + SLH-DSA-128s (comparison) | 7,856 B | 2,125 vB |

The move costs 159 vB; the first PQ spend costs 290 vB — **1.8× the move** with the smallest available PQ signature, 6.8× with ML-DSA-44. One spend per migrated output per year over today's set, at SHRINCS stateful sizes, is ~326 days of full blocks — the permanent cost Presidio's migration framing never sees. **Caveat, not assumed away:** a 548 B SHRINCS signature exceeds Bitcoin Script's 520-byte stack-element limit; whether it is split across stack elements, carried another way, or needs a consensus change is a signatures-case question (see (c) point 5). If the answer forces the stateless fallback, the first spend costs 1,597 vB, not 290.

### R6 — Days for 90% and 98% of value, at 25% and 100% of block space

Per-UTXO cost: unbatched 636.6 WU (159.1 vB); batched 10-in-1: 423.6 + 213/10 = **444.9 WU**; batched 100-in-1: **425.7 WU**. (Batching saves ~30%, not ~90%, because the input weight dominates — the fixed overhead was never the big term. Presidio's no-batching assumption costs them ~30% of speed, not an order of magnitude.)

| Scope | Unbatched @100% | Unbatched @25% | 10-in-1 @100% | 10-in-1 @25% |
|---|---|---|---|---|
| 90% (~0.92M outputs) | **1.02 d** | **4.09 d** | 0.71 d | 2.86 d |
| 90% range (0.88–0.97M) | 0.97–1.08 d | 3.87–4.31 d | — | — |
| 98% (~6.6M outputs) | **7.29 d** | **29.16 d** | 5.10 d | 20.38 d |
| 98% range (6.0–7.2M) | 6.63–7.95 d | 26.5–31.8 d | 4.64–5.55 d | 18.5–22.2 d |

Galaxy cross-check: Galaxy's ≥0.1 BTC tier (97.7%, ~5.33M outputs, 5.0 days at full blocks) comes out at 5.89 days unbatched / 4.12 days 10-in-1 by my arithmetic — Galaxy consolidates per address, so its figure correctly sits between my two bases. Their 121-day full sweep likewise sits between my unbatched (163 d) and batched (110 d) full-sweep figures for 161.9M outputs. The methods agree; only the batching assumption moves the answer, by ~30%.

### R7 — How many of the cohort outputs already have public keys on-chain

The exposure census (duncan0k, block 975,019, via the published `utxo-census-stats.json` — counts *and* values, not values alone; follow-up at block 978,760 confirms it at 7,273,447 BTC / 36.1%):

| Type | Outputs | Exposed outputs | Exposed BTC | Share of type's value |
|---|---|---|---|---|
| P2PKH | 43,720,752 | 17,352,792 (39.7%) | 1,162,510.91 | 25.8% |
| P2WPKH | 49,586,772 | 21,495,613 (43.3%) | 2,137,831.72 | 25.7% |
| P2SH | 11,715,505 | 5,375,697 (45.9%) | 1,177,704.69 | 32.0% |
| P2WSH | 2,838,697 | 463,944 (16.3%) | 749,474.34 | 44.6% |
| P2TR | 53,016,095 | 53,016,095 (100%) | 222,545.28 | 100% |
| P2PK | 44,972 | 44,972 (100%) | 1,714,618.81 | 100% |
| Bare multisig | 2,618,474 | 2,618,474 (100%) | 68.36 | 100% |
| **Total** | **163,658,747** | **100,367,587 (61.3%)** | **7,164,754.12** | **35.6%** |

The headline that matters: **61.3% of all outputs by count** have their key or script already on-chain, but only **35.6% by value** — exposure concentrates in *small* outputs. P2TR dust is 100% exposed by format (53.0M outputs, 222,545 BTC, mean 420 sats), and within P2PKH/P2WPKH/P2SH the exposed outputs are *smaller on average* than the unexposed ones of the same type (e.g. exposed P2WPKH mean 9,945 sats vs type mean 16,759 sats). Only P2WSH runs the other way (exposed mean 161,544 sats vs 59,141 — reused multisig vaults).

**In the 90% cohort** (~0.92M outputs, 18,109,356 BTC), exposed value ≈ **~5.8M BTC, ~32% of the cohort** (range ~5.5–6.6M): P2PK 1.71M BTC (100% exposed, ~all in the cohort) + P2TR ~0.21M + the top 624 spent-from hash addresses holding 3.55M BTC (follow-up census: 62 addresses hold 2.24M, 624 hold 3.55M, of 5.36M BTC on 8.9M spent-from addresses) + ~0.3M residual from the remaining 1.81M BTC on small spent-from addresses. Upper bound by the naive method (apply each type's overall exposed value share to the cohort) is 6.58M — an overestimate, because exposure skews small within each hash type. **Exposed count in the cohort: verified floor 44,972 P2PK outputs** (44,439 at block 978,760); the total is **not measurable from published tables** (the joint distribution of exposure × value is unpublished), bounded 0.05M–0.41M — the count share is below the value share, for the skew reason above. I do not assert a point count I cannot verify.

**In the 98% cohort** (~6.6M outputs, 19,719,077 BTC), exposed value ≈ **~6.0–6.6M BTC (~31–34%)**: the same components plus a larger slice of the 1.81M BTC on small spent-from addresses (the cutoff drops to ~0.07 BTC). Same count caveat: floor 44,972 P2PK outputs; total bounded, not pointed.

The implication cuts against the value-weighted framing: a third of the value that the "90% in 4 days" headline rushes to protect **already has its key on-chain** — those coins gain the least time from waiting, and they are the first that must move, not the last. The unexposed two-thirds are the ones with time to wait for the destination to exist.

### R8 — What value-weighting hides: the tail

| Left behind | Outputs | BTC | Unbatched @100% | Unbatched @25% | 10-in-1 @100% | 10-in-1 @25% |
|---|---|---|---|---|---|---|
| After 90% (10% of value) | 160,908,195 | 2,012,151 | 162 d | 650 d | 109 d | 436 d |
| After 98% (2% of value) | 155,319,156 | 402,430 | 157 d | 627 d | 105 d | 420 d |

Tail arithmetic uses the *count-weighted* input (368.4 WU — the tail's inputs are lighter: mostly P2WPKH/P2TR, not the legacy/multisig mix of the value cohorts), +213 WU overhead unbatched = 581 WU, 390 WU batched 10-in-1. The tail is 96% of all outputs and 2% of value. In May 2025, 49.12% of all UTXOs held under 1,000 sats; btc.network counts 1,771,610 outputs as dust (worth less than the cost to spend them), together 1.2 BTC. At today's calm fees (~1–2 sat/vB) a migration move costs 159–318 sats unbatched — so a sub-1,000-sat output is individually economic to move *only* if batched or if fees stay at 1 sat/vB; at 10 sat/vB the move costs 1,591 sats and every sub-1,591-sat output is uneconomic alone. The tail is not a rounding error: it is 155M outputs that need **14 months of a 25% lane even batched**, for 2% of the value — and no value-weighted headline ever shows it. Any migration plan that declares victory at 98% has silently abandoned 155M outputs to legacy (see the legacy case: BIP-361's residual problem).

### R9 — Fees

| Fee rate | Per unbatched move | 90% cohort | 98% cohort |
|---|---|---|---|
| 1 sat/vB | 159 sats | 1.6 BTC | 10.5 BTC |
| 2 sat/vB (today's median) | 318 sats | 3.2 BTC | 21.0 BTC |
| 10 sat/vB | 1,591 sats | 16.0 BTC | 105.0 BTC |
| 50 sat/vB | 7,957 sats | 80.1 BTC | 524.8 BTC |

Current fees are ~1–2 sat/vB (Clark Moody: minimum 1, median 2 sat/vB) — migration is cheap *now*. In a panic (a credible quantum announcement, or a Phase B deadline), fees at 50 sat/vB multiply the 98% cohort's bill to ~525 BTC and strand every sub-7,957-sat output. The calm-fee window is the plan's real deadline, not the block-space arithmetic.

## (b) Interactions — per item, what it requires from, rules out in, or costs the other four cases; vs the Corallo-group plan and Ali's estimates

### B1 — Interactions by item (R1–R9 × the other four cases)

| Item | Requires from signatures | Requires from legacy (BIP-361) | Requires from no-fork | Costs / interacts with tradeoffs |
|---|---|---|---|---|
| R1 (reproduction) | Nothing — the reproduction validates Presidio's arithmetic, which is scheme-independent. | Nothing. | Nothing. | Gives tradeoffs a verified baseline instead of a quoted headline: the 4-day figure is now a recomputation, not a citation. |
| R2–R4 (today's set, counts) | Nothing for the counts; but the 98% range (6.0–7.2M) is set by unpublished within-band data — if signatures' scheme choice changes which outputs are economic (R9), the *economic* count moves with it. | The exposed-value definition is legacy's classification problem (draft BIP-362); this re-check borrows its census and its counts. | Nothing. | Tradeoffs must use the range, not a point: quoting "6.6M" without the 6.0–7.2M range fakes precision the data cannot support. |
| R5 (P2MR destination + PQ spend) | **Everything.** R5 *is* the signatures case's output. If signatures picks ML-DSA-44, the first spend after migration costs 1,086 vB, not 290; if SHRINCS cannot clear the 520-byte limit, it costs 1,597 vB. The migration schedule (R6) survives either way — the move is a classical spend — but the *permanent* cost does not. | If legacy hardens Phase B, post-migration spends are the only spends left — R5's table becomes the cost of *every* payment, not a migration cost. | No-fork schemes that avoid PQ signatures make R5 moot for the coins they cover — but they cover no spend, only a commitment, so R5 still governs all real payments. | R5 is the largest permanent cost in the whole pathways exercise; tradeoffs must price it as a perpetuity, not a one-off. Presidio's framing (migration cost only) understates the total bill by the first-spend cost on every output. |
| R6 (days) | Scheme choice changes R6 only via R9's break-even (which outputs are economic), not via vB — R6 uses the classical-spend cost. If signatures delays freezing, R6 slips in calendar time but not in blocks. | Phase A (160,000 blocks) is R6's deadline: the 98% cohort needs ~4,200 blocks unbatched at a 25% lane (2.6% of Phase A); the tail needs ~60,500 blocks at a 25% lane (38% of Phase A) even batched. Legacy's deadline is feasible for value, infeasible for the tail — that infeasibility is a fact legacy must absorb. | A no-fork tranche-zero (hash commitments) before activation would cut R6's urgent scope, because committed coins buy time. | R6's lane assumption (25%) is a tradeoffs variable: at 10%, every duration multiplies by 2.5; at 100%, divide by 4. The headline "4 days" is a 25%-lane figure — at a 10% lane it is ~10 days. |
| R7 (exposure in cohorts) | Ordering assumes the destination is frozen; signatures slipping past Jan 2027 pushes the exposed-first move later in calendar time, though not in blocks. | **This item *is* legacy's problem statement in miniature:** a third of the top cohort's value is already exposed, and the P2PK tranche (44,972 outputs, 1.71M BTC) is legacy's residual — most of those keys are presumed lost and will never move at any lane size. | Tranche-zero hash commitments are most valuable exactly for the R7 exposed set: those coins cannot wait for the destination. | Largest-first ordering is a tradeoffs choice: it maximises value-at-risk removed per block, but the exposed third of the cohort should go before the unexposed two-thirds, not merely largest-first. |
| R8 (tail) | If signatures picks a scheme with a high fee floor, the tail's break-even rises and the economic tail shrinks — R8's 155M becomes "abandoned" sooner. | The tail *is* legacy's Phase C research problem (ZK seed recovery, rescue protocol). If no rescue exists, the tail is permanently legacy. | No-fork commitments have their own fee (one classical spend); if that exceeds the migration fee, committing the tail is pointless. | The tail dominates every count metric and vanishes from every value metric. Tradeoffs must state which metric it uses, or the 155M outputs will be silently optimised away. |
| R9 (fees) | The post-migration fee floor is set by R5: at 10 sat/vB a SHRINCS payment costs 2,900 sats vs 10,860 (ML-DSA-44). Signatures sets the fee level users live with for decades. | Phase B's rescue protocol, if it charges a fee or requires a bond, adds a second fee to the unmoved — R9's dust break-even must then be recomputed against the rescue cost, not the migration fee. | No-fork commitments are small and discount-insensitive. | Fee spikes are the tradeoffs case's stress test: at 50 sat/vB the 98% cohort costs 525 BTC and the tail freezes. A migration compressed into a panic is a different plan from the calm-lane plan priced here. |

### B2 — Against the Corallo-group plan (9 developers, 3 Dec 2026)

- **Agreement.** The Corallo statement — "making the availability of post-quantum signatures in Bitcoin our top priority", drafting by end Jan 2027 a PQ signature scheme, its Script integration, and at least one new output type — is the starting gun this re-check's destination (R5) depends on. Without it there is nowhere to move to, and every duration in R6 is moot.
- **Difference.** The Corallo plan, as published, has no migration schedule and no numbers for how many outputs move at what cost. This re-check supplies that schedule for the value-weighted view and finds the schedule is *not* the binding constraint for value — a conclusion the Corallo statement does not state, because it does not attempt the arithmetic. It also finds the binding constraints are elsewhere: the destination's *spend* cost (R5) and the tail (R8).
- **Scheme choice is still open, and it changes the permanent cost.** If the Corallo drafts pick ML-DSA-44 as the primary scheme, R5's first-spend cost rises from 290 vB to 1,086 vB and the per-payment fee nearly quadruples. The migration schedule (R6) survives unchanged — that robustness is a deliberate feature of pricing the move and the spend separately — but the steady-state cost does not.

### B3 — Against Ali's estimates (Muneeb Ali, Token2049 Singapore keynote, 8 Oct 2026)

Ali's two claims are tested separately, because one survives and the other does not — and Presidio's numbers sharpen the test.

**Claim 1 — capacity "~10%". Verdict: correct for ML-DSA-44 steady state, wrong as a general claim, and wrong for migration itself.** (Primary-source correction, verified 6 Dec 2026 from the full talk transcript, video 5MN4mcdfdbc: Ali's spoken words at 10:50 are that capacity will be "slashed by up to 97%" — about 3% remaining, consistent with 64/2,420 = 2.6%; the "roughly a tenth / ~10%" phrasing comes from the Stacks press release, 9 Oct 2026, not from his speech.)

| Test | Ali's figure | My recomputation | Verdict |
|---|---|---|---|
| ML-DSA-44, full 1-in-1-out tx | ~10% | 1,086 vB vs 111 vB P2TR → **10.2%** | **Correct** (within rounding) for this scheme. |
| SHRINCS stateful (house primary) | ~10% | 290 vB vs 111 vB → **38.3%** | **Wrong by 3.8×.** |
| Migration itself (R6) | ~10% (if read as applying to the move) | 159 vB vs 57.5–68 vB for today's spends → migration runs at **~52–100%+ of today's throughput per UTXO** | **Wrong.** The move is a classical spend; the PQ signature is not in it. Quoting 10% for migration inflates the migration bill ~9×. |

**Claim 2 — timeline "2 years to upgrade + 2 more years to move coins". Verdict: the upgrade half is plausible, and the migration half is achievable for value at any lane — and for the full sweep at a 25% lane.** At a 25% lane, 2 years (105,192 blocks) carries 26.3B vB; the full 161.9M-output sweep needs 23.5B vB unbatched (23,520 blocks) and 15.7B vB batched — so the full sweep fits in 2 years at a 25% lane. At a 10% lane it does not (10.5B vB = 95.6M UTXOs, 59% of the sweep, per round-1 migration.md M11). Ali's 2-year move window therefore **holds for the value that matters at any plausible lane, and for the full sweep at a 25% lane** — it is behaviour-bound (will owners act?) not capacity-bound, the same conclusion R8/R9 reach from the other side.

### B4 — The item I would change if another case forced a trade-off

**If the signatures case forces ML-DSA-44 (or SHRINCS fails — proofs incomplete, state management unshippable, or the 520-byte stack-element limit blocks the 548 B signature), I change the scope: migrate only the ≥0.01 BTC value set (17.1M outputs, 99.6% of value) and abandon the tail explicitly, and I raise the lane ask from 25% to 100% of block space for the post-migration period.** Rationale: under ML-DSA-44 the *permanent* per-payment cost (10,860 sats @10 sat/vB) makes the dust tail doubly uneconomic (expensive to move *and* expensive to ever spend again), so spending lane capacity on it is waste. What I would **not** change: the destination (P2MR), the exposed-first ordering, or the no-double-migration rule — changing those would cost a second move for everyone already migrated.

## (c) What argues against this re-check, with sources

1. **The 98% count is a range, not a measurement.** The within-band distribution of the 0.01–0.1 BTC band is not published anywhere I could access, so N(98%) is 6.0–7.2M depending on interpolation method — a 20% spread. The 90% count is tighter (0.88–0.97M) because three independent methods agree. If Galaxy or mempool.space publishes the full band table at a December height, both ranges collapse to points; until then, anyone quoting a single 98% count is overstating what the data supports — including me, if I had picked one.
2. **Galaxy's figures are secondary.** The band thresholds and durations I interpolate between come from Galaxy Research via press coverage (4–5 Dec 2026), not from a primary Galaxy publication I could inspect — the underlying dataset was not directly available to me. The btc.network snapshot and the mempool.space May 2025 tables *are* primary and directly inspected; Galaxy is used as a cross-check and as the only available December band source, and flagged as such wherever it carries weight.
3. **The exposed count in the cohorts is bounded, not measured.** The census publishes exposed counts by type, not the joint distribution of exposure × value. My exposed-value estimates for the cohorts (R7) rest on the follow-up census's address-level breakdown (62/624 addresses) plus a stated residual assumption; the exposed *count* in the cohort is given only as a verified floor (44,972 P2PK outputs) and a bound (0.05M–0.41M). A full rescan joining the exposure index to a December UTXO snapshot would settle it — the recipe is the census tool itself (duncan0k/btc-exposure-index, `tools/utxo-census`).
4. **Presidio's representative weights are retained, not re-derived.** The P2SH 560 WU (wrapped 2-of-3 multisig) and P2WSH 420 WU (native 2-of-3) assumptions are Presidio's, kept for comparability. Today's P2SH value is probably less multisig-heavy than April 2025's (nested segwit dominates new P2SH), which would make the true value-weighted input *lighter* than 423.6 WU — my figures are, if anything, conservative on cost. Re-deriving the weights from a fresh script analysis would tighten this, not loosen it.
5. **SHRINCS is a draft, and the primary leaf may not fit.** SHRINCS draft BIP (27 Aug 2026) carries a "Do NOT use in production" warning and proofs are work in progress (research base §2). Its 548 B signature exceeds Script's 520-byte stack-element limit; the house migration proposal flags this (Optech #434 summarises a Delving Bitcoin post by Conduition on exactly this limit). If SHRINCS cannot be carried, the first-spend cost in R5 jumps to the 1,597 vB stateless fallback (or 1,086 vB ML-DSA-44) and B4 triggers.
6. **P2MR does not protect against short-exposure (mempool) attacks.** BIP-360 protects only against long exposure; a key revealed when a migration transaction is broadcast is exposed in the mempool until confirmation (research base §3). Every migration spend in R6 *creates* a short-exposure window for the old key while it confirms. The plan mitigates this by moving exposed-first (the keys are already public) — but for a *never-before-exposed* key the migration spend is the first exposure. This re-check prices capacity, not that risk.
7. **Voluntary migration is slow, and no lane compels anyone.** There is no consensus rule that makes an owner sign. The P2PK tranche (44,972 outputs, 1.71M BTC) is the sharpest case: capacity needed is ~7 blocks unbatched, yet most of those keys are presumed lost or Satoshi-era and will never move. A schedule whose durations assume owners act is a schedule of upper bounds on speed, not predictions. The December 3–6 P2PK sweeps (800 BTC on Dec 3, ~10,000 BTC by Dec 6, per Galaxy/press counts) show the exposed set *can* move fast when holders choose to — and also that it moves only when they do.
8. **Fee spikes can freeze the tail and compress the schedule.** R9 prices calm fees (1–10 sat/vB). If migration compresses into a panic, fees at 50 sat/vB make every sub-7,957-sat output uneconomic and multiply the 98% cohort's bill to ~525 BTC. The 25% lane is voluntary; in a panic, ordinary users outbid migration transactions and the lane collapses to whatever miners choose.
9. **The total UTXO count disagrees by ~1.4% between sources.** btc.network (161.9M) and Clark Moody (161.6M) agree; Galaxy (159.6M) is lower. If Galaxy's total is right and the others over-count (e.g. by including outputs Galaxy excludes), the tail in R8 shrinks by ~2M outputs and ~2 days — immaterial to the verdict, but the discrepancy should be resolved by a single stated counting rule before anyone builds a schedule on it.
10. **The quantum timeline itself is uncertain in both directions.** No cryptographically relevant quantum computer is publicly demonstrated; the Corallo statement's signers said they had no private information about the 2 Dec 2026 US-government-referenced discoveries and knew of no specific attacks. If the threat is decades away, this re-check's urgency — and the permanent per-payment tax in R5 (2,900 sats per SHRINCS payment @10 sat/vB, forever) — is a real cost paid for a distant risk. If the threat is nearer than the 2+2-year window, the schedule is too slow regardless of lane size, because activation is the bottleneck and migration cannot start before the destination exists.

### Sources and reproduction notes

- **Presidio Bitcoin, *Quantum Readiness* report, April 2026** — https://github.com/presidiobtc/bitcoin-quantum (report: `index.md` / `presidio-bitcoin-quantum-readiness-v1-apr-2026.pdf`; Appendix: Quantum Migration Timeline Methodology, Tables 1–3; §Orderly Transition Scenario, "…~90% of bitcoin's value could move in ~4.4 days (~956k UTXOs), and ~98% in ~3.5 weeks (~5.3M UTXOs)").
- **mempool.space UTXO Set Report** (snapshot block 892,385, 14 Apr 2025; the May 18, 2025 figures Presidio cites) — https://research.mempool.space/utxo-set-report/ — size-band table (173,190,861 UTXOs) and script-type table used in §C of the script.
- **btc.network — Bitcoin Supply Audit & UTXO Analytics** (full-node `gettxoutsetinfo` snapshot, block 978,955, 6 Dec 2026: 161,914,724 outputs, 20,121,507 BTC, by script type) — https://btc.network/supply
- **Galaxy Research, 4 Dec 2026** (block 978,754: 159.6M UTXOs; thresholds ≥100/≥10/≥1/≥0.1/≥0.01/≥0.001/≥0.0001 BTC; durations 32 min / 4.1 h / 1.1 d / 5.0 d / 16 d / 35 d / 58 d / 121 d; 25%-lane figures 483 d full / 63 d ≥0.01) — secondary press coverage, underlying dataset not directly inspected: https://bitcoinversus.tech/2026/12/06/galaxy-bitcoin-post-quantum-migration-block-space-16-days-december-2026/ ; https://onchainbeat.com/news/2026/12/post-quantum-bitcoin-migration-would-fill-121-days-of-blocks/
- **duncan0k, UTXO exposure census, block 975,019** (Delving Bitcoin, 18 Nov 2026; 7,164,754.12 BTC = 35.6% exposed) — https://delvingbitcoin.org/t/how-much-btc-sits-behind-keys-or-scripts-already-on-chain-block-975-019/3088 — counts *and* values: https://github.com/duncan0k/btc-exposure-index/blob/main/results/975019/utxo-census-stats.json
- **Follow-up census, block 978,760** (Delving Bitcoin, 5 Dec 2026; 7,273,447 BTC = 36.1%; 5.36M BTC on 8.9M spent-from addresses; 62 addresses 2.24M, 624 addresses 3.55M) — https://delvingbitcoin.org/t/after-the-joint-statement-what-wallets-should-tell-everyday-users-about-quantum-exposure-right-now/3197
- **Bitcoin Optech Newsletter #434 (4 Dec 2026)** — joint statement summary, duncan0k census summary, 520-byte stack-element discussion — https://bitcoinops.org/en/newsletters/2026/12/04/
- **BIP-360 (P2MR):** Hunter Beast, Ethan Heilman, Isabel Foxen Duke — https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki
- **BIP-361 (sunset):** Lopp et al., Draft, merged as PR #1895, 14 Apr 2026 — https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki
- **SHRINCS draft BIP:** Conduition et al., 27 Aug 2026 — https://github.com/SHRINCS/shrincs-bip/blob/main/SHRINCS.md
- **NIST FIPS 204 (ML-DSA)** and **FIPS 205 (SLH-DSA)**, Aug 2024 — https://csrc.nist.gov/pubs/fips/204/final ; https://csrc.nist.gov/pubs/fips/205/final
- **Muneeb Ali, Token2049 Singapore keynote, 8 Oct 2026** (2+2-year clock; spoken capacity words "slashed by up to 97%") — primary transcript via https://youtube2text.diguardia.org/v/muneeb-ali-the-frontier-of-bitcoin-token2049-singapore-2026-5MN4mcdfdbc (video 5MN4mcdfdbc, TOKEN2049 channel); press report: https://cryptobriefing.com/muneeb-ali-bitcoin-post-quantum-timeline/
- **Corallo-group joint statement (3 Dec 2026):** Delving Bitcoin post by Pieter Wuille — via Optech #434; original X post https://x.com/TheBlueMatt/status/2128598941738709310
- **Chain tip / fees at writing:** block 979,127 (mempool.space); Clark Moody dashboard (UTXO set 161,645,162 at block 979,128; min fee 1 sat/vB, median 2 sat/vB) — https://bitcoin.clarkmoody.com/dashboard/ ; Blockchair stats (circulation 20,122,246 BTC at block 979,127) — https://api.blockchair.com/bitcoin/stats
- **House research base + round-1 migration proposal (per-input vB tables, P2MR + SHRINCS-first):** `~/workspace/aibtc/pathways/research/RESEARCH-BASE.md`; https://github.com/mikeytenji/aibtc-pathways-proposals/blob/main/migration.md — Pathways Lead `lead_0mxatovn2441d9861fb440052`.
- **Reproduction:** `presidio-recheck.py` (same workspace): `days = N × WU ÷ 3,999,100 ÷ 144 ÷ lane`; `fee_BTC = N × vB × rate ÷ 10⁸`; batched per-UTXO WU = input WU + 213/k. All tables in this document are that script's output.
- **What I could not verify (omitted, not invented):** the within-band value distribution behind the 98% range (reported as a range, not a point); the exposed *output count* inside the 90%/98% cohorts (verified floor + bound only); Galaxy's primary dataset (used via secondary coverage, flagged); a primary recording of Ali's talk beyond the verified transcript (used); any testnet/mainnet deployment of P2MR + SHRINCS (none claimed).
