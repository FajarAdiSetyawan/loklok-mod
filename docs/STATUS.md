# STATUS

Last verified: 2026-12-22 (takeover verification: assets, tooling, emulator run; signing
identity renewal; Phase 3: BUG-001 Windows emulator startup FC vs BUG-002 16 KB warning;
Phase 4: native crash LambdaTest/MMKV/Berberis evidence; Phase 5: compatibility-test project
built/verified, runtime pending; Phase 6: preflight/build tooling + physical harness, device
disconnected before install). Historical device-verification dates are kept — a build that was
verified on hardware is marked as such; anything else is static-only or emulator-only.

`docs/STATUS.md` is the canonical `PROJECT_STATUS.md` equivalent for this repository. See
[SESSION_HANDOFF.md](SESSION_HANDOFF.md) for the latest session handoff.

## TL;DR

The two goals that matter are **done and verified on hardware**: the dpmods secret-key gate
and the "Modded by …" startup toast no longer appear. Everything that remains is either
(a) cosmetic clean-up of the tooling, or (b) closed as not achievable client-side.

As of 2026-12-22 the take-over also verified the release assets, the build pipeline, and the
emulator bug screenshot. Two documentation errors were found and corrected: the published
asset is **not** all-ABI toast-patched (v7a is still original), and the current
`apply_patches.py` had dropped the dex header refresh (fixed in code this session).

## Verified on device

| Item | Device-verified | Date |
|---|---|---|
| Keygate overlay gone | yes | 2026-10-07 |
| Startup toast gone (arm64) | yes, two cold starts | 2026-10-23 |
| App launches, Home renders, playback works | yes | 2026-10-23 |
| VIP 1080P dialog still appears | yes (expected — untouched) | 2026-10-25 |

## Physical device & compatibility assessment (2026-12-22, read-only; Phase 3 corrected)

Kebijakan runtime terbaru: **physical-device-only via Wireless ADB**; emulator/AVD/BlueStacks
dilarang. Detail lengkap ada di [docs/ANDROID_COMPATIBILITY.md](ANDROID_COMPATIBILITY.md) dan
[STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md).

- Perangkat fisik terhubung via Wireless ADB: Xiaomi Redmi Note 5 Pro (`whyred`),
  LineageOS Android 15 / API 35, primary ABI `arm64-v8a`, kernel 4.19.325, **page size
  4096 byte**. Serial/IP diredaksi.
- Aplikasi sudah terpasang: `com.woden.celestis` 3.27.1 (versionCode 3230), `base.apk`
  142 912 332 byte, SHA-256 **`87100e…`** (streaming hash verified = asset publish); signer
  digest prefix `49f756b4…`. Signer berbeda dari keystore permanen baru (`672352f1…caac`),
  jadi build baru tidak bisa di-install in-place; tidak ada uninstall/install yang dilakukan.
- **Baseline startup fisik (VERIFIED):** COLD `Status ok`, `TotalTime 3396 ms`,
  `HomeActivityNew`, PID 11202 stabil >76 detik; logcat pid aplikasi tanpa
  FATAL/AndroidRuntime/SIGSEGV/UnsatisfiedLinkError; screenshot t0/t60 menunjukkan Home +
  dialog sesi "Your login status is invalid"; SIGSEGV di logcat hanya `gle.android.gms`
  (proses lain). Lihat `STARTUP_CRASH_ANALYSIS.md` bagian 4.
- **BUG-001 — Windows Emulator Startup Force Close (HIGH, OPEN, root cause UNCONFIRMED,
  USER_CONFIRMED):** Windows AMD x86_64 dengan Android Studio Emulator, BlueStacks, dan
  emulator lain: instalasi **berhasil**, splash tampil, lalu **langsung force close saat
  startup**. **APK yang sama** dipakai di macOS M4 dan Windows AMD (jangan tanya ulang soal
  APK berbeda). Tidak ada logcat/tombstone/exit-info Windows; guest ABI/API/page size Windows
  **UNKNOWN**; host x86_64 tidak sama dengan guest ABI. Bukti dikumpulkan via
  `docs/WINDOWS_DIAGNOSTICS.md`.
- **Phase 4 — LambdaTest (Environment D, VERIFIED runtime):** `bug/lambdatest-crash.txt`
  membuktikan host x86_64, guest arm64, Android 17/API 37, image `sdk_gphone16k_x86_64`,
  page 16 KB, native bridge `libndk_translation.so` Berberis. Tiga proses independen
  (PID 4342/4437/4519) crash dengan pola sama: `Fatal signal 4 (SIGILL), code -1
  (SI_QUEUE)` thread `DefaultDispatch`; host backtrace `libc raise` →
  `berberis::UndefinedInsnThunk+13` → `/memfd:exec`; guest backtrace `liblog.so
  __android_log_print+0/+4` → `libmmkv.so 0x22b90` → `libmmkv.so JNI_OnLoad+948` →
  `libnative_bridge_vdso.so`. Mekanisme langsung **VERIFIED**: translator gagal pada
  instruksi guest di entry `liblog` saat dipanggil logging `MMKVInfo` JNI_OnLoad (MMKV
  v1.2.5, API 37); opcode persis **INCONCLUSIVE**. MMKV bukan defect terbukti; `libmmkv.so`
  arm64 Build ID `1d4d…` cocok dengan `release.apk`; 16 KB RELRO bukan mekanisme crash.
  Detail: [docs/NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md).
- **Phase 5 — compatibility-test project (2026-12-23, BUILD/STATIC VERIFIED; runtime
  pending):** `compatibility-test/` dibuat sebagai proyek Android terisolasi (Kotlin, C++,
  JNI, NDK 28.2.13676358, CMake 3.22.1, AGP 9.5.3, Gradle 9.6.0, JBR 25.0.4.1). **7 APK**
  dibangun dan diverifikasi (`artifacts/`): baseline ABI-independent; MMKV 1.2.5 official
  arm64/x86_64; MMKV 2.5.0 official arm64/x86_64; native logging JNI original arm64/x86_64.
  Semua `apksigner` v1/v2/v3 true; unit test 3/3 lulus; lint 0 error/47 warning; ABI/native
  inventory dan byte-equality dengan AAR official lolos. MMKV 1.2.5 (`com.tencent:mmkv-static:1.2.5`)
  tidak tersedia di Maven Central/JCenter langsung; mirror JCenter Aliyun dipakai dengan
  AAR SHA-256 `0dd5f429…` dan `libmmkv.so` arm64 byte-identical dengan `release.apk` (Build
  ID `1d4d…`). Latest official `com.tencent:mmkv:2.5.0` (64-bit only). Signing memakai
  identitas development khusus `compatibility-test/signing/compat-test-dev.keystore`
  (Keychain `loklok-compat-test-signing`), bukan keystore Loklok. ZIP:
  `compatibility-test/compatibility-test-phase5-artifacts.zip` (5 866 454 byte, SHA-256
  `c8e9134d…`). **Pengujian runtime belum dijalankan** (perangkat fisik tidak terhubung;
  emulator/cloud/upload dilarang). Detail: `docs/PHASE5_COMPATIBILITY_TEST.md`.
- **Phase 6 — emulator compatibility remediation/tooling (2026-12-23, tooling
  FIXED_AND_VERIFIED; app remediation blocked):** `scripts/compat_preflight.py` (audit
  read-only APK+device; 12/12 unit test; laporan `compatibility-test/reports/phase6-preflight.*`),
  `compatibility-test/scripts/run-physical-tests.py` (harness 4 APK arm64; belum selesai
  dijalankan), `scripts/build.sh` kini `zipalign -P 16` + preflight read-only (diuji ke
  output sementara dengan keystore development, artefak asli utuh). Bukti user (USER_CONFIRMED,
  log tidak di repo): MMKV 1.2.5 x86_64 PASS di LambdaTest; ARM64 translated tetap UNVERIFIED.
  Perangkat fisik `whyred` terverifikasi via Wireless ADB (Android 15/API 35, aarch64, page
  4096, non-emulator, com.woden.celestis terpasang, package uji belum ada), lalu terputus
  sebelum instalasi; tidak ada APK uji terinstal. **App remediation `BLOCKED_BY_MISSING_SOURCE`**
  (source app/17 library vendor/packer tidak ada; modifikasi binary proprietary dilarang);
  **Windows/x86_64 translation `BLOCKED_BY_EXTERNAL_RUNTIME`**; BUG-001 tetap OPEN/HIGH root
  cause Windows UNCONFIRMED; BUG-002 OPEN/MEDIUM; tidak ada perubahan APK/`release.apk`/keystore.
  Detail: `docs/NATIVE_CRASH_ANALYSIS.md` bagian 10B; laporan
  `compatibility-test/reports/phase6-device-check.txt`.
- **Environment A macOS M4 (USER_CONFIRMED):** Android Studio Emulator `Pixel_10_Pro`,
  ARM64, Android 17/API 37, 16 KB → aplikasi berjalan normal (instalasi/splash/startup
  SUCCESS), warning 16 KB PRESENT. **BUG-002 — Android 16 KB Native Library Compatibility
  Warning** (MEDIUM, OPEN) dipisah permanen dari BUG-001 dan tidak diasumsikan menyebabkan
  BUG-001.
- **16 KB resmi (koreksi Phase 2, tetap berlaku):** `arm64-v8a` **7 COMPATIBLE / 17
  INCOMPATIBLE** (2 LOAD `<16 KB`: `libC++_Shared.so`, `libfine.so`; 16 RELRO non-compliant
  termasuk `libC++_Shared.so`; union 17); `armeabi-v7a` **4/20**; `assets/ijm_lib` 8/8
  compliant. `PT_GNU_RELRO.p_align=1` **bukan** kriteria gagal. Dialog 16 KB bukan semata
  kosmetik, tetapi bukan penjelasan umum BUG-001; jangan prioritaskan remediasi BUG-002
  sampai ada kaitan bukti.
- Packaging: `extractNativeLibs=true`, semua 48 `.so` deflated, `zipalign -c -P 16 -v 4`
  **lolos** untuk `release.apk` dan `work/verify/patched-permanent.apk` — ZIP alignment
  COMPATIBLE; masalah 16 KB ada di ELF LOAD/RELRO.
- `release.apk` malformed untuk `apksigner` (`Malformed ZIP entry: res/anim/a0.xml`);
  `patched-permanent.apk` bersih dan v1/v2/v3 true. Perbandingan isi: hanya `classes.dex`,
  kedua `libprotect.so`, `META-INF/MANIFEST.MF`, dan file signature yang berbeda.
- Tidak ada `lib/x86` atau `lib/x86_64` di `lib/` (hanya `arm64-v8a` + `armeabi-v7a`);
  `assets/ijm_lib` punya 8 payload packer di `arm64-v8a`, `armeabi`, `x86`, `x86_64`
  (`libexec.so`/`libexecmain.so`) — bukan library JNI `lib/`. Total 56 `.so` dalam APK.

## Verified on emulator (2026-12-22, historical — emulator sekarang DILARANG)

AVD `Pixel_10_Pro`: arm64-v8a, Android 17 / API 37, 16KB page size
(`google_apis_playstore_ps16k`). Full boot ~11 s; `adb` serial `emulator-5554`.

| Item | Result |
|---|---|
| Fresh repo build installs and launches to Home | yes (`work/verify/patched.apk`) |
| Startup toast window on fresh build | **absent** — 0 Toast windows in 12 s poll |
| Pristine `release.apk` same harness | Toast window present for ~2.7 s — harness validated |
| 16KB page-size compatibility dialog | still shown on both builds (expected — libs untouched) |
| Emulator left in original state | pristine `release.apk` reinstalled, emulator shut down |

The 16KB dialog is a system warning; the app runs in "page size compatible mode". It is
present on the pristine release too and is unrelated to the mod patches. It lists 24
`lib/arm64-v8a/*.so` entries (including 7 libraries that pass the official Android
criteria — see the Phase 2 correction in `STARTUP_CRASH_ANALYSIS.md`). Historical note:
this emulator run was brief and did not record a crash; current policy prohibits emulators.
Phase 3 (USER_CONFIRMED): on macOS M4 ARM64 Android Studio Emulator (`Pixel_10_Pro`,
Android 17/API 37, 16 KB), the **same APK** installs, shows splash, starts successfully, and
remains functional with the 16 KB warning present (BUG-002). Windows AMD x86_64 emulators
crash during splash (BUG-001); the two issues are separate.

## `bug/bug-emulator.png` (classified 2026-12-22)

The screenshot (taken 2026-12-22 18:27 on the `Pixel_10_Pro` AVD) shows the **pristine
`release.apk`**, not a patched build: the installed `base.apk` pulled from the emulator at
That time was 82 002 850 bytes with SHA-256 `bd1af7f0…` (identical to `release.apk`). So it
shows the "Modded by Kimochimod" toast and the 16KB compatibility dialog, which is the
expected baseline behaviour of the original APK — not a regression of the patched build.
A fresh patched build was subsequently installed on the same AVD and showed no toast.

## Published accepted build (`v3.27.1-patched` release asset)

```
com.woden.celestis-3.27.1-patchlab-notoast.apk
size    142 912 332
sha256  87100e6481a3c2eed07c94807a823e5dae9a8ee0bf7f7aa546947b8f9e5e9298
signed  original published key (AB:28:68:EE:…; permanently unavailable — do not search)
```

Re-downloaded and hash-verified 2026-12-22. Content was inspected against `release.apk`
(5 030 entries in both):

| Entry | Published asset | Fresh repo build (with fixed script) |
|---|---|---|
| `classes.dex` | patched, header refreshed | **byte-identical to published** (`sha256 ba9890e5…`) |
| `lib/arm64-v8a/libprotect.so` | patched (`makeText`→`makeTexT`) | **byte-identical to published** |
| `lib/armeabi-v7a/libprotect.so` | **NOT patched** (`makeText` still 1) | patched (`makeText` 0, `makeTexT` 1) |
| `META-INF/services/…` non-ASCII name | mojibake, length 61, flag `0x800` | original raw name preserved (length 37, flag 0) |

So the earlier "all-ABI build containing both patches" wording was wrong for the v7a toast
patch: the published deliverable removes keygate + **arm64** toast. The arm64 toast path is
the one verified on hardware; on arm64-only hardware that is functionally complete.

`scripts/rawcopy.py` currently preserves the original malformed service entry name byte for
byte; the published asset was produced by an older copy that normalised it. That, plus the
v7a patch, explains the fresh build being 4 120 bytes smaller.

Original reference build:

```
release.apk  sha256 bd1af7f0b9731369cf9256918ee90b0acb3c0a31fa5969f75a77e89801f6547f
size 82 002 850
com.woden.celestis 3.27.1, versionCode 3230, minSdk 23, targetSdk 35
ABIs present: arm64-v8a, armeabi-v7a (no x86/x86_64)
```

Local copy restored at `./release.apk` (git-ignored); hash verified 2026-12-22.

## Current repo build (verified 2026-12-22)

Built from `./release.apk` using the current scripts, `BUILD_TOOLS` 36.0.0 and the Android
Studio JBR (OpenJDK 25) with a throwaway keystore (`work/verify/test.keystore`, cert SHA-256
`ea0e88bf…` — **not** the published key):

```
work/verify/patched.apk
size    142 908 212
sha256  7b75542cac1ccb3defb94979c207844a1787961ed661c4cbcf25a2aa487dd64d
verify  v1 true, v2 true, v3 true
rebuild twice with same keystore -> identical sha256 (deterministic)
entries 5030; content differs from release.apk only in:
  classes.dex, lib/arm64-v8a/libprotect.so, lib/armeabi-v7a/libprotect.so,
  META-INF/MANIFEST.MF (re-signed; old ANDROID.* signature replaced by PK.*)
```

This fresh build is **emulator-verified** (above) and **not** installed on physical
hardware. A physical 32-bit device is still unavailable.

## Permanent signing identity (2026-12-22, VERIFIED)

The original signing key is permanently unavailable (user confirmed; do not spend time
searching). A new dedicated permanent keystore was created for authorized local development
and testing:

```
keystore   ~/Library/Application Support/LoklokMod/signing/module.keystore  (outside repo, mode 600)
type       PKCS12
alias      pk
key        RSA 4096, self-signed SHA384withRSA
subject    CN=Loklok Mod Signing, O=Loklok Mod Local Dev, C=ID
valid      2026-12-22 18:56:38 WIB  ->  2054-05-09 18:56:38 WIB  (10000 days)
SHA-256    67:23:52:F1:6D:4A:45:F1:9B:4F:EB:A9:2C:B6:DF:C4:A2:3A:FC:37:51:9B:5C:F5:D6:4E:42:E5:F5:08:CA:AC
SHA-1      2F:74:E0:5B:8A:2C:CF:0C:40:CC:F9:00:57:F1:54:6E:4A:47:C7:67
password   strong random; stored only in macOS Keychain (service loklok-mod-signing, account module.keystore)
```

The public certificate is exported next to the keystore as `module.cert.pem` (not a secret).
The historical temporary `work/verify/test.keystore` is preserved untouched. `scripts/build.sh`
reads the password from Keychain and auto-detects Android Studio JBR + newest build-tools
(36.0.0); it refuses to run if the keystore is missing. Build with the new key:

```
work/verify/patched-permanent.apk
size    142 916 404
sha256  3cbd8370d023e90a8d662924a300de6e6518f3e8b7b6f361597401048487b4e0
verify  v1 true, v2 true, v3 true; signer DN matches above
rebuild twice with same keystore -> identical sha256 (deterministic)
```

**Installation compatibility limitation:** this new key is a different signing identity from
the published `87100e…` APK. Android refuses in-place updates across different signers
(`INSTALL_FAILED_UPDATE_INCOMPATIBLE`); installing a new-key build over an existing published
install requires uninstall + reinstall (app data loss), which must not be done spontaneously
on connected devices. The published asset remains signed by its original (unavailable) key.
The emulator verification above used the throwaway test key; the new-key build is
static/apksigner-verified and was not installed anywhere (no device changes were made).

## Tooling bug found and fixed (2026-12-22)

`scripts/apply_patches.py` renamed the dex string in place but did **not** recompute the dex
header SHA-1 (offset 12) or adler32 (offset 8), even though `docs/FINDINGS.md` said it did.
The published accepted `classes.dex` does have a refreshed header, so a naive rebuild from
the repo produced a stale-header dex that differed from the deliverable.

Fixed by adding `recompute_dex_header()` and calling it after the dex rename. Verified:
patched dex from the fixed script is byte-identical to the published asset's `classes.dex`
(`sha256 ba9890e575079a1301a69ff5a2077bf04706c4ab5c6806416824bed0ee43d04a`).

## Superseded artifacts

| File | sha256 (prefix) | Why superseded |
|---|---|---|
| `*-nosecretkey-allabi.apk` | `51739f79` | keygate gone but toast still shows |
| `*-nosecretkey-arm64.apk` | `11e258ec` | same, and arm64-only (no 32-bit support) |

Both can be deleted on request. Nothing depends on them.

## Known gap: v7a toast patch

The published historical build patches `makeText` **only in
`lib/arm64-v8a/libprotect.so`** (verified again 2026-12-22 by extracting the release asset).
The 32-bit `lib/armeabi-v7a/libprotect.so` still contains the original string at offset
`0x10523`. So on a 32-bit install of the published asset the toast would still fire.

`scripts/apply_patches.py` patches **both** ABIs, so a fresh build from this repo does not
have this gap. Note the two `libprotect.so` files are different builds and share no offsets:

| Entry | size (uncompressed) | `makeText` offset |
|---|---|---|
| `lib/arm64-v8a/libprotect.so` | 615 272 | `0xEE07` (60 935) |
| `lib/armeabi-v7a/libprotect.so` | 487 152 | `0x10523` (66 851) |

A build produced by `scripts/build.sh` was confirmed to contain zero remaining `makeText`
occurrences in either ABI. The arm64 half matches the already-verified published patch byte
for byte. It has **not** been installed and visually re-verified on a 32-bit device (none
was available).

## Open items

1. **Optional**: install the fresh all-ABI build on physical test hardware and confirm both
   the gate and the toast are gone, closing the 32-bit gap above with a device result.
2. **Optional**: a slim arm64-only variant (~134 MB) was requested once but never built
   with the toast patch merged. `scripts/rawcopy.py` supports it via `_drop` in
   `replace.json`.
3. **Pending user decision**: an accessibility-service auto-tapper that skips the 1080P
   rewarded-ad. The user explicitly said *do not build it yet* (2026-10-25); that hold was
   never lifted. Do not start it without an explicit go.
4. **Installation compatibility**: the original published signing key is permanently
   unavailable; the new permanent keystore is a separate identity. A new-key build cannot be
   installed in place over the published `87100e…` APK (requires uninstall/reinstall, which
   loses app data and has not been performed). The new key must be backed up; losing it
   would repeat the same limitation for new-key devices.
5. **BUG-002 — Android 16 KB Native Library Compatibility Warning (MEDIUM, OPEN):** warning
   muncul di macOS M4 16 KB dan aplikasi tetap berfungsi; isu terpisah dari BUG-001.
   Bukti Phase 4: `libmmkv.so` arm64 COMPATIBLE; crash LambdaTest adalah SIGILL translator
   (`UndefinedInsnThunk`), bukan SIGSEGV RELRO. Jangan memprioritaskan remediasi sampai ada
   bukti keterkaitan. Do not suppress the system dialog.
6. **16 KB compatibility (corrected):** `arm64-v8a` 7 COMPATIBLE / 17 INCOMPATIBLE
   (2 LOAD <16 KB + 15 additional RELRO non-compliant); `armeabi-v7a` 4/20; `assets/ijm_lib`
   8/8 compliant; ZIP packaging passes. Fixing requires source rebuild for open-source
   runtime libs (`libC++_Shared.so`) and vendor/packer updates for closed-source SDKs.
   Cannot be fixed by mod byte patches or manual ELF header edits. Full matrix in
   `STARTUP_CRASH_ANALYSIS.md`.
7. **Physical device install/testing blocked by signing**: the connected device has the
   published `87100e…` build installed (SHA-256 verified; signer `49f756b4…`), incompatible
   with the new permanent key (`672352f1…`). Installing the new build on this device would
   require uninstall/reinstall (data loss) — prohibited without explicit user permission.
   Device page size is 4096, so it cannot reproduce the 16 KB warning.
8. **BUG-001 — Windows Emulator Startup Force Close (HIGH, OPEN, root cause Windows
   UNCONFIRMED, USER_CONFIRMED):** Windows AMD x86_64 emulators (Android Studio Emulator,
   BlueStacks, MEmu, lainnya) install sukses, splash shows, lalu force close; same APK works
   on macOS M4 emulator dan physical ARM64. **LambdaTest dicatat sebagai related reproducible
   environment:** crash native berulang 3 proses dengan mekanisme VERIFIED (Berberis
   `UndefinedInsnThunk` → SIGILL pada `liblog __android_log_print` dari `libmmkv JNI_OnLoad`),
   namun root cause Windows tetap UNCONFIRMED tanpa log Windows — jangan menyalin otomatis.
   Guest ABI/API/page size Windows unknown. Lihat `docs/NATIVE_CRASH_ANALYSIS.md` dan
   `docs/STARTUP_CRASH_ANALYSIS.md`.
9. **Windows diagnostic evidence pending:** perlu minimal `environment.txt`, `device-info.txt`,
   hash APK, startup logcat, crash logcat, exit-info sesuai checklist; belum ada bukti Windows
   di repo. Setelah diterima, perbarui analisis dan klasifikasi crash.
10. **Phase 4 bukti LambdaTest tersimpan immutable:** `bug/lambdatest-crash.txt` (tiga
    tombstone + exit-info); `libmmkv.so` auditable via Build ID `1d4d…`; tidak ada perubahan
    APK/library; eskalasi bug translator ke upstream disarankan (Phase 5).
11. **Phase 5 compatibility tests runtime pending:** 7 APK + ZIP lokal siap di
    `compatibility-test/artifacts/`; butuh perangkat fisik via Wireless ADB (dan otorisasi
    instalasi) atau pengujian manual eksternal LambdaTest/Windows. Belum ada hasil PASS/FAIL
    runtime; jangan menandai runtime-verified. Lihat `compatibility-test/TESTING.md` dan
    `docs/PHASE5_COMPATIBILITY_TEST.md`.
12. **Phase 6 device/harness pending:** `whyred` terverifikasi via Wireless ADB tetapi
    koneksi hilang sebelum `adb install`; belum ada APK uji terinstal. Jalankan
    `compatibility-test/scripts/run-physical-tests.py --serial <serial> --install` saat
    perangkat terhubung. Bukti user x86_64 MMKV 1.2.5 PASS di LambdaTest adalah
    USER_CONFIRMED (log tidak di repo); ARM64 translated tetap unverified.

## Do not reopen

The app's own VIP 1080P paywall was investigated three times and closed. The user accepted
the outcome in their own words. Do not re-run those experiments — see
[docs/DEAD-ENDS.md](DEAD-ENDS.md). The one exception: if the user brings a **new
observation** themselves, that is a valid reason to look again.

## Where the detail lives

The historical long-form log path
(`~/.zcode/cli/memories/projects/myapk-eae7b386b97d3d7f/memory/myapk-pentest-environment.md`)
is **not present on this machine** (checked 2026-12-22). This repo's docs are now the
authoritative record; `patches/README.md` and `docs/FINDINGS.md` hold the corrected
numbers.
