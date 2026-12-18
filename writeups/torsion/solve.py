#!/usr/bin/env python3
# Invert the Torsion Befunge flag checker.
import sys
W, H = 80, 25
src = open(sys.argv[1] if len(sys.argv) > 1 else 'torsion.bf').read()
g = [[32]*W for _ in range(H)]
for y, l in enumerate(src.split('\n')[:H]):
    for x, c in enumerate(l[:W]): g[y][x] = ord(c)
# target bytes: hex nibbles 'A'..'P' in rows 2 and 3, columns 1..32
T = [(g[2][j+1]-65)*16 + (g[3][j+1]-65) for j in range(32)]
# key stream s: depends only on step index and the code itself (rows 6,7,9)
s, S = 137, []
for i in range(128):
    j = i % 32
    x = (s + 3*j + i//32) % 79
    y = s % 3 + (s % 3)//2 + 6
    s = (s*7 + g[y][x]) % 251
    S.append(s)
# forward step: v = (k*c (+|-) a*b + s + 63001) % 251, k/sign set by previous v
B = T[:]
for n in range(127, -1, -1):
    j = n % 32
    if n == 0: k, sign = 3, 1
    else:
        pv = B[(n-1) % 32]
        k, sign = pv % 9 + 1, (1 if pv % 2 == 0 else -1)
    a, b, v = B[(j-1) % 32], B[(j+1) % 32], B[j]
    B[j] = (v - sign*a*b - S[n] - 63001) * pow(k, -1, 251) % 251
print(bytes(B).decode())
