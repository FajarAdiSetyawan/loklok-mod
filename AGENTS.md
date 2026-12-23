# AGENTS.md

Instructions for AI agents working in this workspace. Read
[docs/STATUS.md](docs/STATUS.md) first — it is the canonical `PROJECT_STATUS.md` equivalent
and states what is done, what is closed, and what is open. Then read
[docs/SESSION_HANDOFF.md](docs/SESSION_HANDOFF.md). This file covers mechanics.

## What this repo is

Not a software project. It is the tooling and documentation for reverse-engineering
**one** Android app build, `com.woden.celestis` v3.27.1 ("Loklok"), to remove a third-party
mod ("dpmods") that was injected into it. No build system, no test suite, no lint, no git
history to lean on. There is nothing to compile except the APK, and the whole pipeline runs
in about 3 seconds.

APK binaries are **not committed** — a 78 MB blob in git history is permanent, and GitHub
rejects files over 100 MiB anyway. They live as Release assets on the `v3.27.1-patched`
tag. `release.apk` is the pristine original; fetch it from the release if it is missing
locally (it is present and hash-verified at the repo root as of 2026-12-22, git-ignored).

## Scope

Authorized analysis, integrity, documentation, and maintenance of this one APK build.
In scope: removing the injected dpmods keygate/toast, keeping the build pipeline
reproducible, documenting findings. Out of scope: circumventing authentication, DRM,
licensing, subscription restrictions, or server-side authorization. The app's own VIP
1080P paywall is closed as not patchable client-side — do not reopen it.

## Physical device testing policy (WAJIB)

Runtime testing default dan **eksklusif** hanya lewat **perangkat fisik rooted** via
**Wireless ADB**.

- Dilarang menjalankan Android Studio Emulator, AVD, `Pixel_10_Pro`, BlueStacks, atau
  membuat emulator baru.
- Dilarang otomatis fallback ke emulator. Jika tidak ada perangkat fisik, lanjutkan analisis
  offline independen dan laporkan bahwa koneksi perangkat diperlukan.
- Gunakan Wireless ADB saja; pilih perangkat target secara eksplisit (`adb -s <serial>`),
  verifikasi identitas target (bukan emulator, model/device sesuai), dan jangan pernah
  menjalankan perintah device-specific terhadap perangkat yang belum teridentifikasi.
- Jika ada beberapa transport/device, verifikasi dulu target sebelum bertindak.
- Jangan mengubah security setting/perangkat sistem; root tidak wajib untuk assessment awal.
- Sebelum instalasi: cek aplikasi sudah terpasang, kompatibilitas signer, dan jangan pernah
  uninstall aplikasi atau clear data otomatis. Jika butuh uninstall, stop dan laporkan konflik.
- Serial, alamat IP, dan identifier sensitif perangkat diredaksi dari laporan persisten.

Detail hasil assessment: [docs/ANDROID_COMPATIBILITY.md](docs/ANDROID_COMPATIBILITY.md).

## Layout

| Path | Purpose |
|---|---|
| `scripts/apply_patches.py` | The byte patches. Writes payloads + `replace.json`. Recomputes dex header SHA-1/adler32. |
| `scripts/rawcopy.py` | Tolerant APK zip re-copy. The only repack path that works. |
| `scripts/build.sh` | Full pipeline: patch → re-copy → zipalign → sign. |
| `scripts/ondevice/` | `sh` scripts for root process-memory scanning on the phone. |
| `patches/README.md` | Exact patch table (entry, offset, bytes). Source of truth. |
| `docs/STATUS.md` | Current state + verified-on-device/emulator claims + open items. |
| `docs/FINDINGS.md` | Packer/mod mechanics, offsets, why byte patches not smali. |
| `docs/DEAD-ENDS.md` | Refuted approaches with failure signatures. |
| `docs/ENVIRONMENT.md` | Tool versions, device/emulator, USB recovery, scan commands. |
| `docs/SESSION_HANDOFF.md` | Latest session summary, verification results, next action. |
| `docs/DECISIONS.md` | Architecture/operational decisions and their evidence. |
| `docs/CHANGELOG.md` | History of changes (reconstructed from git + new sessions). |
| `docs/TOOLS_AND_SKILLS.md` | Hermes skills/plugins/MCP/tool assessment. |
| `docs/ANDROID_COMPATIBILITY.md` | Bukti 16 KB, inventaris perangkat fisik, assessment kompatibilitas resmi, koreksi laporan. |
| `docs/STARTUP_CRASH_ANALYSIS.md` | BUG-001 Windows startup FC, BUG-002 16 KB warning, matriks 48 library, baseline fisik, hipotesis Phase 3, update Phase 4. |
| `docs/NATIVE_CRASH_ANALYSIS.md` | Analisis crash native LambdaTest Phase 4: matriks 3 crash, backtrace host/guest, MMKV, ARM translation, remediasi. |
| `docs/PHASE5_COMPATIBILITY_TEST.md` | Implementasi Phase 5: proyek `compatibility-test/`, variant A–D, toolchain, APK, verifikasi, kendala, pengujian pending. |
| `compatibility-test/` | Proyek Android terisolasi Phase 5: Kotlin/C++/JNI/NDK/CMake, variant baseline/MMKV 1.2.5/MMKV 2.5.0/native logging, artifacts + ZIP lokal. |
| `compatibility-test/signing/` | Identitas development khusus compatibility-test (git-ignored); **bukan** keystore Loklok; password di Keychain `loklok-compat-test-signing`. |
| `docs/WINDOWS_DIAGNOSTICS.md` | Checklist bukti Windows untuk BUG-001 (minimum/opsional/interpretasi/cara kirim). |
| `work/` | Scratch, git-ignored: decoded trees, intermediate APKs, verification artifacts. |
| `~/Library/Application Support/LoklokMod/signing/module.keystore` | Permanent local signing key (PKCS12, alias `pk`, RSA 4096, cert SHA-256 `67:23:52:F1:…:CA:AC`), outside the repo. Password is in macOS Keychain (`loklok-mod-signing` / `module.keystore`) — never written to disk or docs. **Back it up.** Original published signing key is permanently unavailable. |

## Documentation index

- Start here: [docs/STATUS.md](docs/STATUS.md)
- Handoff: [docs/SESSION_HANDOFF.md](docs/SESSION_HANDOFF.md)
- Mechanics/evidence: [docs/FINDINGS.md](docs/FINDINGS.md), [patches/README.md](patches/README.md)
- Environment: [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md)
- Compatibility/physical device: [docs/ANDROID_COMPATIBILITY.md](docs/ANDROID_COMPATIBILITY.md)
- Startup crash BUG-001 & corrected matrix: [docs/STARTUP_CRASH_ANALYSIS.md](docs/STARTUP_CRASH_ANALYSIS.md)
- Phase 4 native crash evidence LambdaTest: [docs/NATIVE_CRASH_ANALYSIS.md](docs/NATIVE_CRASH_ANALYSIS.md)
- Phase 5 compatibility test project: [docs/PHASE5_COMPATIBILITY_TEST.md](docs/PHASE5_COMPATIBILITY_TEST.md)
- Windows crash evidence checklist: [docs/WINDOWS_DIAGNOSTICS.md](docs/WINDOWS_DIAGNOSTICS.md)
- Do not repeat: [docs/DEAD-ENDS.md](docs/DEAD-ENDS.md)
- Decisions/history/tools: [docs/DECISIONS.md](docs/DECISIONS.md),
  [docs/CHANGELOG.md](docs/CHANGELOG.md), [docs/TOOLS_AND_SKILLS.md](docs/TOOLS_AND_SKILLS.md)

## Build

```bash
./scripts/build.sh release.apk work/verify/patched.apk
```

The script auto-detects Android Studio's bundled JBR (since there is no system Java on
`PATH`) and auto-detects the newest installed Android SDK build-tools (currently `36.0.0`).
`ANDROID_HOME`/`ANDROID_SDK_ROOT`/`BUILD_TOOLS` and `JAVA_HOME` can override the detection
when needed. `apksigner`/`zipalign` are not on `PATH`.

Signing defaults to the permanent keystore outside the repo
(`~/Library/Application Support/LoklokMod/signing/module.keystore`, alias `pk`). The
password is read from the macOS Keychain item `loklok-mod-signing` / `module.keystore` (or
an explicit `KEYSTORE_PASS` environment variable) and passed to `apksigner` through
`env:LOKLOK_KS_PASS`, never via the command line or a hardcoded literal. A missing
keystore is a hard error: the script **never** silently generates a new key. For an
explicit throwaway keystore, pass `KEYSTORE=/path/file.keystore KEYSTORE_PASS=...` (the
historical `work/verify/test.keystore` is preserved but is not used by default).

There is no test suite. The equivalent of a test is: build, then assert the anchor counts
(0 old bytes / 1 new byte per patch), assert the dex header checksum/SHA-1 is valid, verify
`apksigner verify --verbose` reports v1/v2/v3 true, and reinstall on an emulator/device to
confirm behaviour visually.

## Environment requirements

macOS arm64; Python 3.9+ (stdlib only); Android SDK platform-tools (`adb`); Android SDK
build-tools with `zipalign` + `apksigner` (newest auto-detected; `36.0.0` here); Java
(Android Studio JBR 25 auto-detected here); macOS Keychain for the signing password;
**perangkat fisik Android rooted via Wireless ADB** untuk runtime testing (emulator/AVD
dilarang). `apktool` dan `jadx` tidak terpasang di host ini dan tidak diperlukan untuk
build/verify. Jangan instal dependency tambahan tanpa permintaan user.

## Language preferences

Communication with the user, analysis reports, progress updates, and newly created project
documentation must be in **Bahasa Indonesia**. Keep source identifiers, commands,
filenames and technical terminology in their original language. Preserve the language of
existing English documentation when updating it (English stays English; new docs are
Indonesian).

## Session initialization procedure

1. Read `AGENTS.md`.
2. Read `docs/STATUS.md` (the `PROJECT_STATUS.md` equivalent).
3. Read `docs/SESSION_HANDOFF.md`.
4. Check `git status` and recent `git log --oneline -5`.
5. Review uncommitted changes and available local artifacts (`release.apk`, `work/verify/`).
6. Read `docs/ENVIRONMENT.md` for the current host paths; do not trust stale versions.
7. Confirm the permanent keystore and Keychain item exist; never regenerate or overwrite
   them. Report immediately if either is missing.
8. Untuk pengujian runtime: cek perangkat fisik via Wireless ADB. Jangan menjalankan
   emulator/AVD/BlueStacks. Jika tidak ada perangkat fisik, lanjutkan analisis offline dan
   laporkan kebutuhan koneksi. Untuk BUG-001, jangan klaim root cause tanpa logcat/tombstone/
   exit-info; minta bukti runtime dari emulator/BlueStacks.
9. Identify the last verified milestone and summarize the state to the user in Bahasa
   Indonesia before acting.

## Session completion procedure

At the end of every completed milestone, update `docs/STATUS.md` and
`docs/SESSION_HANDOFF.md` with: timestamp (WIB), current objective, completed tasks,
modified files, verification results, known issues, pending tasks, decisions, and
recommended next action. Record changes in `docs/CHANGELOG.md` and new decisions in
`docs/DECISIONS.md`. Never mark untested work as verified; never fabricate command output.

## Artifact preservation rules

- Never modify `release.apk` in place; copy/build output to `work/` or `out/`.
- Never delete original artifacts or uncommitted user files (`Continue.md`, `bug/`).
- APK binaries stay git-ignored; never commit `.apk`, `.so`, `.dex`, keystores or keys.
- Keep the signing keystore outside the repo and backed up; never hardcode/store its
  password in source, scripts, logs, or documentation. Never auto-generate a replacement
  key when the permanent keystore is missing — fail loudly and report.
- Never uninstall apps or delete app data on connected devices without explicit permission.
- Clean up after device/emulator work: temporary files, MITM modules, reboot to drop
  Magisk overlay, reset proxy, restore emulator app state if you changed it.

## Verification requirements

- A patch that looks right in the file is not evidence. Verify on the physical device when
  a runtime check is needed; use offline read-only analysis if no device is connected.
- Check the dex header after patching (SHA-1 at offset 12, adler32 at offset 8).
- Confirm patch anchors exist exactly once; `apply_patches.py` aborts otherwise.
- Dismiss the app's own onboarding permission/system dialogs before judging the screen.
- Historical emulator toast detection (do not launch emulators now): pristine `release.apk`
  triggers a Toast window, a correctly toast-patched build does not. Current policy is
  physical-device-only via Wireless ADB; emulator/AVD/BlueStacks are prohibited.
- Distinguish the 16KB `Android App Compatibility` system dialog (expected on 16KB
  emulator/device because native libs are 4KB-aligned; present on pristine too) from a patch
  regression. Jangan menyembunyikan peringatan sistem. Warning/RELRO 16 KB adalah **BUG-002**
  terpisah (OPEN, MEDIUM); aplikasi tetap berfungsi di macOS M4 16 KB. Jangan mengasumsikan
  BUG-002 menyebabkan BUG-001 (Windows startup FC) tanpa bukti.

## Hard rules

1. **Never rebuild the dex from smali.** `apktool b` on this tree produced
   `IncompatibleClassChangeError` at runtime. Patch bytes in place, equal length only.
2. **Never recompress untouched entries.** Keep original `compress_type`, or the APK grows
   by ~25 MB. `rawcopy.py` already does this.
3. **Never modify `release.apk` in place.** Copy first.
4. **Verify on device/emulator.** A patch that looks right in the file is not evidence.
5. **Clean up after device work.** Delete `/data/local/tmp` scripts/dumps, remove MITM
   modules, reboot to drop the Magisk overlay, `settings put global http_proxy :0`.
6. **Do not push** without explicit authorization; do not perform destructive git
   operations.
7. **Never hardcode passwords or credentials** in source, scripts, logs, or docs. Signing
   credentials live in macOS Keychain (outside the repo). A missing permanent keystore is a
   hard error, not a reason to generate a new key.
8. **Physical-device-only runtime testing.** Jangan jalankan emulator/AVD/BlueStacks/
   `Pixel_10_Pro`, jangan buat emulator baru, jangan fallback otomatis; gunakan Wireless ADB
   dengan target eksplisit dan identitas terverifikasi. Jangan uninstall aplikasi/clear data.
9. **Compatibility diagnostics are read-only.** Jangan menyembunyikan peringatan
   kompatibilitas Android, jangan ubah proteksi platform/security check, jangan modifikasi
   interest akses/langganan.
10. **BUG-001 dan BUG-002 terpisah.** BUG-001 = Windows Emulator Startup Force Close
    (HIGH, OPEN, root cause Windows UNCONFIRMED); BUG-002 = Android 16 KB Native Library
    Compatibility Warning (MEDIUM, OPEN; aplikasi tetap berfungsi di macOS M4 16 KB).
    Jangan menyimpulkan BUG-002 menyebabkan BUG-001 tanpa bukti; jangan menganggap akses
    properti `qemu.*` sebagai bukti terminasi. Jangan bertanya ulang apakah APK macOS vs
    Windows berbeda (USER_CONFIRMED APK yang sama). Jangan menyamakan host architecture
    dengan guest ABI; guest ABI Windows harus diukur. Checklist bukti Windows:
    `docs/WINDOWS_DIAGNOSTICS.md` (dijalankan user di Windows; jangan menjalankan emulator
    di Mac ini).
11. **Phase 4 — bukti LambdaTest:** `bug/lambdatest-crash.txt` adalah evidence immutable:
    tiga crash native konsisten pada emulator x86_64 + guest arm64 Android 17
    (`sdk_gphone16k_x86_64`, page 16 KB, native bridge Berberis): SIGILL SI_QUEUE,
    `berberis::UndefinedInsnThunk` → guest `liblog __android_log_print` dipanggil
    `libmmkv JNI_OnLoad`; mekanisme langsung VERIFIED, opcode persis INCONCLUSIVE. Root
    cause Windows tetap UNCONFIRMED; jangan menyalin otomatis. Jangan memodifikasi APK/
    library/proteksi, jangan upload APK/diagnostik/cloud session baru, jangan pakai kredit
    cloud, jangan tambah root/instrumentasi.
12. **Phase 5 — compatibility-test project:** `compatibility-test/` adalah proyek terisolasi
    (Kotlin, C++, JNI, NDK 28.2.13676358, CMake 3.22.1, AGP 9.5.3, Gradle 9.6.0, JBR 25).
    Build/verify/package via `cd compatibility-test && ./scripts/build-all.sh`. Proyek
    memakai **identitas development khusus** (`compatibility-test/signing/compat-test-dev.keystore`,
    Keychain `loklok-compat-test-signing`); jangan pernah memakai/mengubah keystore produksi
    Loklok (`module.keystore`) atau `work/verify/test.keystore`, dan jangan menaruh password
    di source/log/ZIP/artefak. Jangan mengekstrak/memakai ulang library proprietary dari
    `release.apk`; MMKV official dari AAR yang diverifikasi checksum (1.2.5 dari mirror
    JCenter Aliyun, 2.5.0 dari Maven Central). Artefak ada di `compatibility-test/artifacts/`
    + `compatibility-test-phase5-artifacts.zip`; pengujian runtime perangkat fisik belum
    dijalankan (tidak ada perangkat terhubung/otorisasi), emulator/cloud/upload tetap
    dilarang. Jangan menandai APK runtime-verified tanpa bukti nyata; jangan commit/push.
13. **Phase 6 — emulator compatibility remediation/tooling:** `scripts/compat_preflight.py`
    (audit read-only APK+device; serial eksplisit; 12 unit test lulus) dan
    `compatibility-test/scripts/run-physical-tests.py` (harness 4 APK arm64 Phase 5; hanya
    dengan `--install`, verifikasi whyred/non-emulator/ARM64/page4096/hash manifest; tanpa
    uninstall/clear data/root/Frida) tersedia. `scripts/build.sh` kini memakai
    `zipalign -P 16` dan menjalankan preflight read-only; sudah diuji dengan keystore
    development compatibility-test ke output sementara (bukan keystore produksi; artefak
    asli tidak berubah). **Tidak ada perubahan APK/source proprietary**; BUG-001 tetap OPEN
    root cause Windows UNCONFIRMED, BUG-002 OPEN/MEDIUM; remediasi aplikasi
    `BLOCKED_BY_MISSING_SOURCE` (tidak ada source app/17 library vendor/packer; modifikasi
    binary proprietary dilarang) dan runtime emulator Windows `BLOCKED_BY_EXTERNAL_RUNTIME`.
    Bukti user baru: MMKV 1.2.5 x86_64 PASS di LambdaTest (USER_CONFIRMED, log tidak di repo);
    ARM64 translated tetap UNVERIFIED. Perangkat fisik `whyred` sempat terverifikasi via
    Wireless ADB tetapi terputus sebelum instalasi; tidak ada APK uji terinstal; lihat
    `compatibility-test/reports/phase6-device-check.txt`. Jangan mengklaim Windows fixed atau
    runtime-verified tanpa bukti; jangan commit/push.

## Do not retry

LSPosed, Zygisk, Frida, TLS interception, and client-side VIP 1080P bypasses are all
refuted with hardware evidence. See [docs/DEAD-ENDS.md](docs/DEAD-ENDS.md) before
attempting anything in those areas — it will save hours.

## Current state (2026-12-22)

Keygate and startup toast removal are done and device-verified (arm64). The app's own VIP
1080P paywall is closed as not patchable client-side; the user accepted that. Do not reopen
it unless the user brings a new observation themselves.

The published `87100e…` release asset was re-verified: `classes.dex` + arm64 libpatched;
v7a toast patch is **not** in that asset (corrected 2026-12-22). The repo script patches
both ABIs; a fresh build (`7b75542c…`) is deterministic, dex-identical to the published
asset, and emulator-verified with no startup toast. The dex header refresh bug in
`apply_patches.py` was fixed this session.

There is a standing **hold** on the accessibility-service auto-tapper: the user said do not
build it yet. Do not start it without an explicit go.

New permanent signing identity created 2026-12-22 (outside repo, RSA 4096, alias `pk`,
certificate SHA-256 `67:23:52:F1:6D:4A:45:F1:9B:4F:EB:A9:2C:B6:DF:C4:A2:3A:FC:37:51:9B:5C:F5:D6:4E:42:E5:F5:08:CA:AC`).
The original published signing key is permanently unavailable; builds signed with the new
key cannot update the published `87100e…` install in place (Android will require
uninstall/reinstall). A build with the new key:
`work/verify/patched-permanent.apk` (142 916 404 bytes, SHA-256 `3cbd8370…`, deterministic,
v1/v2/v3 verified). The temporary `work/verify/test.keystore` is preserved untouched.

Compatibility assessment 2026-12-22 (lihat
[docs/ANDROID_COMPATIBILITY.md](docs/ANDROID_COMPATIBILITY.md) dan
[docs/STARTUP_CRASH_ANALYSIS.md](docs/STARTUP_CRASH_ANALYSIS.md)): perangkat fisik Xiaomi
Redmi Note 5 Pro (Android 15/API 35, arm64-v8a, page size 4096) terhubung via Wireless ADB;
aplikasi terpasang adalah build publish `87100e…` (SHA-256 verified; signer `49f756b4…`,
tidak cocok dengan keystore baru `672352f1…`) dan baseline startup normal (COLD ok, 3396 ms,
stabil >76 detik, tanpa crash pid aplikasi).

Koreksi Phase 2: instalasi **berhasil** di emulator; klaim lama "instalasi gagal" dibatalkan.
Validasi 16 KB dengan kriteria resmi Android (`developer.android.com/guide/practices/page-sizes`)
mengoreksi klaim lama 24/24 INCOMPATIBLE: **arm64-v8a 7 COMPATIBLE / 17 INCOMPATIBLE**
(2 LOAD <16 KB, 16 RELRO non-compliant, union 17; `PT_GNU_RELRO.p_align=1` bukan kriteria
gagal), **armeabi-v7a 4 COMPATIBLE / 20 INCOMPATIBLE**, `assets/ijm_lib` 8/8 compliant;
packaging ZIP `zipalign -c -P 16` lolos. Matriks lengkap 48 library di
`docs/STARTUP_CRASH_ANALYSIS.md`.

Phase 3 (2026-12-22, USER_CONFIRMED): **BUG-001 = Windows Emulator Startup Force Close**
(HIGH, OPEN, root cause UNCONFIRMED): Windows AMD x86_64, Android Studio Emulator + BlueStacks
dan emulator lain → instalasi sukses, splash tampil, langsung force close; **APK yang sama**
dipakai di macOS M4 dan Windows AMD (jangan tanya ulang soal APK berbeda). **Environment A
macOS M4 ARM64**, Android Studio Emulator `Pixel_10_Pro`, Android 17/API 37, 16 KB →
aplikasi berjalan normal, warning 16 KB PRESENT (dipisah menjadi **BUG-002 = Android 16 KB
Native Library Compatibility Warning**, MEDIUM, OPEN; jangan diasumsikan menyebabkan BUG-001).
Host vs guest ABI harus dibedakan; guest ABI/page size/API Windows masih UNKNOWN; tidak ada
logcat Windows; tugas berikutnya mengumpulkan bukti via `docs/WINDOWS_DIAGNOSTICS.md`.
Akses properti `qemu.*` bukan bukti terminasi; build/signer RULED_OUT sebagai penjelasan A vs B.

Phase 4 (2026-12-23, evidence LambdaTest): `bug/lambdatest-crash.txt` memverifikasi tiga
crash native konsisten (PID 4342/4437/4519) di Environment D: host x86_64, guest arm64,
Android 17/API 37, image `sdk_gphone16k_x86_64`, page 16 KB, translator
`libndk_translation.so` Berberis. Mekanisme: SIGILL SI_QUEUE dari
`berberis::UndefinedInsnThunk` saat translated guest entry `liblog.so __android_log_print`
dipanggil `libmmkv.so JNI_OnLoad` (logging API level 37; MMKV v1.2.5, Build ID cocok dengan
`release.apk`). Mekanisme langsung VERIFIED; opcode/penyebab persis INCONCLUSIVE; MMKV
bukan defect terbukti; 16 KB RELRO bukan mekanisme; BUG-001 Windows tetap root cause
UNCONFIRMED; BUG-002 tetap OPEN/MEDIUM terpisah. Analisis lengkap:
`docs/NATIVE_CRASH_ANALYSIS.md`. Tidak ada emulator/cloud session/upload baru.

Phase 5 (2026-12-23, implementation): proyek terisolasi `compatibility-test/` dibuat dan
dibangun: **7 APK** (baseline ABI-independent, MMKV 1.2.5 arm64/x86_64, MMKV 2.5.0
arm64/x86_64, native logging arm64/x86_64), unit test 3/3 lulus, lint 0 error/47 warning,
semua APK apksigner v1/v2/v3 true. MMKV 1.2.5 (`com.tencent:mmkv-static:1.2.5`) tidak
tersedia di Maven Central/JCenter langsung; dipakai mirror JCenter Aliyun dengan AAR
SHA-256 `0dd5f429…` dan `libmmkv.so` arm64 byte-identical dengan `release.apk` (Build ID
`1d4d…`). MMKV latest `com.tencent:mmkv:2.5.0` dari Maven Central (64-bit only). Signing
memakai identitas development khusus di `compatibility-test/signing/` (Keychain
`loklok-compat-test-signing`), bukan keystore Loklok. Artefak + ZIP lokal tersedia; **belum
ada pengujian runtime** karena perangkat fisik tidak terhubung dan tidak ada otorisasi
instalasi; emulator/cloud/upload tidak dijalankan. Detail:
`docs/PHASE5_COMPATIBILITY_TEST.md`; panduan: `compatibility-test/TESTING.md`.

Phase 6 (2026-12-23, implementation/tooling): `scripts/compat_preflight.py` + 12 unit test
lulus; audit 9 APK + device profile, reproduksi 17 library arm64 noncompliant 16 KB;
`scripts/build.sh` memakai `zipalign -P 16` dan preflight read-only (diuji ke output
sementara dengan keystore dev compatibility-test; hash temp `f6af2821…`, artefak asli tidak
berubah); `compatibility-test/scripts/run-physical-tests.py` ditambahkan tetapi belum
selesai dijalankan karena `whyred` (identitas terverifikasi via Wireless ADB) terputus
sebelum instalasi (tidak ada APK uji terinstal). Bukti user baru: MMKV 1.2.5 x86_64 PASS di
LambdaTest (USER_CONFIRMED); ARM64 translated tetap UNVERIFIED. Remediasi aplikasi
**BLOCKED_BY_MISSING_SOURCE** (source app/17 library vendor/packer tidak ada; modifikasi
binary proprietary dilarang) + Windows **BLOCKED_BY_EXTERNAL_RUNTIME**; BUG-001 OPEN/HIGH
root cause Windows UNCONFIRMED; BUG-002 OPEN/MEDIUM. Tidak ada perubahan APK/keystore/perangkat;
laporan `compatibility-test/reports/phase6-preflight.{json,md,log}` dan
`phase6-device-check.txt`; tidak ada emulator/cloud/upload; tidak commit/push.

## Longer history

The historical memory path
`~/.zcode/cli/memories/projects/myapk-eae7b386b97d3d7f/memory/myapk-pentest-environment.md`
is not present on this machine (checked 2026-12-22). Trust `patches/README.md`,
`docs/FINDINGS.md`, and `docs/STATUS.md` for numbers.
