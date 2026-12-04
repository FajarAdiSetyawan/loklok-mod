# FINDINGS

Static facts about this APK, each with how it was verified. Offsets are byte offsets
inside the **uncompressed payload** of the named entry, not inside the APK file.

## Why byte patches instead of smali

`apktool d` works, but `apktool b` on this tree has already produced a build that crashed
at runtime with `IncompatibleClassChangeError` ("Found interface X, but class was
expected"). R8-optimized output loses synthetic access-bridge relationships in a
disassemble/reassemble round-trip even though `class_defs` and access flags look untouched.

So the rule here is: **never rebuild the dex from smali.** Change bytes in place, and only
in ways that keep the dex structurally identical. That is what an equal-length string
rename does — the `string_data_item` uleb128 length prefix stays the same length, so no
offset, index or table shifts. The dex header's SHA-1 (from offset 32) and adler32
(from offset 12) must then be recomputed; `dex_strpatch.py` from the `apk-reverse` skill
does this, and `scripts/apply_patches.py` performs the equivalent patch directly.

## Patch 1 — keygate, `classes.dex`

| | |
|---|---|
| Entry | `classes.dex` (150 728 bytes uncompressed) |
| Anchor | `Lcom/dpmods/dpdialog;` at offset 52 878, exactly 1 occurrence |
| Replace | `Lcom/dpmods/dpdxalog;` (equal length, 21 bytes) |

The mod resolves its dialog class by name from native code. After the rename the lookup
misses. The caller handles the miss without aborting, so the app, playback and the mod's
other hooks keep working — the gate simply never appears. This is why the app still starts
normally; a throw inside the packer's init would have killed the process.

Verified on device 2026-10-07: overlay absent after 45 s of interactive use (the gate
normally fires 15–45 s after launch, once Home is interactive).

## Patch 2 — toast, `libprotect.so`

| Entry | Size | Anchor | Offset |
|---|---|---|---|
| `lib/arm64-v8a/libprotect.so` | 615 272 | `makeText` | `0xEE07` (60 935) |
| `lib/armeabi-v7a/libprotect.so` | 487 152 | `makeText` | `0x10523` (66 851) |

Replace with `makeTexT` (equal length, 8 bytes), 1 occurrence each.

Counter-intuitive and worth stating plainly: the toast text and its reflection targets are
**not in the dex**. They live in `libprotect.so`, which also holds `Toast`,
`com/kimochi/mod` and the mod's certificate PEM. Renaming `makeText` makes the mod's
reflection lookup for `android.widget.Toast.makeText` miss; the mod catches the miss and
soft-fails, so the toast is skipped without breaking init.

Verified on device 2026-10-23 across two cold starts, arm64. The build in this repo also
patches the v7a copy (untested on hardware — no 32-bit device available).

### Why the toast text cannot be replaced, only removed

The brand string is VM-encrypted. Searches of the dex, `resources.arsc`, every native lib
and the iJiami payloads found no plaintext form, in both raw and UTF-16. The deliverable
therefore removes the toast instead of rebranding it.

## Why the container must be re-copied

The APK zip is deliberately malformed: entries overlap, and `META-INF/services` contains a
name that is invalid in cp437. Consequences:

- `unzip` and `zipalign` reject the file outright.
- `apktool b` and `apksigner` also reject it.

`scripts/rawcopy.py` walks the central directory, tolerates padding and signature gaps,
decompresses each entry to verify its CRC, then re-emits a clean zip. Untouched entries are
copied using their **original raw compressed bytes**, not recompressed — recompression is
what previously bloated builds.

### The 82 MB illusion and the size floor

`release.apk` is 78–82 MB, but the sum of `csize` across its 5 030 entries is ~142 MB. The
difference is overlap obfuscation — physically shared byte ranges. Any clean, signable
rebuild therefore has a hard floor near **142 MB** all-ABI, or **~134 MB** arm64-only
(drop `lib/armeabi-v7a`, `lib/x86*`, and non-arm64 `assets/ijm_lib`).

A consequence worth knowing: forcing `ZIP_STORED` on `.so` or `ijm_lib` entries produced a
167 MB build with no benefit on Android 14. Keep each entry's original `compress_type`.

## App's own paywall strings (for reference only)

Inside `resources.arsc` (6 611 504 bytes, stored uncompressed) the VIP dialog strings are
UTF-8, not UTF-16:

| String | Offset |
|---|---|
| `Activate VIP` | `0x3DE8F` |
| `Current quality is a VIP benefit` | `0x44D48` |
| `Try again later` | `0x49DE2` |
| `Watch Ad` | `0x4AE2A` |
| `Watch ads to enjoy for free` | `0x44C2F` |

Editing these changes wording only; the dialog still appears, because the decision is made
server-side. See [DEAD-ENDS.md](DEAD-ENDS.md).

## Packer behaviour

iJiami uses a **VM interpreter**, not `InMemoryDexClassLoader`. A full heap scan for the
`dex\n035` magic found no app dex in memory, and no app dex exists on disk. The real gate
logic therefore cannot be read or patched statically — this is the reason several
approaches below are closed rather than merely untried.
