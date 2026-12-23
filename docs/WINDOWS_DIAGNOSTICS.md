# WINDOWS DIAGNOSTICS — BUG-001

Checklist pengumpulan bukti untuk **BUG-001 — Windows Emulator Startup Force Close**
(instalasi berhasil, splash screen tampil, aplikasi langsung force close saat startup).
Dibuat 2026-12-22 Phase 3; diperbarui 2026-12-23 Phase 4.

> **Phase 4 update:** crash native LambdaTest sudah terverifikasi sebagai kegagalan
> translator Berberis (`UndefinedInsnThunk` → SIGILL) pada `liblog __android_log_print`
> yang dipanggil `libmmkv JNI_OnLoad` (lihat `docs/NATIVE_CRASH_ANALYSIS.md`). **Jangan
> mengasumsikan Windows memakai translator/penyebab yang sama** tanpa log Windows; guest
> ABI/engine BlueStacks/MEmu/Android Studio Emulator dapat berbeda. Checklist ini tetap
> diperlukan untuk bukti Windows.

Konteks singkat:

- **Environment A (macOS M4, ARM64, Android Studio Emulator, Android 17/API 37, 16 KB):**
  aplikasi berjalan normal; warning 16 KB muncul → **BUG-002**, bukan crash.
- **Environment B (Windows AMD x86_64, Android Studio Emulator + BlueStacks + emulator
  lain):** instalasi sukses, splash tampil, startup gagal/force close → **BUG-001**.
- User mengonfirmasi **APK yang sama** diuji di macOS M4 dan Windows AMD (USER_CONFIRMED).
- **Belum ada logcat/tombstone/exit-info Windows** yang tersedia. Dokumen ini menjelaskan
  cara mengambil bukti minimum dari Windows tanpa perlu menjalankan emulator di Mac.

> Jangan uninstall aplikasi, jangan clear data, dan jangan mengubah setting keamanan
> perangkat/emulator. Checklist ini hanya membaca informasi dan mengambil log.

## Ringkasan langkah (PowerShell di Windows)

1. Buat folder `C:\loklok-diag` dan buka **PowerShell**.
2. Cek `adb devices -l`; tentukan serial emulator yang crash, misalnya `emulator-5554`
   (Android Studio Emulator) atau `127.0.0.1:5555` (BlueStacks; aktifkan ADB di setting
   BlueStacks terlebih dahulu, port dapat berbeda).
3. Salin semua file hasil ke `C:\loklok-diag`, zip, lalu kirim ke Hermes.

Jika perintah `adb` tidak dikenali di PowerShell, pakai path lengkap:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" version
```

Untuk singkatnya, contoh di bawah memakai `adb`; ganti dengan path lengkap tersebut bila
perlu. Ganti `$d` dengan serial emulator Anda.

```powershell
mkdir C:\loklok-diag
cd C:\loklok-diag
adb devices -l
$d = "emulator-5554"   # ganti sesuai output adb devices -l
```

## 1. Evidence minimum yang wajib dikumpulkan

### 1.1 Identitas host Windows & emulator (tulis manual di `environment.txt`)

Isi file `C:\loklok-diag\environment.txt` dengan:

```text
Windows host CPU/architecture : (AMD x86_64 / lainnya)
Windows version               : (mis. Windows 11 24H2)
Emulator product & version    : (Android Studio Emulator versi? / BlueStacks versi?)
Emulator engine/image          : (mis. Android Studio x86_64 image; BlueStacks Android 11/Pie)
Daftar emulator yang dicoba    : (tulis semua yang menunjukkan gejala yang sama)
APK yang di-install (nama file): (path lengkap file APK di Windows)
Catatan gejala                 : splash tampil -> force close; ada pesan "keeps stopping"?
```

Cara cepat melihat versi emulator:

- Android Studio Emulator: buka **Android Studio → Tools → SDK Manager → SDK Tools →
  Android Emulator** (terlihat versi terpasang), atau jalankan `emulator -version` jika
  `emulator` ada di PATH (`%LOCALAPPDATA%\Android\Sdk\emulator\emulator.exe -version`).
- BlueStacks: **Settings → About** (versi) dan **Multi-Instance Manager / Instance
  settings** (versi Android/engine), atau menu **Help → About**.
- Host CPU: PowerShell `echo $env:PROCESSOR_ARCHITECTURE` (hasil biasanya `AMD64`). Sebutkan
  juga bahwa prosesor fisik AMD (mis. Ryzen) — jangan menyebut hanya "x86_64" tanpa
  konteks host.

### 1.2 Properti Android guest, ABI, page size, aplikasi

Jalankan di PowerShell (pastikan `$d` sudah diisi):

```powershell
adb -s $d shell 'echo abi=$(getprop ro.product.cpu.abi); echo abilist=$(getprop ro.product.cpu.abilist); echo abilist32=$(getprop ro.product.cpu.abilist32); echo abilist64=$(getprop ro.product.cpu.abilist64); echo android=$(getprop ro.build.version.release); echo sdk=$(getprop ro.build.version.sdk); echo model=$(getprop ro.product.model); echo manufacturer=$(getprop ro.product.manufacturer); echo fingerprint=$(getprop ro.build.fingerprint); echo native_bridge=$(getprop ro.dalvik.vm.native.bridge); echo native_bridge_exec=$(getprop ro.enable.native.bridge.exec); echo qemu=$(getprop ro.kernel.qemu)' | Out-File -Encoding utf8 device-info.txt
adb -s $d shell 'echo page_size=$(getconf PAGE_SIZE)' | Out-File -Encoding utf8 -Append device-info.txt
adb -s $d shell 'pm path com.woden.celestis' | Out-File -Encoding utf8 -Append device-info.txt
adb -s $d shell 'dumpsys package com.woden.celestis | grep -E "versionName|versionCode|primaryCpuAbi|secondaryCpuAbi"' | Out-File -Encoding utf8 -Append device-info.txt
```

File `device-info.txt` harus memuat:

- **Android version & API level** (`android`, `sdk`)
- **Guest ABI** (`abi`, `abilist`, `abilist32`, `abilist64`)
- **Native bridge / ARM translation** (jika ada nilainya, mis. `libndk_translation.so`,
  `libhoudini.so`, atau `arm64-v8a` di abilist)
- **Memory page size** (`page_size`; 4096 atau 16384)
- Application version (`versionName`/`versionCode`) dan path `base.apk`.

### 1.3 APK SHA-256

Cari file APK yang Anda install di Windows (file asli yang Anda pilih saat drag/install;
jangan ambil dari folder sementara jika tidak yakin), lalu:

```powershell
certutil -hashfile "C:\path\ke\file\loklok.apk" SHA256 | Out-File -Encoding utf8 apk-sha256.txt
```

Jika Anda tidak tahu lokasi file asli, tulis di `environment.txt`; sebagai gantinya
opsional ambil `base.apk` dari emulator (bagian 2) lalu hash file tersebut.

### 1.4 Startup logcat (wajib; paling penting)

1. Bersihkan buffer logcat:

```powershell
adb -s $d logcat -c
```

2. Mulai menangkap log di jendela PowerShell ini (biarkan berjalan):

```powershell
adb -s $d logcat -v threadtime | Out-File -Encoding utf8 startup-logcat.txt
```

3. Di jendela emulator, buka aplikasi `com.woden.celestis` (dari ikon/launcher). Tunggu
   splash screen muncul dan aplikasi force close. Tunggu sekitar **10 detik** setelah
   close, lalu tekan **Ctrl+C** di jendela PowerShell untuk menghentikan logcat.
4. Segera setelah crash, ambil juga seluruh buffer dan crash buffer (di jendela PowerShell
   baru / setelah Ctrl+C):

```powershell
adb -s $d logcat -d -b all -v threadtime | Out-File -Encoding utf8 crash-logcat-all.txt
adb -s $d logcat -d -b crash -v threadtime | Out-File -Encoding utf8 crash-buffer.txt
```

> Jika `startup-logcat.txt` kosong, ulangi dengan memastikan `$d` adalah emulator yang benar
> dan aplikasi benar-benar dibuka setelah logcat mulai berjalan.

### 1.5 Application exit info & Android crash records

```powershell
adb -s $d shell dumpsys activity exit-info com.woden.celestis | Out-File -Encoding utf8 exit-info.txt
adb -s $d shell dumpsys dropbox --print data_app_crash | Out-File -Encoding utf8 dropbox-data-app-crash.txt
adb -s $d shell dumpsys dropbox --print data_app_native_crash | Out-File -Encoding utf8 dropbox-native-crash.txt
```

Catatan: jika `exit-info` tidak tersedia di API lama, pesan error cukup ditulis; logcat
tetap yang utama. `data_app_crash`/`data_app_native_crash` dapat kosong bila tidak ada
catatan crash.

### 1.6 Daftar minimum file yang dikirim

Minimal kirim 5 file ini (zip seluruh folder lebih baik):

1. `environment.txt`
2. `device-info.txt`
3. `apk-sha256.txt` (atau tulis path/hash APK)
4. `startup-logcat.txt`
5. `crash-logcat-all.txt` + `exit-info.txt`

## 2. Optional supporting evidence (tambahan, membantu)

Tidak wajib, tetapi sangat berguna bila tersedia:

- **Hash `base.apk` terpasang** (jika file APK asli tidak ditemukan):
  ```powershell
  adb -s $d shell pm path com.woden.celestis
  # salin path setelah "package:" ke perintah berikut
  adb -s $d pull "/data/app/.../base.apk" installed-base.apk
  certutil -hashfile installed-base.apk SHA256 | Out-File -Encoding utf8 apk-sha256.txt
  ```
- **Screenshot** splash screen atau dialog “keeps stopping” (`splash.png` / `crash.png`)
  — screenshot saja tidak cukup tanpa logcat.
- **Logcat events** (untuk process death/ANR):
  ```powershell
  adb -s $d logcat -d -b events -v threadtime | Out-File -Encoding utf8 events-logcat.txt
  ```
- **Daftar proses & status aplikasi** sebelum/sesudah launch:
  ```powershell
  adb -s $d shell 'pidof com.woden.celestis' | Out-File -Encoding utf8 pid.txt
  ```
- **Full `getprop` dan `dumpsys package`**:
  ```powershell
  adb -s $d shell getprop | Out-File -Encoding utf8 getprop-all.txt
  adb -s $d shell dumpsys package com.woden.celestis | Out-File -Encoding utf8 dumpsys-package.txt
  ```
- **`adb bugreport`** (file besar; hanya bila diminta):
  ```powershell
  adb -s $d bugreport bugreport.zip
  ```
- **Waktu & durasi**: perkiraan berapa detik splash tampil sebelum close; apakah perilaku
  sama di semua emulator (Android Studio, BlueStacks, lainnya); apakah aplikasi pernah
  mencapai layar Home sebelum close.
- **Untuk BlueStacks:** nama engine/instance, versi Android (mis. Android 11/Pie), apakah
  fitur ARM translation/native bridge aktif, dan apakah `adb connect` ke port BlueStacks
  berhasil (`adb devices -l` menampilkan serial `127.0.0.1:<port>`).
- **Untuk Android Studio Emulator:** nama system image (x86_64/arm64), API level, dan
  apakah ada dua emulator berbeda yang dicoba.

## 3. Expected diagnostic results — cara membaca hasil

Tabel ini membantu memahami hasil; **jangan menganggap hasil pasti muncul** sebelum log
benar-benar dikirim. Root cause BUG-001 tetap **UNCONFIRMED** tanpa bukti runtime.

| Temuan di log/properti | Arti yang mungkin | Status yang tepat |
|---|---|---|
| `ro.product.cpu.abilist` hanya `x86_64`/`x86` dan `native_bridge`/`native_bridge_exec` kosong | Guest tidak menyediakan ABI ARM; instalasi sukses mungkin lewat pengecualian/engine khusus. Perlu dicek apakah ada `arm64-v8a`/`armeabi-v7a` di abilist32/64. | VERIFIED (bila properti terbaca) |
| `abilist` memuat `arm64-v8a`/`armeabi-v7a`, atau `native_bridge` berisi `libndk_translation.so`/`libhoudini.so` | Emulator memakai **ARM translation/native bridge**; aplikasi ARM berjalan di guest x86_64 lewat translasi. Bisa jadi sumber ketidakcocokan instruksi/JNI. | HYPOTHESIS (perlu log crash) |
| `UnsatisfiedLinkError: dlopen failed ... "lib/.../libxxx.so" is 64-bit instead of 32-bit` / `has unexpected e_machine` / `library "lib..." not found` | Kegagalan load native library (ABI/arsitektur/path). Catat pesan lengkap dan nama library. | VERIFIED (bila muncul di logcat) |
| `Fatal signal 11 (SIGSEGV)`, `SIGILL`, `SIGABRT`, `backtrace:` dengan nama library | Crash native. `SIGILL` bisa terkait instruksi tidak didukung saat translasi; `SIGSEGV` perlu dilihat fault address/library. Jangan menuduh library tertentu tanpa backtrace/tombstone. | VERIFIED (bila muncul) |
| `FATAL EXCEPTION` / `AndroidRuntime` dengan stack Java (mis. `ExceptionInInitializerError`, `RuntimeException`) | Java exception saat startup; bedakan dengan crash native. | VERIFIED (bila muncul) |
| `exit-info` berisi `reason=... SIGNALED status=...` (mis. 9=SIGKILL, 11=SIGSEGV, 6=SIGABRT, 4=SIGILL) | Catatan terminasi proses. SIGKILL (9) sering system/OOM/force-stop, bukan bukti native crash; signal 4/6/11 dapat menunjukkan native crash bila ada tombstone/catatan. | VERIFIED (record ada); interpretasi HYPOTHESIS |
| `exit-info` berisi `USER REQUESTED`/`FORCE STOP` | Penghentian oleh user/sistem, bukan crash startup. | VERIFIED (record ada) |
| `page_size=4096` | Isu RELRO 16 KB (BUG-002) tidak dapat menjadi penyebab startup crash di lingkungan ini. | VERIFIED (bila properti terbaca) |
| `page_size=16384` dan ada SIGSEGV di library yang RELRO non-compliant | Kandidat hubungan BUG-002 → crash; tetapi macOS M4 16 KB dengan APK sama berjalan normal, jadi bukti tambahan tetap wajib. | HYPOTHESIS |
| Tidak ada baris crash di logcat, tetapi proses hilang dan ada `am_proc_died`/`Killing`/`Force stopping` | Kemungkinan proses dihentikan sistem/emulator/OOM; perlu logcat lengkap di sekitar waktu kejadian. | INCONCLUSIVE sampai log lengkap dianalisis |
| Hanya `ClassNotFoundException` non-fatal seperti `androidx.core.app.CoreComponentFactory` / `IdentifierManager` | Juga ditemukan di perangkat fisik yang berjalan normal; bukan bukti crash. | VERIFIED non-fatal (bandingkan baseline fisik) |
| Akses properti `qemu.*` (Access denied/terbaca) | Akses properti sistem biasa; **bukan bukti** aplikasi sengaja menghentikan diri. Jangan jadikan kesimpulan utama. | HYPOTHESIS rendah / bukan bukti terminasi |

Jika logcat tidak memuat `FATAL EXCEPTION` maupun `Fatal signal`, jangan langsung
menyimpulkan “tidak ada crash”; periksa `events-logcat.txt` dan `exit-info.txt` untuk
melihat apakah proses dihentikan sistem.

## 4. Cara mengembalikan bukti ke Hermes

1. Pastikan file berada di `C:\loklok-diag`.
2. Zip folder:
   ```powershell
   Compress-Archive -Path C:\loklok-diag\* -DestinationPath "$env:USERPROFILE\Desktop\loklok-diag.zip" -Force
   ```
3. Lampirkan `C:\Users\<nama>\Desktop\loklok-diag.zip` ke chat Hermes (atau kirim file
   `startup-logcat.txt`, `crash-logcat-all.txt`, `exit-info.txt`, `device-info.txt`,
   `environment.txt` satu per satu jika zip sulit).
4. Tulis di chat: emulator mana yang menghasilkan zip (nama/versi), dan apakah perilaku
   force close dapat diulang.
5. **Privasi:** file log/perangkat dapat memuat serial/IP/nama akun. Anda boleh
   menyensor (redact) serial/IP sebelum mengirim; Hermes juga akan meredaksi identifier
   sensitif dari laporan persisten. Jangan pernah mengirim password/credential.

Jika ada pertanyaan sebelum menjalankan: cukup kirim `adb devices -l` dan isi
`environment.txt` terlebih dahulu. Jangan menjalankan emulator/AVD/BlueStacks di MacBook
Hermes; checklist ini hanya untuk Windows Anda.
