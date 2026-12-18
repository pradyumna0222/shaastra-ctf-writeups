# Judgment Day

**Category:** OSINT  
**Points:** 279

## Challenge overview

The challenge provided a candidate's resume (`resume.pdf`). The task was to find out more about an unreleased project that the candidate had listed as confidential.

I first went through the resume and noted the details that could help with the investigation:

- **Name:** Dave Synthmort
- **Date of birth:** 29 August 1997
- **GitHub:** <https://github.com/Dave-Synthmort>
- **Project:** Backend lead for Project TECHCOM at Cyberdyne Systems Research, described as internal and unreleased.

## Investigation

I checked the candidate's GitHub profile and compared the public repositories with the projects listed on the resume. Alongside `lsm-kv` and `raft-lite`, I found a repository named `genesis`.

The repository described itself as a goal-pursuing agent orchestrator. Its README also contained a useful clue:

> Formerly TECHCOM (internal codename). Renamed before the public README. Mostly.

That connected the public repository to the project mentioned in the resume.

Next, I looked through the repository's Git history and closed pull requests. In closed PR #1, titled `local dev config + settings loader`, I found an earlier commit that had added an `.env` file. A later commit removed it, but the original change was still visible in the pull-request history.

The earlier commit was `7932ddbc2c6a258b5d9d38d05116d9297cb62faf`, and the removal happened in commit `55a22ca54e5cc73f7f16ee9919d75c353f0ff798`.

The old `.env` diff contained a sealed release key:

```text
# TECHCOM release key, sealed with genesis.vault.
# key is the usual (the day it all started).
TECHCOM_RELEASE_KEY=sealed:1997082902140000d2a6c0de008849eae297b2ef60329a83ba6c300ea10642924b01e9c36f2d7d0376257c897b13a44d203382ae2da68c471d65bdee1e
```

## Recovering the key

I then inspected `genesis/vault.py` to understand how the value was sealed. The `unseal()` function used PBKDF2-SHA256 with 200,000 iterations, a SHA-256 counter-based keystream and a 16-byte HMAC-SHA256 authentication tag.

The function's documentation said that the key should be a date in `DDMMYYYY` format. I found the same date in two places: Dave's birthday on the resume and `DAY_ZERO = "1997-08-29T02:14:00"` in `genesis/config.py`.

Both clues pointed to the same key:

```text
29081997
```

## Solution

I used the date to derive the 64-byte key, split it into encryption and MAC keys, verified the authentication tag, and generated the keystream to decrypt the ciphertext.

```python
import hashlib
import hmac

SALT = b"genesis/techcom"
ROUNDS = 200_000
blob = "sealed:1997082902140000d2a6c0de008849eae297b2ef60329a83ba6c300ea10642924b01e9c36f2d7d0376257c897b13a44d203382ae2da68c471d65bdee1e"

raw = bytes.fromhex(blob.removeprefix("sealed:"))
nonce, ct, tag = raw[:12], raw[12:-16], raw[-16:]
k = hashlib.pbkdf2_hmac("sha256", b"29081997", SALT, ROUNDS, dklen=64)
enc, mac = k[:32], k[32:]
assert hmac.compare_digest(tag, hmac.new(mac, nonce + ct, "sha256").digest()[:16])

stream = b""
ctr = 0
while len(stream) < len(ct):
    stream += hashlib.sha256(enc + nonce + ctr.to_bytes(4, "big")).digest()
    ctr += 1

print(bytes(a ^ b for a, b in zip(ct, stream[:len(ct)])).decode())
```

## Result

The script verified the authentication tag and decrypted the sealed value. The recovered flag was:

**Flag:** `Shaastra{end.of.the.world.secret}`
