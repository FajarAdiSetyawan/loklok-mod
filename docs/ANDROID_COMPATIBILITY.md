# ANDROID COMPATIBILITY

Penilaian kompatibilitas read-only untuk `com.woden.celestis` v3.27.1 (Loklok), termasuk
bukti `bug/bug-emulator.png`, pengujian perangkat fisik via Wireless ADB, analisis 16 KB
memory page size, dan startup crash Windows (BUG-001) vs warning 16 KB (BUG-002). Dokumen
ini diperbarui **2026-12-22 (Phase 3)**.

> **Koreksi penting (Phase 2):** versi sebelumnya (19:08 WIB) salah mengklaim (a) instalasi
> gagal di BlueStacks/emulator — perilaku yang dilaporkan user sebenarnya adalah instalasi
> **berhasil**, splash screen tampil, lalu **force close saat startup**; dan (b) 24/24
> library arm64 INCOMPATIBLE karena `PT_GNU_RELRO.p_align=1` — menurut kriteria resmi
> Android, `p_align=1` bukan kriteria gagal. Validasi ulang menghasilkan **7/24 COMPATIBLE,
> 17/24 INCOMPATIBLE** untuk arm64-v8a dan **4/24 COMPATIBLE, 20/24 INCOMPATIBLE** untuk
> armeabi-v7a. Catatan lama dipertahankan sebagai riwayat koreksi. Detail BUG-001, matriks
> lengkap 48 library, dan baseline perangkat fisik ada di
> [STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md).

Tidak ada APK asli yang diubah, tidak ada aplikasi yang di-uninstall/di-clear datanya, dan
tidak ada emulator/AVD/BlueStacks yang dijalankan pada sesi ini.

## 1. Ringkasan eksekutif (terkoreksi)

- **Wireless ADB:** perangkat fisik terhubung. Xiaomi Redmi Note 5 Pro (`whyred`),
  LineageOS Android 15 / API 35, primary ABI `arm64-v8a`, kernel 4.19.325, **page size 4096
  byte**. Serial/IP diredaksi.
- **Aplikasi terpasang:** `com.woden.celestis` 3.27.1 (3230); `base.apk` 142 912 332 byte,
  SHA-256 **`87100e6481a3c2eed07c94807a823e5dae9a8ee0bf7f7aa546947b8f9e5e9298`** (diverifikasi
  langsung dari perangkat) = asset publish `87100e…`; signer digest prefix `49f756b4…`.
  Signer berbeda dari keystore permanen baru (`672352f1…caac`); update in-place tidak bisa
  tanpa uninstall (tidak dilakukan).
- **Startup perangkat fisik (baseline):** COLD `Status ok`, `TotalTime 3396 ms`, Home
  `HomeActivityNew`, PID stabil >76 detik; tidak ada Java/native crash pada proses aplikasi.
  Dialog login invalid yang muncul adalah dialog sesi/network aplikasi, bukan crash.
- **BUG-001 — Windows Emulator Startup Force Close (HIGH, OPEN, root cause UNCONFIRMED,
  USER_CONFIRMED):** Windows AMD x86_64 emulators (Android Studio Emulator, BlueStacks,
  others) install successfully, splash displays, then immediately force close; same APK
  works on macOS M4 ARM64 emulator and physical ARM64 device. Guest ABI/API/page size
  Windows unknown; no Windows logcat/tombstone/exit-info yet. Lihat
  [STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md) dan
  [WINDOWS_DIAGNOSTICS.md](WINDOWS_DIAGNOSTICS.md).
- **Environment A macOS M4 (USER_CONFIRMED):** Android Studio Emulator `Pixel_10_Pro`,
  ARM64, Android 17/API 37, 16 KB → aplikasi berjalan normal; warning 16 KB PRESENT.
- **BUG-002 — Android 16 KB Native Library Compatibility Warning (MEDIUM, OPEN):** warning
  pada 16 KB image; isu terpisah dari BUG-001 dan tidak diasumsikan menyebabkan BUG-001.
- **Phase 4 — LambdaTest (Environment D, VERIFIED runtime):** `bug/lambdatest-crash.txt`
  membuktikan host x86_64, guest arm64, Android 17/API 37, image `sdk_gphone16k_x86_64`,
  page 16384, translator Berberis; tiga crash native konsisten (SIGILL SI_QUEUE;
  `berberis::UndefinedInsnThunk` → `liblog __android_log_print` dari `libmmkv JNI_OnLoad`).
  `libmmkv.so arm64` COMPATIBLE 16 KB; crash bukan SIGSEGV RELRO. Detail:
  [NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md).
- **Screenshot `bug/bug-emulator.png`:** dialog sistem `Android App Compatibility` 16 KB
  pada emulator 16 KB; overlay `Modded by Kimochimod` karena screenshot berasal dari
  `release.apk` pristine. Screenshot menunjukkan UI aplikasi, bukan crash log/tombstone.
- **16 KB resmi (terkoreksi):** `arm64-v8a` **7 COMPATIBLE / 17 INCOMPATIBLE** (2 LOAD
  `<16 KB`: `libC++_Shared.so`, `libfine.so`; 16 RELRO non-compliant termasuk
  `libC++_Shared.so`); `armeabi-v7a` **4/20**. `assets/ijm_lib` (8 payload) compliant by
  ELF. Packaging ZIP **COMPATIBLE**: `extractNativeLibs=true`, 48/48 `.so` deflated,
  `zipalign -c -P 16 -v 4` lolos untuk `release.apk` dan `patched-permanent.apk`.
- **Perbandingan APK:** isi data hanya berbeda pada `classes.dex`, dua `libprotect.so`,
  `META-INF/MANIFEST.MF`; signature lama `ANDROID.RSA/SF` diganti `PK.RSA/SF`. Semua library
  native lain identik byte-per-byte; status 16 KB shared library sama untuk kedua APK.

## 2. Bukti screenshot `bug/bug-emulator.png`

File: `bug/bug-emulator.png` (605 216 byte, diambil 2026-12-22 18:27 WIB pada emulator
`Pixel_10_Pro`, arm64-v8a, Android 17/API 37, image `google_apis_playstore_ps16k`, 16 KB
page size). Yang terlihat:

- Judul dialog: `Android App Compatibility`
- Pesan: *"This app isn't 16 KB compatible. LOAD segment and RELRO segment alignment checks
  failed. This app will be run using page size compatible mode. For best compatibility,
  please recompile the application with 16 KB support. For more information, see
  https://developer.android.com/16kb-page-size"*
- Subjudul daftar: *"The following libraries are not 16 KB aligned:"*
- 15 entri terlihat (daftar dapat digulir):
  - `lib/arm64-v8a/libapplovin-native-crash-reporter.so : Unknown error`
  - `lib/arm64-v8a/libC++_Shared.so : LOAD segment not aligned`
  - `lib/arm64-v8a/libadt_ops.so : Unknown error`
  - `lib/arm64-v8a/libsls_producer.so : RELRO segment not aligned`
  - `lib/arm64-v8a/libsigner.so : Unknown error`
  - `lib/arm64-v8a/libapminsightb.so : Unknown error`
  - `lib/arm64-v8a/libfile_lock_pgl.so : Unknown error`
  - `lib/arm64-v8a/libbarhopper_v3.so : Unknown error`
  - `lib/arm64-v8a/libbuffer_pgl.so : Unknown error`
  - `lib/arm64-v8a/libsurface_util_jni.so : Unknown error`
  - `lib/arm64-v8a/libmod.so : Unknown error`
  - `lib/arm64-v8a/libmmkv.so : Unknown error`
  - `lib/arm64-v8a/libconscrypt_jni.so : RELRO segment not aligned`
  - `lib/arm64-v8a/libhyphenate.so : RELRO segment not aligned`
  - `lib/arm64-v8a/libBugly_Native.so : RELRO` (terpotong di tepi bawah dialog)
- Tombol: `OK`, `Don't Show Again`
- Overlay/toast: `Modded by Kimochimod` (ikon ungu `LOKLON`), petunjuk screenshot diambil
  saat `release.apk` pristine terpasang.

Catatan: screenshot sistem emulator masih mencantumkan 24 library, termasuk 7 library yang
lolos kriteria resmi Android (`libadt_ops.so`, `libbarhopper_v3.so`, `libmmkv.so`,
`libmod.so`, `libnms.so`, `libprotect.so`, `libsigner.so`) dengan label `Unknown error`.
Perbedaan ini dicatat sebagai perilaku/klasifikasi dialog emulator yang belum terjelaskan
(`INCONCLUSIVE`); klasifikasi resmi di dokumen ini mengikuti halaman dokumentasi Android
`page-sizes`. Screenshot bukan bukti crash: tidak ada stack trace/tombstone di dalamnya.

## 3. Perangkat fisik, Wireless ADB, dan baseline startup

**Status koneksi:** terhubung via mDNS `_adb-tls-connect._tcp` + `adb connect` (percobaan
pertama timeout saat perangkat tidak merespons; percobaan ulang berhasil). Semua perintah
memakai serial target eksplisit dan diverifikasi bukan emulator (`ro.kernel.qemu` kosong,
`ro.hardware=qcom`, `ro.product.device=whyred`). Serial/IP **diredaksi**.

| Item | Nilai |
|---|---|
| Manufacturer / model | Xiaomi Redmi Note 5 Pro |
| Device / board | `whyred` / `sdm660` |
| Android / API | 15 / 35 (`lineage_whyred-userdebug 15 BP1A.250305.020.T2 eng.arijit release-keys`) |
| Security patch | 2025-03-05 |
| Primary ABI / supported | `arm64-v8a` / `arm64-v8a, armeabi-v7a, armeabi` |
| Kernel | 4.19.325 aarch64 |
| Memory page size | **4096 byte** |
| Root | dilaporkan user rooted; tidak dipakai untuk assessment ini |
| Storage `/data` | 21G total, 1.9G terpakai, 19G bebas |
| App terpasang | `com.woden.celestis` 3.27.1 (3230), minSdk 23, targetSdk 35 |
| Installed `base.apk` | 142 912 332 byte; SHA-256 `87100e…` (streaming hash verified) |
| Installed signing | `apkSigningVersion=3`; signatures digest prefix `49f756b4…` |
| Signing compatibility | **tidak kompatibel in-place** dengan keystore permanen baru `672352f1…caac` |
| Installed times | firstInstallTime = lastUpdateTime = 2026-10-24 20:53:49 |

**Baseline startup non-destruktif (2026-12-22, VERIFIED):**

- `am force-stop com.woden.celestis` (hanya menghentikan proses; data tidak dihapus), lalu
  cold start `am start -W -n com.woden.celestis/.module_home.HomeActivityNew`:
  `Status: ok`, `LaunchState: COLD`, `TotalTime: 3396`, `WaitTime: 3403`, PID `11202`,
  foreground `HomeActivityNew`.
- Observasi 19:15:08–19:16:24 WIB (±76 detik, polling 5 detik): PID 11202 tetap, foreground
  activity Home, screenshot t=0 dan t≈60 detik menampilkan Home dengan dialog *"Your login
  status is invalid. Please log in again."* (dialog sesi, bukan crash).
- Logcat pid 11202: tidak ada `FATAL EXCEPTION`, `AndroidRuntime`, `SIGSEGV`, `SIGABRT`,
  `UnsatisfiedLinkError`, `ExceptionInInitializerError`, ANR, atau process death.
  Exception non-fatal: `LoadedApk` ClassNotFoundException `androidx.core.app.CoreComponentFactory`;
  `IdentifierManager` ClassNotFoundException `com.android.id.impl.IdProviderImpl`;
  `FlashHttpException`/`VIPDiscountHelper`; `Access denied finding property "qemu.*"`.
  SIGSEGV di logcat berasal dari `gle.android.gms` (Google Play Services), bukan aplikasi.
- Bukti: `work/verify/device-startup-baseline.txt`, `device-logcat-baseline.txt`,
  `device-exit-info.txt`, `device-baseline-t0.png`, `device-baseline-t60.png`.

Karena aplikasi terpasang memakai signer berbeda dari keystore permanen baru, sesuai aturan
safety **tidak ada instalasi yang dicoba/dilakukan**; uninstall/clear data dilarang tanpa
izin eksplisit user.

## 4. Penilaian kompatibilitas 16 KB — kriteria resmi (terkoreksi)

Sumber: https://developer.android.com/guide/practices/page-sizes (diakses 2026-12-22;
last updated 2026-12-09). Metode read-only: parser program header ELF dari payload APK,
skrip resmi `check_elf_alignment.sh`, `aapt2 dump badging`/`xmltree`, `zipalign -c -P 16 -v
4`, `apksigner verify --verbose --print-certs`, bukti screenshot/dialog emulator. Data
mentah: `work/verify/compat-official-analysis.json`,
`work/verify/official-check-elf-extracted.txt`, `work/verify/compat-analysis.json`,
`work/verify/zipalign-*.txt`.

### 4.1 Kriteria resmi

1. **PT_LOAD:** semua segmen `PT_LOAD` harus `p_align >= 0x4000` (16 KB). `2**13`, `2**12`,
   atau lebih kecil → UNALIGNED.
2. **RELRO:** `PT_GNU_RELRO` compliant jika salah satu: tidak ada RELRO; atau
   `(RELRO.VirtAddr + RELRO.MemSiz) % 0x4000 == 0`; atau RELRO mengisi seluruh sisa LOAD
   segment (`LOAD.VirtAddr + LOAD.MemSiz == RELRO.VirtAddr + RELRO.MemSiz`). `p_align = 1`
   pada RELRO **bukan** alasan gagal.
3. **RELRO non-compliant** (RELRO berakhir tidak aligned dan data writable mengikuti di LOAD
   segment yang sama) dapat memicu **SIGSEGV** saat runtime di perangkat 16 KB.
4. **ZIP packaging:** shared library uncompressed harus 16 KB ZIP-aligned; APK ini memakai
   compressed libraries (`extractNativeLibs=true`) dan `zipalign -P 16` lolos.

### 4.2 Hasil koreksi

| ABI | Total | COMPATIBLE | INCOMPATIBLE | LOAD <16 KB | RELRO non-compliant |
|---|---:|---:|---:|---|---|
| `arm64-v8a` | 24 | **7** | **17** | 2: `libC++_Shared.so`, `libfine.so` | 16 (termasuk `libC++_Shared.so`) |
| `armeabi-v7a` | 24 | **4** | **20** | 9 | 17 |
| `assets/ijm_lib` | 8 | 8 (by ELF criteria) | 0 | 0 | 0 |

**arm64-v8a COMPATIBLE (7):** `libadt_ops.so`, `libbarhopper_v3.so`, `libmmkv.so`,
`libmod.so`, `libnms.so`, `libprotect.so`, `libsigner.so`.

**arm64-v8a INCOMPATIBLE (17):** `libBugly_Native.so`, `libC++_Shared.so`,
`libapminsighta.so`, `libapminsightb.so`, `libapplovin-native-crash-reporter.so`,
`libbuffer_pgl.so`, `libcipherdb.so`, `libconscrypt_jni.so`, `libfile_lock_pgl.so`,
`libfine.so`, `libhyphenate.so`, `libimage_processing_util_jni.so`, `libpglarmor.so`,
`libsls_producer.so`, `libsurface_util_jni.so`, `libtt_ugen_layout.so`, `libyyeva.so`.

**armeabi-v7a COMPATIBLE (4):** `libbuffer.so`, `libfile_lock.so`, `libmod.so`,
`libprotect.so`; INCOMPATIBLE (20): sisanya (daftar lengkap di matriks
[STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md)).

Matriks lengkap 24+24 library (ukuran, `LOAD p_align`, RELRO end mod 0x4000, RELRO end =
LOAD end, status, tindakan) ada di bagian 3.3–3.4
[STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md). Klasifikasi tindakan:
**REQUIRES_SOURCE_REBUILD** untuk `libC++_Shared.so` (NDK runtime; dapat dibangun ulang);
**REQUIRES_VENDOR_UPDATE** untuk library closed-source/SDK (termasuk packer `libprotect.so`,
`libmod.so`, `libcipherdb.so`, `libsigner.so`). Tidak ada library yang diubah.

### 4.3 Perbedaan dari assessment sebelumnya

| Library / grup | Assessment lama (salah) | Assessment terkoreksi |
|---|---|---|
| Semua 24 library arm64 | INCOMPATIBLE karena RELRO `p_align=1` | 7 COMPATIBLE; 17 INCOMPATIBLE (2 LOAD <16 KB + 15 RELRO-only) |
| 7 library: `libadt_ops.so`, `libbarhopper_v3.so`, `libmmkv.so`, `libmod.so`, `libnms.so`, `libprotect.so`, `libsigner.so` | INCOMPATIBLE | **COMPATIBLE** (RELRO end 16 KB aligned atau LOAD/RELRO boundary memenuhi syarat) |
| `libmmkv.so` | INCOMPATIBLE | **COMPATIBLE** (RELRO end 0 mod 0x4000) |
| v7a | 24/24 INCOMPATIBLE | 4 COMPATIBLE, 20 INCOMPATIBLE |
| `assets/ijm_lib` | dicatat belum selaras | 8/8 COMPLIANT menurut kriteria ELF resmi |
| Dialog emulator | dianggap bukti semua 24 gagal | bukti historis warning sistem; tetap mencantumkan 24 termasuk 7 yang officially compliant → dicatat INCONCLUSIVE, tidak menggeser klasifikasi resmi |

### 4.4 Packaging

- `extractNativeLibs=true`; 48/48 `.so` di `lib/` deflated; tidak ada `.so` stored.
- `zipalign -c -P 16 -v 4` → `Verification successful` untuk `release.apk` dan
  `work/verify/patched-permanent.apk`.
- `zipalign` build script saat ini `-p -f 4`; disarankan upgrade ke `-P 16 -f 4` untuk
  masa depan, tetapi packaging saat ini **COMPATIBLE**.

## 5. Perbandingan `release.apk` vs `work/verify/patched-permanent.apk`

| Item | `release.apk` | `patched-permanent.apk` |
|---|---|---|
| Ukuran | 82 002 850 | 142 916 404 |
| SHA-256 | `bd1af7f0…6547f` | `3cbd8370…487b4e0` |
| Entry ZIP | 5 030 | 5 030 |
| `package`/versi | `com.woden.celestis` 3.27.1 (3230) | sama |
| minSdk/targetSdk/compileSdk | 23 / 35 / 36 | sama |
| `native-code` | `arm64-v8a`, `armeabi-v7a` | sama |
| `lib/` `.so` | 24 arm64 + 24 v7a, semua deflated | sama |
| `zipalign -c -P 16` | lolos | lolos |
| `apksigner verify` | **gagal** `Malformed ZIP entry: res/anim/a0.xml` | **lolos**: v1/v2/v3 true, v4 false |
| Signer | key publish lama | `CN=Loklok Mod Signing…`, SHA-256 `672352f1…caac` |

Perbedaan isi: `classes.dex`, `lib/arm64-v8a/libprotect.so`, `lib/armeabi-v7a/libprotect.so`,
`META-INF/MANIFEST.MF`; signature `ANDROID.*` → `PK.*`. Semua library native lain identik;
alignment ELF `libprotect.so` tidak berubah oleh rename 1 byte. Status 16 KB shared library
**sama** untuk kedua APK (7 compatible/17 incompatible arm64). Ingat: build yang terpasang
di perangkat fisik adalah `87100e…` (publish lama), bukan `3cbd8370…`; jangan asumsikan
ketiga build berperilaku runtime identik.

## 6. Startup crash Windows (BUG-001) dan warning 16 KB (BUG-002) — Phase 3

Perilaku terkonfirmasi:

- **BUG-001 — Windows Emulator Startup Force Close** (HIGH, OPEN, root cause UNCONFIRMED):
  Windows AMD x86_64 dengan Android Studio Emulator, BlueStacks, dan emulator lain:
  instalasi **berhasil**, splash screen tampil, lalu **langsung force close saat startup**;
  semua emulator Windows yang diuji user menunjukkan gejala sama. Guest ABI/API/page size
  Windows **UNKNOWN**; belum ada logcat/tombstone/exit-info Windows.
- **Environment A macOS M4** (USER_CONFIRMED): Apple Silicon M4, Android Studio Emulator
  `Pixel_10_Pro`, Android 17/API 37, ARM64, page size 16 KB → instalasi/splash/startup
  **SUCCESS**, aplikasi berfungsi; warning 16 KB PRESENT; force close NO.
- **APK yang sama** diuji di macOS M4 dan Windows AMD (USER_CONFIRMED); jangan bertanya
  ulang soal APK berbeda. SHA-256 kedua instalasi belum diverifikasi independen.
- **BUG-002 — Android 16 KB Native Library Compatibility Warning** (MEDIUM, OPEN): warning
  16 KB; aplikasi tetap berfungsi di macOS M4 16 KB. Isu dipisah permanen dari BUG-001;
  jangan mengasumsikan BUG-002 menyebabkan BUG-001; jangan prioritaskan remediasi 16 KB
  tanpa bukti keterkaitan.
- **Phase 4 — LambdaTest (VERIFIED runtime):** Environment D host x86_64/guest arm64,
  Android 17/API 37, page 16384, translator `libndk_translation.so` Berberis. Tiga proses
  (4342/4437/4519) crash dengan `SIGILL SI_QUEUE`; host `libc raise` → `UndefinedInsnThunk`
  → `/memfd:exec`; guest `liblog __android_log_print` → `libmmkv JNI_OnLoad+948`.
  `libmmkv.so` Build ID `1d4d…` cocok `release.apk`; `libmmkv.so arm64` COMPATIBLE 16 KB;
  crash SIGILL translator, bukan RELRO. Detail: [NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md).

Analisis lengkap, hipotesis berurutan, matriks tiga lingkungan, dan checklist Windows ada di
[STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md) dan
[WINDOWS_DIAGNOSTICS.md](WINDOWS_DIAGNOSTICS.md). Ringkas:

- **Native inventory:** 56 `.so` total — 24 `lib/arm64-v8a` + 24 `lib/armeabi-v7a` + 0
  `lib/x86`/`lib/x86_64` + 8 payload packer `assets/ijm_lib` (`arm64-v8a`, `armeabi`,
  `x86`, `x86_64` × `libexec.so`/`libexecmain.so`). Host AMD x86_64 tidak otomatis berarti
  guest ABI x86_64; guest ABI harus diukur.
- **Hipotesis prioritas:** (1) cross-architecture/guest ABI & ARM translation (HYPOTHESIS);
  (2) native loading/runtime compatibility (HYPOTHESIS); (3) Android runtime environment
  differences (INCONCLUSIVE); (4) BUG-002/RELRO (RULED_OUT sebagai penjelasan umum karena
  macOS M4 16 KB berfungsi; HYPOTHESIS hanya bila Windows page 16 KB + SIGSEGV terbukti);
  (5) anti-emulator `qemu.*` (HYPOTHESIS rendah; akses properti bukan bukti terminasi);
  (6) build/signer (RULED_OUT untuk A vs B); (7) process termination/OOM (INCONCLUSIVE);
  (8) Java/SDK exception (INCONCLUSIVE).
- Root cause BUG-001 **UNCONFIRMED**; bukti runtime Windows diperlukan.

## 7. Penyebab terverifikasi vs dugaan

**Terverifikasi (bukti langsung):**
1. Perangkat fisik Xiaomi Redmi Note 5 Pro, Android 15/API 35, arm64-v8a, page size 4096,
   Wireless ADB; aplikasi 3.27.1 terpasang, `base.apk` 142 912 332 byte SHA-256 `87100e…`,
   signer `49f756b4…`.
2. Baseline startup fisik: COLD `Status ok`, 3 396 ms, Home, PID 11202 stabil >76 detik;
   tidak ada Java/native crash pada pid aplikasi; SIGSEGV logcat hanya `gle.android.gms`.
3. 16 KB kriteria resmi: arm64 7 COMPATIBLE / 17 INCOMPATIBLE; v7a 4/20; `assets/ijm_lib`
   8/8 compliant; 2 library arm64 LOAD <16 KB (`libC++_Shared.so`, `libfine.so`); 16 library
   arm64 RELRO non-compliant (termasuk `libC++_Shared.so`).
4. Packaging ZIP lolos `zipalign -c -P 16`; `extractNativeLibs=true`; 48/48 `.so` deflated.
5. `release.apk` malformed untuk `apksigner`; `patched-permanent.apk` v1/v2/v3 true;
   perbedaan isi hanya entry mod/manifest/signature.
6. 56 `.so`: 24 arm64 + 24 v7a di `lib/`, 0 x86/x86_64 di `lib/`; 8 payload packer di
   `assets/ijm_lib` (arm64-v8a, armeabi, x86, x86_64).
7. Aplikasi terpasang di perangkat fisik memakai signer lama `49f756b4…`, berbeda dari
   keystore permanen baru `672352f1…`; update in-place tidak bisa.
8. `bug/bug-emulator.png` adalah dialog 16 KB + overlay mod di atas UI; bukan crash log.
9. Tidak ada artefak logcat/tombstone/exit-info crash Windows di repo.
10. **USER_CONFIRMED:** macOS M4 ARM64 emulator 16 KB dengan APK yang sama → berfungsi
    (warning 16 KB PRESENT); Windows AMD x86_64 emulator → install sukses, splash tampil,
    langsung force close; APK yang sama dipakai di keduanya.

**Dugaan / belum terverifikasi (HYPOTHESIS/INCONCLUSIVE):**
1. Cross-architecture/guest ABI & ARM translation di Windows — perlu `abilist*`/native
   bridge/logcat; instalasi sukses mengimplikasikan ada mekanisme penerimaan ABI.
2. Native runtime/loading failure (UnsatisfiedLinkError/linker/SIGSEGV/SIGABRT/SIGILL) —
   perlu logcat/tombstone; jangan menuduh library spesifik tanpa backtrace.
3. Android runtime environment/API/engine/page size differences — perlu device-info.
4. Anti-emulator deteksi via properti `qemu.*` — hipotesis rendah, bukan bukti terminasi.
5. Perbedaan build/signer — RULED_OUT sebagai penjelasan A vs B (APK sama).
6. Process termination sistem/OOM/emulator — perlu `exit-info`/events logcat.
7. RELRO/16 KB — RULED_OUT sebagai penjelasan umum; HYPOTHESIS terbatas hanya bila Windows
   page size 16 KB dan ada SIGSEGV pada library non-compliant.

## 8. Rekomendasi

1. **Kumpulkan bukti BUG-001 terlebih dahulu** sesuai `docs/WINDOWS_DIAGNOSTICS.md`:
   environment, `device-info.txt` (guest ABI/abilist/native bridge, API, page size), hash
   APK, startup logcat, crash logcat, `exit-info`, dropbox crash records. Jangan menjalankan
   emulator/BlueStacks di host Mac ini.
2. Analisis logcat berdasarkan kategori: `UnsatisfiedLinkError`/linker → H2/ABI;
   `Fatal signal 4/6/11` + backtrace → native/translation; `FATAL EXCEPTION` → Java/SDK;
   `exit-info` reason/signal → process termination; page size 16384 + RELRO crash → BUG-002
   correlation hanya bila terbukti.
3. Jangan menuduh library spesifik tanpa bukti runtime; jangan menambah x86 binary tanpa
   source; jangan bypass integrity/security.
4. **BUG-002:** jangan prioritaskan remediasi 16 KB sampai ada kaitan bukti dengan BUG-001;
   tetap OPEN/MEDIUM terpisah. Perbaikan memerlukan rebuild source (NDK/flag 16 KB + RELRO)
   dan update vendor/packer; jangan mengedit header ELF atau menyembunyikan warning.
5. **Packaging:** pertahankan `zipalign -P 16 -f 4`; jangan ubah `extractNativeLibs` tanpa
   verifikasi ulang.
6. **Perangkat fisik:** jangan uninstall/clear data/ganti APK tanpa izin eksplisit user;
   baseline sehat dengan `87100e…` tidak perlu diulang tanpa alasan baru.
7. **Kebijakan:** physical-device-only via Wireless ADB; jangan jalankan emulator/AVD/
   BlueStacks di Mac.

## 9. Batasan teknis tanpa source code

- Library `.so` pihak ketiga/packer tidak memiliki source di repo; perbaikan alignment/ABI
  hanya lewat rebuild/relink dari source atau update vendor; patch byte mod tidak mengubah
  alignment atau menambah dukungan x86/x86_64.
- `release.apk` terproteksi iJiami; tidak ada app dex asli untuk dianalisis; manifest
  terproteksi.
- Perangkat fisik yang tersedia ber-page-size 4096; validasi runtime 16 KB hanya dari bukti
  emulator macOS M4 (USER_CONFIRMED) + analisis ELF offline.
- Log crash Windows tidak tersedia; BUG-001 belum dapat diklasifikasikan sebagai Java
  exception/native crash/linker failure/translation failure/process termination tanpa bukti.
- Host architecture ≠ guest ABI; guest ABI Windows belum diukur.
- Perbedaan perilaku antar artefak/build belum dipetakan; namun untuk discrepansi macOS vs
  Windows user mengonfirmasi APK yang sama sehingga perbedaan build/signer dideprioritaskan.

## 10. Status & referensi

- Status perangkat fisik: terhubung, baseline read-only selesai, aplikasi tetap utuh, tidak
  ada perubahan data/APK.
- Status bug: **BUG-001 HIGH/OPEN/root cause Windows UNCONFIRMED** (LambdaTest related
  reproducible environment dengan mekanisme native crash VERIFIED); **BUG-002 MEDIUM/OPEN**
  (terpisah; `libmmkv.so arm64` COMPATIBLE; bukan RELRO crash ini).
- Bukti mentah: `work/verify/compat-official-analysis.json`,
  `work/verify/official-check-elf-extracted.txt`, `work/verify/compat-analysis.json`,
  `work/verify/zipalign-patched.txt`, `work/verify/zipalign-release.txt`,
  `work/verify/device-startup-baseline.txt`, `work/verify/device-logcat-baseline.txt`,
  `work/verify/device-exit-info.txt`, `work/verify/device-baseline-t0.png`,
  `work/verify/device-baseline-t60.png`.
- Screenshot: `bug/bug-emulator.png`.
- Dokumen terkait: [STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md),
  [NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md),
  [WINDOWS_DIAGNOSTICS.md](WINDOWS_DIAGNOSTICS.md), `docs/STATUS.md`, `docs/FINDINGS.md`,
  `docs/ENVIRONMENT.md`, `docs/SESSION_HANDOFF.md`.
