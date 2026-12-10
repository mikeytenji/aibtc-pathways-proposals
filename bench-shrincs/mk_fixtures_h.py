#!/usr/bin/env python3
"""Convert fixtures.json (hex) into bench_fixtures.h (C byte arrays)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "fixtures.json")) as f:
    fx = json.load(f)


def c_array(name, hexstr):
    b = bytes.fromhex(hexstr)
    body = ", ".join(f"0x{x:02x}" for x in b) if b else "0x00 /* empty, len 0 */"
    return f"static const unsigned char {name}[] = {{{body}}};\n" \
           f"static const size_t {name}_len = {len(b)};\n"


out = ["/* Auto-generated from fixtures.json by mk_fixtures_h.py — do not edit. */\n"]
for key in ("pk", "message", "ctx", "sig_stateful_min", "sig_stateful_max", "sig_stateless"):
    out.append(c_array("fx_" + key, fx[key]))
with open(os.path.join(HERE, "bench_fixtures.h"), "w") as f:
    f.write("\n".join(out))
print("wrote bench_fixtures.h")
