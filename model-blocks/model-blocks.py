#!/usr/bin/env python3
"""Model (b): BIGGER BLOCKS for a SHRINCS-era Bitcoin.
Bounty: "Benchmark bigger blocks vs shorter block intervals for a SHRINCS-era
Bitcoin (Pathways case tradeoffs)", AIBTC mxgw3doj4cfdb83c3a4a.

Sources / inputs (all from the house research base unless noted):
- RESEARCH-BASE.md: block weight limit 4,000,000 WU; witness 1 WU/B,
  non-witness 4 WU/B; SHRINCS stateful sig 548 B, stateless 5,777 B;
  SHRINCS verify 255-509 SHA-256 compressions (stateful), up to 2,792
  (stateless); P2MR+SHRINCS per-input mailing-list figures 948 WU stateful /
  6,177 WU stateless.
- proposals/tradeoffs.md A10: 1-in/1-out weights P2TR 442 WU, SHRINCS
  stateful 1,160 WU, ML-DSA-44 4,144 WU, SHRINCS stateless 6,389 WU,
  SLH-DSA-128s 8,300 WU; arithmetic method (41 B non-witness input = 164 WU,
  43 B P2TR output = 172 WU, ~10 B tx overhead = 40 WU).
- Reference post (Jakob @jakob_btc, X): 1-in/2-out model, Taproot ~154 vB,
  stateful SHRINCS ~298 vB, stateless ~1,605 vB.
- Lopp 2025 node performance tests (blog.lopp.net, Dec 2025): Bitcoin Core
  30.0 full validation (assumevalid=0) to block 928,000 in 12 h 7 min on an
  Intel i7-8700 (6 cores, 2018), 32 GB RAM, NVMe SSD; 690 GB downloaded;
  3.238e9 ECDSA verifications at 5,130 ns each (4.6 h pure-verify floor).

MODEL CHOICE (honest discrepancy note): tradeoffs.md uses 1-in/1-out
(110.5 vB P2TR); the post uses 1-in/2-out (~154 vB). BOTH are recomputed
below from first principles. Capacity tables use the post's 1-in/2-out model
as primary (a payment has a change output) and show 1-in/1-out as cross-check.
"""
import math

# ---------------------------------------------------------------- byte model
# Non-witness bytes: version 4 + input-count 1 + locktime 4 = 9, plus output
# count 1 = 10 B of fixed overhead. Input: 32 txid + 4 vout + 1 scriptSig
# len + 4 sequence = 41 B. Output: 8 value + 1 script len + 34 scriptPubKey
# (1 OP + 1 push + 32 bytes, P2TR/P2MR) = 43 B.
FIXED_NW = 10      # bytes, x4 WU
INPUT_NW = 41      # bytes, x4 WU
OUTPUT_NW = 43     # bytes, x4 WU

# Witness bytes per spend type (1 input). P2TR key-path: 1 (n items) + 1 (len)
# + 64 (sig) = 66 B. P2MR+SHRINCS / ML-DSA: taken from the mailing-list
# per-input figures in RESEARCH-BASE (948 WU stateful / 6,177 WU stateless
# per input, incl. the 164 WU non-witness input), i.e. witness = per-input
# WU - 164. A minimal bottom-up count (sig + 33 B depth-1 control block +
# ~52 B leaf script + length prefixes) comes out ~147 WU SMALLER than the
# mailing-list figure for BOTH SHRINCS paths (see section 1 output); the
# residual is unexplained witness bytes in the mailing-list model, so the
# mailing-list totals are used for the tables, not the smaller bottom-up.
WITNESS = {
    "P2TR": 66,
    # per-input WU from RESEARCH-BASE minus 164 WU non-witness input:
    "SHRINCS-stateful": 948 - 164,    # = 784 WU
    "SHRINCS-stateless": 6177 - 164,  # = 6,013 WU
    # tradeoffs.md A10: ML-DSA-44 1-in/1-out = 4,144 WU; per-input =
    # 4,144 - 172 (output) - 40 (overhead) = 3,932 WU -> witness 3,768.
    "ML-DSA-44": 3932 - 164,          # = 3,768 WU
    # SLH-DSA-128s 1-in/1-out = 8,300 WU -> per-input 8,088 -> witness 7,924.
    "SLH-DSA-128s": 8088 - 164,       # = 7,924 WU
}

def tx_weight(n_out, kind):
    nw = FIXED_NW + INPUT_NW + n_out * OUTPUT_NW
    return 4 * nw + WITNESS[kind]

def tx_serialized(n_out, kind):
    # Serialized bytes = non-witness bytes + witness bytes.
    nw = FIXED_NW + INPUT_NW + n_out * OUTPUT_NW
    return nw + WITNESS[kind]

KINDS = ["P2TR", "SHRINCS-stateful", "ML-DSA-44", "SHRINCS-stateless",
         "SLH-DSA-128s"]

print("=== (1) BYTE-BY-BYTE WEIGHT ARITHMETIC (1 input) ===")
print("Non-witness: fixed 10 B (version 4 + counts 2 + locktime 4) = 40 WU;")
print("  input 41 B = 164 WU; output 43 B = 172 WU each. Witness 1 WU/B.")
for kind in KINDS:
    w11 = tx_weight(1, kind)
    w12 = tx_weight(2, kind)
    print(f"{kind:18s} 1-in/1-out {w11:5d} WU = {w11/4:8.2f} vB | "
          f"1-in/2-out {w12:5d} WU = {w12/4:8.2f} vB | "
          f"serialized 1-in/2-out {tx_serialized(2, kind):5d} B")
print("Cross-check vs tradeoffs.md A10 (1-in/1-out): P2TR 442 (exact), "
      "stateful 1,160 (exact), ML-DSA-44 4,144 (exact), stateless 6,389 (exact).")
print("Cross-check vs Jakob post (1-in/2-out): P2TR 153.5 vB vs post ~154 "
      "(exact); stateful 333.0 vB vs post ~298 (post ~35 vB / 140 WU lower);")
print("  stateless 1,640.2 vB vs post ~1,605 (post ~35 vB / 141 WU lower).")
print("  The post's implied per-input witness is ~140 WU smaller than the")
print("  mailing-list model in both SHRINCS paths -- a script/control-block")
print("  assumption difference, not an arithmetic error. Tables below use")
print("  the mailing-list (tradeoffs.md) figures; using the post's figures")
print("  would raise SHRINCS throughput by ~10% (stateful) / ~2% (stateless).")
print("Bottom-up check: minimal witness = sig + 33 B control block + ~52 B")
print("  leaf script + 4 B prefixes = stateful 637 B vs mailing-list 784 B;")
print("  stateless 5,866 B vs 6,013 B. Residual ~147 WU in both cases;")
print("  mailing-list totals used (conservative = larger).")

# ---------------------------------------------------------------- (b) tables
LIMITS = [4_000_000, 8_000_000, 42_000_000]
MIXES = {
    "all-stateful": {"SHRINCS-stateful": 1.0},
    "all-stateless": {"SHRINCS-stateless": 1.0},
    "50/50": {"SHRINCS-stateful": 0.5, "SHRINCS-stateless": 0.5},
}
BLOCKS_PER_YEAR = 365.25 * 24 * 6   # 52,596 blocks/year at 10-min intervals
BLOCKS_PER_DAY = 144

def mix_weight(mix, n_out=2):
    return sum(w * tx_weight(n_out, k) for k, w in mix.items())

def mix_serialized(mix, n_out=2):
    return sum(w * tx_serialized(n_out, k) for k, w in mix.items())

print("\n=== (2) PAYMENTS PER BLOCK AND PER SECOND (1-in/2-out primary) ===")
print("tx/s uses the 600 s mean block interval.")
for limit in LIMITS:
    for name, mix in MIXES.items():
        w = mix_weight(mix)
        n = int(limit // w)
        print(f"limit {limit/1e6:5.1f}M WU  {name:14s} weight {w:8.1f} WU "
              f"-> {n:6d} payments/block = {n/600:6.2f} tx/s")
print("-- 1-in/1-out cross-check (same limits/mixes) --")
for limit in LIMITS:
    for name, mix in MIXES.items():
        w = mix_weight(mix, n_out=1)
        n = int(limit // w)
        print(f"limit {limit/1e6:5.1f}M WU  {name:14s} weight {w:8.1f} WU "
              f"-> {n:6d} payments/block = {n/600:6.2f} tx/s")
print("Reference: today's P2TR 1-in/2-out at 4M WU: "
      f"{4_000_000 // tx_weight(2, 'P2TR')} payments/block = "
      f"{(4_000_000 // tx_weight(2, 'P2TR'))/600:.2f} tx/s.")

print("\n=== (3) WHY ~42M WU IS THE INTERESTING NUMBER ===")
p2tr_w = tx_weight(2, "P2TR")
for kind in ("SHRINCS-stateful", "SHRINCS-stateless"):
    restore = tx_weight(2, kind) / p2tr_w * 4_000_000
    print(f"{kind:18s} restores today's P2TR throughput at "
          f"{tx_weight(2, kind)}/{p2tr_w} x 4M = {restore/1e6:.2f}M WU")
print("So 8M WU ~= the stateful-restoration point (8.68M) and 42M WU ~= the")
print("stateless-restoration point (42.74M). 42M is the weight limit that")
print("lets an all-stateless SHRINCS network carry today's payment rate.")
print("1-in/1-out version of the same arithmetic: stateless restoration =")
print(f"  {tx_weight(1, 'SHRINCS-stateless')}/{tx_weight(1, 'P2TR')} x 4M = "
      f"{tx_weight(1, 'SHRINCS-stateless')/tx_weight(1, 'P2TR')*4:.2f}M WU;")
print("  the 42M figure belongs to the 1-in/2-out (payment + change) model.")

print("\n=== (4) BANDWIDTH PER NODE (full blocks, steady state) ===")
print("ASSUMPTIONS (stated): compact-block relay (BIP 152) is the norm, so a")
print("node downloads one compact sketch per block: 80 B header + 6 B short")
print("txid per tx + missing txs (assumed 2% of txs, fetched at full")
print("serialized size). The node relays the sketch to 8 full-relay peers")
print("(Bitcoin Core default: 8 outbound full-relay peers). Header")
print("announcements and tx relay are excluded (unchanged by block size).")
print("Full-block row = no-compact-blocks upper bound (new peer / IBD).")
for limit in LIMITS:
    for name, mix in MIXES.items():
        n = int(limit // mix_weight(mix))
        ser = mix_serialized(mix)
        sketch = 80 + 6 * n + 0.02 * n * ser
        down = sketch / 600            # B/s download
        up = 8 * sketch / 600          # B/s upload (relay to 8 peers)
        full = (80 + n * ser) / 600    # B/s, full-block download only
        print(f"limit {limit/1e6:5.1f}M WU  {name:14s} n={n:6d} sketch "
              f"{sketch/1024:8.1f} KiB/block -> down {down/1024:7.2f} KiB/s, "
              f"up {up/1024:7.2f} KiB/s, total {((down+up))/1024:7.2f} KiB/s "
              f"| full-block download {full/1024:7.2f} KiB/s")
print("Note: compact sketches stay small because missing-tx share is low;")
print("bandwidth scales ~linearly with tx count, not with witness bytes.")

print("\n=== (5) CHAIN GROWTH PER YEAR (full blocks) ===")
print("Block bytes = 80 B header + ~3 B tx-count varint + n x avg serialized")
print("tx size. 52,596 blocks/year. 1 GB = 1e9 bytes.")
for limit in LIMITS:
    for name, mix in MIXES.items():
        n = int(limit // mix_weight(mix))
        block_bytes = 80 + 3 + n * mix_serialized(mix)
        gpy = block_bytes * BLOCKS_PER_YEAR / 1e9
        print(f"limit {limit/1e6:5.1f}M WU  {name:14s} block "
              f"{block_bytes/1e6:7.2f} MB -> {gpy:7.1f} GB/year "
              f"({gpy/1024:.2f} TB/year)")
print("Reference: today's chain grows ~50-80 GB/year (Spark/Lopp summaries,")
print("mid-2026: blockchain ~700 GB, +~12%/year). A 42M all-stateless chain")
print("grows ~2.1 TB/year -- roughly 25-40x today's rate in byte terms.")

# ------------------------------------------------------- (iv) initial sync
print("\n=== (6) INITIAL SYNC TIME (incremental: one extra year of chain) ===")
print("REFERENCE MACHINE (published benchmark): Jameson Lopp 2025 tests,")
print("blog.lopp.net/2025-bitcoin-node-performance-tests (Dec 2025): Intel")
print("i7-8700, 6 cores (2018), 32 GB RAM, NVMe SSD; Bitcoin Core 30.0,")
print("assumevalid=0, to block 928,000: 12 h 7 min wall, 690 GB downloaded,")
print("3.238e9 ECDSA verifications at 5,130 ns each = 4.6 h pure-verify floor.")
print("MODEL: sync is verify-bound (Lopp: CPU-bound with assumevalid=0).")
print("SHA-256 compression rate ASSUMPTION (labelled, not measured): 10M")
print("compressions/s/core (640 MB/s single-core SHA-256, OpenSSL-class, no")
print("SHA-NI); 5 worker threads (Core default par = cores-1). Sensitivity")
print("at 5M and 50M comp/s/core shown. SHRINCS verify: stateful worst 509")
print("compressions, stateless 2,792 (RESEARCH-BASE); best case stateful 255.")
print("HONEST FLAG: RESEARCH-BASE also says SHRINCS is 4-16x faster PER BYTE")
print("than Schnorr verify. At 10M comp/s/core, stateful worst-case is")
print("509/10e6 = 50.9 us per sig = 93 ns/B vs Schnorr ~5.1 us/64 B = 80 ns/B")
print("-- i.e. NOT faster per byte at this rate. The 4-16x claim implies")
print(">= ~50M comp/s/core (SHA-NI-class). It is NOT independently")
print("reproduced here; the sensitivity columns bracket it.")
COMP = {"SHRINCS-stateful": 509, "SHRINCS-stateless": 2792}
THREADS = 5
for rate in (5_000_000, 10_000_000, 50_000_000):
    print(f"-- SHA-256 rate {rate/1e6:.0f}M compressions/s/core, {THREADS} threads --")
    for limit in LIMITS:
        for name, mix in MIXES.items():
            n = int(limit // mix_weight(mix))
            comp_per_block = n * sum(w * COMP[k] for k, w in mix.items())
            comp_per_year = comp_per_block * BLOCKS_PER_YEAR
            secs = comp_per_year / (rate * THREADS)
            print(f"  limit {limit/1e6:5.1f}M WU  {name:14s} "
                  f"{comp_per_block/1e6:7.2f}M comp/block -> "
                  f"one extra year syncs in {secs/3600:6.2f} h "
                  f"({secs/60:7.1f} min)")
print("Baseline for scale: syncing the pre-SHRINCS history to block 928,000")
print("took 12.1 h wall on this machine (Lopp 2025). One extra SHRINCS-era")
print("year at 4M WU adds ~0.5 h at the central rate (0.1-1.0 h across the")
print("sensitivity range); at 42M stateless it adds ~10x that verify work,")
print("but still hours, not days -- because verify is ~50 us/sig, not seconds/sig.")

print("\n=== (7) WORST-CASE BLOCK VALIDATION TIME ===")
print("Same machine/rate assumptions as (6). Worst case = full block, every")
print("input uses the most expensive verify path (stateful 509 / stateless")
print("2,792 compressions). ECDSA reference: 6,514 P2TR txs/block x 5.13 us")
print("single-thread = 33.4 ms total CPU, ~6.7 ms wall on 5 threads.")
for rate in (5_000_000, 10_000_000, 50_000_000):
    print(f"-- SHA-256 rate {rate/1e6:.0f}M comp/s/core, {THREADS} threads --")
    for limit in LIMITS:
        for name, mix in MIXES.items():
            n = int(limit // mix_weight(mix))
            comp = n * sum(w * COMP[k] for k, w in mix.items())
            wall = comp / (rate * THREADS)
            print(f"  limit {limit/1e6:5.1f}M WU  {name:14s} n={n:6d} "
                  f"{comp/1e6:7.2f}M compressions -> {wall*1000:8.1f} ms/block")
print("Even the worst case (42M all-stateless, slowest rate) validates in")
print("~0.7 s -- far inside the 600 s block interval. Validation time is NOT")
print("the binding constraint on bigger blocks; bandwidth, disk growth and")
print("UTXO-set I/O are. (A full worst-case analysis would also add UTXO")
print("cache misses; not modelled -- see MODEL-RESULTS.md.)")
