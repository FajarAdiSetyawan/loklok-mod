# PHASE 5 — COMPATIBILITY TEST PROJECT

Dokumen implementasi Phase 5 (2026-12-23). Ringkasan: proyek Android terisolasi
`compatibility-test/` dibuat dari source original dengan Kotlin, C++, JNI, Android NDK,
CMake, Gradle Kotlin DSL, dan dependency MMKV official. Tujuh APK berhasil dibangun,
ditandatangani dengan identitas development khusus, diverifikasi, dan dikemas ke ZIP lokal.
Pengujian runtime belum dijalankan karena tidak ada perangkat fisik terhubung dan emulator/
cloud session dilarang pada host ini.

## 1. Tujuan dan batasan

Tujuan: memisahkan tiga variabel yang muncul pada crash native LambdaTest Phase 4:
logging native (`__android_log_print`/`liblog`), inisialisasi MMKV, dan ARM translation
pada x86_64 runtime.

Batasan yang dipertahankan:

- Tidak mengekstrak, memakai ulang, memodifikasi, atau mendistribusikan library native
  proprietary dari `release.apk`.
- Tidak mengubah `com.woden.celestis` atau `release.apk`.
- Tidak memakai/mengubah keystore produksi Loklok (`module.keystore`) atau keystore uji
  historis `work/verify/test.keystore`.
- Tidak menjalankan emulator/AVD/BlueStacks, tidak memulai sesi cloud, tidak memakai kredit
  cloud, tidak mengunggah APK.
- Tidak root/`su`/`adb root`/Frida/hook; pengujian perangkat hanya Wireless ADB standar dan
  hanya setelah otorisasi.

## 2. Struktur project

```
compatibility-test/
├── settings.gradle.kts
├── build.gradle.kts                 # AGP 9.5.3 (built-in Kotlin)
├── gradle.properties
├── gradlew / gradle/wrapper/
├── core/                            # Android library: UI, runtime, logging, stage persistence
│   └── src/main/java/dev/compatibility/core/
├── baseline/                        # Variant A
├── mmkvlegacy/                      # Variant B (com.tencent:mmkv-static:1.2.5)
├── mmkvLatest/                      # Variant C (com.tencent:mmkv:2.5.0)
├── nativelogging/                   # Variant D (C++ JNI, CMake)
├── scripts/
│   ├── build-all.sh
│   ├── verify-and-manifest.py
│   └── package-artifacts.py
├── artifacts/                       # APK, build-manifest.json, SHA256SUMS.txt, README.md
├── reports/                         # build-verification.*, gradle-build.log, package logs
├── signing/                         # git-ignored; dedicated dev keystore only
├── README.md
├── TESTING.md
└── compatibility-test-phase5-artifacts.zip
```

Project adalah Gradle project terpisah (bukan subproject Gradle repo Loklok), tidak
mengganggu repo/Flutter lain. Source tidak bergantung pada APK asli.

## 3. Toolchain dan konfigurasi

| Item | Nilai pada host ini |
|---|---|
| macOS | 27.3 (26C62), arm64 |
| Android SDK platform | `android-36` (compileSdk 36) |
| targetSdk / minSdk | 35 / 23 |
| Android build-tools | `36.0.0` (`aapt2`, `apksigner`) |
| Android NDK | `28.2.13676358` (dipin di `nativelogging`) |
| CMake | `3.22.1` |
| JDK | Android Studio JBR `OpenJDK 25.0.4.1` (`25.0.4.1+...`) |
| Gradle | wrapper `9.6.0` |
| Android Gradle Plugin | `9.5.3` (built-in Kotlin; plugin `org.jetbrains.kotlin.android` tidak diperlukan/ ditolak AGP 9) |
| Dependency test | JUnit `4.13.2` |
| Signing | development identity khusus `CN=Compatibility Test Dev, O=Compatibility Test, C=ID`, RSA 2048, cert SHA-256 `e57c81d0a7aab08161016cd7435e37f6f911b7d941ade24a7751abd49069bed2`; password hanya di macOS Keychain `loklok-compat-test-signing` / `compat-test-dev.keystore` |

Tidak ada downgrade/penghapusan tool. NDK 30 juga terpasang tetapi proyek memakai NDK
28.2.13676358 untuk konsistensi dengan Phase 4.

## 4. Variant dan implementasi

| Variant | Module | Application ID | Dependency | Perilaku |
|---|---|---|---|---|
| A — Baseline | `:baseline` | `dev.compatibility.baseline` | tidak ada | UI diagnostik + status startup; tanpa MMKV/native |
| B — MMKV Legacy | `:mmkvlegacy` | `dev.compatibility.mmkvlegacy` | `com.tencent:mmkv-static:1.2.5` | `MMKV.initialize(context)`, `MMKV.version()`, `mmkvWithID("compat_diag")`, tulis/baca `compat_token`, verifikasi roundtrip |
| C — MMKV Latest | `:mmkvLatest` | `dev.compatibility.mmkvlCurrent` | `com.tencent:mmkv:2.5.0` | Perilaku identik dengan B; dependency/versi berbeda |
| D — Native Logging | `:nativelogging` | `dev.compatibility.nativelogging` | original C++ JNI `libnativelogging.so` | `System.loadLibrary`, `JNI_OnLoad` memanggil `__android_log_print`, probe JNI mengembalikan arch/pid; tanpa MMKV |

Arsitektur:

- Variant B/C/D punya flavors `arm64` (`arm64-v8a`) dan `x8664` (`x86_64`).
- Variant A tidak punya native library sehingga ABI-independent; hanya satu artifact
  `artifacts/arm64-v8a/baseline.apk` yang mewakili baseline.
- ABI aktual diperiksa dari `aapt2` dan isi ZIP; tidak ada asumsi dukungan ABI.
- B/C/D architecture variants memakai applicationId persis sesuai requirement; arm64 dan
  x86_64 dari logical variant yang sama tidak dapat dipasang bersamaan di satu perangkat
  (harus berurutan/uninstall APK uji, bukan Loklok).
- Aplikasi UI generik di `:core`: menampilkan variant, status berwarna (PASS hijau, FAIL
  merah, INCONCLUSIVE oranye, NOT EXECUTED abu-abu), Android version, API level, supported
  ABIs, primary ABI, process architecture, runtime page size, MMKV version, JNI initialization
  status, storage verification, startup duration, last completed test stage; tombol **Run
  Test Again**, **Copy Diagnostic Report**, **Export Diagnostic Report** (SAF + fallback app
  files), tanpa network/login/analytics/ads.
- Startup test dijalankan dari `Application.onCreate` pada thread bernama `DefaultDispatch`,
  dengan batas tunggu 4000 ms. Setiap tahap ditulis ke Logcat tag `CompatDiag` dan
  SharedPreferences lokal (`commit()`) sebelum operasi native; crash native tidak di-intercept.

## 5. Dependency MMKV dan provenance

### Variant B — MMKV 1.2.5

- Coordinate official: `com.tencent:mmkv-static:1.2.5` (tag GitHub `v1.2.5`, published
  2020-11-13T14:53:52Z).
- **Kendala availability:** Maven Central mengembalikan 404 untuk `1.2.5`; JCenter sekarang
  me-redirect ke Maven Central dan juga 404. Official Tencent wiki menyatakan versi
  <= 1.2.7 masih di JCenter. Proyek memakai mirror publik JCenter Aliyun
  (`https://maven.aliyun.com/repository/jcenter`) melalui content filter untuk
  `com.tencent:mmkv-static` saja; versi tidak disubstitusi.
- **Authenticity verification (VERIFIED):** AAR SHA-256
  `0dd5f429842c5d9ce63cd31aa07c46b1098b2c8f3a72d14b0226f6922b33a318`; SHA-1 cocok dengan
  sidecar JCenter `66328f4de13c978eeda75b13a66950e620c72620`; AAR POM
  groupId `com.tencent`, artifactId `mmkv-static`, version `1.2.5`. `libmmkv.so` arm64 di
  AAR byte-identical dengan `libmmkv.so` arm64 di `release.apk` (SHA-256
  `279bb70adddc9ad5cc2861b3cd951052fccd300a2068f651ada898758dc0c9fc`, Build ID
  `1d4d460b8122bc59765ac014d2cea4a6342c6d14`). Ini membuktikan AAR/mirror tersebut membawa
  binary official yang sama dengan yang ada di APK asli, bukan hasil ekstraksi APK.
- AAR memiliki 5 ABI (`arm64-v8a`, `armeabi`, `armeabi-v7a`, `x86`, `x86_64`); proyek hanya
  mengemas arm64-v8a atau x86_64 sesuai flavor. Old x86_64 library LOAD alignment 4096
  (dicatat; arm64 65536). Aplikasi memakai binary AAR **tanpa strip** (AGP `keepDebugSymbols`)
  sehingga byte-identical dengan AAR; verifikasi membuktikan packaged `libmmkv.so` == AAR.

### Variant C — MMKV 2.5.0

- Release stable terbaru official: GitHub `v2.5.0` published 2026-12-17T10:23:24Z; Maven
  Central `com.tencent:mmkv:2.5.0`; AAR SHA-256
  `75665155eacc7cbb2785c07c304b8d1d76156bba03639c82f04f93ba0491689d`.
- AAR hanya berisi `arm64-v8a` dan `x86_64` (dukungan 64-bit saja); tidak ada library 32-bit
  yang dibuat-buat. `libmmkv.so` arm64 1 155 504 byte (Build ID
  `97b735538c4757abfcf1d0661fe8bccc0ff16872`), x86_64 1 138 984 byte (Build ID
  `bf8012bf404cde192ae4724d4b880be15f6a4fbd`); keduanya LOAD alignment 16384.
- Packaged library byte-identical dengan AAR official.

### Variant D — Native logging

- C++ original: `nativelogging.cpp` + `CMakeLists.txt`, NDK 28.2.13676358, CMake 3.22.1,
  `ANDROID_STL=c++_static`, link `log`; `JNI_OnLoad` menulis log informational lewat
  `__android_log_print` (tag `CompatDiag`) dan mengembalikan `JNI_VERSION_1_6`; `probe`
  mengembalikan arch compile-time/pid.
- Symbol JNI terverifikasi di kedua APK: `JNI_OnLoad` dan
  `Java_dev_compatibility_nativelogging_NativeBridge_probe`. `libnativelogging.so` hanya
  NEEDED `liblog.so`/`libm.so`/`libdl.so`/`libc.so`, LOAD alignment 16384.

## 6. Artifact final (VERIFIED)

Diambil dari `artifacts/build-manifest.json` (generated 2026-12-23T03:10:30Z, build final
setelah `versionNameSuffix -x86_64`):

| File | Application ID | ABI | Ukuran (byte) | SHA-256 | Signing |
|---|---|---|---:|---|---|
| `arm64-v8a/baseline.apk` | `dev.compatibility.baseline` | ABI-independent | 661 691 | `9945eaf229318a846827fafce4f8779d90a467a6b283693a9840cd1e8b0f6bc1` | v1/v2/v3 true |
| `arm64-v8a/mmkv-1.2.5.apk` | `dev.compatibility.mmkvlegacy` | arm64-v8a | 1 237 806 | `04b7001f6a19f17f3c7ca54fc264efc0d1f0bbc0181dd8a6cdac880c22644967` | v1/v2/v3 true |
| `x86_64/mmkv-1.2.5.apk` | `dev.compatibility.mmkvlegacy` | x86_64 | 1 279 002 | `743833b68731dd790708483bc464ec3129a55c03f93ff615049a1d173c388f3e` | v1/v2/v3 true |
| `arm64-v8a/mmkv-latest.apk` | `dev.compatibility.mmkvlCurrent` | arm64-v8a | 1 853 091 | `ff65c85f321e88916af4b6aa34eebc18afe3fa0781e48ef1d7c1486e9bdd99de` | v1/v2/v3 true |
| `x86_64/mmkv-latest.apk` | `dev.compatibility.mmkvlCurrent` | x86_64 | 1 836 560 | `e994f064c24ba7a466d85e4c08fdc87c213fc2dc44f3e8851d6c931614ed223b` | v1/v2/v3 true |
| `arm64-v8a/native-logging.apk` | `dev.compatibility.nativelogging` | arm64-v8a | 682 563 | `622ef492977f9f96bac5c89e7c1a9367acb57b80ae1168fe2392aeb49fac147d` | v1/v2/v3 true |
| `x86_64/native-logging.apk` | `dev.compatibility.nativelogging` | x86_64 | 682 542 | `e7b08b343531d841387cb0c351ad7099ede4216806e6abc36b9b2ae4999499c2` | v1/v2/v3 true |

Catatan: nilai timestamp manifest dan hash artifact final akan diperbarui otomatis oleh
`scripts/build-all.sh`; angka tabel adalah hasil build final saat dokumen ini dibuat.
Semua APK: `apksigner verify` v1/v2/v3 true, single signer development; `v3.1/v4 false`.
`versionName` x86_64 sekarang `1.0-x86_64`; arm64 `1.0-arm64`; baseline `1.0`.
ABI/native inventory diverifikasi: baseline/native-logging tanpa MMKV class; B/C memuat
`libmmkv.so` satu ABI saja; D memuat `libnativelogging.so` satu ABI saja; tidak ada library
tak terduga.

## 7. Build, unit test, dan static analysis

Perintah final:

```bash
cd compatibility-test
./scripts/build-all.sh
```

Hasil final:

- Gradle build semua module/flavor: **BUILD SUCCESSFUL** (`:baseline:assembleRelease`,
  `:mmkvlegacy:assembleRelease`, `:mmkvLatest:assembleRelease`,
  `:nativelogging:assembleRelease`).
- Unit test JVM: **3 test, 0 failure, 0 error, 0 skipped** (`TestChecksTest` di `:core`).
- Lint: **0 error, 47 warning** (warning non-fatal antara lain icon/application label/
  localization dan metadata; tidak ada error). `lintVital` release berjalan.
- Verifikasi otomatis `scripts/verify-and-manifest.py`: 7/7 APK lolos
  packageId/minSdk/targetSdk/ABI/native inventory/signing/native symbol/byte-equality.
- ZIP lokal: `compatibility-test/compatibility-test-phase5-artifacts.zip`, ukuran
  5 866 454 byte, SHA-256
  `c8e9134d067c91f95f78609e341800aaefdbc43da69a6ac2751725a1acc7f2d3`; isi 7 APK,
  `artifacts/build-manifest.json`, `SHA256SUMS.txt`, `README.md`, `TESTING.md`,
  `artifacts/README.md`, `reports/build-verification.md`; tidak berisi keystore/password.
- Artefak build: `artifacts/build-manifest.json`, `artifacts/SHA256SUMS.txt`,
  `reports/build-verification.md`, `reports/gradle-build.log`.

## 8. Pengujian runtime

**Tidak dijalankan pada Phase 5 build ini.** Alasan:

- `adb devices -l` kosong dan `adb mdns services` tidak menemukan service; tidak ada
  perangkat fisik terhubung saat pemeriksaan.
- Tidak ada otorisasi eksplisit untuk instalasi APK baru ke perangkat; tidak ada uninstall/
  clear data/instalasi yang dilakukan.
- Emulator/cloud session/upload dilarang; tidak ada yang dijalankan.
- Tidak ada screenshot UI runtime yang bisa diverifikasi di host ini; verifikasi UI bersifat
  static/build/unit/lint. APK disiapkan untuk manual testing di lingkungan eksternal.

**Physical device (jika nanti terhubung dan diizinkan):** lihat `compatibility-test/TESTING.md`;
cek `whyred`, Wireless ADB, install APK arm64 satu per satu, buka UI, catat status/warna,
Logcat tag `CompatDiag`, `dumpsys activity exit-info`, screenshot; jangan uninstall/clear
`com.woden.celestis`; jangan root/`su`/Frida/hook.

**LambdaTest/Windows (manual, eksternal):** uji arm64 dan x86_64 sesuai urutan di
`compatibility-test/TESTING.md`; bandingkan baseline, MMKV 1.2.5, MMKV 2.5.0, native logging;
catat SIGILL/UndefinedInsnThunk, log `JNI_ONLOAD`, exit-info, guest ABI/translator. Jangan
memakai kredit cloud/upload APK dari host ini.

## 9. Matriks interpretasi

| Skenario | Baseline | MMKV 1.2.5 | MMKV latest | Native logging | Interpretasi |
|---|---|---|---|---|---|
| A | PASS | FAIL | PASS | — (boleh PASS) | Kemungkinan isu compatibility spesifik versi 1.2.5 |
| B | PASS | FAIL | FAIL | FAIL | Kemungkinan isu native runtime/translasi bersama, termasuk `liblog`/translator |
| C | PASS fisik ARM64; ARM64 FAIL di x86_64 translation; x86_64 native PASS | PASS/FAIL sesuai | PASS/FAIL sesuai | PASS/FAIL sesuai | Bukti kuat cross-architecture translation compatibility |
| D | Semua PASS | PASS | PASS | PASS | Kegagalan asli mungkin bergantung interaksi runtime spesifik aplikasi lain; bukan MMKV/logging absolut |

Jangan mengklaim causation dari satu test tak terkontrol; ulangi minimal 3 cold start per
kombinasi dan simpan report/screenshot/logcat.

## 10. Kendala teknis yang ditemukan

1. **MMKV 1.2.5 tidak tersedia di Maven Central/JCenter langsung** (404); mirror JCenter
   Aliyun dipakai dan diverifikasi checksum + byte-identical library terhadap APK asli.
2. **AGP 9.5.3 built-in Kotlin** menolak plugin `org.jetbrains.kotlin.android`; plugin
   dihapus, konfigurasi memakai built-in Kotlin AGP.
3. **AGP strip library lama** mengubah section header `libmmkv.so` 1.2.5; `keepDebugSymbols`
   ditambahkan agar packaged library byte-identical dengan AAR (penting untuk replikasi
   binary asli).
4. **MMKV 2.5.0 hanya 64-bit**; x86/armeabi tidak tersedia dan tidak dibuat.
5. **MMKV 1.2.5 x86_64 LOAD alignment 4096** (arm64 65536); varian x86_64 lama tidak strict
   16 KB, dicatat sebagai keterbatasan dependency lama; jangan disamakan dengan arm64/
   native-logging yang 16384. Ini bukan target patch; hanya observasi.
6. **Perangkat fisik tidak terhubung** saat Phase 5; pengujian runtime belum dijalankan.
7. **Lint warnings** 47 non-fatal (icon/label/locale/metadata); 0 error.
8. **Tidak ada test runtime UI** terverifikasi secara visual; build/static/unit lulus.

## 11. Rekomendasi Phase 6

1. Hubungkan perangkat fisik `whyred` via Wireless ADB dan minta/menggunakan otorisasi
   instalasi; jalankan urutan `TESTING.md`: baseline -> native logging -> MMKV latest ->
   MMKV 1.2.5 (arm64), tiga cold start + Run Test Again, simpan screenshot/logcat/export
   report.
2. Lanjutkan manual testing LambdaTest/Windows pada lingkungan eksternal yang diizinkan;
   utamakan kombinasi arm64-v8a di x86_64 translation dan x86_64 native; kumpulkan guest
   ABI/translator/exit-info.
3. Interpretasikan dengan matriks; jika Scenario C terkonfirmasi, perkuat laporan upstream
   Phase 4 dengan APK uji independent (bukan aplikasi asli) dan hasil logcat.
4. Jangan ubah APK Loklok, jangan klaim BUG-001/002 selesai hanya dari build test belum
   dijalankan; jangan commit/push tanpa izin.

## 12. Phase 6 update (2026-12-23)

- **Bukti baru dari user (USER_CONFIRMED, log tidak disertakan di repo):** aplikasi
  diagnostik **MMKV 1.2.5 x86_64 lulus di LambdaTest** meskipun ada 16 KB compatibility
  warning. Ini menunjukkan binary MMKV 1.2.5 x86_64 native berjalan di lingkungan tersebut;
  **bukan** bukti ARM translation benar. Variant arm64-v8a yang ditranslasi tetap unverified.
- **Tooling baru/Phase 6:** `scripts/compat_preflight.py` (audit read-only APK + device;
  unit test 12/12), `compatibility-test/scripts/run-physical-tests.py` (harness 3 cold start
  untuk 4 APK arm64 Phase 5; belum selesai dijalankan), `scripts/build.sh` kini memakai
  `zipalign -P 16` dan menjalankan preflight read-only. Detail: `docs/NATIVE_CRASH_ANALYSIS.md`
  bagian 10B dan `docs/DECISIONS.md` D-028/D-029.
- **Perangkat fisik:** koneksi Wireless ADB sempat terdeteksi (`whyred`, Android 15, arm64,
  page 4096, `ro.kernel.qemu` kosong, `com.woden.celestis` terpasang; package uji belum ada).
  Saat instalasi APK Phase 5 dimulai, perangkat terputus (`device not found`; `adb devices`/
  mDNS kosong). **Tidak ada APK uji terinstal**, tidak ada uninstall/clear data/root/Frida;
  laporan: `compatibility-test/reports/phase6-device-check.txt`. Pengujian runtime perangkat
  fisik untuk variant Phase 5 tetap **pending/blocked**.
- **Preflight artifact:** `compatibility-test/reports/phase6-preflight.{json,md,log}` —
  release/patched: ARM-only, 17 library arm64 noncompliant 16 KB, zip alignment PASS,
  x86_64 memerlukan ARM translation; x86_64/mmkv-1.2.5.apk: 1 library LOAD 4096 (warning);
  variant lain 16 KB PASS; semua APK `apksigner` v1/v2/v3 true (release.apk tidak lolos
  signing verification).
- Ringkasan: `BUILD/STATIC VERIFIED` untuk tooling; **tidak ada perubahan pada APK/asli**;
  runtime belum diverifikasi; tetap `BLOCKED_BY_MISSING_SOURCE` / `BLOCKED_BY_EXTERNAL_RUNTIME`.
