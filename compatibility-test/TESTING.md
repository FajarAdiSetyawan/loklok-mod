# Panduan Pengujian — compatibility-test Phase 5

Semua APK sudah diverifikasi secara statis. Pengujian runtime harus dilakukan manual di
lingkungan eksternal yang diizinkan; jangan menjalankan emulator lokal di MacBook, jangan
memulai sesi cloud dari host ini, jangan mengunggah APK tanpa izin.

## Daftar artifact

| File | Package ID | ABI | Tujuan |
|---|---|---|---|
| `artifacts/arm64-v8a/baseline.apk` | `dev.compatibility.baseline` | ABI-independent | Baseline minimal tanpa native/MMKV |
| `artifacts/arm64-v8a/mmkv-1.2.5.apk` | `dev.compatibility.mmkvlegacy` | arm64-v8a | MMKV official 1.2.5 (ARM translation test) |
| `artifacts/x86_64/mmkv-1.2.5.apk` | `dev.compatibility.mmkvlegacy` | x86_64 | MMKV official 1.2.5 native x86_64 |
| `artifacts/arm64-v8a/mmkv-latest.apk` | `dev.compatibility.mmkvlCurrent` | arm64-v8a | MMKV official 2.5.0 (ARM translation test) |
| `artifacts/x86_64/mmkv-latest.apk` | `dev.compatibility.mmkvlCurrent` | x86_64 | MMKV official 2.5.0 native x86_64 |
| `artifacts/arm64-v8a/native-logging.apk` | `dev.compatibility.nativelogging` | arm64-v8a | JNI `__android_log_print` minimal |
| `artifacts/x86_64/native-logging.apk` | `dev.compatibility.nativelogging` | x86_64 | JNI logging native x86_64 |

SHA-256 tersedia di `artifacts/SHA256SUMS.txt` dan `artifacts/build-manifest.json`.

## Interpretasi UI

- Status badge: **PASS** (hijau), **FAIL** (merah), **INCONCLUSIVE** (oranye), **NOT
  EXECUTED** (abu-abu).
- Field yang ditampilkan: Application variant, Test status, Android version, API level,
  Supported ABIs, Primary ABI, Process architecture, Runtime page size, MMKV version, JNI
  initialization, Storage verification, Startup duration, Last completed test stage.
- Tombol: **Run Test Again**, **Copy Diagnostic Report**, **Export Diagnostic Report**.
- Setiap tahap ditulis ke Logcat tag `CompatDiag` dan ke SharedPreferences lokal sebelum
  operasi native dipanggil; tahap terakhir yang tersimpan dapat dibaca lewat
  `adb shell run-as <package> cat shared_prefs/compat_diag.xml` (debug build/root opsional;
  tidak perlu root untuk membaca UI/logcat). Jangan pakai `su`, `adb root`, Frida, atau hook.

## Tahap yang dicatat

- Common: `APP_START`, `TEST_THREAD_START` (implicit via thread start), `TEST_RESULT`.
- Baseline: `BASELINE_START`, `BASELINE_COMPLETE`, `TEST_COMPLETED`.
- MMKV legacy/latest: `TEST_START`, `MMKV_INIT_START`, `MMKV_INIT_OK` (atau
  `MMKV_INIT_SKIP` pada Run Test Again), `MMKV_VERSION`, `STORAGE_WRITE_START`,
  `STORAGE_READ_START`, `TEST_COMPLETED`/`TEST_FAILED`.
- Native logging: `TEST_START`, `NATIVE_LOAD_START`, `NATIVE_LOAD_OK`, `JNI_PROBE_START`,
  `JNI_PROBE_OK`, `TEST_COMPLETED`/`TEST_FAILED`; log C++ memakai `[stage=JNI_ONLOAD]` dan
  `[stage=NATIVE_PROBE]`.
- Jika proses crash native sebelum tahap selesai, tahap terakhir yang tersimpan menunjukkan
  lokasi kegagalan pada run berikutnya (field **Previous run last stage** jika run
  sebelumnya tidak selesai).

## Physical device (Xiaomi Redmi Note 5 Pro / whyred, Android 15, arm64, 4 KB)

Hanya jika user mengizinkan instalasi APK uji baru dan perangkat terhubung via Wireless ADB.
Aplikasi Loklok yang sudah ada **tidak** di-uninstall/di-clear; package ID uji berbeda.

```bash
# 1) Cari koneksi Wireless ADB; pilih serial eksplisit, verifikasi identitas
adb mdns services
adb connect <ip>:<port>
adb devices -l
adb -s <serial> shell getprop ro.product.device       # harus whyred
adb -s <serial> shell getprop ro.kernel.qemu            # harus kosong
```

Transfer artifact ke perangkat (pilih folder ABI sesuai perangkat; `x86_64/` tidak dapat
di-install di perangkat ARM); install hanya dengan izin user:

```bash
adb -s <serial> install -r artifacts/arm64-v8a/baseline.apk
adb -s <serial> install -r artifacts/arm64-v8a/mmkv-1.2.5.apk
adb -s <serial> install -r artifacts/arm64-v8a/mmkv-latest.apk
adb -s <serial> install -r artifacts/arm64-v8a/native-logging.apk
```

Jalankan tiap aplikasi, catat PASS/FAIL/INCONCLUSIVE, ambil screenshot dan logcat:

```bash
adb -s <serial> logcat -c
adb -s <serial> shell am start -W -n dev.compatibility.mmkvlegacy/dev.compatibility.core.DiagActivity
adb -s <serial> logcat -d -v threadtime CompatDiag:* *:S
adb -s <serial> shell run-as dev.compatibility.mmkvlegacy cat shared_prefs/compat_diag.xml 2>/dev/null || true
```

Lakukan hal yang sama untuk package lain (ganti package name). Untuk Variant D lihat log
`[stage=JNI_ONLOAD]` dan `[stage=NATIVE_PROBE]`; untuk RUN Test Again tekan tombol.

## LambdaTest (x86_64 runtime + ARM64 guest) / Windows

Gunakan aplikasi manual di lingkungan yang diizinkan; jangan memulai sesi/ kredit cloud dari
host Mac ini dan jangan upload APK tanpa izin. Uji **arm64-v8a** untuk jalur ARM translation
dan **x86_64** untuk pembanding native.

1. Install satu APK per package ID pada satu waktu (B/C/D ABI arm64 dan x86_64 berbagi
   applicationId; jangan mencoba install keduanya bersamaan tanpa uninstall test app).
2. Buka aplikasi; bandingkan status pada UI dan Logcat tag `CompatDiag`:
   ```bash
   adb logcat -c
   adb shell am start -W -n <package>/dev.compatibility.core.DiagActivity
   adb logcat -d -v threadtime CompatDiag:* *:S
   adb shell dumpsys activity exit-info <package> | head -100
   ```
3. Untuk LambdaTest x86_64 + guest arm64:
   - Install `arm64-v8a/baseline.apk` -> harus PASS (membuktikan runtime dasar/ARM translation
     untuk APK tanpa native).
   - Install `arm64-v8a/mmkv-latest.apk` -> bandingkan dengan `arm64-v8a/mmkv-1.2.5.apk`.
   - Install `arm64-v8a/native-logging.apk` -> memisahkan `__android_log_print` dari MMKV.
   - Install `x86_64/mmkv-latest.apk`, `x86_64/mmkv-1.2.5.apk`,
     `x86_64/native-logging.apk` -> pembanding native tanpa translasi (jika guest x86_64
     tersedia).
4. Catat `Fatal signal`, `SIGILL`, `UndefinedInsnThunk`, `JNI_ONLOAD`, `_android_log_print`,
   package/pid, exit-info reason, dan screenshot. Jangan menyimpulkan causation dari satu
   test tak terkontrol.
5. Windows: jalankan urutan yang sama di emulator yang diizinkan; guest ABI/translator dapat
   berbeda dari LambdaTest; kumpulkan guest ABI/abilist/native bridge dan logcat.

## Matriks interpretasi hasil

| Skenario | Baseline | MMKV 1.2.5 | MMKV latest | Native logging | Interpretasi |
|---|---|---|---|---|---|
| A | PASS | FAIL | PASS | PASS | Kemungkinan isu compatibility spesifik versi MMKV 1.2.5 |
| B | PASS | FAIL | FAIL | FAIL | Kemungkinan isu native runtime/translasi bersama (termasuk sistem `liblog`/translator) |
| C | Semua PASS di fisik ARM64; ARM64 FAIL di x86_64 translation; x86_64 native PASS | — | — | — | Bukti kuat isu compatibility cross-architecture translation |
| D | Semua PASS di semua lingkungan | — | — | — | Kegagalan asli mungkin bergantung interaksi runtime spesifik aplikasi lain, bukan MMKV/logging absolut |

Jangan mengklaim causation dari satu test yang tidak terkontrol; ulangi minimal tiga kali
cold start per kombinasi dan simpan logcat/screenshot/report.

## Otomasi pengujian perangkat fisik (Phase 6)

Gunakan harness repo (tidak membuat APK baru; hanya menjalankan APK Phase 5 yang sudah
diverifikasi):

```bash
python3 compatibility-test/scripts/run-physical-tests.py \
  --serial <explicit-adb-serial> \
  --out compatibility-test/reports/phase6-physical \
  --runs 3 --install
```

Harness memverifikasi `whyred`, `ro.kernel.qemu` kosong, `uname -m=aarch64`, page size 4096,
dan hash APK terhadap `artifacts/build-manifest.json`. `--install` hanya menginstal 4 package
uji (`dev.compatibility.*`) dengan `adb install -r`; tidak ada uninstall, clear data, root,
`su`, Frida, atau perubahan pada `com.woden.celestis`. Harness menjalankan 3 cold start per
variant, mencatat `am start -W`, `CompatDiag` logcat, pid alive, `dumpsys activity exit-info`,
crash buffer, screenshot run pertama, dan UI dump ke folder output. Serial/IP diredaksi dari
laporan. Jika perangkat terputus sebelum instalasi, harness berhenti dengan error dan tidak
melakukan perubahan.

## Catatan keamanan

- Jangan uninstall atau clear data `com.woden.celestis`.
- Jangan root/`su`/`adb root`/Frida/hook/property changes; Wireless ADB standar saja.
- Jangan ubah system partition/security setting.
- Jangan menyertakan keystore, password, atau file signing dalam ZIP/berbagi artifact.
