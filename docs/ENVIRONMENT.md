# ENVIRONMENT

Tool and device facts needed to reproduce results. Recorded 2026-12-04 on macOS (arm64).

## Host toolchain

| Tool | Version | Notes |
|---|---|---|
| `apktool` | 3.0.3 | `/opt/homebrew/bin/apktool` — decode only; do not `b` this tree |
| `jadx` | 1.5.6 | `/opt/homebrew/bin/jadx` — yields only the `s.h.e.l.l.S` loader stub |
| Python | 3.13.9 | stdlib only (`struct`, `zlib`, `hashlib`, `json`) — no pip deps |
| Java | OpenJDK 21.0.11 | needed by `apksigner` |
| `adb` | 1.0.41 | `~/Library/Android/sdk/platform-tools/adb` |

`apksigner` and `zipalign` are **not on `PATH`**. They live under
`~/Library/Android/sdk/build-tools/<ver>/` (30.0.3, 35.0.0, 36.0.0, 36.1.0 present).
`scripts/build.sh` defaults to `35.0.0` and accepts `BUILD_TOOLS=...` to override.
`aapt2` also is not on `PATH`; add build-tools if you need it.

## Signing key

`work/build/module.keystore` — PKCS12, alias `pk`, store and key password `premiumkill`,
certificate `CN=PremiumKill, O=Pentest, C=ID`, RSA 2048. Git-ignored: `scripts/build.sh`
generates it on first run if absent, and reuses it thereafter.

Back it up. Android refuses in-place updates from a differently-signed APK, so a lost key
forces an uninstall/reinstall on every test device.

This is a throwaway pentest key, not a real identity. `apksigner verify` on the deliverable
reports v1/v2/v3 true, v4 false, single signer — that is expected.

## Device

Redmi Note 5 Pro (`whyred`), Magisk root, "Project Sakura 9.5" / Android 14. Serial is
recorded in the project memory file; it changes with the USB port, and `adb devices` is the
source of truth. Expect arm64, so the arm64-only build path is the relevant one on this
hardware.

Magisk notes:
- Keep **Zygisk disabled** — enabling it kills iJiami processes at init.
- Root for the `shell` uid (2000) can get policy-denied. If `su` says "Permission denied",
  the fix is granting "[SharedUID] Shell" in Magisk → Superuser. Ask the user; it cannot be
  granted from the shell.

## USB flakiness

The link drops randomly mid-command and returns after a few seconds. `adb devices` printing
the serial while `shell` fails is a normal transient state — retry before concluding
anything.

Recovery, in order of usefulness:

1. `adb reconnect` (often restores in ~3 s)
2. `adb kill-server && adb start-server`
3. `adb usb`
4. ask the user to reseat the cable or try another port

If the device vanishes from both `adb devices` **and** `system_profiler SPUSBDataType`, it
is a cable/port problem, not an adb problem.

Because of the flakiness, prefer pushing an on-device script once and letting it write to
`/data/local/tmp/`, then polling for a status file. Long `adb shell` streams break.

## On-device memory scanning

Requires root. Scripts in `scripts/ondevice/` are `sh` (toybox), pushed and run on device.

The only reliable read pattern on this ROM:

```sh
dd if=/proc/$PID/mem ibs=4096 skip=$(( off / 4096 )) count=2048 of=$OUT/chunk.bin
grep -a -q "needle" $OUT/chunk.bin                          # UTF-8
tr -d '\000' < $OUT/chunk.bin > $OUT/chunk16.bin
grep -a -q "needle" $OUT/chunk16.bin                        # UTF-16
```

sweeping the hardcoded Dalvik main space `0x02000000`–`0x42000000` in 8 MB chunks.
`maps`-driven region iteration produced 0-byte dumps here — see
[DEAD-ENDS.md](DEAD-ENDS.md#memory-scan-pitfalls).

`membig*.sh` are earlier variants that stream-search per-region; `vipscan*.sh` are the
hardcoded-range version. Prefer the latter.

## Cleanup discipline

Any device-side investigation must clean up after itself: delete scan scripts and dumps
under `/data/local/tmp/`, remove any MITM Magisk module, **reboot** to drop the overlay,
reset `settings put global http_proxy :0`, and relaunch the app to confirm it is normal.
