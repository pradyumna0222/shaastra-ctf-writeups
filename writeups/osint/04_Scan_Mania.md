# Scan Mania

**Category:** OSINT  
**Points:** 172

## Challenge overview

The challenge supplied a 100 MB disk image named `diskkkk.img`. The goal was to inspect the image and recover a flag hidden somewhere in its contents.

## Inspecting the disk image

I started by checking the partition table. It showed a Linux partition (`0x83`) beginning at sector `2048`, which corresponds to a byte offset of `1,048,576`. The filesystem used was ext4, identified by its magic value `0xef53`.

After extracting the filesystem, I found four main directories: `Desktop`, `Documents`, `Music` and `Pictures`.

Most of the files looked like decoys:

- `Desktop/` contained `a.out`, `adder.exe` and `notasecret.sh`.
- `Documents/` contained `funnyspeech.txt`, `oishimono ga tabetayi.txt` and `my diary.txt`.
- `Music/` contained an MP3 file that turned out to be a Rick Astley rickroll.
- `Pictures/` contained two files that needed a closer look: `window.png` and `flag`.

## First part of the flag

I checked `Pictures/window.png` and noticed that its extension did not match its actual file format. The file was HEIC, identified by the `ftypheic` signature.

While inspecting the data near the end of the file, just after the EXIF camera information below, I found a Base64-encoded string:

```text
OnePlus 11R 5G back camera 5.59mm f/1.8

Vm14U1MySXlSa2RpUm14VllXdEtjVmxzVmxwTk1WcHlXa2MxYUZJd01UUlVNR2h2WVcxU05rMUVhejA9
```

Decoding the string five times in succession produced the first part of the flag:

```text
Shaastra{Th!s_1s
```

## Second part of the flag

The other file, `Pictures/flag`, was also an HEIC image despite having no normal image extension. On inspecting its contents, I found an embedded JPEG thumbnail between the JPEG start and end markers (`FF D8 FF` and `FF D9`). The thumbnail occupied bytes `4291` through `7576`.

I extracted the thumbnail and viewed it. It showed handwritten text on a piece of white paper:

```text
_the_fl@g}
```

## Putting the parts together

Combining the text recovered from the two images gave the complete flag:

`Shaastra{Th!s_1s` + `_the_fl@g}`

### Base64 decoding snippet

This short script reproduces the decoding step for `window.png`:

```python
import base64

s = b"Vm14U1MySXlSa2RpUm14VllXdEtjVmxzVmxwTk1WcHlXa2MxYUZJd01UUlVNR2h2WVcxU05rMUVhejA9"
for _ in range(5):
    s = base64.b64decode(s)
print(s.decode())  # Shaastra{Th!s_1s
```

**Flag:** `Shaastra{Th!s_1s_the_fl@g}`
