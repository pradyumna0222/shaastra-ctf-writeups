# Bananino

- **Category:** misc
- **Event:** Shaastra
- **Points:** 259 (39 solves)
- **Author:** K Teja

## Challenge

> We found a license checker on a retired server. It refuses to say what a valid key looks like, but it clearly knows. Find a key it accepts and see what it hands out.
>
> No server is involved. Everything you need is in the attached file.
>
> Flag format: `Shaastra{...}`

**Files given:** `bananino` (ELF binary)

## TL;DR

The binary checks a 12-character `[A-Z0-9]` key with a chain of constraints `(3*k[i] + k[i+1]) & 0xff == T[i]` and an XOR-sum check. Fixing the first character determines every other one, so only 36 candidates need testing. The only valid key is `R3V3RS3M4NGO`, and the program decodes the flag from a table XORed with the key.

## Solution

### 1. Read the challenge

The challenge describes an offline license checker that prints a reward (the flag) when given a valid key. No server is involved, so all the logic needed to recover the key is inside the binary.

![step](img/01-challenge.png)

### 2. Initial reconnaissance

The file is a stripped, dynamically linked x86-64 PIE ELF. Its strings include the prompt `Enter license key: `, the failure message `Invalid key.` and the success message `License accepted. Your reward: `. The imports (`fgets`, `strlen`, `strcspn`, `putchar`) suggest that the key is read from stdin and the reward is printed one character at a time.

![step](img/02-recon.png)

```bash
file bananino; strings -n 5 bananino | head -60
```

### 3. Disassemble the key checks and reward routine

The disassembly of `main` shows these checks, in order:

1. The newline is stripped and `strlen(key) == 12` is required.
2. A helper function at `0x1209` is called on each character. It only accepts `A-Z` and `0-9`.
3. **Chained constraint (0x1325-0x137f):** for `i` in `0..10`, the byte `(3*k[i] + k[i+1]) & 0xff` must equal `T[i]`, where `T` is a table in `.rodata` at `0x2020`.
4. **XOR check (0x1381-0x13a9):** the XOR of all 12 key bytes must equal `0x09`.

When every check passes, the **reward loop (0x13e1-0x1446)** prints 32 bytes:

```
out[i] = D[i] ^ k[i % 12] ^ ((7*i) & 0xff),   i = 0..31
```

`D` is a 32-byte table at `0x2040`. The `imul 0x2aaaaaab` sequence is the compiler's way of computing `i % 12`. Both tables were read with Python straight from the file: `T` is the 11 bytes at file offset `0x2020` and `D` is the 32 bytes at file offset `0x2040`.

![step](img/03-checks.png)

```bash
objdump -d -M intel --no-show-raw-insn bananino
```

### 4. Solve for the key

Each constraint can be rearranged as `k[i+1] = (T[i] - 3*k[i]) & 0xff`. As a result, the first character determines the whole key. The search space shrinks from 36^12 to 36 candidates. Each candidate is kept only if every derived character is in `[A-Z0-9]` and the XOR check passes. Exactly one key is left, `R3V3RS3M4NGO`, and the script decodes the reward with the same formula as the binary.

![step](img/04-solve.png)

```bash
python3 -I writeup/solve.py bananino
```

### 5. Verify with the real binary

Giving the key to the original program confirms the result. The binary prints the flag itself.

![step](img/05-flag.png)

```bash
echo R3V3RS3M4NGO | ./bananino
```

### 6. Solve script

The full solver is shown below and reproduced in the next section.

![step](img/06-solve-script.png)

## Exploit / solve script

```python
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
```

## Flag

```
Shaastra{k3y_g3n_m4k3s_m3_d1zzy}
```

## Takeaways

- **Chained linear constraints collapse the key space.** A constraint that ties each character to the one after it means a single free variable decides the whole key. Rearranging the constraints turned a 36^12 search into 36 candidates, which can be checked instantly.
- **Read the decoding routine directly.** The reward is a simple XOR of a stored table, the key and `7*i`. Copying the formula and the tables from the binary is enough to reproduce the output without running the program.
- **Known-plaintext shortcut.** The flag starts with `Shaastra{`, so `k[i] = D[i] ^ out[i] ^ (7*i)` gives the first 9 key bytes with no other work. The chain constraint then gives the remaining three.
- **Compiler idioms.** Multiplying by `0x2aaaaaab` followed by shifts is the usual code for signed division by a constant (here `i % 12`). Recognizing it makes the indexing clear.
