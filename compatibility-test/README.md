# compatibility-test — Phase 5

Proyek Android terisolasi untuk mengisolasi tiga variabel runtime:

1. baseline Android tanpa native library (Variant A),
2. inisialisasi MMKV official (Variant B: 1.2.5; Variant C: 2.5.0),
3. logging native JNI minimal tanpa MMKV (Variant D).

Proyek ini **tidak** memakai library native proprietary dari `release.apk`, tidak mengubah
`com.woden.celestis`, tidak memakai atau mengubah keystore permanen Loklok, dan memiliki
identitas signing development sendiri (`signing/compat-test-dev.keystore`, password hanya di
macOS Keychain `loklok-compat-test-signing` / `compat-test-dev.keystore`).

## Requirements

- Android SDK platform `android-36`, build-tools `36.0.0`
- Android NDK `28.2.13676358`
- CMake `3.22.1`
- Android Studio JBR (OpenJDK 25.0.4.1 di host ini) atau JDK 17+
- Gradle wrapper `9.6.0` (AGP `9.5.3`, built-in Kotlin)
- macOS Keychain item `loklok-compat-test-signing` / `compat-test-dev.keystore`

Build semua variant, verifikasi, dan buat ZIP:

```bash
cd compatibility-test
./scripts/build-all.sh
```

`build-all.sh` tidak pernah memakai keystore Loklok (`module.keystore`) dan gagal keras jika
keystore development khusus compatibility-test atau item Keychain tidak ada. Password tidak
pernah ditulis ke source, script, log, atau ZIP.

## Variants dan Application ID

| Variant | Module | Application ID | Dependency | Output |
|---|---|---|---|---|
| A — Baseline | `:baseline` | `dev.compatibility.baseline` | none | `artifacts/arm64-v8a/baseline.apk` (ABI-independent) |
| B — MMKV Legacy | `:mmkvlegacy` | `dev.compatibility.mmkvlegacy` | `com.tencent:mmkv-static:1.2.5` | `mmkv-1.2.5.apk` (arm64-v8a, x86_64) |
| C — MMKV Latest | `:mmkvLatest` | `dev.compatibility.mmkvlCurrent` | `com.tencent:mmkv:2.5.0` | `mmkv-latest.apk` (arm64-v8a, x86_64) |
| D — Native Logging | `:nativelogging` | `dev.compatibility.nativelogging` | original C++ JNI (`libnativelogging.so`) | `native-logging.apk` (arm64-v8a, x86_64) |

Architecture variants B/C/D share the exact application ID for a variant (required ID) and
therefore are tested sequentially, not installed side-by-side. Variant A/B/C/D have distinct
IDs and can coexist.

## Dependency provenance

- **MMKV 1.2.5 (`com.tencent:mmkv-static:1.2.5`)**: versi ini tidak lagi tersedia di Maven
  Central (`1.2.5` 404); JCenter sekarang redirect ke Maven Central 404. Official Tencent
  wiki menyatakan versi <= 1.2.7 masih di JCenter. Proyek memakai mirror publik JCenter
  Aliyun (`https://maven.aliyun.com/repository/jcenter`) melalui repository content filter.
  AAR SHA-256 `0dd5f429842c5d9ce63cd31aa07c46b1098b2c8f3a72d14b0226f6922b33a318`; SHA-1
  cocok dengan sidecar JCenter `66328f4de13c978eeda75b13a66950e620c72620`; `libmmkv.so`
  arm64 byte-identical dengan library di `release.apk` (SHA-256
  `279bb70adddc9ad5cc2861b3cd951052fccd300a2068f651ada898758dc0c9fc`, Build ID
  `1d4d460b8122bc59765ac014d2cea4a6342c6d14`). Ini bukan ekstraksi dari APK; ini artefak
  official AAR yang direplikasi oleh mirror dan diverifikasi terhadap APK.
- **MMKV terbaru (`com.tencent:mmkv:2.5.0`)**: GitHub release terbaru `v2.5.0`
  (2026-12-17T10:23:24Z) dan Maven Central; AAR SHA-256
  `75665155eacc7cbb2785c07c304b8d1d76156bba03639c82f04f93ba0491689d`. AAR hanya berisi
  64-bit (`arm64-v8a`, `x86_64`); tidak ada 32-bit (didokumentasikan, bukan dibuat-buat).
- **Native logging**: C++ JNI original, NDK 28.2.13676358, CMake 3.22.1, hanya link `log`;
  `JNI_OnLoad` memanggil `__android_log_print`; Kotlin memanggil `System.loadLibrary` dan
  probe JNI.

## Verification

`scripts/verify-and-manifest.py` memeriksa setiap APK: applicationId, version, minSdk/targetSdk,
ABI inventory, native library inventory, apksigner v1/v2/v3, signer cert, ketiadaan/keberadaan
class MMKV sesuai variant, byte-equality library MMKV dengan AAR official, JNI symbols untuk
native logging, dan alignment LOAD native logging. Hasil ada di
`artifacts/build-manifest.json`, `artifacts/SHA256SUMS.txt`, `reports/build-verification.md`.

Phase 6 menambahkan tooling read-only (tidak mengubah APK Phase 5):

```bash
# audit APK + device (serial eksplisit; serial/ID sensitif diredaksi dari laporan)
python3 ../scripts/compat_preflight.py --device --serial <serial> \
  --apk artifacts/arm64-v8a/mmkv-1.2.5.apk --json-out reports/preflight.json

# jalankan APK Phase 5 pada perangkat fisik ARM64 yang terverifikasi (whyred)
python3 scripts/run-physical-tests.py --serial <serial> \
  --out reports/phase6-physical --runs 3 --install
```

`run-physical-tests.py` memverifikasi target (`whyred`, non-emulator, ARM64, page 4096),
hanya menginstal 4 APK uji dengan `--install`, tidak pernah uninstall/clear data/root/Frida,
dan tidak menyentuh `com.woden.celestis`. Laporan runtime belum tersedia jika perangkat
terputus sebelum instalasi.

## Runtime testing

Lihat [TESTING.md](TESTING.md). Pengujian runtime tidak dijalankan secara lokal di emulator;
tidak ada cloud session atau upload APK. APK disiapkan untuk pengujian manual di lingkungan
eksternal yang diizinkan.
