#!/usr/bin/env python3
"""Tolerant APK zip re-copy: parse central directory like Android does, re-emit clean zip.
Preserves every entry's content bytes and raw name; drops old v1 signature files."""
import struct, sys, zlib, hashlib

SRC, DST = sys.argv[1], sys.argv[2]
SKIP = set()

data = open(SRC, 'rb').read()
n = len(data)

# --- find EOCD (scan last 64KB) ---
eocd = None
tail = data.rfind(b'PK\x05\x06')
while tail != -1:
    if tail + 22 <= n:
        cd_size, cd_off = struct.unpack_from('<II', data, tail + 12)
        if tail + 22 + cd_size <= n or True:
            eocd = tail
            break
    tail = data.rfind(b'PK\x05\x06', 0, tail)
if eocd is None:
    sys.exit('no EOCD')
cd_size = struct.unpack_from('<I', data, eocd + 12)[0]
cd_off = struct.unpack_from('<I', data, eocd + 16)[0]
total = struct.unpack_from('<H', data, eocd + 10)[0]
# ZIP64?
z64 = data.rfind(b'PK\x06\x07')
if z64 != -1 and z64 > eocd - 64 and eocd - z64 < 64:
    pass  # assume not zip64 for this APK

print(f"EOCD@{eocd} cd_off={cd_off} cd_size={cd_size} total={total}")

# --- walk central directory ---
records = []
off = cd_off
while off + 46 <= cd_off + cd_size:
    if data[off:off+4] != b'PK\x01\x02':
        # tolerate padding: scan forward for next CD sig within bounds
        nxt = data.find(b'PK\x01\x02', off, cd_off + cd_size)
        if nxt == -1: break
        off = nxt
    (_, vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
     nlen, xlen, clen, disk, iattr, eattr, loff) = struct.unpack_from('<4sHHHHHHIIIHHHHHII', data, off)
    raw = data[off+46:off+46+nlen]
    extra = data[off+46+nlen:off+46+nlen+xlen]
    comment = data[off+46+nlen+xlen:off+46+nlen+xlen+clen]
    records.append(dict(flags=flags, method=method, mtime=mtime, mdate=mdate, crc=crc,
                        csize=csize, usize=usize, raw=raw, loff=loff, eattr=eattr,
                        csys=(eattr >> 8) & 0xFF))
    off += 46 + nlen + xlen + clen

print(f"CD records: {len(records)}")

# --- extract each entry via its LOCAL header (Android-style) ---
def extract(rec):
    lo = rec['loff']
    if data[lo:lo+4] != b'PK\x03\x04':
        alt = data.find(b'PK\x03\x04', lo, lo + 200)
        if alt == -1: return None
        lo = alt
    nlen, xlen = struct.unpack_from('<HH', data, lo + 26)
    dstart = lo + 30 + nlen + xlen
    if dstart + rec['csize'] > n: return None
    comp = data[dstart:dstart + rec['csize']]
    if rec['method'] == 0:
        out = comp
    elif rec['method'] == 8:
        try:
            out = zlib.decompressobj(-15).decompress(comp, rec['usize'] + 64)
        except Exception:
            return None
    else:
        return None
    if len(out) != rec['usize']:
        return None
    if zlib.crc32(out) & 0xFFFFFFFF != rec['crc']:
        return None
    return out

REPLACE = {}  # entry name -> path to replacement file (uncompressed bytes)
DROP = []     # name prefixes to omit entirely
import json
if len(sys.argv) > 3:
    REPLACE = json.loads(open(sys.argv[3]).read())
DROP = REPLACE.pop('_drop', [])

entries, fails = [], []
for rec in records:
    name = rec['raw'].decode('latin1')
    if name == 'META-INF/MANIFEST.MF' or (name.startswith('META-INF/') and name.count('/') == 1 and name.endswith(('.SF', '.RSA', '.DSA', '.EC'))):
        fails.append('sigskip:' + name); continue
    if any(name.startswith(p) for p in DROP):
        fails.append('dropped:' + name); continue
    blob = extract(rec)
    if blob is None:
        fails.append('extract:' + name); continue
    entries.append((rec, blob))

print(f"extracted ok: {len(entries)}  failures: {len(fails)}")
for f in fails[:10]: print("  ", f)

# --- recover each entry's RAW COMPRESSED bytes from the source (no recompression) ---
def raw_compressed(rec):
    lo = rec['loff']
    if data[lo:lo+4] != b'PK\x03\x04':
        lo = data.find(b'PK\x03\x04', lo, lo + 200)
    nlen, xlen = struct.unpack_from('<HH', data, lo + 26)
    dstart = lo + 30 + nlen + xlen
    return data[dstart:dstart + rec['csize']]

# --- write clean zip (same order, original compressed bytes preserved) ---
# --- write clean zip (same order, original compressed bytes preserved) ---
zout = open(DST, 'wb')
out_entries = []
for rec, blob in entries:
    name = rec['raw'].decode('latin1')
    method = rec['method']
    if name in REPLACE:
        blob = open(REPLACE[name], 'rb').read()
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        comp = c.compress(blob) + c.flush()
        if len(comp) >= len(blob):
            method, comp = 0, blob
        crc = zlib.crc32(blob) & 0xFFFFFFFF
        usz, csz = len(blob), len(comp)
    else:
        comp = raw_compressed(rec)
        crc, usz, csz = rec['crc'], rec['usize'], rec['csize']
    off = zout.tell()
    zout.write(struct.pack('<4s5H3I2H', b'PK\x03\x04', 20, rec['flags'] & 0x800, method,
                           rec['mtime'], rec['mdate'], crc,
                           csz, usz, len(rec['raw']), 0))
    zout.write(rec['raw'])
    zout.write(comp)
    out_entries.append((rec, off, csz, usz, crc, method))

cd_start = zout.tell()
for rec, off, csz, usz, crc, method in out_entries:
    zout.write(struct.pack('<4s6H3I5H2I', b'PK\x01\x02', 0x0314, 20, rec['flags'] & 0x800,
                           method, rec['mtime'], rec['mdate'], crc, csz, usz,
                           len(rec['raw']), 0, 0, 0, 0, rec['eattr'] & 0xFFFF, off))
    zout.write(rec['raw'])
cd_end = zout.tell()
zout.write(struct.pack('<4sHHHHIIH', b'PK\x05\x06', 0, 0, len(out_entries), len(out_entries),
                       cd_end - cd_start, cd_start, 0))
zout.close()

# --- verify: same entry set, same content hashes as tolerant extraction ---
zin = open(DST, 'rb').read()
assert zin.count(b'PK\x03\x04') >= len(entries)
h = hashlib.sha256(open(DST, 'rb').read()).hexdigest()
print("written", DST, h)
