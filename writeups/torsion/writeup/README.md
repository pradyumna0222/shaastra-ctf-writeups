# Torsion

- **Category:** misc
- **Event:** Shaastra CTF
- **Points:** 448 (31 solves)
- **Author:** K Teja

## Challenge

> A flag checker written in Befunge-93, running on an 80x25 torus. The reference interpreter is included.
>
> `python3 befunge.py torsion.bf`, type your guess, press Enter. It says Correct! or Nope.
>
> Patching it is up to you. It might not like that.
>
> Flag format: `Shaastra{...}` (case-sensitive)

**Files given:** `torsion.zip`, which contains `befunge.py` (the reference interpreter), `torsion.bf` (the checker) and `README.md`.

## TL;DR

The checker reads 32 bytes and runs 128 rounds of a modular mixing step over them. The key stream for each round comes from the checker's own source code, which is the anti-patch measure. Because that key stream does not depend on the input and the modulus 251 is prime, every step can be undone. Recomputing the key stream from the unmodified grid and running the rounds in reverse from the stored target gives the flag.

## Solution

### 1. Read the challenge README

The README gives the interpreter semantics that matter here. The program runs on an 80x25 torus, cells hold unbounded integers, `~` returns -1 on EOF, and `g`/`p` outside the grid read 0 or do nothing.

![step](img/01-challenge.png)

```
cat README.md
```

### 2. Inspect the Befunge source

Rows 2 and 3 hold a 32-column block of letters in the range `A`..`P`. These are hex nibbles: each target byte is `(row2[j]-'A')*16 + (row3[j]-'A')`. Rows 6 to 20 contain the input reader, the mixer and the comparer.

![step](img/02-source.png)

```
cat torsion.bf
```

### 3. Decode the checker logic by hand

No command was used for this step. The program was traced by hand, following the instruction pointer across the grid and tracking the cells it reads and writes with `g` and `p`. The checker works as follows:

- **Row 6 (reader):** reads 32 characters with `~` and stores them in row 1, columns 1..32. The counter is kept in cell (6,4).
- **Initialisation:** sets `i = 0` in cell (1,4) and the state `s = 137` in cell (2,4).
- **Mixer (rows 8-11):** loops `i = 0..127`, which is four passes over the 32-byte buffer, with `j = i % 32`:
  - `a = buf[j-1]`, `b = buf[j+1]` (indices wrap around the buffer)
  - `s = (7*s + grid[(s%3) + (s%3)//2 + 6][(s + 3j + i//32) % 79]) % 251`. The state reads characters from the program's own code in rows 6, 7 and 9. Patching any of those cells changes the key stream and breaks the check.
  - `v = (k*buf[j] (+|-) a*b + s + 63001) % 251`, then `buf[j] = v`.
  - **Self-modification:** `p` writes `v%9 + '1'` into cell (8,10), which becomes the multiplier `k` for the next step, and writes `+` or `-` into cell (4,11) depending on whether `v` is even or odd. This sets the sign of the `a*b` term in the next step. On the first step the multiplier is 3 and the sign is `+`.
- **Row 14:** one more `~` must return EOF, so the input has to be exactly 32 characters.
- **Row 16 (comparer):** checks `buf[j] == (row2[j]-'A')*16 + (row3[j]-'A')` for every `j`, then prints `Correct!` or `Nope`.

Two observations make the cipher invertible:

1. The key stream `s` depends only on the step index and the code cells it reads. It never depends on the buffer, so it can be computed ahead of time from the unmodified grid.
2. The modulus 251 is prime and `k` is always in the range 1..9, so `k` has an inverse mod 251. The `k` and sign used at step `n` come from the value written at step `n-1`. When working backwards, that value is still in the buffer at position `(n-1) % 32`.

![step](img/02b-analysis.png)

### 4. Write the inversion script

`solve.py` loads the grid, extracts the target bytes and replays the key-stream recurrence to get all 128 values of `s`. It then undoes the steps from 127 down to 0. Each step is reversed with `buf[j] = (v - sign*a*b - s - 63001) * k^-1 mod 251`.

![step](img/03a-exploit.png)

```
cat solve.py
```

### 5. Run the solver

![step](img/03-solve.png)

```
python3 -I solve.py torsion.bf
```

Output:

```
Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
```

### 6. Verify with the reference interpreter

The unmodified checker accepts the recovered flag.

![step](img/04-verify.png)

```
python3 -I befunge.py torsion.bf <<< 'Shaastra{s3lf_r3wr1t1ng_0pc0d3s}'
```

Output:

```
Correct!
```

## Exploit / solve script

```python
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
```

## Flag

```
Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
```

## Takeaways

- **Reading self-modifying Befunge:** in Befunge, code and data share one grid. `g` and `p` can read and rewrite instructions while the program runs, so you have to track which cells hold data and which hold opcodes that change at runtime. Here those were the multiplier digit at (8,10) and the `+`/`-` operator at (4,11).
- **Code as key (anti-tamper):** the checker uses its own instruction cells as key material. Patching the program, for example to skip the comparison or print internal state, changes the key stream and breaks the check. Rebuilding the logic in a separate script and reading the original grid avoids the problem.
- **Inverting a sequential modular cipher:** when the keystream does not depend on the data, a cipher can be undone step by step. Each step depends only on known neighbouring values and on control state taken from the previous output, so it can be reversed in exact reverse order starting from the target.
- **Prime modulus means invertibility:** with modulus 251, every nonzero multiplier has a modular inverse (`pow(k, -1, 251)`). The multiplication step therefore cannot destroy information, and the input is uniquely determined by the target.
