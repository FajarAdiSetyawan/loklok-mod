#!/usr/bin/env python3
"""Apply the known byte patches to a Loklok APK and emit replacement payloads.

Does not modify the input. For every target it:
  1. locates the entry via the central directory (tolerant of the malformed container),
  2. decompresses and asserts the patch anchor is present exactly once,
  3. writes the patched payload to <outdir>/<sanitized-name> (the dex header's
     SHA-1 and adler32 are recomputed after the equal-length rename),
  4. records the entry name -> payload path mapping in <outdir>/replace.json.

That JSON is consumed by scripts/rawcopy.py to build a clean, re-signable APK while
keeping every other entry's original raw compressed bytes.

Usage:
  python3 scripts/apply_patches.py release.apk build/patch
  python3 scripts/rawcopy.py release.apk build/clean.apk build/patch/replace.json
"""
import hashlib
import json
import os
import struct
import sys
import zlib

# Each patch is a byte-level, EQUAL-LENGTH rename. Equal length keeps the dex string
# length prefix and every offset stable, so no structural table needs rewriting.
DEX_PATCHES = [
    # Disables the dpmods HWID secret-key gate: the native caller resolves
    # Lcom/dpmods/dpdialog; and misses, then fails gracefully.
    (b"Lcom/dpmods/dpdialog;", b"Lcom/dpmods/dpdxalog;"),
]

# (entry name, old bytes, new bytes). The toast path is a reflection lookup for
# android.widget.Toast.makeText inside the mod's protected string pool; renaming it
# makes the lookup miss and the mod's own catch swallows it.
SO_PATCHES = [
    ("lib/arm64-v8a/libprotect.so", b"makeText", b"makeTexT"),
    ("lib/armeabi-v7a/libprotect.so", b"makeText", b"makeTexT"),
]


def read_entries(path):
    data = open(path, "rb").read()
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0:
        sys.exit("no EOCD found")
    cd_size = struct.unpack_from("<I", data, eocd + 12)[0]
    cd_off = struct.unpack_from("<I", data, eocd + 16)[0]
    recs = {}
    off = cd_off
    while off + 46 <= cd_off + cd_size:
        if data[off:off + 4] != b"PK\x01\x02":
            nxt = data.find(b"PK\x01\x02", off, cd_off + cd_size)
            if nxt == -1:
                break
            off = nxt
        (_, _, _, flags, method, mtime, mdate, crc, csize, usize,
         nlen, xlen, clen, _disk, _iattr, _eattr, loff) = struct.unpack_from(
            "<4sHHHHHHIIIHHHHHII", data, off)
        name = data[off + 46:off + 46 + nlen].decode("latin1")
        recs[name] = dict(method=method, csize=csize, usize=usize, loff=loff)
        off += 46 + nlen + xlen + clen
    return data, recs


def payload(data, rec):
    lo = rec["loff"]
    if data[lo:lo + 4] != b"PK\x03\x04":
        lo = data.find(b"PK\x03\x04", lo, lo + 200)
        if lo == -1:
            return None
    nlen, xlen = struct.unpack_from("<HH", data, lo + 26)
    start = lo + 30 + nlen + xlen
    comp = data[start:start + rec["csize"]]
    if rec["method"] == 0:
        return comp
    if rec["method"] == 8:
        try:
            return zlib.decompressobj(-15).decompress(comp, rec["usize"] + 64)
        except zlib.error:
            return None
    return None


def recompute_dex_header(blob):
    """Refresh the dex SHA-1 (offset 12) and adler32 (offset 8) after a rename.

    The header fields cover the bytes that follow them, so they must be updated
    in this order: SHA-1 first, then adler32 over [12:]. Equal-length string
    edits keep every table and offset stable; only these 24 header bytes change.
    """
    if blob[:4] != b"dex\n":
        sys.exit("not a dex file (bad magic)")
    buf = bytearray(blob)
    buf[12:32] = hashlib.sha1(bytes(buf[32:])).digest()
    struct.pack_into("<I", buf, 8, zlib.adler32(bytes(buf[12:])) & 0xFFFFFFFF)
    return bytes(buf)


def patch_once(blob, old, new, label):
    if len(old) != len(new):
        sys.exit(f"{label}: replacement must be equal length "
                 f"({len(old)} vs {len(new)})")
    n = blob.count(old)
    if n != 1:
        sys.exit(f"{label}: expected exactly 1 occurrence of {old!r}, found {n}")
    return blob.replace(old, new, 1)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    data, recs = read_entries(src)

    replace = {}

    for entry in ("classes.dex",):
        if entry not in recs:
            sys.exit(f"missing entry {entry}")
        blob = payload(data, recs[entry])
        if blob is None:
            sys.exit(f"could not extract {entry}")
        for old, new in DEX_PATCHES:
            blob = patch_once(blob, old, new, entry)
        blob = recompute_dex_header(blob)
        out = os.path.join(outdir, "classes.dex")
        open(out, "wb").write(blob)
        replace[entry] = out
        print(f"patched {entry}: {len(DEX_PATCHES)} dex rename(s)")

    for entry, old, new in SO_PATCHES:
        if entry not in recs:
            print(f"skip {entry}: not present")
            continue
        blob = payload(data, recs[entry])
        if blob is None:
            sys.exit(f"could not extract {entry}")
        blob = patch_once(blob, old, new, entry)
        safe = entry.replace("/", "__")
        out = os.path.join(outdir, safe)
        open(out, "wb").write(blob)
        replace[entry] = out
        print(f"patched {entry}: {old.decode()} -> {new.decode()}")

    manifest = os.path.join(outdir, "replace.json")
    json.dump(replace, open(manifest, "w"), indent=2)
    print(f"wrote {manifest}")
    print("next: python3 scripts/rawcopy.py <original.apk> <clean.apk> " + manifest)


if __name__ == "__main__":
    main()
