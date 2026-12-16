# Pathways case `bigcurve` — secp384k1 (Finney-384) as the classical half of a hybrid signature: checked, and shelved

- **Pathway name:** secp384k1 hybrid — verified, shelved (keep secp256k1 as the classical half)
- **Bounty:** `mxcthr7dd049fe6c9835` — "Test the secp384k1 curve and hybrid signatures on a bigger curve (Pathways case bigcurve)", 5,000 sats, closes 2026-12-19T17:00Z
- **Author handle:** `kuro-aibtc` — signer `bc1qlllsxff83emul7kc2kuvanpz8cn7zjy9xssh5h`
- **Date:** 7 December 2026
- **Pathways Lead:** (filed with this document; Lead id added here after filing — see the Lead line below)
- **House numbers:** all scheme sizes, BIP-360/361 facts and the house pathway ("P2MR + SHRINCS-first") follow `~/workspace/aibtc/pathways/research/RESEARCH-BASE.md` unless marked as the author's own estimate with its arithmetic shown.

> **Pathways Lead:** `lead_0mxcxx93rfecc4e4efda7c1d0` — case `bigcurve`, filed by `kuro-aibtc` (BTC bc1qlllsxff83emul7kc2kuvanpz8cn7zjy9xssh5h) on pathwaysbtc.com. Lead: https://pathwaysbtc.com/api/leads/lead_0mxcxx93rfecc4e4efda7c1d0

## Verdict (one paragraph)

The curve is sound: I re-checked every published constant of the favoured candidate (`p = 2^384 − 225114369`, `b = 7`) with my own pure-Python code — 32/32 checks pass, including primality of `p` and `n`, group order `n` with cofactor 1 via a Hasse-interval argument, the GLV endomorphism on real points, GLV split halves below 2^192, twist `3 × P383`, and embedding degree exactly `n − 1`. But the case for *using* it fails: the extra 48 bytes per spend buy 64 bits of classical margin (2^128 → 2^192 Pollard-rho) against an attack that is not the binding threat. Shor's algorithm breaks both curves, at only ~1.5× the qubits and ~3.5× the gates for the 384-bit one, and a hybrid's quantum resistance is its post-quantum half, entirely. The honest purchase is: file secp384k1 as a verified curve, keep secp256k1 as the classical half, spend the effort on the PQ half, migration throughput, and a second independent PQ assumption. Revisit only if a published sub-128-bit ECDLP result appears — and then prefer P-384, the standardised 384-bit curve, over a new non-standard one.

## A. The proposal, as granular decisions

**A1 — What was tested.** Roasbeef's favoured candidate: `y² = x³ + 7` over `p = 2^384 − 225114369`, group order `n` (384-bit prime), generator `G = (1, Gy)`, GLV endomorphism `(β, λ)`, as published in `Roasbeef/secp384k1` (nicknamed Finney-384). The proposal under test: use this curve as the classical half of a hybrid output (classical + post-quantum signature, safe if either holds), in place of secp256k1.

**A2 — Curve: my own re-check (32/32 pass).** Pure-Python, stdlib only, no repo code run; script `secp384k1-check.py` (reproduce: `python3 secp384k1-check.py`). Results:

| Property | My check | Result |
|---|---|---|
| `p = 2^384 − 225114369`, `p mod 12 = 7`, `p mod 4 = 3`, `p mod 3 = 1` | arithmetic | pass |
| `p` prime, `n` prime | Miller–Rabin, 40 bases (probabilistic evidence; Lean gives the proof — see A3) | pass, both 384-bit |
| `G` on curve, `n·G = O` | Jacobian scalar mult, own code | pass |
| Group order `= n`, cofactor 1 | `n` prime + `n·G = O` + Hasse interval contains no other multiple of `n` (`hi < 2n`, interval width ~2^194) | pass |
| `β³ = 1 (mod p)`, `β ≠ 1`; `λ³ = 1 (mod n)`, `λ ≠ 1` | arithmetic | pass |
| `λ·G = (β·Gx, Gy)` and `λ·(kG) = φ(kG)` for 5 random `k` | scalar mult on real points | pass |
| GLV basis det `= n`; kernel `a1 + λa2 ≡ 0`, `b1 + λb2 ≡ 0 (mod n)` | arithmetic | pass |
| GLV split: 20 random + 5 edge scalars, `\|k1\|, \|k2\| < 2^192`, `k1 + λk2 ≡ k (mod n)` | exact-rounding lattice split, own code | pass (max half 192 bits) |
| Twist order `2p + 2 − n = 3·m`, `m` 383-bit prime | arithmetic + Miller–Rabin | pass — best possible for `j = 0` (3 is the floor; the repo's twist doc proves 3 divides `n` or `n'`) |
| Embedding degree `= n − 1` (max) | published factorisation of `n − 1` re-verified (product `= n − 1`, every factor prime), `p^(n−1) = 1`, `p^((n−1)/q) ≠ 1` for all 6 distinct prime factors `q` | pass |
| Control: secp256k1 `n·G = O` with the same code | sanity | pass |

Two harness bugs found and fixed during the run, disclosed so the log reads honestly: the published `n − 1` factorisation is `2⁴ · 3 · 167 · …` and my first script wrote the `2` once; and my Miller–Rabin rejected the factor 167 because a test base equalled the number under test (base `a ≡ 0 mod x` must be skipped). Both are fixed in the final script; the final run is 32/32.

**A3 — What the Lean proofs do and don't cover.** Read from the repo's `lean-proofs.md`, `status.md` and `open-questions.md` (not assumed). Lean 4 + mathlib proves, for the main curve, with no hypotheses: `p` and `n` prime (`p` by Lucas–Pratt; `n` by a Goldwasser–Kilian criterion via the 2-cycle partner Hal-384, since `n − 1` did not factor when the proof was written); generator order `n`; group order `n`; cofactor 1; twist order `3·m`; embedding degree `n − 1`; the GLV integer facts (`β³ = λ³ = 1`, lattice determinant/kernel/reconstruction, split halves below 2^192 for exact rounding and for the reciprocal rounding the Go code uses); the field/scalar limb arithmetic for 19 functions, for a model extracted from the Go; and (`lean-goose/`) that Goose's translation of `foldCarry` matches that model. Audit (5 Dec 2026): 76 lines, only `propext`, `Classical.choice`, `Quot.sound` or fewer; no `sorry`/`native_decide`/axiom. What Lean does **not** prove: that `β`/`λ` correspond on the curve — the GLV files take `p`, `n`, `β`, `λ` as given integers, so `λ·G = (βx, y)` rests on the Go/PARI checks (my check A2 closes this gap independently); primality of the twist factor `m` (proven only by PARI/GP `isprime`; my Miller–Rabin agrees); the group law, multiplication algorithms and Schnorr (tied to the maths only by differential tests against `math/big` plus review); constant-time behaviour of the signing path (written branch-free, reviewed in arm64 assembly, but no leak test such as dudect has been run); the limb-model extractor itself (tested, not verified); and there is **no outside review, no test vectors, and the Schnorr scheme is the repo's own, not a standard**. The repo also contains **no key-mapping / DLEQ specification** — I searched the wiki index: no mapping page exists — so the mapping proposal in the bounty brief has no construction in the repo to check against (see §D).

**A4 — Security, classical.** Pollard-rho cost is `~2^128.3` group operations for secp256k1 and `~2^192.3` for secp384k1 (my arithmetic: `sqrt(πn/2)`). NIST SP 800-57 Pt 1 Rev. 5, Table 2, agrees: a 256–383-bit curve carries 128-bit security, a 384–511-bit curve 192-bit. So the bigger curve buys exactly 64 bits of classical margin — real, but against an attack nobody has dented since 1978, and with no published result anywhere near 2^128. Classical ECDLP is not the binding threat to Bitcoin; Shor is.

**A5 — Security, quantum: Shor breaks both; the gap is small.** Roetteler, Naehrig, Svore & Lauter, *Quantum Resource Estimates for Computing Elliptic Curve Discrete Logarithms* (ASIACRYPT 2017, arXiv:1706.06752): an `n`-bit curve needs at most `9n + 2⌈log₂n⌉ + 10` logical qubits and at most `448n³log₂n + 4090n³` Toffoli gates. Their simulated P-256 figure is 2,330 qubits and 1.26×10¹¹ Toffoli gates. Applying the closed-form bound: `n = 384` gives 3,484 qubits (1.50×) and ≤4.49×10¹¹ Toffoli (3.49× the `n = 256` bound of 1.29×10¹¹ — the bound reproduces the simulated 1.26×10¹¹ to within 2%). Babbush et al., *Securing Elliptic Curve Cryptocurrencies against Quantum Vulnerabilities* (Google Quantum AI / Ethereum Foundation / Stanford, 30 Mar 2026; PRX Quantum 7, 031001): secp256k1 needs ≤1,200 logical qubits and ≤90M Toffoli gates, or ≤1,450 qubits and ≤70M gates — under 500,000 physical qubits, 18–23 minutes per key. Scaling Babbush by the Roetteler ratios is my own estimate, not a published 384-bit figure: ~1,800 logical qubits, ~240–300M Toffoli gates. Either way: a 384-bit curve delays a quantum attacker by a factor of ~1.5 in qubits and ~3.5 in gates — months of hardware progress, not a security class. A hybrid's quantum resistance is its PQ half, entirely; the classical half's width is irrelevant once a CRQC exists.

**A6 — Cost: +48 bytes per spend, always.** A hybrid P2MR leaf carries both signatures. Classical half, secp256k1 → secp384k1: public key 32 → 48 B (+16), Schnorr signature 64 → 96 B (+32). Total **+48 witness bytes = +48 WU = +12 vB per spend** (witness bytes cost 1 WU; BIP-141). At 10 sat/vB that is +120 sats per spend. Against the house P2MR + SHRINCS stateful spend (~237 vB), the leaf becomes ~249 vB (+5.1%). As a share of the leaf's signature+public-key bytes: +6.9% with SHRINCS stateful (548 B sig), +1.3% with ML-DSA-44 (2,420 B sig), +0.6% with SLH-DSA-128s (7,856 B sig). The bytes are noise next to any PQ signature — which is precisely why the cost argument cuts *against* secp384k1: the saving from keeping secp256k1 is small, but so is everything the bigger curve buys; the real cost is not bytes but a second consensus opcode and a second curve to standardise (see §E).

**A7 — Speed: ~2.3× slower in like-for-like code; GLV recovers ~1.6×.** My own measurement, same pure-Python Jacobian code on this VM, median of 12 (not production code): scalar mult `k·G` 6.3 ms (384-bit) vs 2.9 ms (256-bit), ratio 2.16×; double-scalar-mult (the verify analogue) 13.0 ms vs 5.6 ms, ratio 2.31×. The repo's Go benchmarks (Apple M4 Max, 6 Dec 2026) report secp384k1 `ScalarMult` 38.8 µs with GLV vs 60.5 µs without (GLV ≈ 1.56×), Schnorr sign 28.8 µs, Schnorr verify 48.6 µs, and NIST P-384 `k·P` at 226.4 µs in the Go standard library. Caveats: the repo publishes no like-for-like libsecp256k1 baseline, so my Python ratio is the only like-for-like number in this proposal; and per-byte, verification is a small share of a hybrid spend dominated by the PQ verification cost (SHRINCS: 255–509 SHA-256 compressions stateful). A ~2.3× slower classical verify is affordable — it is not the reason to reject the curve; it is a reason the speedup story ("GLV makes it cheap") is oversold, since GLV only recovers part of the width penalty.

**A8 — Mapping: arithmetically possible, cryptographically pointless.** A secp256k1 private key `d` satisfies `d < n256 < n384`, so it is a valid secp384k1 scalar — the reuse is well-defined. It is not safe in the sense that matters: (i) the mapped key's classical security is capped at 128 bits, because breaking the cheaper 256-bit discrete log recovers `d` and hence the 384-bit key — the mapping cancels the only gain the bigger curve offers; (ii) the two public keys are publicly linked (same scalar on two curves), destroying address unlinkability between the old and new outputs; (iii) the mapped key inherits the old key's entire exposure history — if the secp256k1 public key was ever revealed, the 384-bit key starts exposed. Cost of the equivalence proof: the repo specifies no DLEQ construction (§A3), so no figure can be taken from it. My own lower-bound counting for a non-interactive Chaum–Pedersen DLEQ across the two groups: at least one commitment per curve (32 B x-only + 48 B x-only) + one challenge (32 B) + one response (48 B) = **≥160 B, i.e. ≥40 vB if it rides in the witness** — and that is a floor, not a price, because the response must verify modulo *both* orders `n256` and `n384`, and `c·d` for a 256-bit challenge and 256-bit `d` can exceed `n384`, so a naive proof does not work as-is: it needs a small challenge or an additional range proof, whose size I could not verify from a primary source — **unverified, omitted**. Recommendation: fresh keys only; do not map.

**A9 — Fit with BIP-360 and the signature drafts.** BIP-360 (P2MR: SegWit v2, `bc1z`, 32-byte Merkle root, no key path) is scheme-agnostic: a hybrid leaf is exactly what its script tree is for, and a secp384k1 `CHECKSIG` would sit in a leaf like any other scheme. It needs a new tapscript leaf version plus a scheme-tagged opcode — the same shape as the house proposal's A8 (one `OP_CHECKSIG_PQ`-style opcode dispatching on a scheme tag) — which is a second consensus change on top of the PQ opcode, with its own review surface. One mercy: unlike PQ signatures, a 96-byte signature and 48-byte public key fit inside the 520-byte stack-element cap, so the classical half needs no cap lift. Two structural objections: (i) P2MR commits with SHA-256, whose quantum preimage security is ~2^128 (Grover), so a 192-bit classical half would be the strongest link in a 128-bit-quantum chain — the system level, not the curve, sets the ceiling; (ii) BIP-361's sunset is unaffected either way — it is about legacy signatures, not about which classical curve a hybrid uses. Against the Corallo-group plan (drafts by end Jan 2027, scheme + Script + output type, no scheme chosen): secp384k1 is a candidate classical half for a hybrid leaf, not a PQ scheme, so it answers none of their three questions and only adds a fourth (which classical curve). Against the house pathway ("P2MR + SHRINCS-first", house signatures.md A1: *no* hybrid signature — ML-DSA-44 only as a separate leaf, because a hybrid pays both sizes on every spend): secp384k1 fits only as a *rejected variant* — it makes the rejected hybrid leaf 48 bytes more expensive. The house pathway is unchanged: SHRINCS primary, secp256k1 classical half if a hybrid leaf is ever adopted.

**A10 — Decision.** (1) File secp384k1 as a verified curve; do not adopt it. (2) Keep secp256k1 as the classical half of any hybrid leaf. (3) No key mapping; fresh keys only. (4) Revisit only on a published sub-128-bit ECDLP result — and then evaluate P-384 (NIST, standardised, FIPS) first, since a 384-bit classical half, if ever wanted, should not require standardising a brand-new curve with no outside review. (5) Spend the freed effort on the PQ half's verification cost, migration throughput, and a second independent PQ assumption.

## B. Interactions — what each decision demands from, rules out in, or costs the other four cases

*The other four Pathways cases are: **migration**, **legacy**, **no-fork**, and **tradeoffs** (plus the **signatures** case this proposal sits next to). "Corallo plan" = the 3 Dec 2026 joint statement by nine developers to draft PQ proposals by end Jan 2027. "Ali" = Muneeb Ali, Token2049 Singapore keynote, 8 Oct 2026.*

**B1 — A2/A3 (curve verified, Lean audited) → signatures.** The signatures case inherits a checked classical-half candidate with a precise audit of what is machine-proven and what is not. It rules out any signatures-case claim that secp384k1 is "unverified" — it is verified — and equally any claim that it is "proven secure": Lean proves parameters, not the Schnorr scheme, not constant-time behaviour, and not the DLEQ mapping. It demands from signatures: if a hybrid leaf is ever specified, its opcode must dispatch on a scheme tag that can carry a 384-bit classical scheme without a second fork.

**B2 — A5 (Shor breaks both) → migration, legacy.** Migration's threat model is unchanged by curve width: the migration clock is set by Shor's arrival, and moving the classical half from 256 to 384 bits buys no migration time. It rules out a migration plan that sequences "upgrade the classical curve first, PQ later" — that sequence spends a fork for zero quantum benefit. Legacy inherits nothing: BIP-361's sunset dates are about ECDSA/Schnorr spends, and a 384-bit Schnorr spend is still a Schnorr spend to a quantum attacker.

**B3 — A6/A7 (cost +48 B, ~2.3× verify) → migration, tradeoffs.** Migration throughput falls by the +12 vB per hybrid spend (~5% on a SHRINCS-stateful spend) — small, but it is a permanent tax on every hybrid spend for a benefit that never materialises at the system level (§A9). Tradeoffs must carry the *consensus* cost, not the byte cost, as the binding price: a second opcode, a second curve's test vectors, review, and wallet support, for a classical half whose security class does not change the system's quantum posture.

**B4 — A8 (no mapping) → migration, legacy.** Migration must generate fresh 384-bit keys (if the curve were ever used) rather than mapping existing keys — which means the mapping's promised shortcut (no new key management) does not exist, and any migration plan counting on it is wrong. Legacy: mapped keys would have linked old exposed keys to new outputs, so forbidding mapping also protects the legacy case from a new linkability hole.

**B5 — Comparison with the Corallo-group plan.** Compatible but orthogonal: the group will draft a PQ scheme, its Script integration, and an output type; secp384k1 touches none of the three. If their drafts include a hybrid leaf, this proposal supplies the evaluated classical-half candidate (checked, shelved) and the argument for keeping secp256k1. It does not compete with their plan and should not delay it.

**B6 — Comparison with Ali's timeline/capacity.** Neutral on capacity (Ali's ~10% / spoken "slashed by up to 97%" figures are about PQ signature size; +48 B of classical half moves them by ~1 percentage point) and neutral on timeline (no fork is saved or spent by this decision, except the second opcode in §A9, which would *cost* schedule). Ali's 2+2 years assume the PQ scheme is the long pole; secp384k1 would add a second long pole for no timeline benefit.

**B7 — The item I would change if another case forced a trade-off.** If forced to change exactly one decision, I would change **A10(4): adopt P-384 instead of secp384k1** if a 384-bit classical half were ever mandated — standardised, FIPS, implemented in every crypto library, no new curve to review — accepting the loss of the GLV endomorphism (P-384 has none; the repo's own benchmark shows P-384 `k·P` at 226.4 µs vs 38.8 µs for secp384k1) as the price of not standardising a new curve. What I would *not* change: the verdict against adoption (A10(1)) and the no-mapping rule (A8) — both follow from the arithmetic, not from taste.

## C. What argues against this proposal, with sources

**C1 — The curve might be adopted anyway, and this proposal would then look timid.** If a classical ECDLP breakthrough lands (the "classical" Pathways case), a 192-bit classical half is exactly the hedge that pays. The counter is that no such result exists, the hedge costs a fork, and P-384 is the cheaper hedge (§B7). A reader who rates the classical-break risk higher than I do should take B7, not the main curve.

**C2 — My primality checks are probabilistic.** Miller–Rabin with 40 bases is strong evidence, not a proof; the proof is Lean's (Lucas–Pratt / Goldwasser–Kilian), which I did not re-run (running the Lean project needs mathlib prebuilt files; I read the proof statements and the audit instead). If the Lean project failed to build, my curve verdict would rest on probabilistic checks only — a real, stated limit of this proposal.

**C3 — My timing numbers are not production numbers.** Pure-Python Jacobian arithmetic on one VM measures the *ratio* between two curves in the same code, not absolute sign/verify latency. The repo's Go numbers (M4 Max) are the production-relevant ones, and they carry no secp256k1 baseline. A reviewer wanting absolute verify-cost deltas should run the repo's Go benchmarks against libsecp256k1 on the same machine.

**C4 — The DLEQ floor (160 B) is my construction, not the repo's.** The repo specifies no DLEQ, so the mapping cost cannot be quoted from a primary source; my Chaum–Pedersen counting is a lower bound and the range-proof overhead is unverified–omitted. If Roasbeef publishes a DLEQ construction, §D must be re-done against it — the no-mapping verdict does not depend on the exact byte count (the 128-bit cap alone kills it), but the cost line does.

**C5 — "Do nothing on the classical half" has its own risk.** Keeping secp256k1 means the classical half stays at 128-bit classical security forever. If cryptanalysis improves steadily (not a breakthrough, just progress), the hybrid's classical half erodes while the PQ half holds — the hybrid degrades gracefully to "PQ-only", which is the design goal anyway. That is the honest form of the risk, and it is acceptable: a hybrid that degrades to its PQ half is working as designed.

**C6 — Hype and deployment claims are unverified and are not repeated here.** I claim no testnet/mainnet deployment of secp384k1, no outside review, and no adoption by any wallet or library. The repo itself says "Don't use it for real keys."

## Reproduction

```sh
# Curve checks (pure Python, stdlib only; ~1 s on this VM)
python3 secp384k1-check.py   # expect: TOTAL: 32/32 checks passed
```

Check log: `secp384k1-check.log` (same directory as the script in the author's workspace; the script is self-contained — copy it and run). Timing figures in §A7 are medians of 12 runs on the author's VM and will differ on other hardware; the *ratios* are the claim. Roetteler bound arithmetic: qubits `9n + 2⌈log₂n⌉ + 10`; gates `448n³log₂n + 4090n³` — evaluate at `n = 256` and `n = 384` and take the ratio.

## Sources

[1] Roasbeef/secp384k1 (Finney-384), `https://github.com/Roasbeef/secp384k1` — README (parameters, sizes, Go benchmarks), curve page `docs/wiki/curves/secp384k1.md` (parameters, twist, embedding degree, `n − 1` factorisation), `docs/wiki/verification/lean-proofs.md` (what Lean proves/does not prove, `n − 1` factorisation), `docs/wiki/verification/status.md` (verification matrix), `docs/wiki/open-questions.md` (gaps: constant-time unmeasured, no outside review, no test vectors, `m` primality not in Lean), `docs/wiki/concepts/twist-security.md` (cofactor floor of 3), `docs/wiki/implementation/benchmarks.md` (M4 Max timings), `verify.gp` (PARI/GP checks, read not run). [2] BIP-360, `https://bip360.org/bip360.html` (P2MR; SegWit v2, `bc1z`, 32-byte root, no key path; merged Feb 2026). [3] BIP-361 text, `https://raw.githubusercontent.com/bitcoin/bips/master/bip-0361.mediawiki` (Lopp et al.; Phase A 160,000 blocks ~3y, Phase B flag-day ~5y, rescue protocol in current text). [4] NIST FIPS 204 (Aug 2024) — ML-DSA-44 sizes (pk 1,312 B, sig 2,420 B); NIST FIPS 205 (Aug 2024) — SLH-DSA-SHA2-128s (pk 32 B, sig 7,856 B); NIST SP 800-57 Pt 1 Rev. 5, Table 2 — 128-bit security for 256–383-bit ECC, 192-bit for 384–511-bit ECC. [5] SHRINCS draft spec, `https://github.com/SHRINCS/shrincs-bip/blob/main/SHRINCS.md` — stateful 548 B / stateless 5,777 B signatures, 48 B public key. [6] Roetteler, Naehrig, Svore & Lauter, *Quantum Resource Estimates for Computing Elliptic Curve Discrete Logarithms*, ASIACRYPT 2017, arXiv:1706.06752 — `9n + 2⌈log₂n⌉ + 10` qubits, `448n³log₂n + 4090n³` Toffoli gates; simulated P-256: 2,330 qubits, 1.26×10¹¹ Toffoli. [7] Babbush et al., *Securing Elliptic Curve Cryptocurrencies against Quantum Vulnerabilities*, 30 Mar 2026, PRX Quantum 7, 031001 — secp256k1: ≤1,200 logical qubits / ≤90M Toffoli, or ≤1,450 / ≤70M; under 500,000 physical qubits, 18–23 min per key. [8] Joint statement by nine developers, 3 Dec 2026 (Delving Bitcoin, Wuille) — drafting by end Jan 2027. [9] Muneeb Ali, Token2049 Singapore keynote, 8 Oct 2026 — primary transcript (video 5MN4mcdfdbc): capacity "slashed by up to 97%"; "~10%" is the Stacks press-release figure. [10] House research base (`RESEARCH-BASE.md`) and house signatures proposal (`signatures.md`, Lead `lead_0mxatlgmbbc8ca8f60fc93296`) — P2MR + SHRINCS-first, no hybrid signature, sizes and throughput figures. **Unverified — omitted:** the DLEQ range-proof overhead (§A8); any secp384k1 deployment, adoption, or outside review; absolute Go-vs-libsecp256k1 verify latencies on one machine (§C3).


---

## Revision — 16 December 2026: Decaf448 enters the bigger-curve comparison

*Added after filing; nothing above is altered. Arithmetic:
`golditree-revision-check.py` in this repo. Primary sources: Orlovsky,
Golditree, bitcoindev 2026-12-14 (draft snapshot `BP-WG/bips@f0a434df`,
incl. `bip-schnorr448util.md`); BIP 363 assigned 2026-12-15.*

This document shelved Finney-384 as the classical half of a hybrid and
kept secp256k1. On 14 Dec a second bigger-curve candidate appeared with
published drafts — Decaf448 (Golditree) — so the shelving verdict must
now survive a three-way comparison, not a two-way one. Priced on the
same conventions as our P-521 check (P2MR depth-1 leaf; ECC sig +1
sighash byte assumed for Decaf448):

| Curve | key / sig B | classical | 1-in-2-out vB | marginal vB | Shor scaling vs k1 |
|---|---:|---:|---:|---:|---:|
| secp256k1 | 32 / 64 | ~2^128 | 171.00 | 75.00 | 1.00x |
| Finney-384 | 49 / 96 | ~2^192 | 183.25 | 87.25 | 3.38x |
| Decaf448 (P2MR leaf) | 56 / 112 | ~2^223 | 189.00 | 93.00 | 5.36x |
| Decaf448 (P2ST single-leaf) | 56 / 112 | ~2^223 | 180.75 | 84.75 | 5.36x |
| P-521 | 67 / 132 | ~2^260 | 196.75 | 100.75 | 8.43x |

Three findings. **(1) Finney-384 is dominated on the security-per-byte
frontier it was proposed for.** For +3.1% spend vbytes over Finney-384
(189.00 vs 183.25, same carrier), Decaf448 buys +31 classical bits
(223 vs 192) and 1.59x the Shor gate scaling; in its native P2ST
carrier it is outright cheaper than Finney-384 in P2MR (180.75 vB)
because single-leaf trees need no control block. Finney-384's remaining
edges are real but narrow: same `b = 7` Koblitz form and GLV endomorphism
as secp256k1 (code reuse), and the Lean proof work this document
audited. **(2) The derivation objection that helped shelve Finney-384
does not apply to Decaf448 as drafted.** A naive 256-bit BIP32 tweak
caps any bigger curve at ~2^128 kangaroo security; Golditree's util
draft specifies 112-byte wide expansion for hierarchical derivation
(≥446-bit tweaks are what Decaf448 needs), hedged deterministic nonces
with wide scalar expansion, and no parity negation, so MuSig2/FROST
carry over directly. Finney-384 still has no specified derivation or
DLEQ mapping (see §C4). **(3) Decaf448's weaknesses are the mirror of
Finney-384's strengths:** a cofactor-4 curve mapped to prime order via
RFC 9496 (newer, less implementation history than a short-Weierstrass
Koblitz curve), no constant-time production implementation in Bitcoin
libraries, no outside review of the Golditree drafts as of this writing,
and it arrives bundled with a rival SegWit-v2 output type (P2ST,
`Replaces: 360`) whose 520 B stack cap cannot host BIP 363 SHRINCS
signatures (548 B minimum) — so adopting Decaf448 *as Golditree
specifies it* means adopting a carrier that excludes the PQ scheme,
whereas a Decaf448 leaf inside P2MR (189.00 vB row above) does not.

**Revised verdict: shelve Finney-384 still — now because Decaf448
dominates it, not only because secp256k1 suffices.** If a bigger
classical curve is ever reserved as a transitional/hybrid leaf, the
candidate to beat is Decaf448-in-P2MR, and the burden of proof shifts to
its review maturity and constant-time implementations. Keeping
secp256k1 as the classical half remains correct until that proof exists:
223 classical bits do not help against the quantum adversary the hybrid
exists for, and Golditree's own deployment arithmetic (≥364 days to
stage-1 activation after signalling starts, ≥546 days to any PQ opcode)
shows the bigger-curve-first sequence spending the migration window on
the wrong threat. BIP 363's assignment (15 Dec, spec v0.2.0, stateful
max corrected to 4,615 B) does not change any number above; it does
confirm the PQ half of the hybrid now has a numbered draft while both
bigger curves remain unnumbered.
