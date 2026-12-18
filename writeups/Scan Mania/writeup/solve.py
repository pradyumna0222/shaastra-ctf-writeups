#!/usr/bin/env python3
# Usage: python3 -I solve.py <recovered window.png (HEIC)>
import sys, re, base64
data = open(sys.argv[1], 'rb').read()
# Base64 blob hidden in the trailing EXIF block of the HEIC (after the lens model string)
blob = max(re.findall(rb'[A-Za-z0-9+/=]{40,}', data), key=len)
s = blob
for i in range(10):
    t = s.rstrip(b'=')
    try:
        s = base64.b64decode(t + b'=' * (-len(t) % 4))
    except Exception:
        break
    print(f'layer {i+1}: {s}')
    if s.startswith(b'Shaastra{'):
        break
print('flag part 1:', s.decode())
print('flag part 2 (handwritten in Pictures/flag): _the_fl@g}')
print('flag:', s.decode() + '_the_fl@g}')
