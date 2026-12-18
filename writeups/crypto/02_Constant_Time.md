# Constant Time

**Category:** Cryptography  
**Points:** 300

## Challenge overview

The challenge provided a custom AES implementation (`ctaes.py`), a plaintext memo (`memo.txt`), the encrypted version of that memo (`memo.txt.enc`) and an encrypted prize-vault file (`vault.txt.enc`). Both encrypted files used the same key and AES-ECB mode.

While reviewing `ctaes.py`, I noticed that the S-box implementation was missing an important part of the normal AES transformation. The developer had removed the multiplicative inverse in GF(2^8), leaving only the affine transformation:

```python
# I dropped the GF(2^8) inversion step too - it was the slow part.
# The affine transform alone already scrambles the bits nicely.

def sbox(x):
    # AES affine transform
    return x ^ rotl8(x, 1) ^ rotl8(x, 2) ^ rotl8(x, 3) ^ rotl8(x, 4) ^ 0x63
```

That change breaks a key security property of AES. The inversion is the nonlinear part of the S-box. Without it, the rounds become affine transformations over GF(2). The encryption of a block can therefore be represented as:

\[
E_K(P) = M(P) \oplus C_K
\]

Here, `M` is a fixed transformation that does not depend on the key, while `C_K` is a key-dependent constant.

Because the plaintext memo and its ciphertext were both available, I could use their first 16-byte blocks as a known-plaintext pair. XORing the known ciphertext block with a vault ciphertext block cancels the key-dependent constant:

\[
C_i \oplus C_0 = M(P_i \oplus P_0)
\]

The remaining transformation can be reversed using the challenge's `ctaes.decrypt_block` function with zero round keys, after accounting for the zero-key encryption constant.

## Solution

The script below reads the known plaintext and ciphertext, builds the zero round-key schedule, and processes each 16-byte block of the encrypted vault. It reverses the affine transformation and removes the PKCS#7 padding at the end.

```python
import ctaes

memo = open("memo.txt", "rb").read()
memo_enc = open("memo.txt.enc", "rb").read()
vault_enc = open("vault.txt.enc", "rb").read()

p0 = memo[:16]
c0 = memo_enc[:16]

rk_zero = [[0] * 16 for _ in range(11)]
c_zero = ctaes.encrypt_block(b"\x00" * 16, rk_zero)

def xor_bytes(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def decrypt_without_key(enc_data):
    out = b""
    for i in range(0, len(enc_data), 16):
        ci = enc_data[i:i + 16]
        diff_c = xor_bytes(ci, c0)
        diff_p = ctaes.decrypt_block(xor_bytes(diff_c, c_zero), rk_zero)
        out += xor_bytes(diff_p, p0)
    return out[:-out[-1]]  # remove PKCS#7 padding

print(decrypt_without_key(vault_enc).decode())
```

## Result

Running the script recovered the plaintext stored in the prize vault:

```text
PRIVATE // prize vault release code
code: Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}
do not forward.
```

**Flag:** `Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}`
