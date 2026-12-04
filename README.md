# Loklok (com.woden.celestis) APK analysis — working notes

Reverse-engineering notes and reproducible tooling for **one Android app build**:
`com.woden.celestis` v3.27.1 ("Loklok"), an iJiami-packed streaming app that shipped with an
**injected third-party mod ("dpmods")** — a Pine-hook payload that puts a HWID-bound
"GET KEY / Premium" overlay on top of the app and a branded "Modded by …" toast at startup.

Scope: remove that unauthorized injected overlay from a build we own and document why the
app's own paywall cannot be modified client-side. All results below were verified on a
physical test device, not inferred from static analysis.

> **APK binaries are not committed to git** — they are 80–140 MB, and a 78 MB blob in git
> history is permanent. They are distributed as **Release assets** instead
> ([v3.27.1-patched](https://github.com/FajarAdiSetyawan/loklok-mod/releases/tag/v3.27.1-patched)):

| Asset | Bytes | SHA-256 |
|---|---|---|
| `release.apk` (pristine original) | 82 002 850 | `bd1af7f0b9731369cf9256918ee90b0acb3c0a31fa5969f75a77e89801f6547f` |
| `com.woden.celestis-3.27.1-patchlab-notoast.apk` (patched build) | 142 912 332 | `87100e6481a3c2eed07c94807a823e5dae9a8ee0bf7f7aa546947b8f9e5e9298` |

Both were re-downloaded from the release and hash-checked after upload.

## What is solved

| Problem | Status | Mechanism |
|---|---|---|
| dpmods secret-key gate ("GET KEY" overlay) | **removed** | equal-length dex string rename `Lcom/dpmods/dpdialog;` → `Lcom/dpmods/dpdxalog;` |
| "Modded by …" toast at startup | **removed** | equal-length rename `makeText` → `makeTexT` inside `libprotect.so`'s reflection string pool |
| Repacking a deliberately malformed APK | **solved** | tolerant central-directory re-copy (`scripts/rawcopy.py`), preserves original compressed bytes |
| App's own 1080P "VIP benefit" dialog | **not patchable client-side** | server-side authorization; see [docs/DEAD-ENDS.md](docs/DEAD-ENDS.md) |

## Quickstart

```bash
# Rebuild the patched APK from a pristine original (needs Android SDK build-tools).
./scripts/build.sh release.apk out/patched.apk
```

Runs in ~3 s and prints the resulting SHA-256. The signing key is **not tracked**; on first
run the script generates a throwaway one at `work/build/module.keystore` (alias `pk`,
password `premiumkill`) and reuses it after that. **Back that file up.** Android only
accepts in-place updates from an APK signed with the same key, so losing it means an
uninstall/reinstall.

Pipeline, step by step:

```bash
python3 scripts/apply_patches.py release.apk build/patch     # -> payloads + replace.json
python3 scripts/rawcopy.py      release.apk build/clean.apk build/patch/replace.json
~/Library/Android/sdk/build-tools/35.0.0/zipalign -p -f 4 build/clean.apk build/aligned.apk
~/Library/Android/sdk/build-tools/35.0.0/apksigner sign --ks work/build/module.keystore \
    --ks-key-alias pk --ks-pass pass:premiumkill --key-pass pass:premiumkill \
    --out build/final.apk build/aligned.apk
```

The whole pipeline is deterministic for a given keystore: the same `release.apk` rebuilds
to the same SHA-256 every time.

## Repository layout

```
scripts/
  apply_patches.py     deterministic byte patches -> replacement payloads + replace.json
  rawcopy.py           tolerant APK zip re-copy (the only repack path that works here)
  build.sh             apply -> re-copy -> align -> sign, end to end
  ondevice/            adb shell scripts for process-memory scanning (root required)
patches/
  README.md            exact patch table: entry, anchor bytes, offset, length, effect
docs/
  STATUS.md            current state, verified facts, what is left
  FINDINGS.md          how the packer/mod work and why the patches are safe
  DEAD-ENDS.md         refuted approaches with the evidence that killed them
  ENVIRONMENT.md       tool versions, device, USB flakiness, recovery steps
```

`release.apk` must be present locally to rebuild; fetch it from the release above.
`work/` is scratch space and is git-ignored.

## Read next

- Another agent picking this up: **[docs/STATUS.md](docs/STATUS.md)** first.
- Detailed mechanics and verification data: [docs/FINDINGS.md](docs/FINDINGS.md).
- Do not repeat the failures: [docs/DEAD-ENDS.md](docs/DEAD-ENDS.md).
