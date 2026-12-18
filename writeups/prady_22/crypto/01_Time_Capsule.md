# Time Capsule

**Category:** Cryptography  
**Points:** 100

## Challenge overview

The challenge came with three files: `capsule.py`, `capsule.bin` and `note.txt`. The script encrypted a message, while the note gave a clue about when the capsule had been sealed.

I started by reading `capsule.py` to understand how the encryption key was generated. I noticed that the key was derived directly from the timestamp, down to the millisecond:

```python
moment = time.time_ns() // 1_000_000
key = hashlib.sha256(str(moment).encode()).digest()[:16]
iv = os.urandom(16)
ct = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(message, 16))
open(out, "wb").write(iv + ct)
```

This made the timestamp the weak point. The note narrowed the time down to one minute:

```text
Sealed the capsule backstage right after the Shaastra closing ceremony -
28 Nov 2026, the clock on my phone said 11:47 PM. Not opening it till 2036!
                                                            - Arjun, Chennai
```

Since Chennai uses Indian Standard Time (UTC+05:30), I only had to test the 60,000 possible millisecond timestamps between 11:47:00 PM and 11:47:59.999 PM on 28 November 2026.

## Solution

I wrote a small Python script to loop through that one-minute window. For each timestamp, it generated the SHA-256-based AES key and tried to decrypt the ciphertext. Once the plaintext contained the expected `Shaastra` marker, the script printed the recovered message.

```python
import datetime
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

data = open("capsule.bin", "rb").read()
iv, ct = data[:16], data[16:]

ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
base = datetime.datetime(2026, 11, 28, 23, 47, 0, tzinfo=ist)
start_ms = int(base.timestamp() * 1000)

for moment in range(start_ms, start_ms + 60_000):
    key = hashlib.sha256(str(moment).encode()).digest()[:16]
    pt = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
    if b"Shaastra" in pt:
        print("Timestamp (ms):", moment)
        print(unpad(pt, 16).decode())
        break
```

## Result

The matching timestamp was `1795889870721`. Using it to derive the key successfully decrypted the capsule and revealed the prize code.

```text
Dear future me,
if you are reading this, the capsule worked. the code to claim the prize is
Shaastra{time.is.not.a.secret.key.2b9f}
- A
```

**Flag:** `Shaastra{time.is.not.a.secret.key.2b9f}`
