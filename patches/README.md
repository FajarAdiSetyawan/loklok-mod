# patches/

Machine-readable record of every byte patch applied to this build. These are the source of
truth that `scripts/apply_patches.py` encodes; keep the two in sync.

All offsets are into the entry's **uncompressed** payload. All replacements are
**equal length**, which is what keeps the dex and the ELF string pool structurally valid
without rewriting any table or relocating anything.

## Patch table

| # | Entry | Offset | Old | New | Len |
|---|---|---|---|---|---|
| 1 | `classes.dex` | 52 878 | `Lcom/dpmods/dpdialog;` | `Lcom/dpmods/dpdxalog;` | 21 |
| 2 | `lib/arm64-v8a/libprotect.so` | `0xEE07` (60 935) | `makeText` | `makeTexT` | 8 |
| 3 | `lib/armeabi-v7a/libprotect.so` | `0x10523` (66 851) | `makeText` | `makeTexT` | 8 |

Each anchor occurs **exactly once** in its entry — verified. `apply_patches.py` asserts
this and aborts if an occurrence count differs, so a wrong input build fails loudly instead
of silently patching the wrong place.

After the `classes.dex` rename the script recomputes the dex header SHA-1 (offset 12) and
adler32 (offset 8), in that order. This was restored on 2026-12-22 (the script had briefly
omitted it); the result is byte-identical to the accepted published `classes.dex`
(`sha256 ba9890e5…`). The published release asset `87100e…` contains patch 1 and patch 2
(arm64) only; patch 3 is present in fresh builds from this repo, not in that asset.

## Effect of each patch

**1 — keygate.** The dpmods mod resolves its dialog class by name from native code. The
renamed class does not exist, so the lookup misses, the caller handles the miss and returns
without aborting. The "GET KEY / Premium" overlay never appears; the app and playback are
unaffected.

**2, 3 — startup toast.** The toast text and its reflection targets live in `libprotect.so`,
not the dex. The mod reflectively looks up `android.widget.Toast.makeText`; `makeTexT` does
not exist, the lookup throws, and the mod's own catch swallows it. Net effect: the toast is
skipped, mod init continues.

## Why these are safe

- No structural change: equal-length replacements leave every offset, index and length
  prefix untouched.
- No code execution is redirected — only identifiers are renamed.
- Failure mode is a caught lookup miss, which is why the app still starts normally. A patch
  that made init throw would kill the process at packer startup; that is the failure class
  to avoid on this APK.

## Reproducing

```bash
./scripts/build.sh release.apk out/patched.apk
```

Verify an existing build contains the patches (0 occurrences of the old bytes, 1 of the
new):

```bash
python3 - <<'PY'
import struct, zlib
data = open('out/patched.apk','rb').read()
# ... central-directory walk, then:
#   assert blob.count(b'makeText') == 0 and blob.count(b'makeTexT') == 1
PY
```

`docs/STATUS.md` records which builds have been verified on hardware and which have not.

## Not patched, deliberately

- The app's own `resources.arsc` VIP strings — editing them only changes wording; the
  dialog persists. See [DEAD-ENDS.md](../docs/DEAD-ENDS.md).
- `libsigner.so` — it is the Adjust SDK, not the pinning site.
- `AndroidManifest.xml` — iJiami-protected, does not round-trip; see
  [DEAD-ENDS.md](../docs/DEAD-ENDS.md#manifest-surgery-embedding-an-accessibility-service-in-the-apk).
