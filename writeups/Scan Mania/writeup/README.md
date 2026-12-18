# Scan Mania

**Category:** osint
**Points:** 164
**CTF:** Shaastra CTF
**Author:** K Teja

## Challenge

> We found a disk while surfing through the internet. Analyze it.
>
> Flag format: `Shaastra{...}`

**Files:** `diskkkk.zip` (contains `diskkkk.img`)

## TL;DR

The disk image holds one Linux partition at sector 2048. Two files in `Pictures/` are HEIC images, even though their names suggest otherwise. The converted `flag` image shows the second half of the flag in handwriting. The EXIF block of `window.png` holds a base64 string encoded five times, which decodes to the first half.

## Solution

### 1. Read the challenge

The challenge provides a raw disk image and no other hints. The task is to recover the files on it and find the flag.

![step](img/00-challenge.png)

```bash
unzip diskkkk.zip
```

### 2. Identify the partition layout

`file` and `fdisk` show an MBR disk with one Linux (0x83) partition that starts at sector 2048. The Sleuth Kit tools need this offset to read the partition.

![step](img/01-recon.png)

```bash
file diskkkk.img
fdisk -l diskkkk.img
```

### 3. List and extract the file system

A recursive `fls` at offset 2048 lists the home directories `Desktop`, `Documents`, `Music` and `Pictures`. All files were then extracted with `tsk_recover`. The files in `Desktop`, `Documents` and `Music` turned out to be decoys: a hello-world `a.out`, `adder.exe`, a quote script, text documents and an MP3. Only `Pictures/flag` and `Pictures/window.png` were relevant.

![step](img/02-fls.png)

```bash
fls -r -o 2048 diskkkk.img
tsk_recover -o 2048 -e diskkkk.img ex/
```

### 4. Recognise the HEIC images

Running `file` on the `Pictures` directory shows that both `flag` and `window.png` are HEIF/HEVC (HEIC) images. The `.png` extension on `window.png` is misleading, so the files must be converted before they can be viewed.

![step](img/03-heic.png)

```bash
file ex/Pictures/*
```

### 5. Convert `Pictures/flag` and read the second half

After conversion with ImageMagick, `Pictures/flag` shows the handwritten text `_the_fl@g}`. This is the end of the flag.

![step](img/04-flag-photo.png)

```bash
convert ex/Pictures/flag flag.png
```

### 6. Find the hidden blob in the EXIF data of `window.png`

`exiftool` reports two media data (`mdat`) regions in `window.png`. The first holds the image itself (4,446,841 bytes). The second is a small 1,101-byte region at offset 4,493,165 that holds EXIF data. A hex dump of the region shows a long base64 string after the lens model string.

![step](img/05-exif-blob.png)

```bash
exiftool -a -G1 ex/Pictures/window.png | grep "Media Data"
dd if=ex/Pictures/window.png bs=1 skip=4493157 | xxd | tail -6
```

### 7. Write the decoder

The base64 string is encoded several times over, and some layers have extra `=` padding that a strict decoder rejects. The solve script takes the longest base64-like run in the file. In each round it strips the trailing `=` characters, adds back the correct padding and decodes. It stops when the result starts with `Shaastra{`.

![step](img/06-solve-script.png)

```bash
cat solve.py
```

### 8. Decode and assemble the flag

Five rounds of decoding give `Shaastra{Th!s_1s`. Adding the handwritten half `_the_fl@g}` from step 5 gives the full flag.

![step](img/07-flag.png)

```bash
python3 -I solve.py ex/Pictures/window.png
```

Output:

```
layer 1: b'VmxSS2IyRkdiRmxVYWtKcVlsVlpNMVpyWkc1aFIwMTRUMGhvYW1SNk1Eaz0='
layer 2: b'VlRKb2FGbFlUakJqYlVZM1ZrZG5hR014T0hoamR6MDk='
layer 3: b'VTJoaFlYTjBjbUY3VkdnaGMxOHhjdz09'
layer 4: b'U2hhYXN0cmF7VGghc18xcw=='
layer 5: b'Shaastra{Th!s_1s'
flag part 1: Shaastra{Th!s_1s
flag part 2 (handwritten in Pictures/flag): _the_fl@g}
flag: Shaastra{Th!s_1s_the_fl@g}
```

## Exploit / solve script

```python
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
```

## Flag

```
Shaastra{Th!s_1s_the_fl@g}
```

## Takeaways

- Check partition tables first. The file system starts at sector 2048, and Sleuth Kit needs that offset (`-o 2048`).
- Do not trust file extensions. Use `file` to find the real format. Here a `.png` and a file with no extension were both HEIC images.
- HEIC/ISO-BMFF files can hold more than one `mdat` region and their own EXIF items. A small extra region is a good place to look for hidden data.
- When base64 appears inside metadata, decode it repeatedly until the output stops being base64. Normalise the padding in each round, because the challenge added extra `=` characters to break strict decoders.
- Decoy files (binaries, scripts, text, audio) are common in disk forensics challenges. Rank candidates by how unusual they are rather than reading every file in full.
