#!/usr/bin/env python3
# Quorum solver: deal() draws a1, a2 from 1..255 (never 0). For each hour,
# two shares fix (a1, a2) for every guess s of the key byte; guesses that
# force a1 == 0 or a2 == 0 are impossible. Intersect over all hours.
import csv, sys
from Cryptodome.Cipher import AES

def gmul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a <<= 1
        if a & 0x100: a ^= 0x11B
        b >>= 1
    return r
def ginv(a):
    r = 1
    for _ in range(254): r = gmul(r, a)
    return r

def load(fn):
    rows = list(csv.DictReader(open(fn)))
    return int(rows[0]["x"]), {int(r["hour"]): bytes.fromhex(r["share"]) for r in rows}

xa, A = load("shares_meera.csv")
xb, B = load("shares_kabir.csv")
hours = sorted(set(A) & set(B))
print(f"Meera x={xa}, Kabir x={xb}, common hours={len(hours)}")

# f(x) - s = a1*x + a2*x^2  -> solve 2x2 linear system for (a1, a2)
det = gmul(xa, gmul(xb, xb)) ^ gmul(xb, gmul(xa, xa))
dinv = ginv(det)
def coeffs(s, ya, yb):
    ra, rb = ya ^ s, yb ^ s
    a1 = gmul(dinv, gmul(ra, gmul(xb, xb)) ^ gmul(rb, gmul(xa, xa)))
    a2 = gmul(dinv, gmul(xa, rb) ^ gmul(xb, ra))
    return a1, a2

key = bytearray()
for i in range(32):
    cand = set(range(256))
    for h in hours:
        ya, yb = A[h][i], B[h][i]
        cand = {s for s in cand if 0 not in coeffs(s, ya, yb)}
    assert len(cand) == 1, (i, cand)
    key.append(cand.pop())
print("key =", key.hex())
blob = open("vault.enc", "rb").read()
c = AES.new(bytes(key), AES.MODE_GCM, nonce=blob[:12])
print(c.decrypt_and_verify(blob[28:], blob[12:28]).decode())
