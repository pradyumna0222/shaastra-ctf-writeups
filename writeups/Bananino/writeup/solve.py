#!/usr/bin/env python3
# Bananino solver: key is 12 chars of [A-Z0-9]
#   (3*k[i] + k[i+1]) & 0xff == T[i]  for i in 0..10
#   k[0] ^ k[1] ^ ... ^ k[11] == 9
# Reward: out[i] = D[i] ^ k[i % 12] ^ (7*i & 0xff), i in 0..31
import sys, string
data = open(sys.argv[1] if len(sys.argv) > 1 else 'bananino', 'rb').read()
T = data[0x2020:0x2020 + 11]
D = data[0x2040:0x2040 + 32]
alpha = (string.ascii_uppercase + string.digits).encode()

for c0 in alpha:
    k = [c0]
    for i in range(11):
        k.append((T[i] - 3 * k[i]) & 0xff)
    if all(c in alpha for c in k):
        x = 0
        for c in k: x ^= c
        if x == 9:
            key = bytes(k)
            flag = bytes(D[i] ^ key[i % 12] ^ ((7 * i) & 0xff) for i in range(32))
            print("key :", key.decode())
            print("flag:", flag.decode(errors='replace'))
