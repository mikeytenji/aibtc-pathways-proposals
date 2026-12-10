/* BIP-340 Schnorr verification benchmark — libsecp256k1 (Ubuntu package).
 *
 * Library: libsecp256k1 0.2.0 (Ubuntu noble libsecp256k1-dev 0.2.0-2),
 * installed via apt. Headers: /usr/include/secp256k1*.h
 * (Upstream source build was NOT used: the git clone of
 * bitcoin-core/secp256k1 was blocked by an execution-risk check on the
 * fetch; the distro package is the fallback route and is documented as
 * such in BENCH-RESULTS.md.)
 *
 * Method: fixed secret key (0x01..), fixed 32-byte message, aux_rand
 * fixed; keypair + signature generated once, then N timed
 * secp256k1_schnorrsig_verify() calls, single-threaded, pinned to one
 * CPU by the caller (taskset). Reports median/mean/min/p10/p90 per
 * verify and ns per signature byte (sig = 64 B).
 *
 * Build: gcc -O2 -o bench_schnorr bench_schnorr.c -lsecp256k1
 * Run:   taskset -c 0 ./bench_schnorr [N]   (default N = 20000)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdint.h>
#include <secp256k1.h>
#include <secp256k1_schnorrsig.h>
#include <secp256k1_extrakeys.h>

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static int cmp_u64(const void *a, const void *b) {
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}

int main(int argc, char **argv) {
    long N = argc > 1 ? atol(argv[1]) : 20000;
    if (N < 10) N = 10;

    unsigned char seckey[32];
    memset(seckey, 0, sizeof seckey);
    seckey[31] = 1; /* secret key = 1, deterministic test key */
    unsigned char msg[32];
    memset(msg, 0xab, sizeof msg); /* fixed 32-byte message */
    unsigned char aux[32];
    memset(aux, 0x11, sizeof aux);

    secp256k1_context *ctx = secp256k1_context_create(SECP256K1_CONTEXT_NONE);
    if (!ctx) { fprintf(stderr, "context_create failed\n"); return 1; }

    secp256k1_keypair keypair;
    if (!secp256k1_keypair_create(ctx, &keypair, seckey)) {
        fprintf(stderr, "keypair_create failed\n"); return 1;
    }
    secp256k1_xonly_pubkey pk;
    if (!secp256k1_keypair_xonly_pub(ctx, &pk, NULL, &keypair)) {
        fprintf(stderr, "keypair_xonly_pub failed\n"); return 1;
    }
    unsigned char sig[64];
    if (!secp256k1_schnorrsig_sign32(ctx, sig, msg, &keypair, aux)) {
        fprintf(stderr, "sign failed\n"); return 1;
    }
    /* sanity: verify once, and verify a tampered sig fails */
    if (!secp256k1_schnorrsig_verify(ctx, sig, msg, 32, &pk)) {
        fprintf(stderr, "initial verify FAILED\n"); return 1;
    }
    unsigned char bad[64];
    memcpy(bad, sig, 64); bad[63] ^= 0x01;
    if (secp256k1_schnorrsig_verify(ctx, bad, msg, 32, &pk)) {
        fprintf(stderr, "tampered sig verified!\n"); return 1;
    }
    printf("BIP-340 Schnorr verify benchmark (libsecp256k1)\n");
    printf("sig_len=64 B  msg_len=32 B  N=%ld  single-threaded\n", N);

    /* warmup */
    for (int i = 0; i < 100; i++)
        secp256k1_schnorrsig_verify(ctx, sig, msg, 32, &pk);

    uint64_t *t = malloc(sizeof(uint64_t) * (size_t)N);
    if (!t) return 1;
    for (long i = 0; i < N; i++) {
        uint64_t t0 = now_ns();
        int ok = secp256k1_schnorrsig_verify(ctx, sig, msg, 32, &pk);
        uint64_t t1 = now_ns();
        if (!ok) { fprintf(stderr, "verify failed at iter %ld\n", i); return 1; }
        t[i] = t1 - t0;
    }
    qsort(t, (size_t)N, sizeof(uint64_t), cmp_u64);
    double sum = 0;
    for (long i = 0; i < N; i++) sum += (double)t[i];
    double mean = sum / N;
    uint64_t median = t[N / 2];
    uint64_t p10 = t[N / 10], p90 = t[(9 * N) / 10];
    printf("median=%llu ns  mean=%.1f ns  min=%llu ns  p10=%llu ns  p90=%llu ns\n",
           (unsigned long long)median, mean,
           (unsigned long long)t[0],
           (unsigned long long)p10, (unsigned long long)p90);
    printf("median ns/byte (per 64-B sig) = %.1f\n", median / 64.0);
    printf("mean   ns/byte (per 64-B sig) = %.1f\n", mean / 64.0);
    printf("verifies/sec (median) = %.0f\n", 1e9 / (double)median);
    secp256k1_context_destroy(ctx);
    free(t);
    return 0;
}
