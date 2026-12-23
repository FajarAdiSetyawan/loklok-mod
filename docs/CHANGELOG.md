# CHANGELOG

Riwayat perubahan proyek `loklok-mod`. Tanggal dalam WIB (UTC+07:00).

## 2026-12-23 — Phase 6: emulator compatibility preflight/build tooling + physical harness

Implementasi tooling; tidak ada perubahan pada APK/`release.apk`/`com.woden.celestis`/
keystore/perangkat. Tidak ada emulator/cloud/upload; tidak ada commit/push.

### Ditambahkan

- `scripts/compat_preflight.py` — audit read-only APK+device: auto-detect toolchain,
  `aapt2` badging, `apksigner`, `zipalign -c -P 16`, ELF 16 KB resmi (LOAD/RELRO), inventory
  `.so`/`assets/ijm_lib`, klasifikasi ABI: ABI-independent, x86_64 native, atau ARM
  translation high-risk; device profile memeriksa kernel arch/page size/native bridge.
- `scripts/test_compat_preflight.py` — 12 unit test ELF/kriteria 16 KB & klasifikasi ABI
  (12/12 lulus).
- `compatibility-test/scripts/run-physical-tests.py` — harness 4 APK arm64 Phase 5 (`whyred`
  verification, 3 cold start, `am start -W`, `CompatDiag` logcat, pid, crash buffer,
  exit-info, screenshot/UI dump; `--install` hanya 4 test packages; no uninstall/clear
  data/root/Frida; hash vs manifest; serial redacted). Belum selesai dijalankan.
- Laporan: `compatibility-test/reports/phase6-preflight.{json,md,log}`,
  `phase6-build-tooling-test.log`, `phase6-device-check.txt`.

### Diubah

- `scripts/build.sh`: zipalign memakai `-P 16` (fallback legacy `-p` bila tool lama), lalu
  menjalankan preflight read-only setelah signing. Diuji ke output sementara memakai keystore
  development compatibility-test; build + `zipalign -c -P 16` + signing v1/v2/v3 sukses;
  hash temp `f6af2821…`; artefak asli tidak berubah.
- Dokumentasi: `AGENTS.md`, `docs/STATUS.md`, `docs/SESSION_HANDOFF.md`,
  `docs/CHANGELOG.md`, `docs/DECISIONS.md` (D-028/D-029), `docs/NATIVE_CRASH_ANALYSIS.md`
  (10B), `docs/PHASE5_COMPATIBILITY_TEST.md` (12), `docs/ENVIRONMENT.md`,
  `docs/TOOLS_AND_SKILLS.md`, `compatibility-test/README.md`, `TESTING.md`, skill
  `loklok-mod` v1.7.0.

### Status

- Bukti user baru: **MMKV 1.2.5 x86_64 PASS di LambdaTest** (USER_CONFIRMED; log tidak ada
  di repo); ARM64 translated tetap **UNVERIFIED**; ini bukan bukti ARM translation.
- Perangkat fisik `whyred` terverifikasi singkat via Wireless ADB (Android 15/API 35,
  aarch64, page 4096, non-emulator, `com.woden.celestis` terpasang, package uji belum ada)
  lalu terputus sebelum instalasi (`device not found`); tidak ada APK uji terinstal.
- Remediasi aplikasi: **BLOCKED_BY_MISSING_SOURCE** (source app/17 library vendor/packer
  tidak tersedia; modifikasi binary proprietary dilarang); Windows/x86_64 translation:
  **BLOCKED_BY_EXTERNAL_RUNTIME**. BUG-001 OPEN/HIGH root cause Windows UNCONFIRMED;
  BUG-002 OPEN/MEDIUM. Tooling preflight/build alignment: **FIXED_AND_VERIFIED** dalam
  lingkup tooling; bukan fix aplikasi.

## 2026-12-23 — Phase 5: compatibility-test project (native logging, MMKV, ARM translation)

Implementasi selesai; pengujian runtime belum dijalankan. Tidak ada emulator/AVD/BlueStacks/
cloud session/upload; tidak ada perubahan `release.apk`, `bug/`, keystore Loklok, atau
perangkat; tidak ada commit/push.

### Dibuat

- Proyek Gradle terisolasi `compatibility-test/`: Kotlin + C++/JNI + NDK 28.2.13676358 +
  CMake 3.22.1, AGP 9.5.3 built-in Kotlin, Gradle 9.6.0, JBR 25.0.4.1.
- Variant: A baseline (`dev.compatibility.baseline`, ABI-independent), B MMKV 1.2.5
  (`dev.compatibility.mmkvlegacy`, `com.tencent:mmkv-static:1.2.5`, arm64/x86_64), C MMKV
  latest 2.5.0 (`dev.compatibility.mmkvlCurrent`, `com.tencent:mmkv:2.5.0`, arm64/x86_64),
  D native logging JNI original (`dev.compatibility.nativelogging`, `libnativelogging.so`,
  arm64/x86_64).
- UI diagnostik (status PASS/FAIL/INCONCLUSIVE/NOT EXECUTED, info Android/ABI/page
  size/MMKV/JNI/storage/startup duration/last stage, Run Test Again/Copy/Export), Logcat
  tag `CompatDiag`, persistensi tahap di SharedPreferences sebelum panggilan native.
- Identitas signing development khusus `compatibility-test/signing/compat-test-dev.keystore`
  (alias `compatdev`, cert SHA-256 `e57c81d0…`; password hanya di Keychain
  `loklok-compat-test-signing`). Bukan keystore produksi Loklok.
- Tujuh APK di `artifacts/` + `build-manifest.json` + `SHA256SUMS.txt` +
  `reports/build-verification.md` + ZIP lokal `compatibility-test-phase5-artifacts.zip`;
  `docs/PHASE5_COMPATIBILITY_TEST.md`; `compatibility-test/README.md`, `TESTING.md`.

### Temuan/provenance

- Maven Central/JCenter 1.2.5 404; AAR `com.tencent:mmkv-static:1.2.5` diambil dari mirror
  JCenter Aliyun, SHA-256 `0dd5f429…`, SHA-1 cocok sidecar `66328f4d…`; `libmmkv.so` arm64
  byte-identical dengan `release.apk` (SHA-256 `279bb70…`, Build ID `1d4d…`).
- MMKV latest official v2.5.0 (2026-12-17) dari Maven Central, AAR SHA-256 `75665155…`;
  64-bit only (arm64-v8a, x86_64).
- AGP 9 built-in Kotlin (plugin Kotlin eksternal ditolak); `keepDebugSymbols` mencegah AGP
  strip `libmmkv.so` 1.2.5 agar byte-identical dengan AAR.
- Verifikasi: 7/7 APK lolos packageId/minSdk/targetSdk/ABI/native inventory/signing
  v1/v2/v3/byte-equality; unit test 3/3 lulus; lint 0 error/47 warning.
- Runtime: `adb devices -l` kosong, mDNS kosong; tidak ada instalasi/otorisasi; pengujian
  perangkat fisik/LambdaTest/Windows pending, bukan runtime-verified.

### Diperbarui

- `AGENTS.md`, `docs/STATUS.md`, `docs/NATIVE_CRASH_ANALYSIS.md`,
  `docs/SESSION_HANDOFF.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md` (D-026, D-027),
  `docs/ENVIRONMENT.md`, `docs/TOOLS_AND_SKILLS.md`, skill `loklok-mod` v1.6.0.

## 2026-12-23 — Phase 4: crash native LambdaTest (Berberis/SIGILL) dan analisis MMKV

Sesi offline; tidak ada emulator/AVD/BlueStacks/cloud session yang dijalankan atau diunggah;
tidak ada perubahan APK/library/signing/perangkat; tidak ada commit/push.

### Bukti baru

- `bug/lambdatest-crash.txt` (163 198 byte, immutable): tiga tombstone native + exit-info.
- Environment D (VERIFIED): host ABI x86_64, guest arm64, Android 17/API 37, image
  `sdk_gphone16k_x86_64`, page size 16384, translator
  `/system/lib64/libndk_translation.so` Berberis (`BuildId 062a896d948cc468a865033a6bc04fa7`).
- Tiga proses independen (PID 4342/4437/4519, thread `DefaultDispatch`, uptime 3/2/2 s)
  crash `Fatal signal 4 (SIGILL), code -1 (SI_QUEUE)`; host `libc raise` →
  `berberis::UndefinedInsnThunk+13` → `/memfd:exec`; guest `liblog __android_log_print+0/+4`
  → `libmmkv.so 0x22b90` → `libmmkv.so JNI_OnLoad+948` → `libnative_bridge_vdso.so`.
- ExitInfo: `reason=5 APP CRASH(NATIVE)` untuk 4342/4437/4519; PID 4519 punya record
  `reason=4` duplikat pada timestamp sama (bukan crash Java terpisah); PID 4254 `EXIT_SELF`
  bukan crash; PID 3393 record native lama tanpa tombstone di file.

### Temuan & koreksi

- Mekanisme langsung crash LambdaTest **VERIFIED**: translator Berberis gagal pada instruksi
  guest undefined di entry `liblog __android_log_print` yang dipanggil logging
  `MMKVInfo` (`current API level = 37`) dari `libmmkv.so JNI_OnLoad`; thunk mengirim SIGILL.
- **MMKV bukan defect terbukti:** `libmmkv.so` Build ID `1d4d…` cocok dengan `release.apk`;
  string `v1.2.5` + `native-bridge.cpp` line 103 + argumen register mendukung MMKV v1.2.5;
  MMKV hanya pemanggil logging. Update MMKV belum terbukti memperbaiki crash translator.
- **H1 cross-architecture/translation** STRONGLY_SUPPORTED (LambdaTest), HYPOTHESIS/
  INCONCLUSIVE (Windows); **H2 native crash** VERIFIED (LambdaTest), INCONCLUSIVE (Windows);
  **H3 environment** INCONCLUSIVE; **H4 RELRO/16 KB** RULED_OUT untuk crash ini (bukan
  SIGSEGV RELRO; `libmmkv.so arm64` COMPATIBLE) dan Windows INCONCLUSIVE; H5 qemu property
  RULED_OUT (LambdaTest)/rendah (Windows); H6 build/signer RULED_OUT; H7 OOM RULED_OUT
  (LambdaTest); H8 Java/SDK RULED_OUT (LambdaTest).
- **BUG-001 tetap OPEN/HIGH, root cause Windows UNCONFIRMED**; LambdaTest dicatat sebagai
  related reproducible environment dengan confirmed native crash evidence. Jangan menyalin
  root cause LambdaTest ke Windows tanpa log Windows.
- **BUG-002 tetap OPEN/MEDIUM** berjudul **Android 16 KB Native Library Compatibility
  Warning**; terpisah; tidak cukup bukti digabung dengan BUG-001.
- Remediasi: tidak layak fix tuntas dalam APK tanpa source/vendor; opsi = environment ARM64
  native, update emulator/image, eskalasi bug translator ke Google (closed-source ARM64
  backend, tidak menerima patch eksternal); jangan modifikasi APK/proteksi/upload diagnostik.

### Ditambahkan/diperbarui

- `docs/NATIVE_CRASH_ANALYSIS.md` — dokumen baru Phase 4.
- Diperbarui: `AGENTS.md`, `docs/STATUS.md`, `docs/FINDINGS.md`,
  `docs/ANDROID_COMPATIBILITY.md`, `docs/STARTUP_CRASH_ANALYSIS.md`,
  `docs/ENVIRONMENT.md`, `docs/SESSION_HANDOFF.md`, `docs/CHANGELOG.md`,
  `docs/DECISIONS.md`, `docs/TOOLS_AND_SKILLS.md`, skill `loklok-mod` v1.5.0.

## 2026-12-22 — Phase 3: BUG-001 Windows startup FC vs BUG-002 16 KB warning, checklist Windows

Sesi lanjutan; perubahan belum di-commit; tidak ada emulator/AVD/BlueStacks dijalankan;
tidak ada perubahan APK/baseline fisik/perangkat; tidak ada root/instrumentasi.

### Informasi user baru (USER_CONFIRMED)

- **Environment A — macOS M4:** MacBook Pro Apple Silicon M4 (host ARM64), Android Studio
  Emulator `Pixel_10_Pro`, Android 17/API 37, ARM64 image, page size 16 KB → instalasi/
  splash/startup **SUCCESS**, aplikasi berfungsi; warning 16 KB PRESENT; force close NO.
- **Environment B — Windows AMD:** host x86_64; Android Studio Emulator + BlueStacks +
  emulator lain → instalasi SUCCESS, splash DISPLAYED, startup FAILED/force close saat
  splash; semua yang diuji sama; guest ABI/API/page size UNKNOWN.
- **APK yang sama** diuji di macOS M4 dan Windows AMD (USER_CONFIRMED); jangan bertanya
  ulang soal perbedaan APK; SHA-256 tidak diasumsikan tanpa verifikasi.
- Environment C fisik tetap VERIFIED (3396 ms, 76 s stabil; baseline Phase 2 tidak diulang).

### Koreksi & pemisahan isu

- **BUG-001 = Windows Emulator Startup Force Close** (HIGH, OPEN, root cause UNCONFIRMED);
  **BUG-002 = Android 16 KB Compatibility Warning** (MEDIUM, OPEN); dipisah permanen.
  Jangan asumsikan BUG-002 menyebabkan BUG-001; jangan prioritaskan remediasi 16 KB tanpa
  bukti keterkaitan.
- Asumsi Phase 2 bahwa crash adalah fenomena emulator umum/RELRO 16 KB sebagai hipotesis
  kuat **superseded**: macOS M4 16 KB dengan APK sama berfungsi → RELRO/16 KB **RULED_OUT**
  sebagai penjelasan umum A vs B; tetap HYPOTHESIS terbatas hanya bila Windows page 16 KB
  dan ada SIGSEGV library non-compliant.
- Akses properti `qemu.*` **bukan bukti** terminasi yang disengaja; hipotesis rendah.
- Perbedaan build/signer **RULED_OUT** sebagai penjelasan discrepansi macOS vs Windows
  (APK sama, USER_CONFIRMED); dideprioritaskan.
- Host architecture (Windows AMD x86_64) ≠ guest ABI; guest ABI/abilist/native bridge harus
  diukur, jangan diasumsikan x86_64.

### Ditambahkan

- `docs/WINDOWS_DIAGNOSTICS.md`: checklist bukti Windows (minimum required, optional
  supporting, expected diagnostic results, cara return evidence) — host arch, emulator
  product/version, Android version/API, guest ABI/abilist, page size, APK SHA-256, app
  version, startup logcat, exit-info, Java/native crash records, dropbox crash.
- Inventaris native terverifikasi ulang (offline, targeted): 56 `.so` = 24 `lib/arm64-v8a`
  + 24 `lib/armeabi-v7a` + 0 `lib/x86`/`lib/x86_64` + 8 payload packer `assets/ijm_lib`
  (`arm64-v8a`, `armeabi`, `x86`, `x86_64` × `libexec.so`/`libexecmain.so`).
- `docs/STARTUP_CRASH_ANALYSIS.md` diperbarui Phase 3: registri BUG-001/BUG-002, koreksi
  Phase 2, matriks 3 lingkungan, analisis ARM64 vs x86_64 & ARM translation, native library,
  hipotesis H1–H8 dengan supporting/contradicting/missing evidence, macOS vs Windows,
  RULED_OUT, kelayakan perbaikan tanpa source, rekomendasi Phase 4.

### Diperbarui

- `AGENTS.md`, `docs/STATUS.md`, `docs/FINDINGS.md`, `docs/ENVIRONMENT.md`,
  `docs/ANDROID_COMPATIBILITY.md`, `docs/SESSION_HANDOFF.md`, `docs/CHANGELOG.md`,
  `docs/DECISIONS.md`, `docs/TOOLS_AND_SKILLS.md`, skill `loklok-mod` (v1.4.0).
- Tidak ada perubahan pada `release.apk`, `work/verify/patched*.apk`, artefak Phase 2, atau
  perangkat fisik; tidak ada commit/push.

## 2026-12-22 — Phase 2: koreksi 16 KB, BUG-001 startup crash, baseline perangkat fisik

> **Catatan koreksi Phase 3:** entri ini memakai definisi BUG-001 lama (emulator umum/BlueStacks)
> dan hipotesis RELRO/16 KB yang kuat; Phase 3 (entri di atas) mempersempit BUG-001 menjadi
> Windows emulator startup force close, memisahkan warning 16 KB menjadi BUG-002, dan
> menandai RELRO 16 KB sebagai RULED_OUT untuk penjelasan umum A vs B. Teks dipertahankan
> sebagai jejak audit.

Sesi lanjutan; perubahan belum di-commit; tidak ada emulator/AVD/BlueStacks dijalankan;
tidak ada instalasi/uninstall/clear data pada perangkat; root tidak dipakai.

### Koreksi penting (membatalkan/merevisi entri sebelumnya)

- **Instalasi:** entri "kegagalan instalasi emulator/BlueStacks" sebelumnya **SALAH**.
  Perilaku user sebenarnya: instalasi **berhasil** di Android Emulator dan BlueStacks;
  aplikasi menampilkan splash screen lalu **force close saat startup**; perangkat fisik
  berjalan normal. Diregistrasi sebagai **BUG-001** (USER_REPORTED/INCONCLUSIVE).
- **16 KB:** klaim lama "24/24 arm64 INCOMPATIBLE karena `PT_GNU_RELRO.p_align=1`" **SALAH**.
  Validasi ulang memakai kriteria resmi (developer.android.com/guide/practices/page-sizes):
  **arm64-v8a 7 COMPATIBLE / 17 INCOMPATIBLE; armeabi-v7a 4 COMPATIBLE / 20 INCOMPATIBLE;
  `assets/ijm_lib` 8/8 compliant**. `p_align=1` bukan kriteria gagal; 2 library arm64
  LOAD `<16 KB` (`libC++_Shared.so`, `libfine.so`), 16 library RELRO non-compliant.
- **Dialog 16 KB:** tidak lagi disebut semata "kosmetik"; dokumentasi resmi menyatakan RELRO
  non-compliance dapat memicu SIGSEGV runtime di perangkat 16 KB (menjadi hipotesis BUG-001).

### Ditambahkan

- `docs/STARTUP_CRASH_ANALYSIS.md`: registri BUG-001, koreksi laporan, kriteria & matriks
  resmi 48 library, baseline startup perangkat fisik, bukti historis crash, matriks
  perbandingan fisik/emulator/BlueStacks, hipotesis, informasi yang diperlukan, rekomendasi.
- `work/verify/compat-official-analysis.json`, `official-check-elf-extracted.txt`,
  `check_elf_alignment.sh`, `extracted-arm64-lib/`.
- Bukti baseline perangkat fisik: `device-startup-baseline.txt`,
  `device-logcat-baseline.txt`, `device-exit-info.txt`, `device-baseline-t0.png`,
  `device-baseline-t60.png`.

### Diverifikasi (Phase 2)

- Perangkat fisik: Xiaomi Redmi Note 5 Pro, Android 15/API 35, arm64-v8a, page size 4096,
  Wireless ADB; identitas diverifikasi sebelum sesi. Aplikasi terpasang `com.woden.celestis`
  3.27.1 (3230), `base.apk` SHA-256 streaming =
  `87100e6481a3c2eed07c94807a823e5dae9a8ee0bf7f7aa546947b8f9e5e9298` (= asset publish),
  signer `49f756b4…`.
- Baseline startup: `am force-stop` (data tetap) + `am start -W`: `Status ok`,
  `LaunchState COLD`, `TotalTime 3396 ms`, `WaitTime 3403 ms`, PID 11202,
  foreground `HomeActivityNew`; observasi ±76 detik stabil; screenshot t0/t60 menunjukkan
  Home + dialog sesi "Your login status is invalid"; tidak ada Java/native crash pada pid
  aplikasi; SIGSEGV logcat hanya `gle.android.gms`.
- 16 KB resmi: 24 library arm64—7 COMPATIBLE (`libadt_ops.so`, `libbarhopper_v3.so`,
  `libmmkv.so`, `libmod.so`, `libnms.so`, `libprotect.so`, `libsigner.so`), 17 INCOMPATIBLE;
  skrip resmi `check_elf_alignment.sh`: 2 UNALIGNED (`libC++_Shared.so`, `libfine.so`);
  `zipalign -c -P 16` tetap lolos; ZIP packaging COMPATIBLE.
- `libC++_Shared.so` dimuat saat startup fisik (`nativeloader ... ok`); proses aplikasi
  membaca properti `qemu.*` (Access denied) — dicatat sebagai hipotesis anti-emulator.
- Tidak ada logcat/tombstone/exit-info emulator/BlueStacks di repo; screenshot emulator
  historis tidak menunjukkan crash.

### Diperbarui

- `AGENTS.md`, `docs/STATUS.md`, `docs/FINDINGS.md`, `docs/ANDROID_COMPATIBILITY.md`,
  `docs/SESSION_HANDOFF.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md`, skill `loklok-mod`.

## 2026-12-22 — Physical device testing & Android 16 KB compatibility assessment

> **Catatan koreksi:** sebagian temuan di entri ini dikoreksi oleh entri Phase 2 di atas
> (instalasi sebenarnya berhasil lalu force close saat startup; kriteria 16 KB resmi
> menghasilkan 7/17 arm64, bukan 24/24). Teks historis dipertahankan untuk jejak audit.

Sesi lanjutan; perubahan belum di-commit; tidak ada emulator dijalankan; tidak ada
instalasi/uninstall/clear data pada perangkat.

### Kebijakan & environment

- Ditetapkan kebijakan **physical-device-only via Wireless ADB** (emulator/AVD/`Pixel_10_Pro`/
  BlueStacks dilarang; tidak ada fallback otomatis) di `AGENTS.md`, skill `loklok-mod`, dan
  dokumen terkait.
- Perangkat fisik terhubung lewat mDNS `_adb-tls-connect._tcp` + `adb connect` setelah
  percobaan pertama timeout. Inventory read-only (serial/IP diredaksi): Xiaomi Redmi Note 5
  Pro (`whyred`), LineageOS Android 15/API 35, primary ABI arm64-v8a, kernel 4.19.325,
  page size **4096**, storage 19G bebas.
- Aplikasi terpasang: `com.woden.celestis` 3.27.1 (3230), `base.apk` 142 912 332 byte
  (cocok asset publish `87100e…`), signer digest prefix `49f756b4…` — tidak kompatibel
  in-place dengan keystore permanen baru `672352f1…`; tidak ada perubahan aplikasi.

### Analisis kompatibilitas 16 KB (read-only)

- Bukti `bug/bug-emulator.png` diverifikasi langsung: dialog `Android App Compatibility`
  16 KB, daftar library arm64 (15 entri terlihat) + overlay `Modded by Kimochimod` dari
  `release.apk` pristine.
- 24/24 library `arm64-v8a` `INCOMPATIBLE`: semua `PT_GNU_RELRO.p_align=1`; `PT_LOAD`
  4096 (2: `libC++_Shared.so`, `libfine.so`), 16384 (16), 65536 (6: `libBugly_Native.so`,
  `libcipherdb.so`, `libconscrypt_jni.so`, `libhyphenate.so`, `libmmkv.so`,
  `libsls_producer.so`). 24/24 v7a juga tidak strict-compatible.
- Packaging `COMPATIBLE`: `extractNativeLibs=true`, 48/48 `.so` deflated, tidak ada stored
  `.so`, `zipalign -c -P 16 -v 4` `Verification successful` untuk kedua APK.
- Perbandingan `release.apk` vs `patched-permanent.apk`: entry beda hanya `classes.dex`,
  dua `libprotect.so`, `META-INF/MANIFEST.MF`, dan signature (`ANDROID.*` → `PK.*`); library
  lain identik byte-per-byte sehingga kompatibilitas 16 KB tidak berubah.
- `apksigner verify release.apk` gagal `ApkFormatException: Malformed ZIP entry:
  res/anim/a0.xml`; `patched-permanent.apk` lolos v1/v2/v3. `aapt2 badging`: minSdk 23,
  targetSdk 35, compileSdk 36, `native-code: arm64-v8a armeabi-v7a` (tidak ada
  `lib/x86`/`lib/x86_64`).
- Kegagalan BlueStacks/emulator: tidak ada log error di repo; kandidat ABI mismatch,
  container malformed, signer conflict, storage — semuanya UNVERIFIED tanpa error aktual;
  16 KB warning bukan bukti gagal-install.

### Ditambahkan / diperbarui

- `docs/ANDROID_COMPATIBILITY.md` (baru): bukti screenshot, inventory perangkat, tabel 24
  library arm64, perbandingan APK, evaluasi faktor kegagalan instalasi, batasan tanpa source,
  rekomendasi.
- `AGENTS.md`, `docs/STATUS.md`, `docs/ENVIRONMENT.md`, `docs/FINDINGS.md`,
  `docs/SESSION_HANDOFF.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md`,
  `docs/TOOLS_AND_SKILLS.md`, skill `loklok-mod`.
- Bukti tersimpan di `work/verify/compat-analysis.json`, `zipalign-patched.txt`,
  `zipalign-release.txt`, `device_app_path.txt`.

## 2026-12-22 — Signing identity permanen baru & kompatibilitas environment

Sesi lanjutan; perubahan belum di-commit.

### Ditambahkan

- Keystore permanen baru di luar repo:
  `~/Library/Application Support/LoklokMod/signing/module.keystore` (PKCS12, alias `pk`,
  RSA 4096, SHA384withRSA, subject `CN=Loklok Mod Signing, O=Loklok Mod Local Dev, C=ID`,
  berlaku 10000 hari 2026-12-22 s/d 2054-05-09, SHA-256 cert
  `67:23:52:F1:6D:4A:45:F1:9B:4F:EB:A9:2C:B6:DF:C4:A2:3A:FC:37:51:9B:5C:F5:D6:4E:42:E5:F5:08:CA:AC`).
- Password acak kuat disimpan hanya di macOS Keychain (service `loklok-mod-signing`,
  account `module.keystore`), tidak pernah ditulis ke repo/log/dokumen.
- Public cert diekspor ke `~/Library/Application Support/LoklokMod/signing/module.cert.pem`.
- Keystore uji lama `work/verify/test.keystore` dipertahankan utuh.

### Diubah

- `scripts/build.sh`: auto-detect Android Studio JBR dan build-tools terbaru (`36.0.0`);
  default keystore permanen di luar repo; password dari macOS Keychain atau `KEYSTORE_PASS`
  env; diteruskan ke `apksigner` lewat `--ks-pass env:LOKLOK_KS_PASS`; menolak saat keystore
  hilang (tidak pernah auto-generate kunci); hapus password hardcoded dan versi
  build-tools hardcoded.
- `.gitignore`: tambah pola `*.keystore`, `*.jks`, `*.p12`, `*.pfx`, `*.pem`, `*.key`,
  `credentials*`, `secrets/`, `.env`, `.env.*`.
- `AGENTS.md`, `docs/STATUS.md`, `docs/ENVIRONMENT.md`, `docs/SESSION_HANDOFF.md`,
  `docs/DECISIONS.md`, `README.md`, `docs/TOOLS_AND_SKILLS.md`, skill `loklok-mod`:
  dokumentasi signing identity baru, fingerprint, backup, batasan instalasi, dan
  auto-deteksi environment (tanpa kredensial privat).

### Diverifikasi

- `keytool -list -v` membaca keystore baru; alias `pk` PrivateKeyEntry, RSA 4096, valid
  2026-12-22 18:56:38 WIB s/d 2054-05-09 18:56:38 WIB, SHA-256 di atas; password diambil
  dari Keychain tanpa dicetak.
- `./scripts/build.sh release.apk work/verify/patched-permanent.apk` tanpa env var:
  memakai JDK JBR dan build-tools 36.0.0; hasil 142 916 404 byte, SHA-256
  `3cbd8370d023e90a8d662924a300de6e6518f3e8b7b6f361597401048487b4e0`; build kedua identik;
  `apksigner verify --verbose` v1/v2/v3 true; signer SHA-256 `672352f1…caac`.
- Uji keystore hilang (`KEYSTORE=/tmp/does-not-exist-loklok.keystore`): script gagal dengan
  pesan jelas, tidak membuat output/keystore baru.
- Keystore asli dinyatakan user tidak tersedia permanen; pencarian lanjutan dihentikan.
  Tidak ada perubahan pada perangkat/aplikasi, `release.apk`, atau logika akses/langganan.

## 2026-12-22 — Take-over & inisialisasi konteks persisten

Sesi Hermes Agent; perubahan belum di-commit.

### Diperbaiki

- `scripts/apply_patches.py`: menambahkan `recompute_dex_header()` sehingga SHA-1
  (offset 12) dan adler32 (offset 8) header `classes.dex` dihitung ulang setelah rename
  string equal-length. Sebelumnya header dibiarkan basi, bertentangan dengan klaim
  `docs/FINDINGS.md`; hasil setelah fix byte-identik dengan `classes.dex` asset publish
  (`sha256 ba9890e5…`).

### Diverifikasi

- `release.apk` diunduh ulang dari rilis `v3.27.1-patched`: 82 002 850 byte, SHA-256
  `bd1af7f0…` (cocok dokumen); dipulihkan ke root repo.
- Asset `com.woden.celestis-3.27.1-patchlab-notoast.apk`: 142 912 332 byte, SHA-256
  `87100e64…` (cocok dokumen).
- Isi asset publish: 5 030 entry; `classes.dex` terpatch; arm64 `libprotect.so` terpatch;
  v7a `libprotect.so` **belum** terpatch; nama entry `META-INF/services` non-ASCII
  ter-mojibake (len 61, flag `0x800`). Koreksi klaim lama "all-ABI kedua patch".
- Build baru dengan `BUILD_TOOLS=36.0.0`, JDK Android Studio JBR, keystore uji
  `work/verify/test.keystore`: 142 908 212 byte, SHA-256
  `7b75542cac1ccb3defb94979c207844a1787961ed661c4cbcf25a2aa487dd64d`; build dua kali
  menghasilkan hash sama; `apksigner verify` v1/v2/v3 true.
- Perbandingan dengan `release.apk`: hanya `classes.dex`, kedua `libprotect.so`, dan
  `META-INF/MANIFEST.MF` (re-sign) yang berbeda isi; entry lain identik.
- Emulator `Pixel_10_Pro` (Android 17/API 37, arm64-v8a, 16KB page size): build baru
  terbuka ke Home tanpa Toast window (0 hit/12 s); `release.apk` pristine memicu Toast
  window (11 hit ≈2,7 s). Dialog kompatibilitas 16KB muncul di keduanya (sistem).
- Screenshot `bug/bug-emulator.png` teridentifikasi sebagai `release.apk` pristine
  (`base.apk` di emulator SHA-256 `bd1af7f0…`), bukan regresi build patch.
- Lingkungan saat ini: Java tidak di `PATH` (pakai JBR OpenJDK 25), build-tools hanya
  36.0.0, `apktool`/`jadx` tidak terpasang, keystore asli tidak ditemukan, file memori
  historis `~/.zcode/...` tidak ada.

### Ditambahkan

- `docs/SESSION_HANDOFF.md`, `docs/CHANGELOG.md`, `docs/DECISIONS.md`,
  `docs/TOOLS_AND_SKILLS.md`.
- Skill Hermes proyek `loklok-mod` (profil default).

### Diperbarui

- `docs/STATUS.md`, `docs/FINDINGS.md`, `docs/ENVIRONMENT.md`, `README.md`,
  `patches/README.md`, `AGENTS.md`.

## 2026-12-04 — Dokumentasi asset rilis

Commit `9245a1d` ("Document APK release assets").

- `AGENTS.md`, `README.md`, `docs/STATUS.md`: mencatat bahwa APK tidak di-commit dan
  didistribusikan sebagai Release asset beserta ukuran & SHA-256.

## 2026-12-04 — Fondasi pipeline & dokumentasi analisis

Commit `f454cc1` ("Add reproducible APK patch pipeline and analysis docs").

- Menambahkan `.gitignore`, `AGENTS.md`, `README.md`, `docs/DEAD-ENDS.md`,
  `docs/ENVIRONMENT.md`, `docs/FINDINGS.md`, `docs/STATUS.md`, `patches/README.md`,
  `scripts/apply_patches.py`, `scripts/rawcopy.py`, `scripts/build.sh`, dan
  `scripts/ondevice/*.sh`.
- Merekam hasil investigasi historis: patch keygate (device 2026-10-07), patch toast arm64
  (device 2026-10-23), penutupan paywall 1080P, daftar dead-end (LSPosed/Zygisk/Frida/TLS
  interception/manifest surgery), serta HOLD auto-tapper (2026-10-25).
