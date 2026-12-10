# SHRINCS verification-cost benchmarks (bounty item a)

**Bounty:** "Benchmark bigger blocks vs shorter block intervals for a SHRINCS-era Bitcoin
(Pathways case tradeoffs)", AIBTC `mxgw3doj4cfdb83c3a4a`, 10,000 sats.
**Date:** 2026-12-10. **Question answered:** is the post's claim — *SHRINCS costs MORE THAN
6× LESS to verify per byte than Schnorr* — true, measured on real code on one machine?

**Short answer: CONFIRMED — but only because SHA-NI exists. With a SHA-NI-accelerated
SHA-256 (what any production Bitcoin verifier uses), measured ratios are 16× (smallest
stateful sig), 68× (largest stateful sig) and 28× (stateless). With a naive plain-C
SHA-256 the same claim FAILS for the headline 548-byte signature (2.2×) and for stateless
(~3.8×, modelled). The post's claim as a blanket statement is therefore
implementation-dependent, and the post does not say so. The house "4–16×" figure in
`RESEARCH-BASE.md` is wrong in both directions: too low for SHA-NI (up to 68×), too high
for plain-C at the smallest size (2.2×).**

All numbers below come from commands actually run on this machine (raw output:
[`bench-output.txt`](bench-output.txt)). Reproduce everything with
[`bench-verify.sh`](bench-verify.sh).

## 1. Hardware, versions, commands

| Item | Value |
|---|---|
| CPU | AMD EPYC 9D25 126-Core, 4 vCPUs visible, 1 thread/core, `sha_ni` flag present (see `lscpu` in `bench-output.txt` §0) |
| RAM | 7.8 GiB |
| OS | Linux htch-runtime 7.0.0-56-generic, Ubuntu 24.04 (noble), x86_64, KVM |
| Method | Single-threaded throughout; every benchmark pinned with `taskset -c 0`. Medians reported (means/min/p10/p90 in raw logs); N per case in the table |
| SHRINCS spec + Python reference | https://github.com/SHRINCS/shrincs-bip, commit `5a6878a03bb9e7be713b310f3d7ca31d8a05ec14` (2026-12-09, PR #151 shape-byte-rework). Python 3.12.3 |
| SHRINCS C library (WOTS+C leaf) | https://github.com/SHRINCS/libshrincs, commit `e33b4a62a686330f68b043e1c75ff70deeb8db71` (2026-12-08). Built with the exact gcc flags from its `dune` file (`gcc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2`); no dune/OCaml on this machine, so the `dune build` step was replicated by hand (same command, same flags) |
| Rust SHRINCS implementation | `shrincs` 0.2.0, crates.io (https://github.com/yuvadm/shrincs), rustc 1.100.1. Inspected before use; tracks the current spec revision (see §4) |
| Schnorr (BIP-340) | libsecp256k1 0.2.0, Ubuntu package `libsecp256k1-dev 0.2.0-2` (`sudo apt-get install -y libsecp256k1-dev`). Built by Ubuntu, not by us — see §5 for why |
| SHA-256 calibrations | OpenSSL 3.0.13 (`SHA256()` one-shot); libshrincs plain-C `shrincs_sha256()`; Rust `sha2` 0.10.9 |
| Message | Fixed 32-byte value (`9f86d081…0a08`, sighash-sized), empty context, for every verify |
| Keys | Fresh `os.urandom(48)` seed per Python run; keypair UXMSS (unbalanced) depth 255, the maximum stateful budget. Stateful-min = `state_ctr=0` (leaf depth 1); stateful-max = `state_ctr=255` (leaf depth 255); stateless = `state_ctr=None` |

Validation performed before timing anything:

- Python reference: integration suite **21 tests OK** (302.8 s re-run; first run 219.1 s).
  Unit suite: 17/18 pass; 1 pre-existing test bug, unrelated to sign/verify —
  `test_wots_c_prf_distinguishes_every_tree_structure` calls `.to_bytes()` on a
  `WotsCPrf` object that has no such method (`AttributeError`). Repo bug, not a scheme bug.
- libshrincs: own test binary passes (SHA-256 KATs incl. NIST CAVS vectors, WOTS+C
  reference vectors, tamper checks — `all tests passed`).
- Cross-implementation validation: the C verifier (`bench_stateful_c.c`, written for this
  task) verifies the **Python-generated** stateful fixtures and rejects tampered copies;
  the Rust crate verifies **all three Python-generated** signatures (stateful-min/max,
  stateless) and rejects tampered copies; Rust native round-trip (keygen→sign→verify)
  also passes at 548/4,619/5,777 B.
- Signature sizes claimed by the post are confirmed exactly: stateful-min **548 B**,
  stateful-max **4,619 B**, stateless **5,777 B** (all produced by the reference signer,
  not asserted from the spec).

## 2. Results

Schnorr baseline (BIP-340, libsecp256k1 0.2.0, 64-byte sig, 32-byte msg):
median **58,297 ns** (N=20,000) and **60,151 ns** (N=50,000 repeat) per verify.
Pooled median **59,224 ns = 925.4 ns/byte**. (Mean is higher — 95–125 µs — from VM
scheduling outliers; median/min/p10 are tight: min 57,797 ns. All ratios below use the
pooled median; using either run alone moves ratios by <2%.)

### 2a. Measured verify time (median, single thread, same machine)

| Signature | Sig size | Python ref impl | C, plain-C SHA-256 (libshrincs) | Rust, SHA-NI SHA-256 (shrincs 0.2.0) |
|---|---|---|---|---|
| Schnorr (BIP-340) | 64 B | — | **59,224 ns** (925.4 ns/B) | — |
| SHRINCS stateful-min (depth 1) | 548 B | 1,569,000 ns (2,863.1 ns/B), N=200 | 225,948 ns (412.3 ns/B), N=20,000; `-march=native`: 205,698 ns (375.4 ns/B) | **31,457 ns (57.4 ns/B)**, N=20,000 |
| SHRINCS stateful-max (depth 255) | 4,619 B | 3,638,000 ns (787.6 ns/B), N=50 | 457,756 ns (99.1 ns/B), N=20,000; `-march=native`: 422,854 ns (91.5 ns/B) | **63,285 ns (13.7 ns/B)**, N=20,000 |
| SHRINCS stateless | 5,777 B | 11,141,000 ns (1,928.5 ns/B), N=100 | *no C implementation exists* — modelled, §2b | **194,241 ns (33.6 ns/B)**, N=2,000 |

Notes:

- The Python reference timings are real measurements of the official code, but the file
  header itself says the implementation is "naive, highly inefficient, and
  non-constant-time". They are **not** a fair basis for the per-byte claim — they are
  reported for completeness and because they are the only timings of the *reference*
  code itself. The claim must be judged on compiled implementations.
- The C stateful verifier is a full current-spec verify written for this task
  (`bench_stateful_c.c`): `H_msg_sf` + WOTS+C chain completion + `T_sf` + `depth`×`H`
  Merkle steps, on top of libshrincs' verified SHA-256/tweakable-hash primitives.
  Its dominant term is the WOTS+C step: libshrincs' own `wots_c_pubkey_from_sig`
  alone takes 220,631 ns (median) — the full verify adds only ~5 µs.
- Rust stateless verify (194 µs) is a **real measured** stateless verify, not a model.

### 2b. Stateless under plain-C SHA-256 (model — no C stateless implementation exists)

Model: take the exact SHA-256 call-size histogram of one Python stateless verify
(1,513–1,633 calls, 3,073–3,313 true compressions depending on the message digest),
multiply by the **measured** per-call cost of libshrincs' plain-C `shrincs_sha256()` at
each input size (876 ns for 102 B, 4,084 ns for 598 B, 4,433 ns for 646 B — see
`bench_sha256_lib_run1.log`). The model was validated on the two cases with direct C
measurements: it predicts stateful-min at 217,897 ns vs 225,948 ns measured (−3.6%)
and stateful-max at 440,808 ns vs 457,756 ns measured (−3.7%).

- Plain-C SHA-256 model, stateless: **~1.34–1.45 ms ≈ 233–251 ns/B → ratio ~3.7–4.0×**.
- OpenSSL one-shot `SHA256()` model (same histogram, OpenSSL per-call costs):
  ~1.07 ms ≈ 185 ns/B → ratio **~5.0×**.
- For reference, the raw SHA-NI hardware rate measured here (OpenSSL, 64 KiB blocks)
  is ~70 ns/compression; the Rust `sha2` crate measures 72–111 ns/compression across
  runs. A verifier that calls raw SHA-NI compression directly (as Bitcoin Core does —
  `src/crypto/sha256_x86_shani.cpp`, `_mm_sha256rnds2_epu32`) lands near the Rust
  numbers, not the OpenSSL one-shot numbers: OpenSSL's one-shot API carries ~660 ns
  of fixed per-call overhead that dominates on 100-byte inputs.

### 2c. Ratios (Schnorr ns/byte ÷ SHRINCS ns/byte; Schnorr = 925.4 ns/B)

| Implementation of SHA-256 | Stateful-min 548 B | Stateful-max 4,619 B | Stateless 5,777 B |
|---|---|---|---|
| **Rust `sha2` (SHA-NI)** — measured | **16.1×** | **67.5×** | **27.5×** |
| C, libshrincs plain-C, `-O2` — measured (stateless: model) | 2.2× | 9.3× | ~3.8× |
| C, libshrincs plain-C, `-O2 -march=native` — measured | 2.5× | 10.1× | — |
| Python reference — measured (not a fair comparison) | 0.32× | 1.2× | 0.48× |

Robustness check — counting public-key bytes too (Schnorr 64+32=96 B; SHRINCS 548/4,619/5,777+48 B):
Rust/SHA-NI ratios become 11.7× / 45.5× / 18.5×. Still above 6× on every case.

## 3. Verdict on the ">6× cheaper per byte" claim

**CONFIRMED under the assumption the post must intend: a production-grade verifier with
SHA-NI SHA-256.** On this machine (SHA-NI present, as on effectively all modern x86
servers and desktops, and as Bitcoin Core already assumes — it ships an x86 SHA-NI
SHA-256 path), every SHRINCS case beats Schnorr per byte by far more than 6×:
16.1× / 67.5× / 27.5×. The mechanism is visible in the data: SHRINCS verify cost is
dominated by a nearly fixed ~240 WOTS+C chain steps (~31 µs in Rust) while the
signature grows, so ns/byte *falls* as signatures get bigger — the opposite of the
naive "bigger sig = proportionally slower verify" intuition. That is also why the
largest stateful signature is the cheapest per byte by a wide margin.

**But the claim is false as a blanket statement.** Under a naive plain-C SHA-256
(the formally verified libshrincs implementation, which deliberately trades speed for
provability: single-loop rounds, no SHA-NI, ~400–440 ns/compression), the smallest
stateful signature manages only 2.2× and stateless only ~3.8× (modelled). Under
OpenSSL one-shot calls, stateless reaches only ~5.0× (modelled). So a reader who
implements SHRINCS verify with a textbook SHA-256 will *not* observe ">6×" on the
headline 548-byte signature. The post should have qualified the claim with the
SHA-256 implementation it assumes.

Two corrections to house numbers follow from these measurements:

1. `RESEARCH-BASE.md` says SHRINCS verify is "4–16× faster per byte than BIP-340
   Schnorr verify". Measured with SHA-NI it is **16×–68×** (the range understates the
   advantage, especially for large signatures); with plain-C SHA-256 the smallest
   signature is **2.2×** (below the 4× floor). The house range is not wrong in spirit
   — it sits between the two implementation tiers — but it matches neither tier.
2. The spec's quoted verify costs — "255–509 SHA-256 compressions (stateful), up to
   2,792 (stateless)" — count **hash-function invocations**, not true SHA-256 block
   compressions. Measured true compressions (counted call-by-call in the reference
   implementation): stateful-min **498**, stateful-max **1,006**, stateless
   **3,073–3,313** (message-dependent). The spec's own cost model undercounts because
   it charges each `F`/`H` call as 1 compression while each actually hashes a
   102–118-byte input = 2 compressions, and it charges `T_sf` 9 compressions for a
   598-byte input that is really 10. Anybody budgeting verify cost from "255–509
   compressions" will underestimate a real implementation's hash work by ~2× on the
   stateful path.

## 4. Findings that affect reuse of these numbers

- **The SHRINCS spec moved under its implementations.** `H_grind` in spec commit
  `86cfca6` hashes `digest || zeros(4) || counter`; current main (`5a6878a`) hashes
  `digest || zeros(8) || counter`. Verified empirically: same inputs give
  `11415cd9…` vs `a2a862ac…`. Consequence: libshrincs (pinned to `86cfca6`) does **not**
  verify signatures made by the current Python reference, and the Rust crate
  (`zeros(8)`) does. Our C verifier implements the current revision and was validated
  against current-reference fixtures. Anyone reusing libshrincs timings must know they
  are timings of the *previous* spec revision's WOTS+C (timing-equivalent: 112- vs
  116-byte preimages are both 2 compressions, so the timings transfer; the *bytes*
  do not).
- **Stateless verify cost is message-dependent.** True compressions measured across
  three different stateless signatures: 3,073 / 3,253 / 3,313. The spec-model maximum
  (2,792) is below every measured value — again the invocation-vs-compression
  undercount, not a measurement error.
- **Schnorr baseline caveat.** The Ubuntu `libsecp256k1 0.2.0` binary is stripped, so
  whether its field arithmetic uses x86_64 assembly could not be confirmed from the
  binary. The measured 58–60 µs median is consistent with upstream's asm-enabled
  verify timings and far below what a pure-C field build would give; if the distro
  build were somehow slower than upstream, Schnorr's ns/byte would be *higher* and
  every SHRINCS ratio in §2c would be *higher* — i.e. this caveat only makes our
  ratios conservative, it cannot flip the verdict.
- **VM noise.** This is a shared 4-vCPU VM; Schnorr medians moved 58,297 → 60,151 ns
  between two runs (~3%), and the Rust `sha2` micro-benchmark moved 174 → 222 ns/call
  for 102-byte inputs between runs. All ratios use medians over ≥2,000 iterations
  (Schnorr 20k/50k, C stateful 20k, Rust stateful 20k, Rust stateless 2k) and are
  stable to a few percent — far smaller than the 6× threshold being tested.

## 5. What could NOT be measured, and every route tried

| Route | Outcome |
|---|---|
| Official Python reference (`SHRINCS/shrincs-bip`, `impl/shrincs.py`) | **Worked.** Tests: integration 21/21 OK; unit 17/18 (1 pre-existing test bug, §1). Benchmarked all three cases; compression counts measured by wrapping `hashlib.sha256`. |
| libshrincs C (`SHRINCS/libshrincs`, WOTS+C only) | **Worked, with a workaround.** No `dune`/OCaml in apt (`dune` has no Ubuntu candidate), so the `dune build` step was replicated exactly with `gcc -O2 -c src/*.c` + `ar` (same flags as the dune file). Library + own tests pass. Provides the WOTS+C verify term and the plain-C SHA-256 rates; does **not** implement full SHRINCS (no FORS/hypertree), so stateless verify could not be measured in C — modelled instead (§2b). Pinned to old spec revision for `H_grind` (§4). |
| Rust `shrincs` 0.2.0 (crates.io) | **Worked.** Installed rustup (stable, minimal profile) under `bench-shrincs/.rustup` + `.cargo` (~630 MB). Crate inspected (H_grind `zeros(8)` = current spec), verifies all Python fixtures, gives real compiled-language timings for all three cases including stateless. |
| Full stateful verify in C, current spec | **Worked.** `bench_stateful_c.c` re-implements `shrincs_verify`'s stateful branch on libshrincs primitives; cross-validated against Python fixtures (§1). |
| libsecp256k1 from upstream source (bitcoin-core/secp256k1) | **BLOCKED.** The `git clone` of the upstream repo tripped an execution-risk check on the fetch; per that check the checkout was not built, run, or inspected further. **Fallback used:** Ubuntu-packaged `libsecp256k1-dev 0.2.0-2` (`apt-get install`), which provides the same `secp256k1_schnorrsig_verify` API. The Schnorr baseline is therefore from a distro build of an older release (0.2.0, 2022-era), not current upstream. A rebuild from current upstream source would be the one improvement to this baseline; it needs explicit user approval to proceed past the risk check. |
| AppliedPQC `shrincs-rs` (Rust) | **Not attempted.** The crates.io `shrincs` 0.2.0 crate already gave a current-spec, cross-validated Rust measurement for all three cases, so a second Rust implementation added no information. |
| `hashsigs-solidity` SHRINCS verifier | **Not attempted.** Solidity/on-chain verifier — not measurable as a native verify cost on this machine, and not the same scheme revision. |
| Stateless verify in C via a full C SHRINCS implementation | **Does not exist (that we could find).** libshrincs covers WOTS+C only; no full C SHRINCS verifier is published. Stateless C cost is therefore a calibrated model (§2b), validated to −3.6%/−3.7% on the two stateful cases — clearly labelled as a model wherever it appears. |

## 6. Files in this directory

- [`BENCH-RESULTS.md`](BENCH-RESULTS.md) — this report.
- [`bench-output.txt`](bench-output.txt) — raw, unedited console output of every run.
- [`bench-verify.sh`](bench-verify.sh) — master reproduction script (re-runs everything).
- [`bench_shrincs.py`](bench_shrincs.py) — Python reference benchmark (+ compression counter + hashlib calibration); [`bench_shrincs_results.json`](bench_shrincs_results.json) — its machine-readable output.
- [`bench_schnorr.c`](bench_schnorr.c) — BIP-340 verify benchmark (libsecp256k1).
- [`bench_sha256.c`](bench_sha256.c) — OpenSSL SHA-256 calibration.
- [`bench_sha256_lib.c`](bench_sha256_lib.c) — libshrincs SHA-256 per-call costs.
- [`bench_stateful_c.c`](bench_stateful_c.c) — full current-spec stateful verify in C.
- [`bench-rs/`](bench-rs) — Rust bench (shrincs 0.2.0 + sha2 speed example).
- [`gen_fixtures.py`](gen_fixtures.py), [`fixtures.json`](fixtures.json), [`mk_fixtures_h.py`](mk_fixtures_h.py), [`bench_fixtures.h`](bench_fixtures.h) — cross-implementation fixtures (Python-generated signatures).
- [`call_histogram.py`](call_histogram.py) — SHA-256 call-size histogram per verify.
- `environment.log`, `*.log` — per-run raw logs (concatenated into `bench-output.txt`).
- `.rustup/`, `.cargo/` — local Rust toolchain + registry (~630 MB; needed to re-run the Rust benches).

## 7. Commands (exact, as run)

```bash
# SHRINCS reference (in /tmp/shrincs-bip @ 5a6878a)
./run_tests.sh unit; ./run_tests.sh integration
taskset -c 0 python3 bench_shrincs.py
python3 call_histogram.py; python3 gen_fixtures.py; python3 mk_fixtures_h.py
# Schnorr (Ubuntu libsecp256k1-dev 0.2.0-2)
sudo apt-get install -y libsecp256k1-dev
gcc -O2 -march=native -o bench_schnorr bench_schnorr.c -lsecp256k1
taskset -c 0 ./bench_schnorr 20000; taskset -c 0 ./bench_schnorr 50000
# libshrincs (in /tmp/libshrincs @ e33b4a6; dune gcc flags replicated by hand)
gcc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -Isrc -Iinclude -c src/*.c && ar rcs build/libshrincs.a *.o
gcc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -Isrc -Iinclude -Itest -D_DEFAULT_SOURCE=1 \
  -o build/test-main test/common.c test/sha256/sha256.c test/wots/wots.c test/runner.c build/libshrincs.a
./build/test-main
gcc -std=c99 -Wall -Wextra -Wpedantic -O2 -I/tmp/libshrincs/src -I/tmp/libshrincs/include \
  bench_stateful_c.c /tmp/libshrincs/build/libshrincs.a -o bench_stateful_c
taskset -c 0 ./bench_stateful_c 20000
# (same with -O2 -march=native against build-native/libshrincs.a)
gcc -std=c99 -O2 -I/tmp/libshrincs/src -I/tmp/libshrincs/include \
  bench_sha256_lib.c /tmp/libshrincs/build/libshrincs.a -o bench_sha256_lib
taskset -c 0 ./bench_sha256_lib
gcc -O2 -march=native -o bench_sha256 bench_sha256.c -lcrypto && taskset -c 0 ./bench_sha256
# Rust (RUSTUP_HOME/CARGO_HOME under bench-shrincs/)
cargo build --release && taskset -c 0 ./target/release/bench-rs 20000 2000
cargo build --release --example sha2speed && taskset -c 0 ./target/release/examples/sha2speed
```

No wallet was touched, nothing was signed for any chain, nothing was submitted to any
board. No competitor submission was read. No calls were made to aibtc.com or
pathwaysbtc.com.
