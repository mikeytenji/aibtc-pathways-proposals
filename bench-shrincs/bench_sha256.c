/* SHA-256 small-input calibration (C, OpenSSL one-shot SHA256()).
 *
 * Purpose: measure the per-call / per-compression cost of SHA-256 on
 * the small inputs a C SHRINCS verifier actually hashes (F/H/T calls
 * hash ~96-560 byte inputs = 2-9 compressions). This calibrates the
 * compression-count model for SHRINCS verify cost.
 *
 * Build: gcc -O2 -o bench_sha256 bench_sha256.c -lcrypto
 * Run:   taskset -c 0 ./bench_sha256
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdint.h>
#include <openssl/sha.h>

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void bench_size(size_t size, long iters) {
    unsigned char *buf = malloc(size);
    unsigned char out[SHA256_DIGEST_LENGTH];
    memset(buf, 0x5a, size);
    /* warmup */
    for (long i = 0; i < 1000; i++) SHA256(buf, size, out);
    uint64_t t0 = now_ns();
    for (long i = 0; i < iters; i++) SHA256(buf, size, out);
    uint64_t t1 = now_ns();
    double ns_call = (double)(t1 - t0) / iters;
    /* true SHA-256 block compressions for a one-shot hash of `size` bytes */
    size_t compr = size / 64 + ((size % 64) < 56 ? 1 : 2);
    printf("input %5zu B: %8.1f ns/call  (%zu compression(s)) -> %7.1f ns/compression  "
           "throughput %.0f MB/s\n",
           size, ns_call, compr, ns_call / compr,
           (double)size / ns_call * 1000.0);
    /* keep compiler from discarding the loop */
    printf("  (digest head %02x%02x, checksum guard)\n", out[0], out[1]);
    free(buf);
}

int main(void) {
    printf("SHA-256 C calibration (OpenSSL SHA256 one-shot, single thread)\n");
    bench_size(64, 2000000);
    bench_size(112, 2000000);   /* typical F()/H() input */
    bench_size(128, 2000000);
    bench_size(534, 1000000);   /* typical T_sf() input (22 + 512) */
    bench_size(1024, 1000000);
    bench_size(65536, 20000);
    return 0;
}
