# NATIVE CRASH ANALYSIS

Analisis bukti crash native LambdaTest (TestMu AI) untuk **BUG-001** dan kaitannya dengan
**BUG-002**. Dibuat **2026-12-23 (Phase 4)**. Sumber bukti utama:
`bug/lambdatest-crash.txt` (163 198 byte, 1 306 baris; tidak diubah). Tidak ada emulator/AVD/
BlueStacks/cloud session yang dijalankan atau diunggah pada sesi ini; tidak ada perubahan APK,
perangkat fisik, signing key, atau artefak lain; tidak ada commit/push.

## 1. Executive summary

- **Bukti runtime Windows masih belum ada.** Bukti baru berasal dari **Environment D —
  LambdaTest**: Android 17, host ABI `x86_64`, guest `arm64`, page size 16 KB, native bridge
  `libndk_translation.so` dengan simbol Berberis.
- **Tiga proses aplikasi independen** (`pid 4342`, `4437`, `4519`) mengalami pola crash
  identik dan konsisten: `Fatal signal 4 (SIGILL), code -1 (SI_QUEUE)`, thread
  `DefaultDispatch`; host backtrace `libc.so raise` → `berberis::UndefinedInsnThunk` →
  `/memfd:exec`; guest backtrace `liblog.so (__android_log_print+0/+4)` → `libmmkv.so`
  → `libmmkv.so (JNI_OnLoad+948)` → `libnative_bridge_vdso.so`. Semua Build ID library sama
  di ketiga kejadian; hanya offset JIT `/memfd:exec`, PC guest (+0 vs +4), PID/TID, alamat,
  dan uptime (3 s vs 2 s) yang berbeda.
- **Mekanisme langsung crash (VERIFIED untuk LambdaTest):** translator Berberis menemui
  instruksi ARM64 yang tidak dapat diterjemahkan/didekode pada `liblog.so`
  (`__android_log_print`) yang dipanggil dari `libmmkv.so JNI_OnLoad`; `UndefinedInsnThunk`
  mengirim SIGILL melalui `raise`/signal queue (`SI_QUEUE`), lalu proses mati sebagai native
  crash (`ApplicationExitInfo reason=5 APP CRASH(NATIVE)`). Ini **bukan** hardware CPU fault
  biasa (fault addr kosong, ESR=0, frame `UndefinedInsnThunk` + `libc raise`).
- **MMKV bukan penyebab yang terbukti:** `JNI_OnLoad` MMKV hanya melakukan logging rutin
  `MMKVInfo("current API level = %d")` (source v1.2.5 line 103); crash terjadi di pintu masuk
  system library `liblog.so`, bukan di logika MMKV. MMKV v1.2.5 terdeteksi dari string
  internal + kecocokan line 103; Build ID library cocok dengan `release.apk`.
- **Akar masalah yang belum terkonfirmasi:** opcode/instruksi persis yang dianggap undefined
  oleh translator, dan apakah ini bug/limitasi translator ARM64 Berberis (closed-source) atau
  interaksi dengan system image `sdk_gphone16k_x86_64` Android 17. Tidak ada bukti MMKV
  defective, tidak ada bukti 16 KB RELRO (BUG-002) menyebabkan crash ini.
- **Windows (BUG-001 inti) tetap OPEN/root cause UNCONFIRMED** karena belum ada logcat/
  tombstone/guest ABI Windows; jangan menyalin kesimpulan LambdaTest ke Windows tanpa bukti.
- **BUG-002 tetap terpisah (OPEN, MEDIUM):** warning 16 KB; `libmmkv.so arm64` sendiri
  **COMPATIBLE** (LOAD 65536, RELRO end aligned); crash ini SIGILL dari translator, bukan
  SIGSEGV RELRO.

| Klasifikasi | Isi |
|---|---|
| **VERIFIED** | Crash native LambdaTest tiga kali (PID 4342/4437/4519), SIGILL SI_QUEUE, host/guest backtrace, Build ID, guest arch arm64/host x86_64, page 16384, API 37, libmmkv Build ID cocok dengan `release.apk` |
| **STRONGLY_SUPPORTED** | Crash disebabkan translator Berberis gagal menangani instruksi guest di `liblog.so` saat dipanggil `libmmkv.so JNI_OnLoad`; klasifikasi ARM translation compatibility issue |
| **HYPOTHESIS / INCONCLUSIVE** | Opcode/penyebab persis di translator/system image; apakah bug translator API 37 16KB image atau system liblog instruction; hubungan dengan Windows |
| **RULED_OUT / CONTRADICTED** | MMKV defect sebagai akar masalah; 16 KB RELRO sebagai mekanisme crash ini; OOM/process kill; Java exception; build/signer sebagai mekanisme |

## 2. Crash reproduction matrix

### 2.1 Verifikasi Environment D dari log

| Klaim user/Phase 4 | Validasi independen dari `bug/lambdatest-crash.txt` | Status |
|---|---|---|
| Platform LambdaTest / TestMu AI | Prompt shell `Galaxy A55 :/$` tidak membuktikan image; metadata tombstone menunjukkan image emulator Google `google/sdk_gphone16k_x86_64/emu64xa16k:17/CP31.260623.009/15923651:userdebug/dev-keys`. Label prompt tidak dipakai sebagai identitas device. | **VERIFIED** untuk image emulator; platform cloud USER_CONFIRMED |
| Android 17 / API 37 | Fingerprint mengandung `:17/CP31...`; memori stack guest berisi `current API level = 37` (dari log MMKV). | **VERIFIED** |
| Host ABI x86_64 | Baris `F DEBUG : ABI: 'x86_64'` dan host backtrace x86_64. | **VERIFIED** |
| Guest architecture arm64 | Baris `Guest architecture: 'arm64'`; backtrace memakai `/system/lib64/arm64/...`; `/system/bin/app_process64`. | **VERIFIED** |
| Native translation `libndk_translation.so` | Frame `#01 /system/lib64/libndk_translation.so (berberis::(anonymous namespace)::UndefinedInsnThunk(unsigned long)+13) (BuildId: 062a896d948cc468a865033a6bc04fa7)`. | **VERIFIED** |
| Translator implementation Berberis | Simbol `berberis::(anonymous namespace)::UndefinedInsnThunk`; Build ID translator `062a896d948cc468a865033a6bc04fa7`. Versi `ro.berberis.version` tidak tercetak di log. | **VERIFIED** implementasi Berberis; versi tidak diketahui |
| Memory page size 16 KB | `Page size: 16384 bytes` di tiga tombstone. | **VERIFIED** |
| Startup duration ≈2–3 detik | `Process uptime: 3s` (4342), `2s` (4437), `2s` (4519). | **VERIFIED** |
| Tiga proses konsisten | Tiga tombstone dengan PID berbeda dan pola sama (bagian 2.2). | **VERIFIED** |
| APK SHA-256 LambdaTest | Tidak tersedia di log. Yang bisa diverifikasi: `libmmkv.so` Build ID `1d4d460b8122bc59765ac014d2cea4a6342c6d14` sama dengan `libmmkv.so` dalam `release.apk`/`work/verify/extracted-arm64-lib/`. Ini tidak membuktikan SHA-256 keseluruhan APK identik. | **INCONCLUSIVE** untuk hash APK; Build ID library cocok |

### 2.2 Tiga kejadian crash native (independen, terverifikasi)

| Item | Kejadian 1 | Kejadian 2 | Kejadian 3 |
|---|---|---|---|
| PID / TID | 4342 / 4374 | 4437 / 4466 | 4519 / 4546 |
| Thread name | `DefaultDispatch` | `DefaultDispatch` | `DefaultDispatch` |
| Waktu tombstone/signal | signal 02:33:28.491; tombstone 02:33:28.770; exit 02:33:29.113 | signal 02:33:31.192; tombstone 02:33:31.282; exit 02:33:31.471 | signal 02:33:59.952; tombstone 02:34:00.040; exit 02:34:00.233 |
| Process uptime | 3 s | 2 s | 2 s |
| ExitInfo | `reason=5 (APP CRASH(NATIVE))`, subreason 0, status=4, importance 100 | `reason=5`, subreason 0, status=4, importance 300 | `reason=5`, subreason 0, status=0, importance 230 + record duplikat `reason=4 (APP CRASH(EXCEPTION))` status 0 waktu .235 (PID sama) |
| Signal / code | 4 SIGILL / -1 SI_QUEUE | 4 SIGILL / -1 SI_QUEUE | 4 SIGILL / -1 SI_QUEUE |
| Fault addr / ESR | `--------` / `0000000000000000` | `--------` / 0 | `--------` / 0 |
| Host ABI / guest | x86_64 / arm64 | x86_64 / arm64 | x86_64 / arm64 |
| Host backtrace | `libc.so raise+165` (#00) → `libndk_translation.so berberis::UndefinedInsnThunk+13` (#01) → `/memfd:exec` pc `0x233526` (#02) | `raise+165` → `UndefinedInsnThunk+13` → `/memfd:exec` pc `0x2334ef` | `raise+165` → `UndefinedInsnThunk+13` → `/memfd:exec` pc `0x2368af` |
| Guest PC / backtrace #00 | `liblog.so` pc `0xa1d0` (`__android_log_print+4`) | `liblog.so` pc `0xa1cc` (`__android_log_print+0`) | `liblog.so` pc `0xa1cc` (`__android_log_print+0`) |
| Guest frames #01–#02 | `libmmkv.so+0x22b90`; `libmmkv.so JNI_OnLoad+948` | sama | sama |
| Guest frame #03 | `libnative_bridge_vdso.so+0x8018` | sama | sama |
| Build IDs | libc `d1b828…`; libndk_translation `062a89…`; liblog `b0ee23…`; libmmkv `1d4d46…`; vdso `669de1…` | sama | sama |
| Catatan khusus | guest register `x0=4`, tag/format/arg menunjuk log MMKV; `x8` berisi potongan string API level | guest PC entry `+0`; register sama pola | guest PC entry `+0`; `Frame #00` di `liblog`; ada record exit exception duplikat untuk PID yang sama |

**ExitInfo lain yang tidak boleh dihitung sebagai crash tambahan:**

- `ApplicationExitInfo #0` dan `#1`: **PID 4519 yang sama**, timestamp `.235` dan `.233` —
  satu proses/kejadian; `#0 reason=4 APP CRASH(EXCEPTION)` kemungkinan pencatatan framework
  tambahan untuk kejadian native yang sama, bukan crash Java terpisah (tidak ada stack Java
  di crash buffer). Jangan menghitung dua crash.
- `#4` PID 4254, 02:33:15.878, `reason=1 (EXIT_SELF)`, status 0: bukan native crash.
- `#5` PID 3393, 02:33:00.783, `reason=5 APP CRASH(NATIVE)`, status=4: exit record native
  crash tambahan sebelum rentang crash buffer yang disediakan; **tidak ada tombstone/stack**
  untuk PID ini di bagian log yang disertakan. Catat sebagai exit record terkait, bukan
  kejadian tombstone keempat yang terverifikasi.

### 2.3 Pola berulang

Ketiga tombstone menunjukkan **satu pola berulang** yang identik: call chain guest yang sama
(MMKV `JNI_OnLoad` → log helper → `__android_log_print`), jalur host yang sama (`memfd:exec`
→ `UndefinedInsnThunk` → `libc raise`), sinyal sama (`SIGILL SI_QUEUE`), thread sama
(`DefaultDispatch`), library Build ID sama. Variasi hanya pada alamat ASLR/JIT, PID/TID,
uptime, dan offset PC guest `+0/+4` (dua percobaan masuk tepat di entry `+0`, satu di `+4`),
serta isi memori sekitar pc yang berbeda pada dua percobaan. Variasi kecil ini tidak
mengubah mekanisme; **bukan** bukti beberapa penyebab berbeda.

## 3. Native crash classification

| Kategori | Status untuk crash LambdaTest | Dasar |
|---|---|---|
| Java runtime exception | **RULED_OUT** sebagai penyebab utama | Tidak ada `FATAL EXCEPTION`/stack Java di crash buffer; tombstone native lengkap dan ExitInfo `reason=5 APP CRASH(NATIVE)`. Record `reason=4` untuk PID 4519 terjadi pada proses/timestamp yang sama dengan record native — duplikat, bukan stack Java terpisah. |
| Native runtime crash | **VERIFIED** | SIGILL + tombstone + `reason=5`; host/guest backtrace lengkap; proses mati. |
| Native library loading failure (`UnsatisfiedLinkError`/linker) | **RULED_OUT** untuk kejadian ini | `libmmkv.so` berhasil dimuat dan menjalankan `JNI_OnLoad`; tidak ada `UnsatisfiedLinkError`; kegagalan terjadi saat translator mengeksekusi `liblog.so`. |
| ARM translation compatibility issue | **STRONGLY_SUPPORTED** | Host x86_64 + guest arm64 + native bridge Berberis; `UndefinedInsnThunk` + `SI_QUEUE`; tergantung interpretasi translator terhadap instruksi guest; bukan load failure. |
| Android compatibility/16 KB RELRO issue (BUG-002) | **RULED_OUT** untuk crash ini | Page 16384 ada, tetapi mekanisme crash adalah SIGILL software-generated di translator; bukan SIGSEGV akibat RELRO; `libmmkv.so arm64` COMPATIBLE; fault addr kosong, ESR 0. |
| Process termination/OOM | **RULED_OUT** sebagai penyebab | ExitInfo `APP CRASH(NATIVE)` dengan signal 4 dan tombstone, bukan SIGKILL/OOM/`EXIT_SELF`. |
| Unknown startup failure | Tidak berlaku sekarang untuk LambdaTest | Mekanisme langsung kini terverifikasi; yang masih unknown adalah akar penyebab translator/opcode. |

## 4. Host dan guest backtrace interpretation

### 4.1 Host backtrace (x86_64)

```
#00 libc.so (raise+165)
#01 libndk_translation.so (berberis::(anonymous namespace)::UndefinedInsnThunk(unsigned long)+13)
#02 /memfd:exec
```

- `/memfd:exec` adalah wilayah kode x86_64 hasil terjemahan JIT Berberis (bukan library
  guest). Frame #02 adalah kode terjemahan yang memanggil thunk.
- `UndefinedInsnThunk` adalah jalur Berberis untuk **instruksi guest yang tidak dikenali/
  tidak dapat diterjemahkan**. Thunk memanggil `raise`/signal queue untuk mengirim SIGILL ke
  thread saat ini.
- Register host konsisten dengan pemanggilan signal: `rdi` = PID, `rsi` = TID, `rdx` = 4
  (SIGILL), `rip` di `libc raise+165`; `fault addr --------`, `esr=0` — tidak seperti fault
  hardware CPU yang biasanya menyertakan fault address/ESR. `code -1 (SI_QUEUE)` adalah
  signal yang dikirim lewat queue/raise pengguna, bukan `SI_KERNEL`/fault langsung.
- Publikasi pihak ketiga yang membandingkan implementasi Berberis juga mencatat `SIGILL`
  dengan `si_code = SI_QUEUE (-1)` sebagai perilaku `libndk_translation`/Berberis untuk
  instruksi undefined; ini bukti pendukung, bukan dokumentasi resmi Google.

### 4.2 Guest backtrace (arm64)

```
#00 /system/lib64/arm64/liblog.so (__android_log_print+0/+4)
#01 /data/app/.../lib/arm64/libmmkv.so (offset 0x22b90)
#02 /data/app/.../lib/arm64/libmmkv.so (JNI_OnLoad+948)
#03 /system/lib64/arm64/libnative_bridge_vdso.so (offset 0x8018)
```

- Ini adalah rekonstruksi call chain ARM64 guest pada saat translator menyerahkan kontrol
  ke thunk. `#03` adalah vDSO native bridge (batas masuk guest), `#02/#01` menunjukkan
  `libmmkv.so` sedang menjalankan `JNI_OnLoad`, dan `#00` adalah entry `liblog.so`
  `__android_log_print`.
- Disassembly offline `libmmkv.so` (Build ID sama dengan crash) menunjukkan:
  - `JNI_OnLoad+948` = offset `0xfb94` adalah `bl 0x22964` (helper logging internal).
  - `0x22964` helper memuat format `<%s:%d::%s> %s`, argumen tag `"MMKV"`, file
    `../../../../src/main/cpp/native-bridge.cpp`, line 103, fungsi `JNI_OnLoad`, lalu
    `bl 0xf2e0 <__android_log_print@plt>` pada offset `0x22b90`.
  - Offset `0x22b90` cocok persis dengan guest frame #01; jadi crash terjadi pada panggilan
    `__android_log_print` dari helper log MMKV.
- `MMKV v1.2.5` source line 103 (`native-bridge.cpp`) adalah
  `MMKVInfo("current API level = %d", g_android_api);`; log MMKV v1.2.5 line 103 cocok
  dengan argumen register dan string `"current API level = 37"` di memori stack. With
  strings internal `v1.2.5` dan path build `/Users/lingol/Developer/mmkv/...`, ini
  **STRONGLY_SUPPORTED** bahwa APK membawa MMKV v1.2.5 (bukan hanya ditebak dari Build ID).

### 4.3 Hubungan host/guest dan tahap inisialisasi

- Host dan guest backtrace adalah **dua representasi dari satu kejadian**: guest trace
  menunjukkan lokasi di program ARM64 terjemahan; host trace menunjukkan bahwa sinyal dibuat
  oleh thunk translator, bukan oleh instruksi hardware ARM asli.
- Tahap: aplikasi sudah menjalankan splash (proses hidup 2–3 detik), `libmmkv.so` dimuat
  dan `JNI_OnLoad` berjalan; `JNI_OnLoad` mengambil `SDK_INT` (37) lalu memanggil
  `MMKVInfo` → `__android_log_print`; translator gagal/undefined pada entry `liblog` dan
  mengirim SIGILL; thread `DefaultDispatch` mati dan seluruh proses dihentikan Android
  sebagai native crash.
- `DefaultDispatch` menunjukkan crash terjadi pada thread dispatcher (bukan main thread);
  `libmmkv.so JNI_OnLoad` dapat dipanggil saat loading library di thread tersebut. Karena
  SIGILL tidak ditangani, seluruh proses tetap mati.

### 4.4 Jawaban atas pertanyaan diagnostik Phase 4

| Pertanyaan | Jawaban berbasis bukti | Status |
|---|---|---|
| 1. Apa arti SIGILL dengan SI_QUEUE di sini? | Translator mengirim SIGILL secara software lewat `raise`/signal queue (`SI_QUEUE`) karena menemui instruksi guest undefined; ini bukan semata hardware CPU mengeksekusi instruksi ilegal (fault addr kosong, ESR 0, frame `libc raise` + `UndefinedInsnThunk`). | **VERIFIED** mekanisme; penyebab opcode belum |
| 2. Apa yang ditetapkan frame Berberis `UndefinedInsnThunk`? | Menetapkan jalur translator: Berberis mendeteksi instruksi yang tidak dapat diterjemahkan/didekode lalu memicu SIGILL. Ini menunjuk ke kompatibilitas translasi, bukan crash logika Java/MMKV. | **VERIFIED** |
| 3. Hubungan host dan guest backtrace? | Guest trace = call chain ARM64 (`libmmkv JNI_OnLoad` → `__android_log_print`); host trace = jalur sinyal x86_64 (`memfd:exec` → thunk → `raise`). Satu kejadian, dua lapisan. | **VERIFIED** |
| 4. Tahap inisialisasi native mana? | Awal startup, `libmmkv.so JNI_OnLoad` saat mengambil API level dan logging; sebelum JNI_OnLoad selesai, setelah splash tampil (uptime 2–3 s). | **VERIFIED** |
| 5. Peran inisialisasi MMKV? | MMKV memicu panggilan logging pertama ke `liblog`; crash terjadi di entry `liblog`, bukan logika MMKV. MMKV adalah pemanggil/konteks, bukan penyebab yang terbukti. | **STRONGLY_SUPPORTED** (bukan defect MMKV) |
| 6. Peran library logging Android? | `liblog.so __android_log_print` adalah lokasi guest PC/entry tempat translator melaporkan undefined instruction; sistem liblog menjadi titik kegagalan translasi. | **VERIFIED** lokasi PC; sebab opcode belum |
| 7. Bukti ARM translation issue? | Kuat: host x86_64/guest arm64, `libndk_translation.so` Berberis, `UndefinedInsnThunk`, SI_QUEUE, tanpa fault hardware; tiga proses konsisten; APK hanya ARM. | **STRONGLY_SUPPORTED** |
| 8. Bukti 16 KB alignment issue? | Tidak ada untuk crash ini: page 16384 tetapi mekanisme SIGILL translator; bukan SIGSEGV RELRO; `libmmkv.so arm64` COMPATIBLE; fault addr kosong; macOS M4 16 KB native berfungsi. | **RULED_OUT** untuk mekanisme crash ini |
| 9. Dapatkah penyebab dasar persis ditetapkan dari laporan ini? | Belum. Laporan membuktikan mekanisme langsung (thunk → SIGILL) dan lokasi (`liblog` entry), tetapi tidak memberi opcode/instruksi persis, versi/konfigurasi translator lengkap, atau penjelasan mengapa instruksi itu undefined. Perlu trace Berberis/byte code/versi emulator atau laporan bug upstream. | **INCONCLUSIVE** untuk akar penyebab persis |
| 10. Bukti tambahan untuk membedakan hipotesis? | `berberis: Undefined arm64 instruction ...` log/decoder trace, `ro.berberis.version`, versi emulator/system image, byte kode guest di PC, pembandingan image/translator lain, logcat Windows + guest ABI, uji APK/MMKV update di lingkungan terkontrol. | Daftar verifikasi lanjutan |

## 5. MMKV compatibility assessment

- **Identitas di APK:** `release.apk` memuat `lib/arm64-v8a/libmmkv.so` 544 072 byte,
  GNU Build ID **`1d4d460b8122bc59765ac014d2cea4a6342c6d14`** — identik dengan Build ID di
  ketiga tombstone LambdaTest. `llvm-nm`/strings menunjukkan `JNI_OnLoad` di 0xf7e0,
  `__android_log_print` PLT, string `v1.2.5`, path `/Users/lingol/Developer/mmkv/...` dan
  `../../../../src/main/cpp/native-bridge.cpp`.
- **Versi:** string `v1.2.5` + source line 103 + Build ID cocok dengan **MMKV v1.2.5**
  (rilis upstream 2020-11-13). Ini **STRONGLY_SUPPORTED**, bukan klaim dari Build ID saja.
- **Kompatibilitas 16 KB (Phase 2, tetap):** `libmmkv.so` arm64 **COMPATIBLE** — LOAD
  `p_align` 65536; RELRO end mod 0x4000 = 0 (aligned). `libmmkv.so` v7a tidak strict
  16KB-compatible (LOAD 4096) tetapi bukan library yang dikompilasi di guest arm64 LambdaTest.
  Jadi **libmmkv.so tidak termasuk 17 library arm64 yang non-compliant** dan tidak memicu
  warning 16 KB/RELRO.
- **Dokumentasi upstream:**
  - `native-bridge.cpp` v1.2.5 dan master menunjukkan `JNI_OnLoad` memang melakukan logging
    API level (`MMKVInfo("current API level = %d", ...)`) dan registrasi JNI; `JNI_OnLoad+948`
    cocok dengan panggilan log tersebut.
  - README/releases MMKV: rilis terbaru yang dilihat **v2.5.0 (2026-12-17)**; mulai v2.0.0
    hanya mendukung arsitektur 64-bit; v1.3.x LTS untuk 32-bit/API rendah; repo upstream
    menyediakan source/build Android. Tidak ada bukti bahwa update MMKV akan mengubah
    ketidakmampuan translator menerjemahkan `liblog`; logging bisa tetap memanggil
    `__android_log_print`.
  - Isu upstream yang relevan secara historis: #424 (crash di emulator x86_64 setelah
    1.1.0), #786 (SIGILL saat demo API 16 armeabi-v7a di emulator x86), keduanya lama/closed
    dan bukan stack native-bridge/liblog yang sama; tidak ada laporan upstream MMKV yang
    cocok persis ditemukan dalam pencarian ini.
- **Kesimpulan:** tidak ada bukti MMKV rusak atau penyebab langsung. MMKV hanya pemicu
  panggilan log paling awal; **jangan menuduh MMKV defective** hanya karena muncul di
  backtrace. Update MMKV belum terbukti memperbaiki dan memerlukan source/rebuild APK serta
  regresi.

## 6. ARM translation assessment

- **Bukti runtime:** host ABI x86_64, guest architecture arm64, translator
  `/system/lib64/libndk_translation.so` dengan simbol Berberis, `libnative_bridge_vdso.so`;
  crash selalu di `UndefinedInsnThunk`; translasi berjalan untuk kode `libmmkv.so` sampai
  `JNI_OnLoad+948` (berhasil menerjemahkan banyak kode sebelumnya), lalu gagal di entry
  `liblog.so __android_log_print`.
- **Dokumentasi resmi/publik:**
  - AOSP `frameworks/libs/binary_translation` (Berberis) adalah dynamic binary translator;
    implementasi upstream hanya backend RISC-V. Google mengonfirmasi di Android Issue Tracker
    #527110903 bahwa backend ARM64→x86_64 Berberis dikirim sebagai binary di Android Studio
    Emulator, **closed-source**, dan tidak menerima patch eksternal.
  - AOSP native bridge menjelaskan library guest ditangani linker guest terpisah; ABI guest
    dan host berbeda; native bridge menerjemahkan library.
  - `UndefinedInsnThunk` + SIGILL SI_QUEUE adalah perilaku yang juga dilaporkan publik
    (ReverseEngineering StackExchange; laporan pihak ketiga OpenBook/Digitalis) untuk
    instruksi ARM64 yang tidak didukung decoder/interpreter Berberis (contoh lain: `MRS`
    ID register, `SEVL/WFE`, dan instruksi crypto tertentu). Ini menunjukkan **kelas
    masalah dikenal**: translator tertentu belum/tidak mendukung sebagian instruksi.
  - Android Issue Tracker #388718417 menunjukkan bug `libndk_translation` pada AES flag
    yang diperbaiki di Emulator 35.6.7; ini menunjukkan translator pernah memiliki regresi
    fitur/instruksi dan memerlukan update emulator.
  - Tidak ditemukan laporan publik identik untuk `sdk_gphone16k_x86_64` Android 17 yang
    crash di `__android_log_print` via MMKV JNI_OnLoad dalam pencarian sumber yang ditinjau;
    ketiadaan laporan bukan bukti tidak ada bug.
- **Batasan:** BlueStacks, MEmu, Android Studio Emulator Windows, dan LambdaTest **tidak
  diasumsikan memakai translator/versi yang sama**. LambdaTest memakai image Google API 37
  `sdk_gphone16k_x86_64` + Berberis; Windows guest/engine belum terverifikasi.
- **Kesimpulan ARM translation:** untuk LambdaTest, **STRONGLY_SUPPORTED** bahwa kegagalan
  adalah incompatibilitas eksekusi ARM64 guest di bawah translator Berberis x86_64; bukan
  bukti library aplikasi rusak. Penyebab persis di dalam translator (opcode/decoder/versi)
  belum terkonfirmasi.

## 7. Korelasi dengan 16 KB / BUG-002

- LambdaTest page size **16384**; warning 16 KB memang relevan pada image 16 KB, tetapi
  **mekanisme crash ini bukan RELRO/SIGSEGV**: sinyal SIGILL, `SI_QUEUE`, `libc raise`,
  `UndefinedInsnThunk`, fault addr kosong, ESR 0. Tidak ada bukti akses tulis RELRO.
- `libmmkv.so` arm64 lolos kriteria 16 KB (COMPATIBLE); `liblog.so`/system lib adalah library
  guest platform; crash karena translasi, bukan alignment ELF library aplikasi.
- macOS M4 ARM64 dengan Android 17/16 KB + APK sama berjalan normal (USER_CONFIRMED);
  perangkat fisik 4 KB normal; LambdaTest 16 KB x86_64 gagal karena translasi ARM64.
  **Tidak cukup bukti** untuk menggabungkan BUG-001 dan BUG-002; hubungan kausal tidak
  terbukti. BUG-002 tetap OPEN/MEDIUM terpisah; jangan prioritaskan remediasi 16 KB untuk
  menjelaskan BUG-001. Jika image/emulator 16 KB juga memiliki bug translator, itu masalah
  native bridge/image, bukan bukti RELRO.

## 8. Root cause confidence & remaining uncertainties

| Lingkungan | Kesimpulan | Confidence |
|---|---|---|
| LambdaTest (Environment D) | Native crash SIGILL dari Berberis `UndefinedInsnThunk` saat translated guest entry `liblog __android_log_print`, dipanggil `libmmkv JNI_OnLoad` logging API 37; 3 proses konsisten | **VERIFIED mekanisme; STRONGLY_SUPPORTED translasi** |
| LambdaTest exact root | Opcode/instruksi persis undefined, versi `libndk_translation`/emulator, apakah bug decoder/unsupported instruction/system image API37 16KB | **INCONCLUSIVE** |
| Windows (Environment B) | Startup force close pada beberapa emulator Windows; belum ada logcat/tombstone/guest ABI | **INCONCLUSIVE / root cause UNCONFIRMED** |
| macOS M4 (Environment A) | Berjalan normal dengan APK sama; warning 16 KB | **USER_CONFIRMED** |
| Fisik (Environment C) | Startup normal 3396 ms, stabil 76 s | **VERIFIED** |
| BUG-002 | Warning 16 KB; libmmkv arm64 compliant; crash LambdaTest bukan RELRO | **OPEN/MEDIUM; tidak digabung** |

Ketidakpastian tersisa: (1) opcode/instruksi tepat di `__android_log_print`; (2) apakah
semua percobaan melibatkan library `liblog.so` Build ID sama (ya, `b0ee2350…`); (3) versi
`libndk_translation`/emulator LambdaTest dan apakah bug sudah diperbaiki di build lain;
(4) apakah APK LambdaTest SHA-256 sama dengan artefak lokal (tidak diverifikasi; hanya
Build ID `libmmkv.so` cocok); (5) apakah Windows memakai translator yang sama dan gagal pada
titik yang sama (belum ada log).

## 9. Remediation feasibility assessment

| Opsi | Teknis | Butuh source? | Dependensi | Implikasi kompatibilitas | Risiko regresi | Verifikasi | Layak tanpa source app? |
|---|---|---|---|---|---|---|---|
| Update APK/MMKV ke versi upstream lebih baru | Rebuild library MMKV open-source lalu ganti di APK | Perlu source/build pipeline dan tanda tangan; source app closed/iJiami | NDK, MMKV source, APK rebuild/signing | Belum tentu menghilangkan panggilan `__android_log_print`/bug liblog; MMKV v2 hanya 64-bit, bisa memengaruhi v7a | ABI/API/JNI/behavior MMKV berubah; APK biner berubah dan berisiko integrity/packer | Uji di LambdaTest + macOS + Windows + fisik; logcat | **TIDAK** (tidak boleh modifikasi APK pihak ketiga; source app tidak tersedia; belum terbukti) |
| Source-level workaround MMKV/logging | Ubah MMKV/level log agar tidak memanggil `__android_log_print` saat JNI_OnLoad | Perlu source MMKV + app control; source app tidak tersedia | Rebuild MMKV & APK | Dapat menghindari titik crash tertentu tetapi tidak memperbaiki translator/liblog untuk library lain; logging tetap dibutuhkan | Mengubah perilaku logging/observability; belum tentu berhasil jika crash juga saat call native lain | Uji pada image LambdaTest/Windows/macOS/fisik; pastikan log tidak mengganggu | **TIDAK** untuk fix tuntas; hanya prototipe dengan source owner |
| Update official Android Emulator / system image | Gunakan emulator/image API 37 lebih baru atau image berbeda yang translatornya diperbaiki | Tidak | Android SDK/system image, emulator update | Tidak mengubah APK; compatibility dengan API 37/16KB tetap; perlu cek catatan rilis Google | Perubahan perilaku emulator/image; bug lain muncul | Logcat startup, `Fatal signal` hilang; uji 3 launch | **YA** (lingkungan user/cloud; bukan dilakukan di host ini) |
| Native architecture support (lib x86_64/x86) | Tambah library native x86/x86_64 untuk seluruh dependency | Perlu source semua lib ARM-only/packer closed-source | NDK/vendor builds | App bisa jalan native di x86_64 tanpa translator; packer iJiami closed | Sangat tinggi; sulit tanpa source vendor; tanda tangan/APK berubah | Uji semua fitur; signing | **TIDAK** (mostly closed-source) |
| Upstream translator fix (Google/Berberis) | Laporkan bug ke Android Issue Tracker dengan tombstone/Build ID; tunggu update emulator | Tidak untuk user, perlu vendor Google | Laporan bug, image/emulator baru | Tidak mengubah app; hanya lingkungan x86_64 | Waktu perbaikan tidak pasti; upstream closed-source/no external patch | Logcat setelah emulator update | **YA sebagai eskalasi** (bukan fix langsung) |
| Alternative supported environment | Pakai ARM64 native (macOS M4 emulator / fisik / ARM64 cloud device) | Tidak | Perangkat/ARM64 emulator; sesuai kebijakan physical/available | Aplikasi berjalan normal; tidak memperbaiki x86_64 emulator | Tidak ada untuk app; hanya keterbatasan lingkungan | Baseline 3396 ms/76 s sudah VERIFIED; uji launch berulang | **YA** (solusi sementara); jangan jalankan emulator di Mac ini |
| 16 KB BUG-002 remediation | Rebuild vendor/source 17 library arm64 non-compliant + update alignment | Perlu source/vendor; `libC++_Shared.so` open-source bisa rebuild | NDK r28+/flag 16KB, vendor SDK | Terpisah dari crash LambdaTest; mengurangi warning/risiko SIGSEGV | Perubahan library vendor, ukuran/ABI, regresi | Audit ulang ELF/zipalign + runtime 16KB | **TIDAK** penuh tanpa vendor; bukan prioritas BUG-001 |

**Kesimpulan kelayakan:** perbaikan tuntas BUG-001 di dalam APK **tidak layak tanpa source
code/vendor**; opsi realistis adalah environment ARM64 native/emulator yang berfungsi,
update emulator/image, dan eskalasi bug translator ke Google. Jangan memodifikasi APK,
menambah binary yang tidak jelas sumbernya, inject runtime hook, atau menonaktifkan proteksi/
integrity/access control.

## 10. Recommended next phase (Phase 5)

1. **Eskalasi bukti LambdaTest ke upstream:** siapkan ringkasan tombstone (PID, Build ID
   `libmmkv 1d4d…`, `liblog b0ee…`, `libndk_translation 062a…`, fingerprint
   `google/sdk_gphone16k_x86_64/...:17/...`, page 16384, `UndefinedInsnThunk` + SIGILL
   SI_QUEUE) untuk laporan bug Android Emulator/Issue Tracker; jangan upload file mentah
   berisi identifier perangkat tanpa persetujuan user.
2. **Dapatkan data tambahan LambdaTest (jika user mengizinkan sesi baru):**
   `ro.berberis.version`, versi emulator/API image, `getprop ro.dalvik.vm.native.bridge`,
   `ro.product.cpu.abilist`, logcat main/system saat startup (bukan hanya crash buffer),
   tombstone `.pb` atau log `berberis: Undefined arm64 instruction 0x...`; uji apakah crash
   terjadi pada APK/varian MMKV yang berbeda untuk memastikan.
3. **Windows:** tetap kumpulkan bukti sesuai `docs/WINDOWS_DIAGNOSTICS.md`; bandingkan guest
   ABI/native bridge; jangan menyamakan dengan LambdaTest sampai ada bukti implementasi
   translator.
4. **Jangan prioritaskan BUG-002** atau mengubah APK; pertahankan BUG-002 OPEN/MEDIUM
   terpisah. Jangan mengubah library/header/dialog 16 KB tanpa keputusan berbasis bukti.
5. **Pertahankan kebijakan:** physical-device-only local; tidak meluncurkan emulator/cloud
   session di host ini; tidak uninstall/clear data; tidak upload APK/diagnostik eksternal;
   tidak commit/push.

## 10A. Phase 5 update — independent compatibility-test project

Implementasi Phase 5 selesai sebagian (build/static/unit verification); pengujian runtime
belum dijalankan.

- Proyek terisolasi: `compatibility-test/` (Kotlin + C++/JNI + NDK 28.2.13676358 + CMake
  3.22.1, AGP 9.5.3 built-in Kotlin, Gradle 9.6.0, JBR 25.0.4.1).
- Variant: A baseline (tanpa native/MMKV), B MMKV `com.tencent:mmkv-static:1.2.5`, C MMKV
  `com.tencent:mmkv:2.5.0`, D native logging JNI original (`JNI_OnLoad` +
  `__android_log_print`), masing-masing ABI arm64-v8a dan x86_64 (kecuali baseline
  ABI-independent).
- **7 APK** + manifest + checksum + ZIP lokal berhasil dibuat dan diverifikasi:
  `compatibility-test/artifacts/` dan `compatibility-test/compatibility-test-phase5-artifacts.zip`.
  Semua APK `apksigner` v1/v2/v3 true; unit test 3/3; lint 0 error/47 warning.
- **Provenance MMKV 1.2.5:** official `com.tencent:mmkv-static:1.2.5` tidak lagi tersedia
  di Maven Central/JCenter langsung (404); AAR diambil dari mirror JCenter Aliyun, SHA-256
  `0dd5f429842c5d9ce63cd31aa07c46b1098b2c8f3a72d14b0226f6922b33a318`, dan `libmmkv.so`
  arm64-nya byte-identical dengan library di `release.apk` (SHA-256 `279bb70…`, Build ID
  `1d4d460b8122bc59765ac014d2cea4a6342c6d14`). **MMKV 2.5.0** dari Maven Central (64-bit
  only).
- **Implikasi untuk hipotesis:** APK uji sekarang memisahkan baseline, logging native saja
  (D), MMKV 1.2.5 (B), dan MMKV 2.5.0 (C), pada arm64-v8a (jalur translasi) dan x86_64
  native. Belum ada bukti runtime baru; jangan mengubah klasifikasi Phase 4 sampai hasil
  pengujian tersedia. Catatan teknis: `libmmkv.so` 1.2.5 arm64 LOAD alignment 65536; x86_64
  lama LOAD alignment 4096; MMKV 2.5.0 dan `libnativelogging.so` 16384.
- **Pengujian runtime pending:** `adb devices -l` kosong/mDNS kosong; tidak ada instalasi
  APK baru atau otorisasi; emulator/cloud/upload tidak dijalankan. Lihat
  `docs/PHASE5_COMPATIBILITY_TEST.md` dan `compatibility-test/TESTING.md`.

## 10B. Phase 6 update — emulator compatibility remediation/tooling (2026-12-23)

Fokus: implementasi tooling dan evaluasi blocker remediasi aplikasi; **tidak ada perubahan
pada APK/`release.apk`/`com.woden.celestis`**, tidak ada library proprietary diekstrak/dipakai.

### Bukti runtime baru (user-confirmed; log tidak ada di repo)

- User melaporkan aplikasi diagnostik **MMKV 1.2.5 x86_64 lulus di LambdaTest** meskipun
  muncul 16 KB compatibility warning. Status: **USER_CONFIRMED**, bukan diverifikasi ulang
  dari log di repo. Ini mendukung bahwa binary MMKV 1.2.5 x86_64 native berfungsi dan
  warning 16 KB tidak dengan sendirinya mematikan aplikasi; ini **tidak** membuktikan ARM
  translation Berberis berfungsi. Varian arm64-v8a yang ditranslasi tetap **UNVERIFIED**.
- Konsekuensi untuk BUG-001: mekanisme crash LambdaTest tetap paling mungkin pada jalur
  ARM64 translation (`liblog __android_log_print` via `UndefinedInsnThunk`) dan bukan
  pada binary MMKV 1.2.5 x86_64 native; root cause Windows tetap **UNCONFIRMED** tanpa log.

### Implementasi yang dilakukan

- `scripts/compat_preflight.py`: audit read-only APK + perangkat ADB (serial eksplisit;
  diredaksi dari laporan). Memeriksa auto-detected toolchain, `aapt2` badging, signature
  `apksigner` v1/v2/v3, `zipalign -c -P 16`, ELF 16 KB resmi (`PT_LOAD.p_align >= 0x4000`,
  RELRO end aligned/fills remaining load), inventory `.so`/payload `assets/ijm_lib`, serta
  klasifikasi risiko ABI: `ABI_INDEPENDENT`, `COMPATIBLE_X86_64_NATIVE`, atau
  `X86_64_REQUIRES_ARM_TRANSLATION` (HIGH_KNOWN_RISK); device profile membedakan ARM64
  native vs x86_64 + native bridge (`X86_64_ARM_TRANSLATION_REQUIRED`).
- `scripts/test_compat_preflight.py`: 12 unit test untuk kriteria ELF/RELRO dan klasifikasi
  ABI/device — **12/12 lulus**.
- `scripts/build.sh`: `zipalign` kini memakai `-P 16` (fallback legacy `-p` hanya jika
  tool tidak mendukung; panduan resmi 16 KB), lalu menjalankan preflight read-only setelah
  signing. Diuji dengan keystore development compatibility-test (bukan keystore produksi)
  ke output sementara; build sukses, `zipalign -c -P 16` PASS, preflight mendeteksi 17
  library arm64 noncompliant 16 KB (BUG-002, tidak gagal build), hash temp
  `f6af2821cee81ff0d7d4fcff3f1712a469993081a7d715a945e5c97184f64bd1`; artefak asli tidak
  diubah.
- `compatibility-test/scripts/run-physical-tests.py`: harness otomatis untuk 4 APK arm64
  Phase 5 (3 cold start, `am start -W`, `CompatDiag` logcat, pid alive, crash buffer,
  `dumpsys activity exit-info`, screenshot/UI dump; verifies `whyred`, non-emulator,
  ARM64/API35/page4096, APK hash vs manifest; no uninstall/clear data/root/Frida).
  **Belum selesai dijalankan** karena perangkat terputus sebelum instalasi.
- Laporan preflight: `compatibility-test/reports/phase6-preflight.{json,md,log}`:
  - `release.apk`/`patched-permanent.apk`: arm64-v8a + armeabi-v7a; 48 `.so`; 17 arm64
    noncompliant 16 KB; `zipalign` PASS; x86_64 `X86_64_REQUIRES_ARM_TRANSLATION`.
  - 7 APK compatibility-test: semua signing v1/v2/v3 true, zip alignment PASS; variant
    arm64 16 KB PASS; `x86_64/mmkv-1.2.5.apk` punya 1 library LOAD 4096 (warning);
    baseline ABI-independent; arm64 ARM-only = translation risk.
- Perangkat fisik: identity terverifikasi saat terhubung (`whyred`, Redmi Note 5 Pro,
  Android 15/API 35, aarch64, page 4096, `ro.kernel.qemu` kosong, `arm64-v8a`,
  `com.woden.celestis` terpasang, package uji belum ada), lalu koneksi hilang sebelum
  `adb install` (`device not found`; `adb devices`/mDNS kosong). **Tidak ada APK uji
  terinstal**; laporan `compatibility-test/reports/phase6-device-check.txt`.

### Status remediasi per lingkungan

| Lingkungan/isu | Status | Dasar |
|---|---|---|
| Windows AMD/BlueStacks/MEmu (BUG-001) | **BLOCKED_BY_EXTERNAL_RUNTIME / root cause UNCONFIRMED** | Tidak ada log Windows; kegagalan ARM64 translation di sistem `liblog`/Berberis butuh perbaikan vendor/image atau lingkungan ARM64 native |
| macOS M4 ARM64 emulator | **PASS (USER_CONFIRMED sebelumnya)** | APK asli berjalan normal; warning 16 KB ada |
| Perangkat fisik ARM64 asli | **PASS (baseline asli Phase 2)**; APK diagnostik Phase 5 **pending/BLOCKED_BY_EXTERNAL_RUNTIME** | Device terputus sebelum instalasi/uji harness |
| LambdaTest x86_64 native | **PASS MMKV 1.2.5 x86_64 (USER_CONFIRMED baru)** | Bukti user; bukan bukti ARM translation |
| LambdaTest ARM64 translation | **UNVERIFIED** | Tidak ada log/sesi cloud pada Phase 6; crash Phase 4 tetap bukti risiko |
| Fix aplikasi di APK/source | **BLOCKED_BY_MISSING_SOURCE** | Tidak ada source app/17 library vendor/packer; memperbaiki APK proprietary dan mengganti binary bukan jalur authorized; tidak ada manifest/config resmi yang memilih translator atau menghapus kebutuhan ARM |
| Tooling preflight + build alignment | **FIXED_AND_VERIFIED (tooling scope)** | Unit test 12/12; audit 9 APK + device profile; build.sh temp build + zip16KB PASS; tidak mengklaim fix app |
| BUG-001 | OPEN/HIGH; root cause Windows UNCONFIRMED | Tanpa log runtime Windows |
| BUG-002 | OPEN/MEDIUM | 17 library arm64 noncompliant; tidak ada source vendor; preflight warning konsisten |

**Exact blocker:** crash berada di `libndk_translation.so` Berberis saat menerjemahkan
instruksi guest di `liblog.so`; aplikasi hanya membawa library ARM64/ARMv7 (0 x86/x86_64 di
`lib/`); source aplikasi/17 library vendor/packer tidak tersedia; modifikasi binary
proprietary untuk memilih/membypass translator dilarang; image Android x86_64/Windows/cloud
berada di luar host ini. Remediasi yang didukung: gunakan ARM64 native (perangkat/macOS M4),
update emulator/image resmi yang memperbaiki translator, atau uji dengan preflight +
compatibility-test di lingkungan x86_64 yang diizinkan. Tidak ada klaim Windows fixed.

## 11. Technical references

**Official / AOSP / Android**

- AOSP Berberis README: https://android.googlesource.com/platform/frameworks/libs/binary_translation/+/refs/heads/main/README.md
- AOSP Native Bridge README: https://android.googlesource.com/platform/art/+/main/libnativebridge/README.md
- Android Issue Tracker #527110903 (Berberis ARM64 backend closed-source di Android Studio Emulator; tidak menerima patch eksternal): https://issuetracker.google.com/issues/527110903
- Android Issue Tracker #388718417 (`libndk_translation` AES flag crash; diperbaiki Emulator 35.6.7): https://issuetracker.google.com/issues/388718417
- Android Developers — 16 KB page size: https://developer.android.com/guide/practices/page-sizes
- Android Developers — NDK logging `__android_log_print`: https://developer.android.com/ndk/reference/group/logging

**Upstream dependency (MMKV)**

- MMKV repository: https://github.com/Tencent/MMKV
- `native-bridge.cpp` v1.2.5: https://github.com/Tencent/MMKV/blob/v1.2.5/Android/MMKV/mmkv/src/main/cpp/native-bridge.cpp
- `native-bridge.cpp` master: https://github.com/Tencent/MMKV/blob/master/Android/MMKV/mmkv/src/main/cpp/native-bridge.cpp
- MMKV README/releases (v2.5.0; v2.0+ 64-bit only; v1.3.x LTS 32-bit): https://github.com/Tencent/MMKV/releases
- Isu historis: #424 https://github.com/Tencent/MMKV/issues/424 ; #786 https://github.com/Tencent/MMKV/issues/786

**Third-party observations (bukan dokumentasi resmi; hanya pendukung)**

- ReverseEngineering StackExchange — Berberis `UndefinedInsnThunk` / SIGILL: https://reverseengineering.stackexchange.com/questions/33723/berberis-translated-x86-64-function
- OpenBook `docs/digitalis.md` dan `compat-harness.md` — Berberis `SI_QUEUE`, `MRS` ID register SIGILL, keterbatasan translator: https://github.com/Mhsbrian/OpenBook/blob/main/docs/digitalis.md
- Digitalis — ARM64→x86_64 Berberis-based translator dan catatan upstream: https://digitalisx64.github.io/
- Frida issue #1281 — catatan native bridge/Berberis API 36/37, guest libraries vs host: https://github.com/frida/frida-core/issues/1281

**Runtime evidence proyek**

- `bug/lambdatest-crash.txt` — evidence utama LambdaTest (immutable).
- `work/verify/extracted-arm64-lib/libmmkv.so` — library dari `release.apk`, Build ID
  `1d4d460b8122bc59765ac014d2cea4a6342c6d14`, verifikasi Build ID/line 103.
- `work/verify/compat-official-analysis.json` — status 16 KB `libmmkv.so arm64` COMPATIBLE.
- `docs/STARTUP_CRASH_ANALYSIS.md`, `docs/WINDOWS_DIAGNOSTICS.md`,
  `docs/ANDROID_COMPATIBILITY.md`, `docs/STATUS.md`, `docs/FINDINGS.md`.
- Phase 5 artifacts: `compatibility-test/artifacts/build-manifest.json`,
  `compatibility-test/artifacts/SHA256SUMS.txt`,
  `compatibility-test/compatibility-test-phase5-artifacts.zip`,
  `docs/PHASE5_COMPATIBILITY_TEST.md`.
- Phase 6 tooling/evidence: `scripts/compat_preflight.py`,
  `scripts/test_compat_preflight.py`, `scripts/build.sh`,
  `compatibility-test/scripts/run-physical-tests.py`,
  `compatibility-test/reports/phase6-preflight.json`,
  `compatibility-test/reports/phase6-preflight.md`,
  `compatibility-test/reports/phase6-device-check.txt`,
  `compatibility-test/reports/phase6-build-tooling-test.log`.
