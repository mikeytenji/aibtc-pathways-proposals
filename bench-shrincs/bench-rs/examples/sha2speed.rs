use sha2::{Digest, Sha256};
use std::time::Instant;
fn main() {
    for size in [102usize, 118, 598, 65536] {
        let buf = vec![0x5au8; size];
        let mut h = Sha256::new();
        for _ in 0..1000 { h.update(&buf); let _ = h.finalize_reset(); }
        let n = 2_000_000usize;
        let t0 = Instant::now();
        for _ in 0..n { let mut h = Sha256::new(); h.update(&buf); let _ = h.finalize(); }
        let dt = t0.elapsed();
        let ns = dt.as_nanos() as f64 / n as f64;
        let compr = size / 64 + if size % 64 < 56 { 1 } else { 2 };
        println!("sha2 crate: input {:6} B: {:8.1} ns/call ({} compr) -> {:6.1} ns/compr", size, ns, compr, ns / compr as f64);
    }
}
