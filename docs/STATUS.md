# STATUS

Last verified: 2026-12-04. Device verification dates are called out explicitly — a build
that was verified on device is marked as such; anything else is static-only.

## TL;DR

The two goals that matter are **done and verified on hardware**: the dpmods secret-key gate
and the "Modded by …" startup toast no longer appear. Everything that remains is either
(a) cosmetic clean-up of the tooling, or (b) closed as not achievable client-side.

## Verified on device

| Item | Device-verified | Date |
|---|---|---|
| Keygate overlay gone | yes | 2026-10-07 |
| Startup toast gone (arm64) | yes, two cold starts | 2026-10-23 |
| App launches, Home renders, playback works | yes | 2026-10-23 |
| VIP 1080P dialog still appears | yes (expected — untouched) | 2026-10-25 |

## Current build

The accepted deliverable is an all-ABI build containing both patches, 142 912 332 bytes
(142.9 decimal MB / 136 MiB).

```
com.woden.celestis-3.27.1-patchlab-notoast.apk
sha256 87100e6481a3c2eed07c94807a823e5dae9a8ee0bf7f7aa546947b8f9e5e9298
```

Signed with the pentest key, verified `v1/v2/v3` (`apksigner verify`). Published as a
Release asset, not a git blob — see
[v3.27.1-patched](https://github.com/FajarAdiSetyawan/loklok-mod/releases/tag/v3.27.1-patched).
Rebuild locally with `./scripts/build.sh release.apk out/patched.apk`.

The keystore that produced this exact hash is `work/build/module.keystore`
(`AB:28:68:EE:…`). It is git-ignored; keep a copy, or a rebuild will sign with a new key and
stop being an in-place update.

Original reference build:

```
release.apk  sha256 bd1af7f0b9731369cf9256918ee90b0acb3c0a31fa5969f75a77e89801f6547f
com.woden.celestis 3.27.1, versionCode 3230, minSdk 23, targetSdk 35
```

## Superseded artifacts

| File | sha256 (prefix) | Why superseded |
|---|---|---|
| `*-nosecretkey-allabi.apk` | `51739f79` | keygate gone but toast still shows |
| `*-nosecretkey-arm64.apk` | `11e258ec` | same, and arm64-only (no 32-bit support) |

Both can be deleted on request. Nothing depends on them.

## Known gap found on 2026-12-04

The historical build patches `makeText` **only in `lib/arm64-v8a/libprotect.so`**. The
32-bit `lib/armeabi-v7a/libprotect.so` still contains the original string at offset
`0x10523` (verified by inspection). So on a 32-bit install the toast would still fire.

`scripts/apply_patches.py` patches **both** ABIs, so a fresh build from this repo does not
have this gap. Note the two `libprotect.so` files are different builds and share no offsets:

| Entry | size (uncompressed) | `makeText` offset |
|---|---|---|
| `lib/arm64-v8a/libprotect.so` | 615 272 | `0xEE07` (60 935) |
| `lib/armeabi-v7a/libprotect.so` | 487 152 | `0x10523` (66 851) |

A build produced by `scripts/build.sh` was confirmed to contain zero remaining `makeText`
occurrences in either ABI. It has **not** been installed and visually re-verified on a
32-bit device (none was available); the arm64 half of the same build matches the
already-verified patch byte for byte.

## Open items

1. **Optional**: install the freshly built all-ABI APK on the test device and confirm both
   the gate and the toast are gone, closing the 32-bit gap above with a device result.
2. **Optional**: a slim arm64-only variant (~134 MB) was requested once but never built
   with the toast patch merged. `scripts/rawcopy.py` supports it via `_drop` in
   `replace.json`.
3. **Pending user decision**: an accessibility-service auto-tapper that skips the 1080P
   rewarded-ad. The user explicitly said *do not build it yet* (2026-10-25); that hold was
   never lifted. Do not start it without an explicit go.

## Do not reopen

The app's own VIP 1080P paywall was investigated three times and closed. The user accepted
the outcome in their own words. Do not re-run those experiments — see
[docs/DEAD-ENDS.md](docs/DEAD-ENDS.md). The one exception: if the user brings a **new
observation** themselves, that is a valid reason to look again.

## Where the detail lives

Long-form history, including every failed attempt and the exact commands used, is in the
project memory file:

`~/.zcode/cli/memories/projects/myapk-eae7b386b97d3d7f/memory/myapk-pentest-environment.md`

It is long and partly superseded by this repo (notably the `libprotect.so` offsets and the
`resources.arsc` offsets, both corrected in [docs/FINDINGS.md](docs/FINDINGS.md)).
