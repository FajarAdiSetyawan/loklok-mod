# STARTUP CRASH ANALYSIS

Analisis startup crash dan kompatibilitas aplikasi `com.woden.celestis` v3.27.1 (Loklok).
Dimulai Phase 2 (**2026-12-22 19:13 WIB**), diperbarui Phase 3 (**2026-12-22, mulai
19:27 WIB**), dan **Phase 4 (2026-12-23)** setelah bukti crash native LambdaTest tersedia
(`bug/lambdatest-crash.txt`). Analisis mendalam crash native ada di
[NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md). Semua pemeriksaan lokal read-only;
tidak ada emulator/AVD/BlueStacks/cloud session yang dijalankan atau diunggah; tidak ada
instalasi, uninstall, clear data, atau perubahan APK.

## 1. Registri bug (Phase 3)

### BUG-001 — Windows Emulator Startup Force Close

| Field | Nilai |
|---|---|
| ID | **BUG-001** |
| Judul | **Windows Emulator Startup Force Close** |
| Prioritas | **HIGH** |
| Status | **OPEN**; root cause Windows **UNCONFIRMED** |
| Root cause | Windows: **UNCONFIRMED**; LambdaTest: mekanisme langsung **VERIFIED** (translator Berberis `UndefinedInsnThunk` → SIGILL saat translated guest entry `liblog __android_log_print` dipanggil `libmmkv JNI_OnLoad`), penyebab opcode persis **INCONCLUSIVE** |
| Deskripsi | Aplikasi berhasil di-install dan splash screen tampil, lalu proses berhenti/force close saat startup pada emulator Android yang di-host Windows. APK yang sama berjalan normal di Android Emulator macOS Apple Silicon M4 dan dilaporkan berjalan di perangkat fisik ARM64. |
| Lingkungan terkait | Environment B (Windows AMD x86_64): Android Studio Emulator, BlueStacks, MEmu/emulator lain; semua menunjukkan gejala sama. **Environment D (LambdaTest)**: x86_64 runtime + ARM64 guest, Android 17/API 37, image `sdk_gphone16k_x86_64`, page 16 KB, native bridge `libndk_translation.so` Berberis → crash native berulang 3 proses (PID 4342/4437/4519), SIGILL SI_QUEUE; bukti ada di `bug/lambdatest-crash.txt`. |
| Bukti status | Windows: perilaku **USER_CONFIRMED**; logcat/tombstone/exit-info Windows **belum ada**; root cause Windows **UNCONFIRMED**. LambdaTest: **VERIFIED** tiga tombstone native + exit-info. Jangan menyalin root cause LambdaTest ke Windows tanpa bukti Windows. |
| APK | **APK yang sama** diuji di macOS M4 dan Windows AMD (**USER_CONFIRMED**); jangan bertanya ulang apakah APK berbeda. SHA-256 belum diverifikasi independen untuk kedua lingkungan tersebut; jangan mengasumsikan nilai tertentu. LambdaTest: hash APK tidak tersedia di log; Build ID `libmmkv.so` (`1d4d…`) cocok dengan library di `release.apk` tetapi bukan bukti SHA-256 APK identik. |
| Lingkungan guest Windows | Guest ABI, API level, memory page size, image/engine: **UNKNOWN** — lihat `docs/WINDOWS_DIAGNOSTICS.md` |

Kriteria bukti minimum untuk menaikkan status: logcat startup Windows, `dumpsys activity
exit-info`, tombstone/crash records, guest ABI/abilist/native bridge, page size, Android
API, versi emulator, dan SHA-256 APK. Lihat `docs/WINDOWS_DIAGNOSTICS.md`.

### BUG-002 — Android 16 KB Compatibility Warning

| Field | Nilai |
|---|---|
| ID | **BUG-002** |
| Judul | **Android 16 KB Native Library Compatibility Warning** |
| Prioritas | **MEDIUM** |
| Status | **OPEN** |
| Deskripsi | Android menampilkan native library compatibility warning pada system image 16 KB. Aplikasi tetap berfungsi pada Android Emulator macOS M4 16 KB yang diuji. |
| Hubungan dengan BUG-001 | **Isu terpisah.** Jangan mengasumsikan BUG-002 menyebabkan BUG-001. Jangan memprioritaskan remediasi BUG-002 sebelum ada bukti tambahan yang menghubungkannya. Bukti LambdaTest (Phase 4): page 16384 tetapi crash adalah SIGILL translator (`UndefinedInsnThunk`), bukan SIGSEGV RELRO; `libmmkv.so arm64` COMPATIBLE; mekanisme BUG-002 tidak terbukti menyebabkan crash ini. |
| Bukti | macOS M4 (Android 17/API 37, ARM64, 16 KB) menampilkan warning dan aplikasi berjalan normal; perangkat fisik 4096 byte berjalan normal tanpa warning 16 KB. Detail matriks 48 library ada di bagian 3. |

**Pemisahan permanen:** BUG-001 = terminasi startup khusus emulator Windows (root cause
UNCONFIRMED); BUG-002 = warning kompatibilitas 16 KB yang tidak menghalangi aplikasi berjalan
di macOS M4 16 KB. Keduanya memiliki status, prioritas, dan jalur investigasi terpisah.

## 2. Koreksi terhadap kesimpulan Phase 2

Phase 2 (sebelum ada informasi lingkungan macOS/Windows yang baru) mengandung asumsi yang
sekarang dikoreksi dengan bukti **USER_CONFIRMED**:

| Klaim/asumsi Phase 2 | Status | Koreksi Phase 3 |
|---|---|---|
| Startup crash terjadi pada “emulator” secara umum, terutama dicurigai RELRO 16 KB pada emulator 16 KB | **SUPERSEDED / OUTDATED** | macOS M4 Android Emulator (ARM64, Android 17/API 37, 16 KB) berhasil menjalankan aplikasi dengan APK yang sama; warning 16 KB tetap muncul tetapi aplikasi berfungsi. Crash startup hanya dilaporkan pada emulator yang di-host Windows AMD x86_64. Relro/16 KB bukan penjelasan umum; dipisah menjadi BUG-002. |
| APK yang diuji di emulator/BlueStacks belum diketahui; perbedaan build/signer dipertimbangkan | **SUPERSEDED** | User mengonfirmasi **APK yang sama** diuji di macOS M4 dan Windows AMD (USER_CONFIRMED). Perbedaan build/signer dideprioritaskan sebagai penjelasan discrepansi macOS vs Windows. Jangan bertanya ulang soal perbedaan APK. |
| Akses properti `qemu.*` oleh aplikasi dicurigai sebagai jalur anti-emulator yang menghentikan aplikasi | **DIDEPRIORITASKAN / BUKAN BUKTI** | Akses properti sistem biasa; bukan bukti aplikasi sengaja berhenti. macOS emulator juga merupakan lingkungan QEMU dan aplikasi berjalan normal; properti `qemu.*` juga dibaca di perangkat fisik. Hanya relevan bila log Windows menunjukkan pemeriksaan/exit spesifik aplikasi. |
| BUG-001 dan warning 16 KB dibahas dalam satu alur | **DIKOREKSI** | Dipisah permanen menjadi **BUG-001 (Windows Emulator Startup Force Close, HIGH)** dan **BUG-002 (Android 16 KB Compatibility Warning, MEDIUM)**. BUG-002 tidak diasumsikan menyebabkan BUG-001. |
| Instalasi gagal di BlueStacks/emulator (Phase 1) | **TETAP SALAH / SUDAH DIKOREKSI** | Instalasi berhasil di semua lingkungan; gejala adalah startup force close pada Windows (BUG-001). Koreksi Phase 2 ini tetap berlaku. |
| 24/24 library arm64 INCOMPATIBLE karena `PT_GNU_RELRO.p_align=1` (Phase 1) | **TETAP SALAH / SUDAH DIKOREKSI** | 7/24 arm64 COMPATIBLE, 17/24 INCOMPATIBLE; v7a 4/20; `assets/ijm_lib` 8/8 compliant (kriteria resmi; lihat bagian 3). |

Koreksi Phase 3 diterapkan ke `AGENTS.md`, `docs/STATUS.md`, `docs/FINDINGS.md`,
`docs/ENVIRONMENT.md`, `docs/ANDROID_COMPATIBILITY.md`, `docs/SESSION_HANDOFF.md`,
`docs/CHANGELOG.md`, `docs/DECISIONS.md`, `docs/TOOLS_AND_SKILLS.md`, `docs/WINDOWS_DIAGNOSTICS.md`,
dan skill `loklok-mod`. Catatan historis Phase 1/2 dipertahankan sebagai jejak audit.

## 3. Validasi ulang kompatibilitas 16 KB (kriteria resmi)

Sumber resmi: **https://developer.android.com/guide/practices/page-sizes** (diakses
2026-12-22; last updated 2026-12-09).

### 3.1 Kriteria resmi yang dipakai

1. **PT_LOAD alignment:** semua segmen `PT_LOAD` harus memiliki `p_align >= 2**14` (16384 /
   0x4000). Nilai `2**13` (8192), `2**12` (4096), atau lebih kecil → **UNALIGNED** untuk
   16 KB. Skrip resmi `check_elf_alignment.sh` memeriksa `LOAD` pertama (`align 2**14` ke
   atas = ALIGNED).
2. **RELRO compliance:** `PT_GNU_RELRO` dianggap **COMPLIANT** jika **salah satu** kondisi
   berikut terpenuhi:
   - tidak ada segmen `GNU_RELRO`; **atau**
   - alamat akhir RELRO 16 KB-aligned: `(RELRO.VirtAddr + RELRO.MemSiz) % 0x4000 == 0`; **atau**
   - tidak ada data writable setelah RELRO dalam LOAD segment yang sama:
     `LOAD.VirtAddr + LOAD.MemSiz == RELRO.VirtAddr + RELRO.MemSiz` (RELRO mengisi seluruh
     sisa LOAD segment).
   `PT_GNU_RELRO.p_align = 1` **tidak dengan sendirinya** membuat library tidak kompatibel
   (contoh resmi 2 dan 4 memang memakai `Align 0x1` dan tetap compliant).
3. **Konsekuensi RELRO non-compliant:** linker 16 KB membulatkan proteksi read-only ke batas
   halaman 16 KB; data writable di sisa halaman yang sama menjadi read-only dan dapat
   memicu **SIGSEGV** saat ditulis.
4. **ZIP packaging:** APK dengan shared library uncompressed harus 16 KB ZIP-aligned;
   alternatifnya gunakan compressed shared libraries (seperti APK ini). `zipalign -v -c -P
   16 4 APK` harus `Verification successful`.

Evaluasi dilakukan dengan parser ELF read-only dari payload APK (program header, `PT_LOAD`,
`PT_GNU_RELRO`, vaddr/memsz/align). Hasil mentah: `work/verify/compat-official-analysis.json`.
Skrip resmi dijalankan pada 24 library arm64 hasil ekstraksi dan melaporkan 2 UNALIGNED
(`libC++_Shared.so`, `libfine.so`) dan 22 ALIGNED (sesuai kolom `PT_LOAD`) — output:
`work/verify/official-check-elf-extracted.txt`.

### 3.2 Ringkasan hasil koreksi

| ABI | Total | COMPATIBLE | INCOMPATIBLE | LOAD <16 KB | RELRO non-compliant | Catatan |
|---|---:|---:|---:|---|---|---|
| `arm64-v8a` | 24 | **7** | **17** | 2 (`libC++_Shared.so`, `libfine.so`) | 16 (termasuk `libC++_Shared.so`) | Union LOAD ∪ RELRO = 17; 7 libs compliant keduanya |
| `armeabi-v7a` | 24 | **4** | **20** | 9 | 17 | 16 KB pada dasarnya requirement 64-bit; v7a dicatat informatif |
| `assets/ijm_lib` (8 payload) | 8 | 8 (by ELF) | 0 | 0 | 0 | RELRO end aligned / occupies whole LOAD; bukan library JNI `lib/` |
| Packaging ZIP | — | **COMPATIBLE** | — | — | — | semua 48 `.so` deflated; `extractNativeLibs=true`; `zipalign -P 16` lolos `release.apk` dan `patched-permanent.apk` |

**7 library arm64-v8a yang COMPATIBLE (reklasifikasi dari INCOMPATIBLE):**
`libadt_ops.so`, `libbarhopper_v3.so`, `libmmkv.so`, `libmod.so`, `libnms.so`,
`libprotect.so`, `libsigner.so`.

Catatan penting: dialog emulator 16 KB (`bug/bug-emulator.png`) tetap menampilkan 24 library
(termasuk 7 library yang lolos kriteria resmi) dengan label `Unknown error` untuk 7 library
tersebut. Ini adalah perilaku/klasifikasi sistem emulator Android 17 yang perlu
diperlakukan sebagai bukti terpisah (`HISTORICAL` / `INCONCLUSIVE`); klasifikasi
COMPATIBLE/INCOMPATIBLE di dokumen ini mengikuti kriteria resmi Android. Kemungkinan
aplikasi masuk 16 KB backcompat mode karena adanya library dengan LOAD 4 KB
(`libC++_Shared.so`, `libfine.so`) sesuai dokumentasi; detail perilaku dialog emulator
tidak dijadikan dasar klaim tambahan.

### 3.3 Matriks terkoreksi — `arm64-v8a` (24 library)

Kolom: ukuran, `PT_LOAD p_align`, akhir RELRO mod 0x4000, apakah akhir RELRO = akhir
containing LOAD, status resmi, dan tindakan.

| Library | Ukuran | LOAD `p_align` | RELRO end `% 0x4000` | RELRO end = LOAD end | Status | Tindakan |
|---|---:|---|---:|---|---|---|
| `libBugly_Native.so` | 195 200 | 65536, 65536 | 12288 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libC++_Shared.so` | 21 288 | 4096, 4096, 4096 | 8192 | False | INCOMPATIBLE | REQUIRES_SOURCE_REBUILD |
| `libadt_ops.so` | 156 976 | 16384, 16384 | 0 | False | **COMPATIBLE** | — |
| `libapminsighta.so` | 102 256 | 16384, 16384, 16384 | 4096 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libapminsightb.so` | 124 352 | 16384, 16384, 16384 | 8192 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libapplovin-native-crash-reporter.so` | 860 200 | 16384, 16384, 16384 | 8192 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libbarhopper_v3.so` | 4 946 720 | 16384, 16384, 16384 | 0 | True | **COMPATIBLE** | — |
| `libbuffer_pgl.so` | 9 000 | 16384, 16384 | 8192 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libcipherdb.so` | 3 542 840 | 65536, 65536 | 4096 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libconscrypt_jni.so` | 2 128 224 | 65536, 65536 | 4096 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libfile_lock_pgl.so` | 6 312 | 16384, 16384 | 8192 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libfine.so` | 76 520 | 4096, 4096, 4096 | 0 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE (LOAD <16 KB) |
| `libhyphenate.so` | 8 653 480 | 65536, 65536 | 12288 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libimage_processing_util_jni.so` | 29 008 | 16384, 16384, 16384 | 12288 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libmmkv.so` | 544 072 | 65536, 65536 | 0 | False | **COMPATIBLE** | — |
| `libmod.so` | 268 672 | 16384, 16384, 16384 | 0 | False | **COMPATIBLE** | — |
| `libnms.so` | 296 712 | 16384, 16384, 16384 | 0 | False | **COMPATIBLE** | — |
| `libpglarmor.so` | 68 600 | 16384, 16384, 16384 | 4096 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libprotect.so` | 615 272 | 16384, 16384, 16384 | 0 | False | **COMPATIBLE** | — |
| `libsigner.so` | 945 120 | 16384, 16384, 16384 | 0 | False | **COMPATIBLE** | — |
| `libsls_producer.so` | 174 016 | 65536, 65536 | 8192 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libsurface_util_jni.so` | 4 832 | 16384, 16384 | 4096 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libtt_ugen_layout.so` | 440 672 | 16384, 16384, 16384 | 12288 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |
| `libyyeva.so` | 496 784 | 16384, 16384, 16384 | 4096 | False | INCOMPATIBLE | REQUIRES_VENDOR_UPDATE |

### 3.4 Matriks terkoreksi — `armeabi-v7a` (24 library)

Catatan: requirement 16 KB Google Play/Android resmi menyasar library 64-bit
(`arm64-v8a`/`x86_64`); tabel ini tetap disediakan untuk kelengkapan inventaris. Semua
nilai `PT_LOAD` 4096 atau 16384; status dihitung dengan kriteria yang sama.

| Library | Ukuran | LOAD `p_align` | RELRO end `% 0x4000` | Status |
|---|---:|---|---:|---|
| `libBugly_Native.so` | 182 320 | 4096, 4096 | 4096 | INCOMPATIBLE |
| `libC++_Shared.so` | 19 988 | 4096, 4096, 4096 | 8192 | INCOMPATIBLE |
| `libapminsighta.so` | 85 512 | 16384 x3 | 4096 | INCOMPATIBLE |
| `libapminsightb.so` | 100 368 | 16384 x3 | 4096 | INCOMPATIBLE |
| `libapplovin-native-crash-reporter.so` | 500 664 | 16384 x3 | 8192 | INCOMPATIBLE |
| `libbarhopper_v3.so` | 3 244 440 | 4096 x3 | 12288 (RELRO = whole LOAD) | INCOMPATIBLE (LOAD <16 KB) |
| `libbuffer.so` | 18 000 | 16384, 16384 | 0 | **COMPATIBLE** |
| `libcipherdb.so` | 2 655 388 | 4096, 4096 | 12288 | INCOMPATIBLE |
| `libconscrypt_jni.so` | 1 275 900 | 4096, 4096 | 12288 | INCOMPATIBLE |
| `libfile_lock.so` | 18 000 | 16384, 16384 | 0 | **COMPATIBLE** |
| `libfine.so` | 60 100 | 4096, 4096, 4096 | 0 | INCOMPATIBLE (LOAD <16 KB) |
| `libhyphenate.so` | 6 256 544 | 4096, 4096 | 12288 | INCOMPATIBLE |
| `libimage_processing_util_jni.so` | 20 380 | 16384 x3 | 4096 | INCOMPATIBLE |
| `libmmkv.so` | 325 828 | 4096, 4096 | 0 | INCOMPATIBLE (LOAD <16 KB) |
| `libmod.so` | 143 772 | 16384 x3 | 0 | **COMPATIBLE** |
| `libnms.so` | 190 216 | 16384 x3 | 8192 | INCOMPATIBLE |
| `libpglarmor.so` | 45 660 | 16384 x3 | 12288 | INCOMPATIBLE |
| `libprotect.so` | 487 152 | 16384 x3 | 0 | **COMPATIBLE** |
| `libsigner.so` | 896 300 | 16384 x3 | 4096 | INCOMPATIBLE |
| `libsls_producer.so` | 116 320 | 4096, 4096 | 4096 | INCOMPATIBLE |
| `libsurface_util_jni.so` | 3 440 | 16384, 16384 | 4096 | INCOMPATIBLE |
| `libtobEmbedPagEncrypt.so` | 5 792 | 16384 x3 | 4096 | INCOMPATIBLE |
| `libtt_ugen_layout.so` | 222 336 | 16384 x3 | 8192 | INCOMPATIBLE |
| `libyyeva.so` | 305 248 | 16384 x3 | 12288 | INCOMPATIBLE |

### 3.5 Dampak untuk BUG-002 dan korelasi dengan BUG-001

`libC++_Shared.so` (INCOMPATIBLE: LOAD 4 KB + RELRO non-compliant) terlihat dimuat oleh
aplikasi saat startup di perangkat fisik: logcat pid 11202 mencatat `nativeloader: Load ...
/lib/arm64/libC++_Shared.so ...: ok`. Dokumentasi resmi memperingatkan RELRO non-compliance
dapat memicu SIGSEGV saat data writable di halaman yang sama ditulis pada perangkat 16 KB.

Namun Phase 3 mengoreksi bobot hipotesis: user mengonfirmasi bahwa **Android Emulator macOS
M4 ARM64 dengan system image 16 KB menampilkan warning ini tetapi aplikasi tetap berjalan
normal dengan APK yang sama**. Jadi ketidakpatuhan 16 KB saja tidak cukup untuk menjelaskan
BUG-001; warning/RELRO dipisahkan sebagai **BUG-002**. Untuk Windows, halaman memori guest
belum diketahui: bila 4096 byte, mekanisme 16 KB tidak berlaku; bila 16384 byte dan ada
SIGSEGV pada library non-compliant, hubungan tetap perlu bukti log/tombstone. Jangan
memprioritaskan remediasi BUG-002 sampai bukti tersebut ada.

## 4. Baseline startup perangkat fisik (non-destruktif)

Identitas diverifikasi sebelum sesi: `adb -s <target eksplisit>`, `ro.kernel.qemu` kosong,
`ro.product.device=whyred`, `ro.product.model=Redmi Note 5 Pro`, Android 15/API 35,
arm64-v8a, page size 4096, Wireless ADB. Root tidak dipakai; tidak ada instrumentation.

### 4.1 Aplikasi terpasang

| Item | Nilai |
|---|---|
| Package / versi | `com.woden.celestis` 3.27.1, versionCode 3230, minSdk 23, targetSdk 35 |
| APK terpasang | `base.apk` 142 912 332 byte; SHA-256 **`87100e6481a3c2eed07c94807a823e5dae9a8ee0bf7f7aa546947b8f9e5e9298`** (diverifikasi dengan streaming `exec-out cat` + SHA-256) = asset publish `87100e…` |
| Signer | `apkSigningVersion=3`; digest prefix `49f756b4…` (signer lama, bukan keystore baru `672352f1…`) |
| Data aplikasi | Aplikasi yang sudah ada; tidak di-uninstall, tidak di-clear, tidak diganti |

### 4.2 Cold start

Perintah: `am force-stop com.woden.celestis` (menghentikan proses; data tetap; exit-info
mencatat `reason=10 USER REQUESTED, subreason=21 FORCE STOP`), `logcat -c`, lalu
`am start -W -n com.woden.celestis/.module_home.HomeActivityNew`.

```
Status: ok
LaunchState: COLD
Activity: com.woden.celestis/.module_home.HomeActivityNew
TotalTime: 3396
WaitTime: 3403
```

Setelah start: PID `11202`, `topResumedActivity=ActivityRecord{… com.woden.celestis/
.module_home.HomeActivityNew}`. Startup berhasil ±**3,4 detik**.

### 4.3 Observasi stabilitas ≥60 detik

Observasi 19:15:08–19:16:24 WIB (**±76 detik**, polling tiap 5 detik; bukti lengkap
`work/verify/device-startup-baseline.txt`):

- PID `11202` tetap sama sepanjang observasi (tidak ada restart/crash).
- `topResumedActivity` tetap `com.woden.celestis/.module_home.HomeActivityNew` pada
  sampling yang terbaca (beberapa sampling kosong saat layar/keyguard; PID tetap hidup).
- Screenshot t=0 (`work/verify/device-baseline-t0.png`) dan t≈60s
  (`work/verify/device-baseline-t60.png`) sama-sama menampilkan Home aplikasi Loklok dengan
  dialog *"Your login status is invalid. Please log in again."* (tombol `Cancel` /
  `Sign In/Sign Up`). Dialog ini adalah sesi/login aplikasi (server/akun), bukan crash;
  proses tetap berjalan dan UI tetap foreground.
- `dumpsys activity exit-info com.woden.celestis`: exit terbaru adalah force stop yang
  dilakukan sesi ini (2026-12-22 19:14:58, USER REQUESTED/FORCE STOP); tidak ada exit baru
  setelah startup/observasi.

### 4.4 Logcat aplikasi (pid 11202)

`work/verify/device-logcat-baseline.txt` (5 489 baris; logcat dibersihkan sebelum start):

- **Tidak ada** untuk pid 11202: `FATAL EXCEPTION`, `AndroidRuntime` crash, `SIGSEGV`,
  `SIGABRT`, `UnsatisfiedLinkError`, `ExceptionInInitializerError`, `Fatal signal`, ANR,
  atau `Process com.woden.celestis died`.
- Exception non-fatal yang tercatat dan tidak menghentikan aplikasi:
  - `LoadedApk: java.lang.ClassNotFoundException: Didn't find class
    "androidx.core.app.CoreComponentFactory"` (fallback class loading; app lanjut).
  - `IdentifierManager: java.lang.ClassNotFoundException:
    com.android.id.impl.IdProviderImpl` (provider OAID opsional tidak ada; app lanjut).
  - `com.woden.celestis.net.FlashHttpException` / `VIPDiscountHelper` (error jaringan/
    inisialisasi fitur diskon; stack trace obfuscated; app lanjut).
  - `Access denied finding property "qemu.hw.mainkeys"`, `vendor.qemu.timezone`,
    `vendor.qemu.vport.bluetooth`, `vendor.qemu.sf.fake_camera`,
    `vendor.qemu.dev.bootcomplete`, `vendor.qemu.vport.modem`, `qemu.sf.lcd_density`
    (dibaca oleh proses aplikasi pid 11202, terjadi 2 rangkaian pada 19:15:03 dan
    19:15:09; properti emulator tidak tersedia/ditolak di perangkat fisik).
  - `perf_hint: PowerHAL is not supported`, `cutils-trace` (non-fatal lingkungan).
- **Native crash yang ada di logcat adalah proses lain, bukan aplikasi:**
  `gle.android.gms` (Google Play Services) mengalami beberapa `Fatal signal 11 (SIGSEGV)`
  pada pid 11113/11841/11920/11967/12048 antara 19:15:56–19:16:03 dan menulis tombstone
  (`tombstone_49`, `tombstone_00`, `tombstone_01`, `tombstone_02`). Ini tidak boleh
  diatribusikan ke `com.woden.celestis` (pid 11202). Kejadian GMS ini menunjukkan kondisi
  sistem/lingkungan perangkat yang juga perlu dicatat terpisah.

**Kesimpulan baseline fisik:** aplikasi publish `87100e…` startup normal dalam ~3,4 detik,
stabil >60 detik, tanpa Java/native crash pada proses aplikasi.

## 5. Bukti Phase 3: tiga lingkungan dan artefak historis

### 5.1 Environment A — macOS (USER_CONFIRMED)

- MacBook Pro, Apple Silicon **M4**, host architecture **ARM64**.
- Android Studio Emulator, AVD historis `Pixel_10_Pro`, **Android 17 / API 37**, system image
  **ARM64**, memory page size **16 KB**.
- Instalasi **SUCCESS**, splash screen **SUCCESS**, startup aplikasi **SUCCESS**, aplikasi
  tetap berfungsi; warning **Android 16 KB Compatibility** **PRESENT**; force close **NO**.
- Artefak historis: `bug/bug-emulator.png` dan `work/verify/emu-*.png` dari sesi emulator
  sebelumnya (2026-12-22) menampilkan UI aplikasi + dialog 16 KB + overlay mod; bukan crash
  log. Sesi historis tidak menyimpan logcat, tetapi user mengonfirmasi aplikasi berfungsi.

### 5.2 Environment B — Windows (USER_CONFIRMED; bukti runtime belum ada)

- Prosesor **AMD**, host architecture **x86_64**.
- Android Studio Emulator, **BlueStacks**, dan emulator Android lain yang diuji user.
- Instalasi **SUCCESS**; splash screen **DISPLAYED**; startup aplikasi **FAILED**; aplikasi
  **langsung force close saat splash screen**.
- **Semua emulator Windows yang diuji menunjukkan perilaku sama**.
- Guest ABI, supported ABI list, Android API level, memory page size, versi/engine emulator:
  **UNKNOWN**.
- **Tidak ada logcat/tombstone/exit-info Windows** saat ini. Checklist pengumpulan:
  `docs/WINDOWS_DIAGNOSTICS.md`.

### 5.3 Environment C — perangkat fisik (VERIFIED, baseline Phase 2 tetap berlaku)

- Xiaomi Redmi Note 5 Pro (`whyred`), rooted, LineageOS **Android 15 / API 35**, **ARM64**,
  page size **4096 byte**, Wireless ADB.
- Startup **VERIFIED SUCCESS**: cold start 3 396 ms, stabil 76 detik, tidak ada crash proses
  aplikasi (bagian 4).
- APK terpasang `87100e…` (SHA-256 streaming verified); jangan samakan identitasnya dengan
  APK Environment A/B karena user hanya mengonfirmasi APK yang sama antara macOS dan Windows,
  bukan antara keduanya dengan perangkat fisik. Baseline fisik tidak perlu diulang tanpa
  alasan baru.

### 5.4 Artefak historis dan batasan bukti

- Pencarian repo/work (`FATAL EXCEPTION`, `AndroidRuntime`, `SIGSEGV`, `SIGABRT`,
  `UnsatisfiedLinkError`, `ClassNotFoundException`, `ExceptionInInitializerError`,
  `tombstone`, `DEBUG`, `am_crash`, `am_anr`, `INSTALL_FAILED`, `BlueStacks`) menemukan
  **tidak ada logcat/tombstone/exit-info Windows** untuk BUG-001. Satu-satunya `.log`,
  `work/verify/emulator.log`, adalah log frontend emulator macOS saat shutdown, bukan logcat
  aplikasi.
- Screenshot historis `work/verify/emu-*.png` memakai `release.apk` dan `patched.apk`
  (test key); `patched-permanent.apk` belum tercatat di emulator. Namun per user, APK yang
  sama dipakai di macOS M4 dan Windows AMD; perbedaan build/signer tidak lagi menjadi
  fokus penjelasan discrepansi A vs B.
- `dumpsys activity exit-info` perangkat fisik memuat riwayat 2026-10-25 `reason=2
  SIGNALED status=9` (SIGKILL) tanpa stack trace; itu riwayat fisik, bukan bukti crash
  Windows.
- Kelas bukti Phase 3:
  - **USER_CONFIRMED:** perilaku macOS M4, Windows AMD, dan “APK yang sama”.
  - **VERIFIED:** isi APK (ABI/library/alignment), baseline perangkat fisik, matriks 16 KB.
  - **HISTORICAL:** screenshot emulator macOS dan AVD `Pixel_10_Pro`.
  - **BELUM ADA / INCONCLUSIVE:** logcat/tombstone/exit-info Windows serta guest ABI/page
    size/API Windows.

## 6. Matriks perbandingan Mac M4, Windows AMD, dan perangkat fisik

| Aspek | Environment A — macOS M4 | Environment B — Windows AMD | Environment C — fisik |
|---|---|---|---|
| Status bukti | **USER_CONFIRMED** (+ HISTORICAL screenshot) | **USER_CONFIRMED** (perilaku); runtime log **belum ada** | **VERIFIED** |
| Host architecture | Apple Silicon M4, **ARM64** | Prosesor **AMD**, host **x86_64** | Tidak relevan (ARM64 device) |
| Emulator / runtime | Android Studio Emulator (`Pixel_10_Pro` historis) | Android Studio Emulator, **BlueStacks**, emulator lain | Android 15/API 35 native |
| Android guest API | **Android 17 / API 37** (USER_CONFIRMED/HISTORICAL) | **UNKNOWN** | Android 15 / API 35 (VERIFIED) |
| Guest ABI | **ARM64** system image (USER_CONFIRMED; ABI app `arm64-v8a`) | **UNKNOWN** — jangan disamakan dengan host x86_64 AMD | Primary `arm64-v8a`; supported `arm64-v8a, armeabi-v7a, armeabi` (VERIFIED) |
| Memory page size | **16 KB** | **UNKNOWN** | **4096 byte** (VERIFIED) |
| APK yang diuji | APK yang sama dengan Environment B (**USER_CONFIRMED**); SHA-256 belum diverifikasi | APK yang sama dengan Environment A (**USER_CONFIRMED**); SHA-256 belum diverifikasi | Terpasang `87100e…` (SHA-256 streaming verified; signer `49f756b4…`) |
| Instalasi | SUCCESS | SUCCESS | Sudah terpasang (tidak diubah) |
| Splash screen | SUCCESS | DISPLAYED | Normal mencapai Home |
| Startup aplikasi | **SUCCESS / berfungsi** | **FAILED — langsung force close saat splash** | **SUCCESS** (3 396 ms, stabil 76 s) |
| 16 KB warning | **PRESENT** (BUG-002) | **UNKNOWN** | Tidak muncul (page 4096) |
| Log/crash trace | Screenshot historis; tidak ada logcat crash | **Tidak ada** logcat/tombstone/exit-info | Logcat lengkap tersimpan; PID 11202 tanpa crash |
| Klasifikasi | USER_CONFIRMED / VERIFIED outcome | USER_CONFIRMED / **INCONCLUSIVE** cause | VERIFIED |

Catatan identitas APK: user mengonfirmasi **APK yang sama** diuji di macOS M4 dan Windows
AMD (USER_CONFIRMED). Jangan bertanya ulang apakah berbeda. SHA-256 aktual kedua instalasi
belum diverifikasi independen; jangan mengasumsikan sama dengan `87100e…` milik perangkat
fisik. Perbedaan build/signer **dideprioritaskan** sebagai penjelasan discrepansi A vs B.

Pemisahan host vs guest: **host architecture** (Apple M4 ARM64; Windows AMD x86_64) berbeda
dari **guest Android ABI** (Mac: ARM64 image; Windows: UNKNOWN). Jangan menyimpulkan guest
ABI x86_64 hanya karena host Windows x86_64; guest bisa berupa image ARM yang ditranslasi,
image x86_64 dengan native bridge ARM, atau konfigurasi lain. Ini harus diukur dengan
`getprop ro.product.cpu.abi/abilist*` dan `ro.dalvik.vm.native.bridge` di Windows.

## 7. Analisis kompatibilitas ARM64 dan x86_64

**Inventaris native (VERIFIED, offline; tidak mengubah biner):**

- Total **56 file `.so`** dalam `release.apk`:
  - `lib/arm64-v8a/`: **24** library JNI.
  - `lib/armeabi-v7a/`: **24** library JNI.
  - `lib/x86/`: **0**; `lib/x86_64/`: **0**.
  - `assets/ijm_lib/`: **8** payload packer: `arm64-v8a`, `armeabi`, `x86`, `x86_64`
    (masing-masing `libexec.so` dan `libexecmain.so`).
- `extractNativeLibs=true`; semua `.so` dikompresi; ZIP alignment `zipalign -P 16` lolos.
- 16 KB (BUG-002): arm64 **7 COMPATIBLE / 17 INCOMPATIBLE**; v7a **4/20**; `assets/ijm_lib`
  8/8 compliant (bagian 3). Status ini tidak berubah oleh patch mod.

**Host vs guest (PENTING):**

- macOS M4: host **ARM64**; system image emulator **ARM64**. Library app `arm64-v8a` dapat
  dieksekusi native; warning 16 KB tetap ada tetapi aplikasi berfungsi (BUG-002).
- Windows AMD: host **x86_64**; guest ABI **belum diketahui**. Host x86_64 tidak otomatis
  berarti guest x86_64. Kemungkinan guest:
  1. image x86_64 dengan **ARM translation/native bridge** (`libndk_translation.so` /
     `libhoudini.so` atau sejenis) sehingga `abilist` mencantumkan ARM;
  2. image ARM yang diemulasikan/ditranslasi di host x86_64 (lebih lambat, dukungan terbatas);
  3. guest x86/x86_64 tanpa translasi ARM — namun ini biasanya membuat instalasi APK
     ARM-only gagal `INSTALL_FAILED_NO_MATCHING_ABIS`, bertentangan dengan laporan instalasi
     sukses; perlu verifikasi `abilist`.

**Konsekuensi runtime:**

- Standar Android `System.loadLibrary` mencari library di `lib/<guest ABI>/`; APK ini hanya
  menyediakan `arm64-v8a` dan `armeabi-v7a`. Bila guest x86_64 tidak menyediakan translasi
  ARM, pemuatan library JNI akan gagal (`UnsatisfiedLinkError`/linker error), tetapi belum
  tentu semua library dimuat sebelum splash selesai.
- `assets/ijm_lib/x86_64/libexec.so` dan `libexecmain.so` **ada** — packer iJiami membawa
  payload x86/x86_64 di assets. Ini bisa menjelaskan mengapa instalasi tetap sukses/helper
  packer dapat berjalan di x86_64, tetapi tidak membuktikan library JNI aplikasi (`lib/`)
  tersedia untuk x86_64. Kombinasi “helper packer x86_64 + library JNI ARM-only” adalah
  skenario campuran yang perlu logcat untuk dipastikan.
- macOS ARM64 dan fisik ARM64 sama-sama menjalankan library `arm64-v8a` secara native;
  perbedaan utama Environment B adalah host x86_64 dan guest ABI yang belum terverifikasi.

## 8. Analisis kemungkinan kegagalan ARM translation

Status: **HYPOTHESIS** (belum ada log Windows; tidak menuduh library spesifik).

- **Mekanisme yang mungkin:** emulator Windows x86_64 menjalankan aplikasi ARM melalui
  native bridge/translator (mis. `libndk_translation`/`libhoudini`) atau emulasi ARM. Pada
  jalur ini library ARM (`libprotect.so`, `libcipherdb.so`, `libc++_shared.so`, SDK lain)
  diterjemahkan saat runtime.
- **Potensi titik gagal:** instruksi ARM tidak didukung (`SIGILL`), penerjemahan JNI/ABI
  atau calling convention, manajemen memori/eksekusi halaman, TLS/thread lokal, inisialisasi
  VM packer iJiami yang sensitif lingkungan, perbedaan 32-bit vs 64-bit, atau performa yang
  memicu timeout/ANR — semuanya dapat berujung force close.
- **Mengapa semua emulator Windows bisa menunjukkan gejala sama:** jika semuanya memakai
  jalur translasi/emulasi ARM di host x86_64 atau image/engine yang serupa, faktor bersama
  adalah ketidakcocokan eksekusi ARM di guest x86_64 atau konfigurasi translasi. Namun ini
  korelasi arsitektural, **bukan bukti root cause**; BlueStacks dan Android Studio Emulator
  dapat memakai engine/translator berbeda.
- **Bukti yang mendukung:** macOS M4 (ARM64 native) dan fisik ARM64 berhasil; Windows AMD
  x86_64 konsisten gagal; APK hanya punya library JNI ARM.
- **Bukti yang bertentangan:** instalasi sukses (menandakan guest/engine menerima ABI ARM
  atau punya translasi); tidak ada log `SIGILL`/`UnsatisfiedLinkError`; belum tahu guest
  ABI sebenarnya.
- **Kebutuhan verifikasi:** `ro.product.cpu.abilist*`, `ro.dalvik.vm.native.bridge`, logcat
  startup lengkap, `exit-info`, tombstone/crash buffer, versi/engine emulator.
- **Confidence:** HYPOTHESIS (prioritas tertinggi, belum terverifikasi).
- **Aksi diagnostik:** jalankan checklist `docs/WINDOWS_DIAGNOSTICS.md` pada Android Studio
  Emulator dan BlueStacks; bandingkan baris `UnsatisfiedLinkError` / `Fatal signal` / nama
  library dengan matriks.

## 9. Analisis kompatibilitas native library

- **Yang terverifikasi:** `lib/` berisi 24 library arm64-v8a + 24 armeabi-v7a, tanpa
  `lib/x86`/`lib/x86_64`; `assets/ijm_lib` membawa payload x86/x86_64 packer; status 16 KB
  resmi 7/17 arm64, 4/20 v7a. Library dimuat oleh `extractNativeLibs=true` dari APK.
- **Yang belum terverifikasi:** library mana yang gagal dimuat/dieksekusi di Windows; tidak
  ada logcat/linker/tombstone Windows. **Jangan menuduh library spesifik** seperti
  `libprotect.so` atau `libC++_Shared.so` tanpa bukti runtime.
- **Kemungkinan jalur kegagalan native di Windows:**
  - tidak ada library `lib/x86_64` untuk guest x86_64 tanpa translasi;
  - translasi ARM gagal saat memuat/menjalankan library (termasuk library packer/VM atau
    library SDK seperti Bugly/AppLovin/Conscrypt/hyphenate);
  - library x86_64 packer di assets berhasil dimuat tetapi library JNI arm64 tidak
    (arsitektur campuran);
  - masalah inisialisasi SDK/native dependency setelah splash (bisa juga berupa exception
    Java atau SDK initialization failure, bukan hanya native crash).
- **Kebutuhan verifikasi:** logcat `nativeloader`/linker/`DEBUG`/`libc`, baris
  `UnsatisfiedLinkError`, `Fatal signal ... (SIGSEGV/SIGABRT/SIGILL)`, backtrace nama
  library, dan pada emulator yang dapat di-root (opsional) tombstone.
- **Confidence:** INCONCLUSIVE untuk library spesifik; HYPOTHESIS untuk kelas kegagalan
  native/ABI.

## 10. Hipotesis berdasarkan urutan prioritas

> **Phase 4 update:** klasifikasi H1–H8 di bawah adalah hasil Phase 3 dan sebagian
> **diperbarui Phase 4** setelah bukti LambdaTest. Lihat bagian 17 untuk re-evaluasi
> H1–H8 dengan pemisahan confidence LambdaTest vs Windows, serta
> [NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md). Teks Phase 3 dipertahankan sebagai
> riwayat.

Setiap hipotesis memakai klasifikasi yang diizinkan: VERIFIED, USER_CONFIRMED, HISTORICAL,
HYPOTHESIS, INCONCLUSIVE, RULED_OUT. Tidak ada probabilitas numerik.

### H1 — Cross-architecture / guest ABI dan ARM translation (Priority 1)

- **Deskripsi:** perbedaan host ARM64 (Mac M4) vs x86_64 (Windows AMD) dan guest ABI Windows
  menyebabkan eksekusi library ARM melalui translasi/emulasi yang tidak didukung aplikasi.
- **Supporting evidence:** macOS M4 + fisik ARM64 sukses; Windows AMD x86_64 semua emulator
  gagal dengan gejala sama; `lib/` hanya berisi ARM64/ARMv7 tanpa x86/x86_64; 56 `.so` telah
  diinventaris; instalasi Windows sukses menunjukkan ada mekanisme penerimaan ABI/translasi
  yang harus diverifikasi.
- **Contradicting evidence:** belum ada log yang menunjukkan kegagalan translasi; instalasi
  sukses justru menandakan emulator menerima ABI ARM (kemungkinan translasi tersedia);
  `assets/ijm_lib` memiliki payload x86_64 yang bisa menjadi jalur packer; semua emulator
  Windows gagal bisa juga karena faktor API/engine lain.
- **Missing evidence:** guest `ro.product.cpu.abilist*`, `ro.dalvik.vm.native.bridge`,
  `ro.enable.native.bridge.exec`, logcat, exit-info, versi/engine emulator.
- **Verification requirements:** checklist Windows bagian 1 (`WINDOWS_DIAGNOSTICS.md`);
  bandingkan ABI guest dengan library yang diminta di logcat.
- **Current confidence:** **HYPOTHESIS** (prioritas tertinggi).
- **Recommended action:** minta data Windows; jangan mengubah APK/engine dulu.

### H2 — Native runtime compatibility/loading failure (Priority 2)

- **Deskripsi:** library native gagal dimuat/diinisialisasi saat splash (loader/JNI/packer),
  misalnya `UnsatisfiedLinkError`, linker error, SIGSEGV/SIGABRT/SIGILL, atau inisialisasi
  dependency native.
- **Supporting evidence:** splash tampil lalu langsung force close (pola umum kegagalan
  inisialisasi native awal); APK hanya ARM; `libC++_Shared.so` dan packer libs dimuat saat
  startup fisik; 17/24 arm64 library non-compliant 16 KB (relevan hanya bila page size 16 KB).
- **Contradicting evidence:** tidak ada log native apa pun; splash bisa berarti Java
  Activity sudah mulai; macOS M4 16 KB memuat library yang sama dan berfungsi; tidak ada
  bukti library tertentu.
- **Missing evidence:** logcat `UnsatisfiedLinkError`, `FATAL EXCEPTION`, `Fatal signal`,
  `DEBUG`, `backtrace`, `exit-info`, tombstone.
- **Verification requirements:** startup logcat + crash buffer + exit-info Windows.
- **Current confidence:** **HYPOTHESIS**.
- **Recommended action:** analisis logcat; jangan menuduh library tanpa backtrace.

### H3 — Android runtime environment differences (Priority 3)

- **Deskripsi:** perbedaan API level, system image, memory page size, runtime, graphics/EGL,
  engine emulator, atau lifecycle Android antara macOS M4 (API 37, 16 KB) dan Windows
  (API/engine/page size UNKNOWN).
- **Supporting evidence:** lingkungan macOS/Windows berbeda; BlueStacks sangat berbeda dari
  Android Studio Emulator; aplikasi yang sama gagal di semua emulator Windows.
- **Contradicting evidence:** macOS API 37 16 KB dan fisik API 35 4 KB sama-sama berhasil;
  tidak ada bukti API/page size tertentu menjadi penyebab; kegagalan konsisten di semua
  emulator Windows lebih menonjolkan faktor arsitektur/translasi.
- **Missing evidence:** Android version/API, page size, image/engine, graphics config,
  logcat, lifecycle/proc death records.
- **Verification requirements:** `device-info.txt`, `environment.txt`, logcat events.
- **Current confidence:** **INCONCLUSIVE** (environment differences); sub-hipotesis 16 KB =
  H4 terpisah.
- **Recommended action:** kumpulkan spesifikasi Windows; bandingkan dengan Mac M4.

### H4 — RELRO/16 KB non-compliance menyebabkan BUG-001 (BUG-002 sebagai penyebab)

- **Deskripsi:** RELRO non-compliance (17/24 library arm64) memicu SIGSEGV di halaman 16 KB
  dan menyebabkan force close.
- **Supporting evidence:** dokumentasi resmi menyatakan RELRO non-compliant dapat
  menyebabkan SIGSEGV; 17/24 library arm64 non-compliant; `libC++_Shared.so` dimuat saat
  startup fisik; warning 16 KB muncul di macOS M4.
- **Contradicting evidence (kuat):** macOS M4 16 KB dengan APK yang sama menampilkan warning
  tetap berjalan normal; perangkat fisik 4 KB juga normal; BUG-002 dipisah; jika page size
  Windows 4096, mekanisme 16 KB tidak berlaku; tidak ada log SIGSEGV Windows.
- **Missing evidence:** page size guest Windows, logcat `Fatal signal 11`/SIGSEGV dan nama
  library; apakah warning 16 KB muncul di emulator Windows.
- **Verification requirements:** `getconf PAGE_SIZE` + logcat/native crash records Windows.
- **Current confidence:** **RULED_OUT** sebagai penjelasan umum A vs B (macOS M4 16 KB
  berfungsi); tetap **HYPOTHESIS** hanya untuk Windows bila page size 16 KB dan ada bukti
  SIGSEGV pada library non-compliant. **Bukan prioritas remediasi** saat ini.
- **Recommended action:** cek page size/logcat bila Windows 16 KB; jangan ubah APK/dialog.

### H5 — Anti-emulator property check oleh packer/mod

- **Deskripsi:** aplikasi/packer membaca properti `qemu.*` lalu menghentikan diri di emulator
  Windows.
- **Supporting evidence:** logcat perangkat fisik menunjukkan aplikasi membaca
  `qemu.hw.mainkeys`, `vendor.qemu.*`, `qemu.sf.lcd_density` (Access denied).
- **Contradicting evidence:** macOS M4 emulator juga merupakan lingkungan QEMU dan aplikasi
  berfungsi dengan APK sama; properti `qemu.*` juga dibaca di perangkat fisik; akses
  properti biasa bukan bukti terminasi yang disengaja; macOS emulator bisa memiliki nilai
  properti berbeda, tetapi tidak ada bukti pemeriksaan anti-emulator.
- **Missing evidence:** logcat Windows yang menunjukkan kode/exit spesifik aplikasi,
  dekompilasi tidak tersedia (iJiami VM).
- **Verification requirements:** logcat lengkap + exit-info; hanya lanjut bila ada jejak
  aplikasi berhenti sendiri.
- **Current confidence:** **HYPOTHESIS rendah** (bukan bukti, tidak dijadikan kesimpulan).
- **Recommended action:** jangan fokus ke sini dulu; catat hanya bila log mendukung.

### H6 — Perbedaan build/signer APK (deprioritized)

- **Deskripsi:** build/signer berbeda antara lingkungan menjelaskan crash Windows vs sukses
  macOS.
- **Supporting evidence:** perangkat fisik memakai `87100e…`; build permanen baru
  `3cbd8370…` berbeda signer/isi; baseline historis emulator memakai build lain.
- **Contradicting evidence:** user mengonfirmasi **APK yang sama** diuji di macOS M4 dan
  Windows AMD (USER_CONFIRMED); macOS dengan APK sama sukses; perbedaan build tidak dapat
  menjelaskan perbedaan outcome lingkungan yang sama-sama memakai file yang sama.
- **Missing evidence:** SHA-256 kedua instalasi untuk dokumentasi (bukan pertanyaan ulang
  identitas APK); tidak diperlukan untuk teori utama.
- **Verification requirements:** hash APK di checklist Windows untuk arsip.
- **Current confidence:** **RULED_OUT** sebagai penjelasan discrepansi macOS vs Windows;
  **dideprioritaskan** sesuai instruksi user.
- **Recommended action:** jangan bertanya ulang soal APK berbeda; catat hash saat user
  mengirim checklist.

### H7 — Process termination sistem / low memory / environment (Priority 4)

- **Deskripsi:** proses dihentikan sistem/emulator (OOM, force stop, graphics/EGL failure,
  atau crash proses lain) tanpa Java/native crash aplikasi.
- **Supporting evidence:** gejala “force close” bisa berarti proses hilang; emulator Windows
  dapat memiliki keterbatasan memori/engine.
- **Contradicting evidence:** semua emulator Windows yang diuji konsisten menunjukkan
  splash lalu close; belum ada bukti OOM; macOS emulator berjalan; tidak ada exit-info.
- **Missing evidence:** `dumpsys activity exit-info`, logcat events (`am_proc_died`,
  `am_kill`, `lowmemorykiller`), memori emulator.
- **Verification requirements:** exit-info + logcat events + environment.
- **Current confidence:** **INCONCLUSIVE**.
- **Recommended action:** kumpulkan exit-info/logcat events; jangan kurangi memori/ubah
  setting emulator sebelum data.

### H8 — Java runtime exception / third-party SDK initialization (Priority 4)

- **Deskripsi:** exception Java (ClassNotFound/ExceptionInInitializerError/SDK init)
  menyebabkan startup gagal.
- **Supporting evidence:** baseline fisik mencatat exception non-fatal `LoadedApk`,
  `IdentifierManager`, `FlashHttpException`; SDK init bisa berbeda di lingkungan Windows.
- **Contradicting evidence:** exception tersebut juga ada di perangkat fisik dan tidak
  menghentikan aplikasi; tidak ada log Windows; splash tampil berarti Activity awal berhasil.
- **Missing evidence:** `FATAL EXCEPTION`/stack trace logcat Windows, dropbox crash.
- **Verification requirements:** startup logcat + `data_app_crash` dropbox.
- **Current confidence:** **INCONCLUSIVE**.
- **Recommended action:** periksa log Java setelah Windows checklist dikirim.

## 11. Windows diagnostic preparation

Checklist lengkap ada di **`docs/WINDOWS_DIAGNOSTICS.md`**. Ringkas:

1. **Minimum required evidence:** arsitektur host Windows/AMD, produk+versi emulator, Android
   version/API, guest ABI/abilist/native bridge, page size, APK SHA-256, versi aplikasi,
   startup logcat (threadtime), `dumpsys activity exit-info`, crash buffer, dropbox
   `data_app_crash`/`data_app_native_crash`.
2. **Optional supporting evidence:** hash `base.apk` terpasang via pull, screenshot splash/
   crash, events logcat, full `getprop`/`dumpsys package`, `adb bugreport`, durasi splash,
   daftar semua emulator Windows yang dicoba, detail engine BlueStacks.
3. **Expected diagnostic results:** tabel interpretasi di `WINDOWS_DIAGNOSTICS.md` bagian 3
   (abilist/translation, `UnsatisfiedLinkError`, `Fatal signal`, `FATAL EXCEPTION`,
   `exit-info`, page size 4096 vs 16384, non-fatal exceptions, property access).
4. **Instructions returning evidence:** simpan di `C:\loklok-diag`, zip ke Desktop, kirim via
   chat Hermes; redaksi serial/IP opsional; jangan kirim password.

Semua instruksi ditujukan untuk user di Windows; **tidak memerlukan menjalankan emulator di
MacBook ini**.

## 12. macOS vs Windows — apa yang bisa dan belum bisa dilakukan

| Tugas | Bisa di macOS sekarang | Memerlukan bukti Windows |
|---|---|---|
| Inventaris offline ABI/ELF/asset APK | **YA — selesai** (56 `.so`; 24+24 `lib/`; 8 `assets/ijm_lib`; 7/17 arm64 16 KB) | — |
| Verifikasi artefak APK & signing tetap | **YA — selesai** (`release.apk`, `patched.apk`, `patched-permanent.apk` preserved) | — |
| Baseline fisik read-only | **YA — selesai** (3396 ms; stabil 76 s; tanpa crash) — tidak perlu diulang | — |
| Review screenshot/artefak historis | **YA — selesai**; screenshot bukan crash log | — |
| Menyusun checklist & interpretasi | **YA — selesai** (`docs/WINDOWS_DIAGNOSTICS.md`) | — |
| Menjalankan emulator/AVD/BlueStacks di Mac | **TIDAK — dilarang kebijakan** | — |
| Menentukan guest ABI/native bridge Windows | Tidak bisa | **YA** — `getprop` dari emulator Windows |
| Menentukan API/page size/engine Windows | Tidak bisa | **YA** — device-info/environment |
| Mengklasifikasikan crash (Java/native/termination) | Tidak bisa | **YA** — logcat, exit-info, tombstone/dropbox |
| Menguji ulang perilaku macOS dengan APK yang sama | Sudah USER_CONFIRMED; tidak perlu emulator lokal | Cukup arsip hash dari checklist |
| Memperbaiki APK tanpa source | Tidak bisa untuk library ARM-only/closed-source | — (lihat bagian 14) |

## 13. Kemungkinan yang dapat dikesampingkan (RULED_OUT)

- **Kegagalan instalasi** — sudah dikoreksi Phase 2; instalasi berhasil di semua lingkungan
  yang dilaporkan.
- **Semua library arm64 INCOMPATIBLE karena `PT_GNU_RELRO.p_align=1`** — sudah dikoreksi
  dengan kriteria resmi (7/24 COMPATIBLE, 17/24 INCOMPATIBLE; p_align=1 bukan kriteria).
- **Perbedaan build/signer APK sebagai penjelasan discrepansi macOS vs Windows** —
  **RULED_OUT** untuk A vs B karena user mengonfirmasi APK yang sama dipakai; dideprioritaskan.
- **Warning/RELRO 16 KB sebagai penjelasan umum/tunggal BUG-001** — **RULED_OUT** sebagai
  penjelasan umum karena macOS M4 16 KB dengan APK sama berjalan normal; tetap **HYPOTHESIS
  untuk Windows** hanya bila page size guest 16 KB dan ada bukti SIGSEGV pada library
  non-compliant (dan bukan prioritas remediasi saat ini).
- **Akses properti `qemu.*` sebagai bukti terminasi yang disengaja** — bukan bukti; hanya
  hipotesis rendah yang memerlukan jejak log spesifik aplikasi.
- **Kesimpulan root cause berdasarkan korelasi arsitektur saja** — **RULED_OUT** sebagai
  klaim yang sah; kesimpulan seperti itu tetap HYPOTHESIS sampai ada log/exit-info Windows.
- **Menganggap host x86_64 AMD otomatis berarti guest ABI x86_64** — **RULED_OUT**; host dan
  guest adalah dua hal berbeda yang harus diukur terpisah.

## 14. Kelayakan perbaikan tanpa source code

- **BUG-001:** root cause belum diketahui, jadi belum ada perbaikan yang dapat dibenarkan.
  Jika penyebabnya tidak tersedianya library JNI `x86`/`x86_64` untuk guest x86_64 (tanpa
  translasi ARM yang memadai), APK **tidak dapat diperbaiki di repo ini tanpa source/vendor**:
  library pihak ketiga/packer (`libprotect.so`, `libcipherdb.so`, `libsigner.so`,
  `libhyphenate.so`, SDK lain) closed-source; menambah binary x86/x86_64 tanpa source
  adalah fabrikasi/berisiko dan tidak dilakukan. Jika penyebabnya translasi ARM yang tidak
  mendukung sebagian library, perbaikannya ada di sisi library (source rebuild/vendor update)
  atau konfigurasi/engine emulator Windows — bukan patch byte mod. Jangan memodifikasi APK,
  mem-bypass integrity/security check, atau mengubah licensing/subscription.
- **BUG-002:** 17/24 library arm64 INCOMPATIBLE (2 LOAD `<16 KB`: `libC++_Shared.so`,
  `libfine.so`; 16 RELRO non-compliant termasuk `libC++_Shared.so`). Perbaikan memerlukan
  rebuild source (NDK/flag 16 KB + RELRO alignment) atau update vendor/packer; tidak dapat
  diselesaikan lewat patch byte mod atau edit header ELF manual, dan warning sistem tidak
  boleh disembunyikan. Prioritas remediasi ditunda sampai ada kaitan bukti dengan BUG-001.
- **Yang layak dilakukan sekarang:** pengumpulan bukti Windows (checklist), analisis log,
  dokumentasi, dan menjaga artefak tetap utuh; tidak ada perubahan APK.

## 15. Status BUG-001/BUG-002 dan rekomendasi Phase 4

### Status saat ini

| Item | Status |
|---|---|
| BUG-001 — Windows Emulator Startup Force Close | **OPEN / root cause UNCONFIRMED**; perilaku USER_CONFIRMED; logcat/exit-info Windows belum ada |
| BUG-002 — Android 16 KB Compatibility Warning | **OPEN**; warning PRESENT dan aplikasi tetap berfungsi di macOS M4 16 KB; tidak diasumsikan menyebabkan BUG-001 |
| Phase 2 findings | **Tetap berlaku:** 24 arm64 + 24 v7a library; 7/17 arm64 compliant; 4/20 v7a; ZIP alignment lolos; baseline fisik 3396 ms/76 s; signing permanen & build permanen terverifikasi; tidak ada artefak crash Windows |
| Kebijakan runtime lokal | **Physical-device-only via Wireless ADB**; emulator/AVD/BlueStacks/fallback dilarang; tidak ada uninstall/replace/clear data; tidak ada root/instrumentasi |

### Rekomendasi Phase 4

1. Kirim `docs/WINDOWS_DIAGNOSTICS.md` ke user dan minta bukti minimum dari **satu emulator
   Windows yang crash** (idealnya Android Studio Emulator dan BlueStacks).
2. Setelah zip diterima: ekstrak `device-info.txt` (guest ABI/native bridge/API/page size),
   `environment.txt`, hash APK, lalu analisis `startup-logcat.txt` untuk:
   - `UnsatisfiedLinkError`/linker error → H2/ABI;
   - `Fatal signal 4/6/11` + `backtrace` → H2/ARM translation;
   - `FATAL EXCEPTION`/stack Java → H8;
   - `exit-info` reason/signal → H7 vs native crash;
   - page size 16384 + RELRO crash → H4/BUG-002 correlation (hanya bila terbukti).
3. Apakah guest ABI Windows menyertakan `arm64-v8a`/`armeabi-v7a` atau native bridge ARM?
   Bandingkan dengan library yang diminta/dimuat di logcat. Jangan menuduh library tanpa
   backtrace.
4. Jika bukti mengarah ke keterbatasan ABI/translasi: dokumentasikan sebagai kompatibilitas
   lingkungan; perbaikan APK memerlukan source/vendor (tidak tersedia di repo); jangan
   modifikasi biner atau bypass security.
5. Jangan memprioritaskan remediasi BUG-002/16 KB sampai ada kaitan bukti dengan BUG-001;
   pertahankan BUG-002 terbuka terpisah.
6. Jangan menjalankan emulator di Mac; jangan ulangi baseline fisik tanpa alasan; jangan
   uninstall/replace/clear data perangkat fisik; pertahankan semua artefak dan signing key.
7. Setelah bukti Windows masuk, perbarui `docs/STARTUP_CRASH_ANALYSIS.md`, `docs/STATUS.md`,
   `docs/FINDINGS.md`, `docs/WINDOWS_DIAGNOSTICS.md`, `docs/SESSION_HANDOFF.md`,
   `docs/CHANGELOG.md`, `docs/DECISIONS.md`, dan skill `loklok-mod`.

## 16. Referensi

- `docs/NATIVE_CRASH_ANALYSIS.md` — analisis crash native LambdaTest Phase 4 (primary).
- `bug/lambdatest-crash.txt` — evidence runtime LambdaTest (immutable).
- `docs/WINDOWS_DIAGNOSTICS.md`, `docs/ANDROID_COMPATIBILITY.md`, `docs/STATUS.md`,
  `docs/FINDINGS.md`, `docs/SESSION_HANDOFF.md`, `docs/DECISIONS.md`,
  `docs/CHANGELOG.md`, `docs/ENVIRONMENT.md`, `docs/TOOLS_AND_SKILLS.md`.
- Bukti offline: `work/verify/compat-official-analysis.json`,
  `official-check-elf-extracted.txt`, dan artefak Phase 2 di `work/verify/`; artefak yang
  dilindungi: `release.apk`, `work/verify/patched.apk`, `work/verify/patched-permanent.apk`,
  `bug/bug-emulator.png`.
- Skill: `loklok-mod` (v1.5.0).

## 17. Phase 4 — Bukti LambdaTest dan evaluasi ulang H1–H8

Bukti utama: `bug/lambdatest-crash.txt` (163 198 byte, immutable). Analisis detail:
[NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md). Tidak ada emulator/cloud session
dijalankan; tidak ada APK/perangkat diubah.

### 17.1 Environment D — LambdaTest (VERIFIED runtime)

- Host ABI **x86_64**, guest architecture **arm64**, **Android 17 / API 37**, image
  **`sdk_gphone16k_x86_64`** (`google/sdk_gphone16k_x86_64/emu64xa16k:17/CP31.260623.009/15923651:userdebug/dev-keys`),
  kernel 6.12.69-android16, page size **16384 byte**.
- Native bridge `/system/lib64/libndk_translation.so` dengan simbol Berberis
  (`BuildId 062a896d948cc468a865033a6bc04fa7`); `libnative_bridge_vdso.so` BuildId
  `669de18a1b49081cead6374c9d053f94`; `liblog.so` BuildId
  `b0ee2350b9bf827a830fb362388a3d6c`; `libmmkv.so` BuildId
  `1d4d460b8122bc59765ac014d2cea4a6342c6d14` (cocok dengan `release.apk`).
- **Tiga proses independen** (PID 4342/4437/4519) crash sama: thread `DefaultDispatch`,
  `Fatal signal 4 (SIGILL), code -1 (SI_QUEUE)`, uptime 3 s/2 s/2 s; host backtrace `libc
  raise` → `berberis::UndefinedInsnThunk+13` → `/memfd:exec`; guest backtrace `liblog.so
  __android_log_print+0/+4` → `libmmkv.so 0x22b90` → `libmmkv.so JNI_OnLoad+948` →
  `libnative_bridge_vdso.so`.
- `ApplicationExitInfo`: `reason=5 APP CRASH(NATIVE)` untuk PID 4342/4437/4519 (dan
  record lama PID 3393 tanpa tombstone di file); PID 4519 juga punya record `reason=4 APP
  CRASH(EXCEPTION)` pada timestamp yang sama — **record duplikat satu kejadian**, bukan
  crash Java terpisah. PID 4254 `EXIT_SELF` bukan crash.
- Penyebab langsung **VERIFIED**: translator Berberis menemui instruksi guest undefined
  pada entry `liblog.so __android_log_print` yang dipanggil dari log `MMKVInfo` di
  `libmmkv.so JNI_OnLoad` (source MMKV v1.2.5 line 103, `current API level = 37`); thunk
  mengirim SIGILL; proses mati. MMKV bukan defect yang terbukti; 16 KB RELRO bukan mekanisme.

### 17.2 Re-evaluasi H1–H8 (Phase 3 → Phase 4)

Klasifikasi baru dipisah untuk **LambdaTest** dan **Windows**; tidak ada probabilitas
numerik. Detail bukti/verifikasi di `NATIVE_CRASH_ANALYSIS.md` dan bagian 10.

| Hipotesis | Phase 3 | LambdaTest (Phase 4) | Windows (Phase 4) | Ringkasan bukti |
|---|---|---|---|---|
| H1 Cross-architecture/guest ABI & ARM translation | HYPOTHESIS | **STRONGLY_SUPPORTED** | **HYPOTHESIS / INCONCLUSIVE** | LambdaTest log membuktikan host x86_64 + guest arm64 + Berberis `UndefinedInsnThunk`; Windows guest ABI/translator belum ada |
| H2 Native runtime/loading failure | HYPOTHESIS | **VERIFIED** native crash terjadi; specific library defect **INCONCLUSIVE** | **INCONCLUSIVE** | SIGILL native crash + tombstone di `liblog` entry; bukan `UnsatisfiedLinkError`; Windows tanpa log |
| H3 Android runtime environment differences | INCONCLUSIVE | **INCONCLUSIVE** untuk API/page sebagai sebab independen; environment x86_64 translasi tercakup H1 | **INCONCLUSIVE** | API 37 + page 16384 hadir, tetapi tidak ada uji diferensial; macOS API 37 16KB berhasil |
| H4 RELRO/16 KB (BUG-002) menyebabkan BUG-001 | RULED_OUT umum; HYPOTHESIS terbatas | **RULED_OUT** untuk mekanisme crash ini | **INCONCLUSIVE** (page unknown, no logs) | SIGILL software-generated oleh thunk, fault addr kosong, `libmmkv arm64` COMPATIBLE; bukan SIGSEGV RELRO |
| H5 Anti-emulator `qemu.*` | HYPOTHESIS rendah | **RULED_OUT** untuk crash ini | **HYPOTHESIS rendah / INCONCLUSIVE** | ExitInfo `APP CRASH(NATIVE)` dan translator thunk; tidak ada bukti self-termination; properti bukan bukti |
| H6 Build/signer differences | RULED_OUT A vs B | **RULED_OUT** sebagai mekanisme (Build ID libmmkv cocok; hash APK belum diverifikasi) | **RULED_OUT** A vs B (APK sama) | Mekanisme di translator/system liblog; bukan signing/build |
| H7 Process termination/OOM | INCONCLUSIVE | **RULED_OUT** | **INCONCLUSIVE** | `reason=5` + SIGILL + tombstone, bukan SIGKILL/OOM; `EXIT_SELF` PID 4254 bukan crash |
| H8 Java exception/SDK initialization | INCONCLUSIVE | **RULED_OUT** sebagai penyebab utama | **INCONCLUSIVE** | Tidak ada FATAL EXCEPTION/stack Java; native crash dominan; record reason=4 PID4519 duplikat |

### 17.3 Koreksi/penegasan Phase 4

- **BUG-001 tetap OPEN/HIGH**: root cause **Windows UNCONFIRMED**; LambdaTest dicatat
  sebagai related reproducible environment dengan confirmed native crash; jangan menyalin
  root cause LambdaTest ke Windows tanpa log Windows.
- **BUG-002 tetap OPEN/MEDIUM** berjudul **Android 16 KB Native Library Compatibility
  Warning**; `libmmkv.so arm64` COMPATIBLE; crash LambdaTest adalah SIGILL translasi, bukan
  RELRO/SIGSEGV; tidak cukup bukti menggabungkan BUG-001 dan BUG-002.
- **MMKV:** Build ID `1d4d…` cocok dengan `release.apk`; string `v1.2.5` + line 103 source
  mendukung versi v1.2.5; MMKV hanya memanggil logging rutin; update MMKV tidak terbukti
  memperbaiki crash translator.
- **Rekomendasi Phase 5:** eskalasi bug translator ke Google dengan tombstone/Build ID;
  bila diizinkan, ambil `ro.berberis.version`, versi emulator/image, logcat main/system,
  tombstone `.pb`/debug trace; Windows tetap kumpulkan bukti via `WINDOWS_DIAGNOSTICS.md`;
  jangan modifikasi APK/proteksi/upload diagnostik tanpa izin; physical-device-only lokal.
