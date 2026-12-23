# ENVIRONMENT

Tool and device facts needed to reproduce results. The baseline was recorded 2026-12-04 on
macOS (arm64); a current-host re-assessment was added 2026-12-22.

## Current host snapshot (2026-12-22, VERIFIED)

| Item | Current value | Status vs 2026-12-04 notes |
|---|---|---|
| Host | macOS 27.3 (26C62), arm64 (T8132) | same platform |
| Python | `/usr/bin/python3` 3.9.6 (stdlib only) | version differs; scripts work |
| Java on `PATH` | none (`java` stub reports no runtime) | **OUTDATED/DIFFERS** |
| Working JDK | Android Studio JBR **OpenJDK 25.0.4.1** at `/Applications/Android Studio.app/Contents/jbr/Contents/Home` | use this for `keytool`/`apksigner` |
| Android SDK build-tools | newest installed auto-detected by `build.sh` (currently `36.0.0` under `~/Library/Android/sdk/build-tools/`) | auto-detected; no hardcoded version |
| `adb` | `~/Library/Android/sdk/platform-tools/adb` 1.0.41 / 37.0.3 (not on `PATH`) | present |
| `apktool`, `jadx` | not installed / not on `PATH` | missing (decode-only tools, not needed for build) |
| `brew` | `/opt/homebrew/bin/brew` present | available, but nothing installed this session |
| Physical device | **connected via Wireless ADB**: Xiaomi Redmi Note 5 Pro (`whyred`), LineageOS Android 15 / API 35, arm64-v8a, page size 4096; serial/IP diredaksi | runtime testing default & eksklusif |
| Android emulator | AVD `Pixel_10_Pro` (historical evidence only; **DILARANG dijalankan**) | do not launch emulator/AVD/BlueStacks |
| Permanent keystore | `~/Library/Application Support/LoklokMod/signing/module.keystore` (outside repo; PKCS12, alias `pk`, cert SHA-256 `67:23:52:F1:…:CA:AC`) | active new signing identity 2026-12-22 |
| Keystore password | macOS Keychain generic password: service `loklok-mod-signing`, account `module.keystore` | stored outside repo; never in files/logs/docs |
| Historical keystore `work/build/module.keystore` | absent; original key permanently unavailable (user confirmed) | do not search further; do not auto-regenerate |
| Historical temporary keystore | `work/verify/test.keystore` (cert SHA-256 `ea0e88bf…`) | preserved; not the default |
| `~/.zcode/.../myapk-pentest-environment.md` | **absent** | historical memory file missing |
| `release.apk` | restored at repo root; SHA-256 `bd1af7f0…` verified | git-ignored |

Verified build command for this host (2026-12-22, no env vars needed):

```bash
./scripts/build.sh release.apk work/verify/patched.apk
```

`build.sh` auto-detects the Android Studio JBR (`JAVA_HOME`) and the newest installed
build-tools (`36.0.0`); `JAVA_HOME`, `ANDROID_HOME`/`ANDROID_SDK_ROOT`, and `BUILD_TOOLS`
can override detection. The default signing key is the permanent keystore outside the repo
(`~/Library/Application Support/LoklokMod/signing/module.keystore`, alias `pk`), and its
password comes from the macOS Keychain item `loklok-mod-signing` / `module.keystore`.
For an explicit throwaway keystore only, pass `KEYSTORE=/path/file.keystore` and
`KEYSTORE_PASS=...` via environment (never inline in scripts/docs). A missing keystore is a
hard error — the script never silently generates a replacement. The historical throwaway
`work/verify/test.keystore` (cert SHA-256 `ea0e88bf…`) is preserved untouched and is not
used by default.

## User-confirmed external environments (Phase 3, 2026-12-22; not the local host)

| Environment | Spec | Result |
|---|---|---|
| A — macOS | MacBook Pro Apple Silicon **M4**, host ARM64; Android Studio Emulator, AVD historis `Pixel_10_Pro`, Android 17/API 37, ARM64 image, page size **16 KB** | Instalasi/splash/startup **SUCCESS**, aplikasi berfungsi; warning 16 KB **PRESENT** (BUG-002); force close **NO** |
| B — Windows | Prosesor **AMD**, host **x86_64**; Android Studio Emulator, **BlueStacks**, emulator lain | Instalasi **SUCCESS**, splash **DISPLAYED**, startup **FAILED** — langsung force close saat splash (BUG-001); guest ABI/API/page size **UNKNOWN**; belum ada logcat |
| C — physical | Xiaomi Redmi Note 5 Pro, LineageOS Android 15/API 35, ARM64, page size 4096 | **VERIFIED SUCCESS** (baseline 3396 ms, stabil 76 s; lihat bagian Device) |
| D — LambdaTest (Phase 4) | Cloud Android virtual device (TestMu AI); host/runtime ABI `x86_64`, guest `arm64`, Android 17/API 37, image `sdk_gphone16k_x86_64`, page size 16384, native bridge `libndk_translation.so` Berberis | **VERIFIED native crash** 3 proses (PID 4342/4437/4519): SIGILL SI_QUEUE; `berberis::UndefinedInsnThunk` → `liblog __android_log_print` ← `libmmkv JNI_OnLoad`; detail `docs/NATIVE_CRASH_ANALYSIS.md` |

User mengonfirmasi **APK yang sama** diuji di Environment A dan B (USER_CONFIRMED); jangan
bertanya ulang soal perbedaan APK. SHA-256 kedua instalasi belum diverifikasi independen.
Host x86_64 AMD tidak otomatis berarti guest ABI x86_64. Checklist bukti Windows:
`docs/WINDOWS_DIAGNOSTICS.md` (dijalankan user di Windows; emulator tetap dilarang di host
Mac ini).

## Historical host toolchain (2026-12-04, DOCUMENTED)

| Tool | Version | Notes |
|---|---|---|
| `apktool` | 3.0.3 | `/opt/homebrew/bin/apktool` — decode only; do not `b` this tree |
| `jadx` | 1.5.6 | `/opt/homebrew/bin/jadx` — yields only the `s.h.e.l.l.S` loader stub |
| Python | 3.13.9 | stdlib only (`struct`, `zlib`, `hashlib`, `json`) — no pip deps |
| Java | OpenJDK 21.0.11 | needed by `apksigner` |
| `adb` | 1.0.41 | `~/Library/Android/sdk/platform-tools/adb` |

`apksigner` and `zipalign` are **not on `PATH`**. They live under
`~/Library/Android/sdk/build-tools/<ver>/` (historically 30.0.3, 35.0.0, 36.0.0, 36.1.0
were present; current host auto-detects the newest, `36.0.0`). `scripts/build.sh` now
auto-detects the newest installed version and accepts `BUILD_TOOLS=...` to override.
`aapt2` also is not on `PATH`; add build-tools if you need it.

## Signing key

### Current permanent identity (2026-12-22, VERIFIED)

```
keystore   ~/Library/Application Support/LoklokMod/signing/module.keystore  (mode 600, outside repo)
public cert ~/Library/Application Support/LoklokMod/signing/module.cert.pem
type       PKCS12
alias      pk
key        RSA 4096, self-signed SHA384withRSA
subject    CN=Loklok Mod Signing, O=Loklok Mod Local Dev, C=ID
valid      2026-12-22 18:56:38 WIB -> 2054-05-09 18:56:38 WIB (10000 days)
SHA-256    67:23:52:F1:6D:4A:45:F1:9B:4F:EB:A9:2C:B6:DF:C4:A2:3A:FC:37:51:9B:5C:F5:D6:4E:42:E5:F5:08:CA:AC
SHA-1      2F:74:E0:5B:8A:2C:CF:0C:40:CC:F9:00:57:F1:54:6E:4A:47:C7:67
password   strong random; stored only in macOS Keychain (service `loklok-mod-signing`, account `module.keystore`)
```

The password is not stored in the repo, scripts, logs, or documentation. `build.sh` reads
it from Keychain and passes it to `apksigner` via `env:LOKLOK_KS_PASS` (not on the command
line). `.gitignore` excludes `*.keystore`, `*.jks`, `*.p12`, `*.pfx`, `*.pem`, `*.key`,
`credentials*`, `secrets/`, and `.env*` in addition to `work/`.

Backup requirements: copy the keystore file and the password (export from Keychain Access /
`security find-generic-password -s loklok-mod-signing -a module.keystore -w` into a password
manager) to two secure offline locations. Keep the private password out of logs, shell
history, and the repo. Restore by placing the file back at the same path with mode `600`
and adding the Keychain item (`security add-generic-password -s loklok-mod-signing -a
module.keystore -w`), then verify with `keytool -list -v` and a test build. Never regenerate
a key silently. Losing this key means future builds cannot update existing new-key installs
in place.

**Installation compatibility limitation:** the original published signing key
(`AB:28:68:EE:…`) is permanently unavailable (user confirmed; do not search). The new
permanent key is a different identity, so Android rejects in-place updates over the
published `87100e…` APK (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`). Installing a new-key build
over an existing published install requires uninstall + reinstall (app data loss), which
was not performed. `apksigner verify` on the new-key build reports v1/v2/v3 true, v4 false,
single signer — expected.

### Historical key (superseded, unavailable)

`work/build/module.keystore` — PKCS12, alias `pk`, certificate
`CN=PremiumKill, O=Pentest, C=ID`, RSA 2048. It signed the published `87100e…` asset. The
file is absent on this machine and the key is permanently unavailable; do not search or
auto-regenerate. Historical throwaway `work/verify/test.keystore` remains preserved for
reference only.

## Device

### Physical device policy (2026-12-22, WAJIB)

Runtime testing hanya lewat perangkat fisik rooted via **Wireless ADB**. Jangan jalankan
Android Studio Emulator, AVD, `Pixel_10_Pro`, BlueStacks, atau membuat emulator baru; jangan
fallback otomatis. Pilih target eksplisit (`adb -s <serial>`), verifikasi identitas (bukan
emulator), jangan ubah security setting/system partition, dan jangan uninstall aplikasi atau
clear data. Jika tidak ada perangkat fisik, lanjutkan analisis offline dan laporkan kebutuhan
koneksi. Serial/IP/identifier sensitif diredaksi dari laporan.

### Perangkat fisik terhubung (2026-12-22, read-only assessment)

| Item | Nilai |
|---|---|
| Manufacturer / model | Xiaomi Redmi Note 5 Pro (`whyred`, board `sdm660`) |
| Android / API | LineageOS 15 / API 35, build `lineage_whyred-userdebug 15 BP1A.250305.020.T2 eng.arijit release-keys` |
| Security patch | 2025-03-05 |
| ABI | primary `arm64-v8a`; supported `arm64-v8a, armeabi-v7a, armeabi` |
| Kernel | 4.19.325 aarch64 |
| Memory page size | **4096 byte** |
| Wireless ADB | terhubung lewat mDNS `_adb-tls-connect._tcp` + `adb connect`; serial & IP diredaksi |
| Storage `/data` | 19G bebas |
| App terpasang | `com.woden.celestis` 3.27.1 (3230); `base.apk` 142 912 332 byte = asset publish `87100e…` |
| Installed signer | digest prefix `49f756b4…` → tidak cocok dengan keystore permanen baru `672352f1…caac`; update in-place butuh uninstall/reinstall (tidak dilakukan) |

Prosedur koneksi: `adb mdns services` → resolve `_adb-tls-connect._tcp` (atau `dns-sd -B`) →
`adb connect <ip>:<port>` → `adb -s <serial> shell getprop ...` untuk verifikasi target.
Percobaan pertama dapat timeout jika perangkat sleep/tidak merespons ARP; ulangi discovery
sebelum menyimpulkan tidak ada perangkat. Jangan memilih transport emulator.

### Historical physical device notes (2026-10-07/2026-10-23, DOCUMENTED)

Redmi Note 5 Pro (`whyred`), Magisk root, "Project Sakura 9.5" / Android 14. Serial is
recorded in the project memory file; it changes with the USB port, and `adb devices` is the
source of truth. Expect arm64, so the arm64-only build path is the relevant one on this
hardware.

Historical emulator note (2026-12-22, DO NOT REPEAT locally): AVD `Pixel_10_Pro` (arm64-v8a,
Android 17 / API 37, 16KB page size) showed the 16KB `Android App Compatibility` dialog for
both pristine and patched APKs. Emulator flow is now prohibited locally; use the physical
device or offline analysis. Phase 3 USER_CONFIRMED: on the user's macOS M4 Android Studio
Emulator with the same 16 KB setup/APK, the app starts and remains functional despite the
warning (BUG-002); Windows AMD x86_64 emulators force close during splash (BUG-001).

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
Never uninstall the app or clear its data on the physical device without explicit user
permission; compatibility diagnostics are read-only.

## Phase 6 tool availability and compatibility tooling (2026-12-23)

- `Frida` / `frida-tools`: tidak terpasang (`frida`/`frida-ps` tidak ditemukan; Python
  module frida false). Tidak dipakai.
- `JADX`, `Apktool`, `Ghidra`, `apkanalyzer`: tidak tersedia di PATH/host ini; tidak
  dipakai; tidak ada MCP server lokal terpasang (hosted connector Sentry aktif tetapi
  tidak relevan dan tidak digunakan).
- Tools yang digunakan Phase 6: `adb` (SDK platform-tools), `aapt2`, `apksigner`,
  `zipalign` (build-tools 36.0.0), `llvm-readelf`/`llvm-nm` (NDK 28.2.13676358), Python
  3.9.6, `rg`, Android Studio JBR 25.0.4.1, Gradle 9.6.0/AGP 9.5.3 (build tooling test),
  `shasum`/`security` (Keychain dev compatibility-test; password tidak pernah dicetak).
- Tool baru: `scripts/compat_preflight.py` (audit read-only APK+device; unit test
  `scripts/test_compat_preflight.py` 12/12), `scripts/build.sh` pakai `zipalign -P 16` +
  preflight, `compatibility-test/scripts/run-physical-tests.py` (harness perangkat).
- Laporan Phase 6: `compatibility-test/reports/phase6-preflight.{json,md,log}`,
  `phase6-device-check.txt`, `phase6-build-tooling-test.log`; preflight 9 APK sukses,
  original 17 library arm64 noncompliant 16 KB; device `whyred` sempat terhubung lalu
  terputus sebelum instalasi (tidak ada APK uji terinstal).

## Compatibility-test project toolchain (Phase 5, 2026-12-23)

| Item | Nilai |
|---|---|
| Project | `compatibility-test/` (terisolasi, Gradle Kotlin DSL) |
| Android SDK platform | `android-36` (compileSdk 36), targetSdk 35, minSdk 23 |
| Build-tools | `36.0.0` (`aapt2`, `apksigner`) |
| NDK | `28.2.13676358` (dipin di `nativelogging`; NDK 30 juga terpasang) |
| CMake | `3.22.1` |
| JDK | Android Studio JBR `OpenJDK 25.0.4.1` (`/Applications/Android Studio.app/Contents/jbr/Contents/Home`) |
| Gradle / AGP | wrapper `9.6.0` / AGP `9.5.3` built-in Kotlin (plugin Kotlin eksternal tidak dipakai) |
| Test dependency | JUnit `4.13.2` |
| Signing development | `compatibility-test/signing/compat-test-dev.keystore` (PKCS12, alias `compatdev`, RSA 2048, cert SHA-256 `e57c81d0a7aab08161016cd7435e37f6f911b7d941ade24a7751abd49069bed2`), password hanya di macOS Keychain `loklok-compat-test-signing` / `compat-test-dev.keystore`; **bukan** keystore Loklok |
| Build command | `cd compatibility-test && ./scripts/build-all.sh` |
| Artifacts | `compatibility-test/artifacts/` (7 APK + manifest + SHA256SUMS) + `compatibility-test/compatibility-test-phase5-artifacts.zip` |
| Runtime status | Belum dijalankan: `adb devices -l` kosong, mDNS kosong; emulator/cloud/upload dilarang |
| MMKV dependency | 1.2.5 dari mirror JCenter Aliyun (`com.tencent:mmkv-static:1.2.5`, AAR SHA-256 `0dd5f429…`); 2.5.0 dari Maven Central (`com.tencent:mmkv:2.5.0`, AAR SHA-256 `75665155…`) |

## Android compatibility reference

See [ANDROID_COMPATIBILITY.md](ANDROID_COMPATIBILITY.md) for the 16 KB assessment, full
library table, APK comparison, and startup crash analysis (2026-12-22 Phase 3 corrections:
BUG-001 Windows emulator startup FC vs BUG-002 16 KB warning; Windows evidence checklist in
[WINDOWS_DIAGNOSTICS.md](WINDOWS_DIAGNOSTICS.md)).
