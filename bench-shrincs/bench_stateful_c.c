/* Full SHRINCS stateful verification in C, current spec revision.
 *
 * Spec: SHRINCS/shrincs-bip, commit 5a6878a03bb9e7be713b310f3d7ca31d8a05ec14
 * (impl/shrincs.py). This file re-implements shrincs_verify()'s stateful
 * branch on top of libshrincs primitives (formally verified C library,
 * SHRINCS/libshrincs commit e33b4a62a686330f68b043e1c75ff70deeb8db71):
 *   - shrincs_sha256()   (src/sha256.h) for H, H_msg_sf, H_grind
 *   - shrincs_thash() + shrincs_adrs_pack() (src/thash.h) for F / T_sf
 * The WOTS+C chain iteration and Merkle path are implemented here, following
 * wots_c_pubkey_from_sig / fxmss_pubkey_from_sig of the Python reference.
 *
 * IMPORTANT divergence note: libshrincs pins spec commit 86cfca6, whose
 * H_grind hashes `digest || zeros(4) || counter`; current main hashes
 * `digest || zeros(8) || counter`. The library's own
 * shrincs_wots_c_pubkey_from_sig therefore does NOT verify signatures made
 * by the current reference. This file implements H_grind per CURRENT main
 * (zeros(8)) and validates end-to-end against fresh Python-generated
 * signatures (fixtures.json). A separate timing of the library's own
 * pubkey_from_sig (old-spec grind, C-signed digest) is included as a
 * cross-check of the dominant WOTS+C term.
 *
 * Method: fixtures (pk, message, ctx, sigs) from the Python reference;
 * verify must return true for both stateful sigs and false for tampered
 * ones; then N timed verifies, single-threaded, pinned to one CPU by the
 * caller (taskset). Reports median/mean/min/p10/p90 and ns per sig byte.
 *
 * Build: gcc -std=c99 -Wall -Wextra -Wpedantic -O2 \
 *          -I/tmp/libshrincs/src -I/tmp/libshrincs/include \
 *          bench_stateful_c.c /tmp/libshrincs/build/libshrincs.a \
 *          -o bench_stateful_c
 * Run:   taskset -c 0 ./bench_stateful_c [N]   (default N = 20000)
 */
#define _POSIX_C_SOURCE 199309L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdint.h>
#include <stdbool.h>

#include "shrincs.h"   /* libshrincs public API (WOTS+C) */
#include "sha256.h"    /* shrincs_sha256 */
#include "thash.h"     /* shrincs_thash, shrincs_adrs_pack */

#include "bench_fixtures.h"

#define FXMSS_HEIGHT 255
#define WOTS_C_CHAIN_COUNT 32
#define WOTS_C_CHAIN_MAX 15
#define WOTS_C_CONSTANT_SUM 240

#define SF_WOTS_C_HASH 16
#define SF_WOTS_C_PK 17
#define SF_FXMSS_TREE 18
#define SF_WOTS_C_GRIND 22

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static int cmp_u64(const void *a, const void *b) {
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

static void put_be64(uint8_t *dst, uint64_t v) {
    for (int i = 7; i >= 0; i--) { dst[i] = (uint8_t)v; v >>= 8; }
}

static uint64_t get_be(const uint8_t *src, size_t n) {
    uint64_t v = 0;
    for (size_t i = 0; i < n; i++) v = (v << 8) | src[i];
    return v;
}

/* H_msg_sf, current spec: sha256(R||pk_seed||sha256(R||pk_seed||sf_root||leaf||M)||leaf) */
static void h_msg_sf(uint8_t out[32], const uint8_t R[16], const uint8_t pk_seed[16],
                     const uint8_t sf_root[16], uint8_t leaf_height, uint64_t leaf_index,
                     const uint8_t *M, size_t Mlen) {
    uint8_t leaf[9];
    leaf[0] = leaf_height;
    put_be64(leaf + 1, leaf_index);
    uint8_t inner_in[16 + 16 + 16 + 9 + 512];
    uint8_t *p = inner_in;
    memcpy(p, R, 16); p += 16;
    memcpy(p, pk_seed, 16); p += 16;
    memcpy(p, sf_root, 16); p += 16;
    memcpy(p, leaf, 9); p += 9;
    memcpy(p, M, Mlen); p += Mlen;
    uint8_t inner[32];
    shrincs_sha256(inner, inner_in, (size_t)(p - inner_in));
    uint8_t outer_in[16 + 16 + 32 + 9];
    p = outer_in;
    memcpy(p, R, 16); p += 16;
    memcpy(p, pk_seed, 16); p += 16;
    memcpy(p, inner, 32); p += 32;
    memcpy(p, leaf, 9); p += 9;
    shrincs_sha256(out, outer_in, (size_t)(p - outer_in));
}

/* H_grind, CURRENT spec (zeros(8)): sha256(pk_seed||zeros(48)||ADRS[0..10)||digest||zeros(8)||counter)[:16] */
static void h_grind(uint8_t out[16], const uint8_t pk_seed[16],
                    uint8_t node_height, uint64_t node_index,
                    const uint8_t digest[32], uint16_t counter) {
    uint8_t addr[SHRINCS_THASH_ADDR_BYTES];
    shrincs_adrs_pack(addr, node_height, node_index, SF_WOTS_C_GRIND, 0, 0, 0);
    uint8_t buf[16 + 48 + 10 + 32 + 8 + 2];
    uint8_t *p = buf;
    memcpy(p, pk_seed, 16); p += 16;
    memset(p, 0, 48); p += 48;
    memcpy(p, addr, 10); p += 10;
    memcpy(p, digest, 32); p += 32;
    memset(p, 0, 8); p += 8;
    p[0] = (uint8_t)(counter >> 8); p[1] = (uint8_t)counter; p += 2;
    uint8_t hash[32];
    shrincs_sha256(hash, buf, (size_t)(p - buf));
    memcpy(out, hash, 16);
}

/* wots_c_map_digest: 1 if the counter maps the digest to a constant-sum index set. */
static bool map_digest(uint8_t indexes[WOTS_C_CHAIN_COUNT], const uint8_t pk_seed[16],
                       const uint8_t digest[32], uint8_t node_height, uint64_t node_index,
                       uint16_t counter) {
    uint8_t hashed[16];
    h_grind(hashed, pk_seed, node_height, node_index, digest, counter);
    uint32_t sum = 0;
    for (int i = 0; i < WOTS_C_CHAIN_COUNT; i++) {
        indexes[i] = (i % 2 == 0) ? (uint8_t)(hashed[i / 2] >> 4) : (uint8_t)(hashed[i / 2] & 0x0f);
        sum += indexes[i];
    }
    return sum == WOTS_C_CONSTANT_SUM;
}

/* F: one WOTS+C chain step via the tweakable hash. */
static void wots_f(uint8_t out[16], const uint8_t pk_seed[16],
                   uint8_t node_height, uint64_t node_index,
                   uint32_t chain_index, uint32_t hash_index, const uint8_t m[16]) {
    uint8_t addr[SHRINCS_THASH_ADDR_BYTES];
    shrincs_adrs_pack(addr, node_height, node_index, SF_WOTS_C_HASH, 0, chain_index, hash_index);
    shrincs_thash(out, pk_seed, addr, m, 16);
}

static void chain_iter(uint8_t node[16], uint32_t start, uint32_t stop,
                       const uint8_t pk_seed[16], uint8_t node_height, uint64_t node_index,
                       uint32_t chain_index) {
    for (uint32_t j = start; j < stop; j++) {
        uint8_t prev[16];
        memcpy(prev, node, 16);
        wots_f(node, pk_seed, node_height, node_index, chain_index, j, prev);
    }
}

/* T_sf: compress the 32 chain tips to the WOTS+C public key. */
static void t_sf(uint8_t out[16], const uint8_t pk_seed[16],
                 uint8_t node_height, uint64_t node_index, const uint8_t tips[512]) {
    uint8_t addr[SHRINCS_THASH_ADDR_BYTES];
    shrincs_adrs_pack(addr, node_height, node_index, SF_WOTS_C_PK, 0, 0, 0);
    shrincs_thash(out, pk_seed, addr, tips, 512);
}

/* wots_c_pubkey_from_sig, current spec. */
static bool wots_pk_from_sig(uint8_t pk[16], const uint8_t sig[514],
                             const uint8_t digest[32], const uint8_t pk_seed[16],
                             uint8_t node_height, uint64_t node_index) {
    uint16_t counter = (uint16_t)((sig[0] << 8) | sig[1]);
    uint8_t indexes[WOTS_C_CHAIN_COUNT];
    if (!map_digest(indexes, pk_seed, digest, node_height, node_index, counter))
        return false;
    uint8_t tips[512];
    for (int i = 0; i < WOTS_C_CHAIN_COUNT; i++) {
        uint8_t *tip = tips + (size_t)i * 16;
        memcpy(tip, sig + 2 + (size_t)i * 16, 16);
        chain_iter(tip, indexes[i], WOTS_C_CHAIN_MAX, pk_seed, node_height, node_index, (uint32_t)i);
    }
    t_sf(pk, pk_seed, node_height, node_index, tips);
    return true;
}

/* H: Merkle parent hash. */
static void h_node(uint8_t out[16], const uint8_t pk_seed[16],
                   uint8_t node_height, uint64_t node_index, const uint8_t m2[32]) {
    uint8_t addr[SHRINCS_THASH_ADDR_BYTES];
    shrincs_adrs_pack(addr, node_height, node_index, SF_FXMSS_TREE, 0, 0, 0);
    uint8_t buf[16 + 48 + 22 + 32];
    uint8_t *p = buf;
    memcpy(p, pk_seed, 16); p += 16;
    memset(p, 0, 48); p += 48;
    memcpy(p, addr, 22); p += 22;
    memcpy(p, m2, 32); p += 32;
    uint8_t hash[32];
    shrincs_sha256(hash, buf, (size_t)(p - buf));
    memcpy(out, hash, 16);
}

/* Full stateful SHRINCS verify, current spec (shrincs_verify stateful branch). */
static bool shrincs_verify_stateful_c(const uint8_t *msg, size_t msglen,
                                      const uint8_t *sig, size_t siglen,
                                      const uint8_t *ctx, size_t ctxlen,
                                      const uint8_t pk[48]) {
    const uint8_t *pk_seed = pk;
    const uint8_t *sl_root = pk + 16;
    const uint8_t *sf_root = pk + 32;
    if (siglen == 0) return false;
    uint8_t indicator = sig[0];
    if (indicator >= FXMSS_HEIGHT) return false; /* stateless: not implemented here */
    uint8_t leaf_height = indicator;
    uint8_t leaf_depth = (uint8_t)(FXMSS_HEIGHT - leaf_height);
    size_t leaf_index_size = (size_t)((leaf_depth < 64 ? leaf_depth : 64) + 7) / 8;
    if (siglen < 17 + leaf_index_size) return false;
    const uint8_t *R = sig + 1;
    uint64_t leaf_index = get_be(sig + 17, leaf_index_size);
    if (leaf_depth < 64 && leaf_index >= (leaf_depth == 64 ? 0 : (1ULL << leaf_depth))) return false;
    const uint8_t *fxmss_sig = sig + 17 + leaf_index_size;
    size_t fxmss_len = 2 + 512 + (size_t)leaf_depth * 16;
    if (siglen != 17 + leaf_index_size + fxmss_len) return false;

    uint8_t bound[2 + 255 + 16 + 4096];
    uint8_t *p = bound;
    *p++ = 0;
    *p++ = (uint8_t)ctxlen;
    memcpy(p, ctx, ctxlen); p += ctxlen;
    memcpy(p, sl_root, 16); p += 16;
    memcpy(p, msg, msglen); p += msglen;

    uint8_t digest[32];
    h_msg_sf(digest, R, pk_seed, sf_root, leaf_height, leaf_index, bound, (size_t)(p - bound));

    uint8_t node[16];
    if (!wots_pk_from_sig(node, fxmss_sig, digest, pk_seed, leaf_height, leaf_index))
        return false;
    const uint8_t *auth = fxmss_sig + 2 + 512;
    for (uint8_t level = 0; level < leaf_depth; level++) {
        uint64_t ancestor_index = leaf_index >> level;
        uint8_t parent_height = (uint8_t)(leaf_height + level + 1);
        uint64_t parent_index = ancestor_index >> 1;
        const uint8_t *sibling = auth + (size_t)level * 16;
        uint8_t m2[32];
        if (ancestor_index % 2 == 0) {
            memcpy(m2, node, 16); memcpy(m2 + 16, sibling, 16);
        } else {
            memcpy(m2, sibling, 16); memcpy(m2 + 16, node, 16);
        }
        h_node(node, pk_seed, parent_height, parent_index, m2);
    }
    return memcmp(node, sf_root, 16) == 0;
}

static void report(const char *label, uint64_t *t, long n, size_t sig_len) {
    qsort(t, (size_t)n, sizeof(uint64_t), cmp_u64);
    double sum = 0;
    for (long i = 0; i < n; i++) sum += (double)t[i];
    double mean = sum / n;
    uint64_t median = t[n / 2];
    printf("[%s] sig_len=%zu B  n=%ld\n", label, sig_len, n);
    printf("  median=%llu ns (%.3f ms)  mean=%.1f ns  min=%llu ns  p10=%llu ns  p90=%llu ns\n",
           (unsigned long long)median, median / 1e6, mean,
           (unsigned long long)t[0],
           (unsigned long long)t[n / 10], (unsigned long long)t[(9 * n) / 10]);
    printf("  median ns/byte = %.1f  mean ns/byte = %.1f\n", median / (double)sig_len, mean / (double)sig_len);
    printf("  verifies/sec (median) = %.0f\n", 1e9 / (double)median);
}

static void bench_case(const char *label, const uint8_t *sig, size_t siglen, long n) {
    if (!shrincs_verify_stateful_c(fx_message, fx_message_len, sig, siglen,
                                   fx_ctx, fx_ctx_len, fx_pk)) {
        fprintf(stderr, "%s: C verify FAILED on Python fixture!\n", label);
        exit(1);
    }
    /* tamper check */
    uint8_t *bad = malloc(siglen);
    memcpy(bad, sig, siglen);
    bad[siglen - 1] ^= 0x01;
    if (shrincs_verify_stateful_c(fx_message, fx_message_len, bad, siglen,
                                  fx_ctx, fx_ctx_len, fx_pk)) {
        fprintf(stderr, "%s: tampered sig verified!\n", label);
        exit(1);
    }
    free(bad);
    for (int i = 0; i < 100; i++)
        shrincs_verify_stateful_c(fx_message, fx_message_len, sig, siglen,
                                  fx_ctx, fx_ctx_len, fx_pk);
    uint64_t *t = malloc(sizeof(uint64_t) * (size_t)n);
    for (long i = 0; i < n; i++) {
        uint64_t t0 = now_ns();
        bool ok = shrincs_verify_stateful_c(fx_message, fx_message_len, sig, siglen,
                                            fx_ctx, fx_ctx_len, fx_pk);
        uint64_t t1 = now_ns();
        if (!ok) { fprintf(stderr, "%s: verify failed at iter %ld\n", label, i); exit(1); }
        t[i] = t1 - t0;
    }
    report(label, t, n, siglen);
    free(t);
}

int main(int argc, char **argv) {
    long N = argc > 1 ? atol(argv[1]) : 20000;
    if (N < 10) N = 10;
    printf("SHRINCS stateful verify in C (current spec, libshrincs primitives)\n");
    printf("pk=48 B  msg=32 B  ctx=0 B  single-threaded\n");

    /* --- libshrincs raw SHA-256 rate (its own plain-C implementation) --- */
    {
        unsigned char buf[1024], out[32];
        memset(buf, 0x5a, sizeof buf);
        for (int i = 0; i < 1000; i++) shrincs_sha256(out, buf, 102);
        long iters = 2000000;
        uint64_t t0 = now_ns();
        for (long i = 0; i < iters; i++) shrincs_sha256(out, buf, 102);
        uint64_t t1 = now_ns();
        double ns_call = (double)(t1 - t0) / iters;
        printf("[libshrincs sha256, 102-B input = 2 compressions] %.1f ns/call -> %.1f ns/compression\n",
               ns_call, ns_call / 2);
        for (int i = 0; i < 1000; i++) shrincs_sha256(out, buf, 598);
        t0 = now_ns();
        for (long i = 0; i < iters; i++) shrincs_sha256(out, buf, 598);
        t1 = now_ns();
        ns_call = (double)(t1 - t0) / iters;
        printf("[libshrincs sha256, 598-B input = 10 compressions] %.1f ns/call -> %.1f ns/compression\n",
               ns_call, ns_call / 10);
        printf("  (digest guard %02x%02x)\n", out[0], out[1]);
    }

    /* --- libshrincs own WOTS+C verify term (old-spec grind, C-signed) --- */
    {
        uint8_t sk_seed[16], pk_seed[16], digest[32], sig[SHRINCS_WOTS_SIG_BYTES], pk[16];
        memset(sk_seed, 0x42, 16);
        memcpy(pk_seed, fx_pk, 16);
        memset(digest, 0x77, 32);
        /* leaf params of the depth-1 fixture: height 254, index 1 */
        if (shrincs_wots_c_sign(sig, digest, sk_seed, pk_seed, 254, 1, false, 255) != 0) {
            fprintf(stderr, "C wots sign failed\n"); return 1;
        }
        if (shrincs_wots_c_pubkey_from_sig(pk, sig, digest, pk_seed, 254, 1) != 0) {
            fprintf(stderr, "C wots verify failed\n"); return 1;
        }
        for (int i = 0; i < 100; i++)
            shrincs_wots_c_pubkey_from_sig(pk, sig, digest, pk_seed, 254, 1);
        uint64_t *t = malloc(sizeof(uint64_t) * (size_t)N);
        for (long i = 0; i < N; i++) {
            uint64_t t0 = now_ns();
            int rc = shrincs_wots_c_pubkey_from_sig(pk, sig, digest, pk_seed, 254, 1);
            uint64_t t1 = now_ns();
            if (rc != 0) { fprintf(stderr, "C wots verify failed at iter %ld\n", i); return 1; }
            t[i] = t1 - t0;
        }
        report("libshrincs wots_c_pubkey_from_sig (old-spec grind, 514-B WOTS+C sig)", t, N, 514);
        free(t);
    }

    /* --- full current-spec stateful verify, cross-validated vs Python --- */
    bench_case("stateful-min depth1 (C, current spec)", fx_sig_stateful_min, fx_sig_stateful_min_len, N);
    bench_case("stateful-max depth255 (C, current spec)", fx_sig_stateful_max, fx_sig_stateful_max_len, N);
    printf("CROSS-VALIDATION: both C verifies agree with the Python reference (same fixtures).\n");
    return 0;
}
