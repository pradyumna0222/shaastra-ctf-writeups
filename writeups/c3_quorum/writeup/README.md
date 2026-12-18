# Quorum

- **Category:** crypto
- **Points:** 300
- **CTF:** Shaastra
- **Author:** K Teja

## Challenge

> The prize vault key is split between five custodians. Any three of them can open the vault; two on their own should learn nothing. To be extra careful, the shares are dealt again every hour. Meera and Kabir kept every share they were ever given, and nobody else is willing to help. Open the vault anyway.

Files: `c3_quorum.zip` (`quorum.py`, `shares_meera.csv`, `shares_kabir.csv`, `vault.enc`).

## TL;DR

The key is split byte by byte with 3-of-5 Shamir over GF(2^8), but the version 1.2 "fix" draws the coefficients as `1 + randbelow(255)`, so they are never zero. With two shares from one deal, every guess of a key byte fixes both coefficients, and any guess that makes one of them zero can be ruled out. The key never changes, so intersecting the surviving guesses over 1080 hourly re-deals leaves one value per byte. The recovered key decrypts `vault.enc`.

## Solution

1. **Recon.** The share files hold one row per hour (`hour,x,share`). Meera is custodian `x=2` and Kabir is `x=5`. The header of `quorum.py` says the shares are re-dealt every hour while the vault key stays the same (1.1). It also describes an audit "fix" (1.2). The `deal()` function shows what that fix does: the two random coefficients of each degree-2 polynomial are drawn as `1 + secrets.randbelow(255)`, so they take values in 1..255 and are never 0.

   ![step](img/01-recon.png)

   ```
   head -3 shares_kabir.csv; sed -n '1,12p;55,60p' quorum.py
   ```

2. **Turn the bias into a filter.** For one key byte in one hour, the polynomial is `f(x) = s + a1*x + a2*x^2` over GF(2^8) (AES polynomial `0x11B`). Meera knows `f(2)` and Kabir knows `f(5)`. For any guess `s`, the two equations

   `f(2) - s = a1*2 + a2*4`, `f(5) - s = a1*5 + a2*25` (all products in GF(2^8))

   form a 2x2 linear system that has exactly one solution `(a1, a2)`. With uniform coefficients this is exactly why two shares reveal nothing: every `s` is equally consistent. Here, though, `a1 = 0` and `a2 = 0` never happen, so a guess `s` that yields either is impossible. Each hour rules out roughly 2 of the 256 candidates per byte. The secret is the same in every deal, so the eliminations add up, and after 1080 deals exactly one candidate is left for each of the 32 bytes. The script `solve.py` does this, then decrypts `vault.enc`. The file layout is nonce (12 bytes) || tag (16 bytes) || ciphertext, taken from `seal()`, and the decryption uses AES-GCM with the tag checked.

   ![step](img/02-exploit.png)

   ```
   cat solve.py
   ```

3. **Run the solver.** All 32 bytes end up with a single candidate, and the GCM tag verifies. That confirms the key is correct and gives the release code.

   ![step](img/03-flag.png)

   ```
   python3 -I solve.py
   ```

   Output:

   ```
   Meera x=2, Kabir x=5, common hours=1080
   key = 26974403911edd1dd5a2bbbe529716838a31412a8ecc058df622e15d4d327a23
   PRIZE VAULT // release code
   code: Shaastra{never.zero.is.never.random.c58e}
   Change the code after the ceremony.
   
   ```

## Exploit / solve script

```python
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
```

## Flag

```
Shaastra{never.zero.is.never.random.c58e}
```

## Takeaways

- Shamir's secret sharing hides the secret from fewer than `t` holders only when every coefficient is uniform over the whole field, zero included. Leaving out even a single value (here, zero) turns every set of `t-1` shares into a small amount of leaked information.
- Re-dealing a fixed secret with fresh randomness does not protect it if each deal leaks. The leaks add up over the deals. Proactive re-sharing is only safe when each individual deal is perfectly hiding.
- The audit fix seems to have aimed at keeping the polynomial at full degree (`a2 != 0`). That is not a requirement for Shamir, and enforcing it, along with `a1 != 0`, broke the scheme's security. Changes to cryptographic randomness need a proof, not intuition.
- An authenticated mode (AES-GCM) gives a clear check that the recovered key is right.
