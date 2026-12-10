/* libshrincs shrincs_sha256() per-call cost at the exact input sizes
 * that appear in SHRINCS verify (from call_histogram.py).
 * Build: gcc -std=c99 -O2 -I/tmp/libshrincs/src -I/tmp/libshrincs/include \
 *          bench_sha256_lib.c /tmp/libshrincs/build/libshrincs.a -o bench_sha256_lib
 */
#define _POSIX_C_SOURCE 199309L
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <stdint.h>
#include "sha256.h"

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

int main(void) {
    static const size_t sizes[] = {68, 73, 98, 102, 107, 116, 118, 246, 598, 646};
    unsigned char buf[1024], out[32];
    memset(buf, 0x5a, sizeof buf);
    printf("libshrincs shrincs_sha256() one-shot cost, single thread\n");
    for (size_t s = 0; s < sizeof(sizes) / sizeof(sizes[0]); s++) {
        size_t n = sizes[s];
        for (int i = 0; i < 1000; i++) shrincs_sha256(out, buf, n);
        long iters = 2000000;
        uint64_t t0 = now_ns();
        for (long i = 0; i < iters; i++) shrincs_sha256(out, buf, n);
        uint64_t t1 = now_ns();
        double ns_call = (double)(t1 - t0) / iters;
        size_t compr = n / 64 + ((n % 64) < 56 ? 1 : 2);
        printf("  input %4zu B: %8.1f ns/call (%zu compr) -> %7.1f ns/compression\n",
               n, ns_call, compr, ns_call / compr);
    }
    printf("  (digest guard %02x%02x)\n", out[0], out[1]);
    return 0;
}
