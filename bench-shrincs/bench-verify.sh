#!/usr/bin/env bash
# bench-verify.sh — master reproduction script for the SHRINCS verify-cost benchmarks.
#
# Re-runs every measurement in BENCH-RESULTS.md from scratch on this machine:
#   1. SHRINCS Python reference impl (shrincs-bip @ 5a6878a): unit + integration
#      tests, then bench_shrincs.py (stateful-min/max + stateless verify timings,
#      SHA-256 compression counts, hashlib calibration).
#   2. BIP-340 Schnorr verify with libsecp256k1 (Ubuntu libsecp256k1-dev 0.2.0-2,
#      installed via apt) — bench_schnorr.c.
#   3. libshrincs C library (SHRINCS/libshrincs @ e33b4a6) built with the exact
#      gcc flags from its dune file; its own test suite; bench_stateful_c.c
#      (full current-spec stateful verify in C, cross-validated against the
#      Python reference) at -O2 and -O2 -march=native; bench_sha256_lib.c.
#   4. Rust shrincs 0.2.0 (crates.io) — bench-rs (verifies the same Python
#      fixtures, times stateful + stateless) and the sha2 crate speed check.
#
# What this script does NOT do (by design): it does not clone/build
# bitcoin-core/secp256k1 from source — that route was blocked on this machine
# by an execution-risk check on the fetch (see BENCH-RESULTS.md §5); the
# Ubuntu-packaged libsecp256k1 is used instead.
#
# Usage: ./bench-verify.sh [WORKDIR]   (default WORKDIR=/tmp/bench-shrincs-repro)
# All logs land in <WORKDIR>/logs/ and are also echoed. Needs: git, gcc,
# python3, cargo/rustc (installed under $BENCH_DIR/.rustup + .cargo if missing),
# network access to github.com + crates.io, and sudo for apt if
# libsecp256k1-dev is not already installed.
set -u
BENCH_DIR="$(cd "$(dirname "$0")" && pwd)"
WORK="${1:-/tmp/bench-shrincs-repro}"
LOGDIR="$WORK/logs"
mkdir -p "$WORK" "$LOGDIR"
export RUSTUP_HOME="$BENCH_DIR/.rustup" CARGO_HOME="$BENCH_DIR/.cargo"
export PATH="$CARGO_HOME/bin:$PATH"

say() { echo "== $* =="; }
run() { # run <logname> <cmd...>
  local log="$LOGDIR/$1.log"; shift
  say "$*  (log: $log)"
  "$@" 2>&1 | tee "$log"
}

say "environment"
{ uname -a; lscpu | head -20; free -h; gcc --version | head -1; python3 --version; } | tee "$LOGDIR/00-environment.log"
command -v cargo >/dev/null || { say "installing Rust toolchain (minimal profile)"; curl -sSf https://sh.rustup.rs -o "$WORK/rustup-init.sh" && sh "$WORK/rustup-init.sh" -y --default-toolchain stable --profile minimal; }
rustc --version | tee -a "$LOGDIR/00-environment.log"

say "fetching sources"
[ -d "$WORK/shrincs-bip" ] || git clone https://github.com/SHRINCS/shrincs-bip.git "$WORK/shrincs-bip"
[ -d "$WORK/libshrincs" ] || git clone https://github.com/SHRINCS/libshrincs.git "$WORK/libshrincs"
(cd "$WORK/shrincs-bip" && git rev-parse HEAD | tee "$LOGDIR/01-versions.log")
(cd "$WORK/libshrincs" && git rev-parse HEAD | tee -a "$LOGDIR/01-versions.log")
pkg-config --modversion libsecp256k1 2>/dev/null | tee -a "$LOGDIR/01-versions.log" || {
  say "libsecp256k1-dev missing — installing from Ubuntu (needs sudo)"
  sudo apt-get install -y libsecp256k1-dev | tee -a "$LOGDIR/01-versions.log"
  pkg-config --modversion libsecp256k1 | tee -a "$LOGDIR/01-versions.log"
}

say "SHRINCS Python reference tests"
export SHRINCS_BIP_DIR="$WORK/shrincs-bip"
(cd "$WORK/shrincs-bip" && ./run_tests.sh unit 2>&1 | tee "$LOGDIR/02-python-unit-tests.log" || true)
(cd "$WORK/shrincs-bip" && timeout 900 ./run_tests.sh integration 2>&1 | tee "$LOGDIR/03-python-integration-tests.log")

say "SHRINCS Python benchmark"
(cd "$BENCH_DIR" && taskset -c 0 python3 bench_shrincs.py 2>&1 | tee "$LOGDIR/04-bench_shrincs.log")

say "SHA-256 call-size histogram (model input)"
(cd "$BENCH_DIR" && python3 call_histogram.py 2>&1 | tee "$LOGDIR/05-call_histogram.log")

say "fixtures for cross-implementation validation"
(cd "$BENCH_DIR" && python3 gen_fixtures.py 2>&1 | tee "$LOGDIR/06-gen_fixtures.log" && python3 mk_fixtures_h.py)

say "libsecp256k1 Schnorr benchmark"
(cd "$BENCH_DIR" && gcc -O2 -march=native -o bench_schnorr bench_schnorr.c -lsecp256k1 \
  && taskset -c 0 ./bench_schnorr 20000 2>&1 | tee "$LOGDIR/07-bench_schnorr-20k.log" \
  && taskset -c 0 ./bench_schnorr 50000 2>&1 | tee "$LOGDIR/08-bench_schnorr-50k.log")

say "libshrincs C library (dune gcc flags) + its own tests"
(cd "$WORK/libshrincs" && mkdir -p build build-native \
  && gcc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -Isrc -Iinclude -c src/*.c && ar rcs build/libshrincs.a *.o && rm -f *.o \
  && gcc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -march=native -Isrc -Iinclude -c src/*.c && ar rcs build-native/libshrincs.a *.o && rm -f *.o \
  && gcc -std=c99 -Wall -Wextra -Wpedantic -Werror -O2 -Isrc -Iinclude -Itest -D_DEFAULT_SOURCE=1 -o build/test-main test/common.c test/sha256/sha256.c test/wots/wots.c test/runner.c build/libshrincs.a \
  && ./build/test-main 2>&1 | tee "$LOGDIR/09-libshrincs-tests.log")

say "C stateful verify (current spec) — -O2 and -O2 -march=native"
(cd "$BENCH_DIR" \
  && gcc -std=c99 -Wall -Wextra -Wpedantic -O2 -I"$WORK/libshrincs/src" -I"$WORK/libshrincs/include" bench_stateful_c.c "$WORK/libshrincs/build/libshrincs.a" -o bench_stateful_c \
  && taskset -c 0 ./bench_stateful_c 20000 2>&1 | tee "$LOGDIR/10-bench_stateful_c-O2.log" \
  && gcc -std=c99 -Wall -Wextra -Wpedantic -O2 -march=native -I"$WORK/libshrincs/src" -I"$WORK/libshrincs/include" bench_stateful_c.c "$WORK/libshrincs/build-native/libshrincs.a" -o bench_stateful_c_native \
  && taskset -c 0 ./bench_stateful_c_native 20000 2>&1 | tee "$LOGDIR/11-bench_stateful_c-native.log")

say "libshrincs SHA-256 per-call costs"
(cd "$BENCH_DIR" && gcc -std=c99 -O2 -I"$WORK/libshrincs/src" -I"$WORK/libshrincs/include" bench_sha256_lib.c "$WORK/libshrincs/build/libshrincs.a" -o bench_sha256_lib \
  && taskset -c 0 ./bench_sha256_lib 2>&1 | tee "$LOGDIR/12-bench_sha256_lib.log")

say "OpenSSL SHA-256 calibration"
(cd "$BENCH_DIR" && gcc -O2 -march=native -o bench_sha256 bench_sha256.c -lcrypto \
  && taskset -c 0 ./bench_sha256 2>&1 | tee "$LOGDIR/13-bench_sha256-openssl.log")

say "Rust shrincs 0.2.0 benchmark + sha2 speed check"
(cd "$BENCH_DIR/bench-rs" && cargo build --release 2>&1 | tail -2 \
  && taskset -c 0 ./target/release/bench-rs 20000 2000 2>&1 | tee "$LOGDIR/14-bench_rs.log" \
  && cargo build --release --example sha2speed 2>&1 | tail -1 \
  && taskset -c 0 ./target/release/examples/sha2speed 2>&1 | tee "$LOGDIR/15-sha2speed.log")

say "ALL DONE — logs in $LOGDIR"
