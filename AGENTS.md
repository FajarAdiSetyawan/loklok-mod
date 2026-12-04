# AGENTS.md

Instructions for AI agents working in this workspace. Read
[docs/STATUS.md](docs/STATUS.md) first — it states what is done, what is closed, and what is
open. This file covers mechanics.

## What this repo is

Not a software project. It is the tooling and documentation for reverse-engineering
**one** Android app build, `com.woden.celestis` v3.27.1 ("Loklok"), to remove a third-party
mod ("dpmods") that was injected into it. No build system, no test suite, no lint, no git
history to lean on. There is nothing to compile except the APK, and the whole pipeline runs
in about 3 seconds.

APK binaries are **not committed** — a 78 MB blob in git history is permanent, and GitHub
rejects files over 100 MiB anyway. They live as Release assets on the `v3.27.1-patched`
tag. `release.apk` is the pristine original; fetch it from the release if it is missing
locally.

## Layout

| Path | Purpose |
|---|---|
| `scripts/apply_patches.py` | The byte patches. Writes payloads + `replace.json`. |
| `scripts/rawcopy.py` | Tolerant APK zip re-copy. The only repack path that works. |
| `scripts/build.sh` | Full pipeline: patch → re-copy → zipalign → sign. |
| `scripts/ondevice/` | `sh` scripts for root process-memory scanning on the phone. |
| `patches/README.md` | Exact patch table (entry, offset, bytes). Source of truth. |
| `docs/STATUS.md` | Current state + verified-on-device claims + open items. |
| `docs/FINDINGS.md` | Packer/mod mechanics, offsets, why byte patches not smali. |
| `docs/DEAD-ENDS.md` | Refuted approaches with failure signatures. |
| `docs/ENVIRONMENT.md` | Tool versions, device, USB recovery, scan commands. |
| `work/` | Scratch, git-ignored: decoded trees, intermediate APKs, legacy scripts. |
| `work/build/module.keystore` | Signing key (alias `pk`, pass `premiumkill`). Generated on first `build.sh` run if absent — **back it up**. |

## Build

```bash
./scripts/build.sh release.apk out/patched.apk
```

`apksigner`/`zipalign` are not on `PATH`; the script uses
`~/Library/Android/sdk/build-tools/35.0.0` and honours `BUILD_TOOLS=`.

There is no test suite. The equivalent of a test is: build, then assert the anchor counts
(0 old bytes / 1 new byte per patch) and reinstall on the device to confirm behaviour
visually.

## Hard rules

1. **Never rebuild the dex from smali.** `apktool b` on this tree produced
   `IncompatibleClassChangeError` at runtime. Patch bytes in place, equal length only.
2. **Never recompress untouched entries.** Keep original `compress_type`, or the APK grows
   by ~25 MB. `rawcopy.py` already does this.
3. **Never modify `release.apk` in place.** Copy first.
4. **Verify on device.** A patch that looks right in the file is not evidence. Dismiss the
   app's own onboarding popups before judging, or you measure the wrong window.
5. **Clean up after device work.** Delete `/data/local/tmp` scripts/dumps, remove MITM
   modules, reboot to drop the Magisk overlay, `settings put global http_proxy :0`.

## Do not retry

LSPosed, Zygisk, Frida, TLS interception, and client-side VIP 1080P bypasses are all
refuted with hardware evidence. See [docs/DEAD-ENDS.md](docs/DEAD-ENDS.md) before
attempting anything in those areas — it will save hours.

## Current state (2026-12-04)

Keygate and startup toast removal are done and device-verified. The app's own VIP 1080P
paywall is closed as not patchable client-side; the user accepted that. Do not reopen it
unless the user brings a new observation themselves.

A gap was found and is already fixed in the scripts: the historical build patched
`makeText` only in the arm64 `libprotect.so`, leaving 32-bit installs with the toast.
`apply_patches.py` now patches both ABIs. Details in [docs/STATUS.md](docs/STATUS.md).

There is a standing **hold** on the accessibility-service auto-tapper: the user said do not
build it yet. Do not start it without an explicit go.

## Longer history

`~/.zcode/cli/memories/projects/myapk-eae7b386b97d3d7f/memory/myapk-pentest-environment.md`
holds the full investigation log. It predates this repo and has two offset errors that are
corrected here: the `libprotect.so` v7a offset and the `resources.arsc` VIP string offsets.
Trust `patches/README.md` and `docs/FINDINGS.md` over it for numbers.
