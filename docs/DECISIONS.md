# DECISIONS

Keputusan arsitektur & operasional proyek. Format: ID, tanggal, keputusan, alasan, bukti.
Keputusan historis direkonstruksi dari kode/dokumen yang ada dan ditandai
(DOCUMENTED/VERIFIED).

## D-001 — Patch byte equal-length, bukan rebuild smali

- Tanggal: historis (2026-12-04, DOCUMENTED/VERIFIED)
- Keputusan: jangan pernah `apktool b` ulang dex; ubah byte di tempat dengan panjang sama.
- Alasan: rebuild smali pernah menghasilkan `IncompatibleClassChangeError` saat runtime
  ("Found interface X, but class was expected") karena output R8 kehilangan relasi
  synthetic access-bridge.
- Konsekuensi: hanya rename string equal-length; struktur dex tetap identik; header dex
  wajib dihitung ulang (lihat D-006).

## D-002 — Pertahankan byte terkompresi asli; tanpa recompress entry tak tersentuh

- Tanggal: historis (2026-12-04, VERIFIED)
- Keputusan: `scripts/rawcopy.py` menyalin ulang container secara toleran dan memakai
  kembali byte compressed asli untuk entry yang tidak berubah; `compress_type` asli
  dipertahankan.
- Alasan: APK sengaja malformed (entry tumpang tindih, nama cp437 tidak valid) sehingga
  `unzip`/`zipalign`/`apktool b`/`apksigner` menolak input; recompression meledakkan ukuran
  hingga ~25 MB ekstra.
- Bukti: build baru 2026-12-22 mempertahankan 5 030 entry; hanya entry target + manifest
  yang berubah isi.

## D-003 — Script repo mem-patch kedua ABI; asset publish lama hanya arm64

- Tanggal: historis + verifikasi 2026-12-22
- Keputusan: `apply_patches.py` mem-patch `lib/arm64-v8a/libprotect.so` (`0xEE07`) dan
  `lib/armeabi-v7a/libprotect.so` (`0x10523`).
- Alasan: build historis hanya mem-patch arm64 sehingga instalasi 32-bit masih menampilkan
  toast. Offset kedua library berbeda; anchor masing-masing muncul tepat sekali.
- Catatan: asset publish `87100e…` ternyata masih hanya arm64 (v7a `makeText`=1).
  Build baru dari repo sudah kedua ABI; v7a belum diuji di hardware 32-bit.
- Offset/jumlah selalu diverifikasi ulang dengan pemeriksaan anchor (abort bila ≠1).

## D-004 — Jangan membuka kembali bypass paywall VIP 1080P

- Tanggal: 2026-10-25 (VERIFIED/DOCUMENTED)
- Keputusan: tutup permanen investigasi bypass 1080P sisi klien.
- Alasan: otorisasi server-side; `getPlayerList` hanya mengirim rendition `-sd`; token CDN
  `hdnts` berumur pendek; tiga investigasi gagal; user menerima hasilnya.
- Pengecualian: hanya jika user membawa observasi baru sendiri. Trick yang terbukti
  (tap iklan saat rewarded ad untuk menutup lebih cepat) dicatat di DEAD-ENDS.

## D-005 — Auto-tapper accessibility-service berstatus HOLD

- Tanggal: 2026-10-25 (DOCUMENTED)
- Keputusan: jangan mulai membangun auto-tapper tanpa izin eksplisit user.
- Status: hold belum pernah dicabut per 2026-12-22.

## D-006 — Pulihkan refresh header dex di `apply_patches.py`

- Tanggal: 2026-12-22 (VERIFIED)
- Keputusan: tambahkan `recompute_dex_header()` (SHA-1 offset 12 dari byte 32 ke atas,
  lalu adler32 offset 8 dari byte 12 ke atas) setelah rename string dex.
- Alasan: kode tidak melakukan refresh meskipun `docs/FINDINGS.md` mengklaim demikian;
  asset publish yang diterima memiliki header yang sudah di-refresh. Memperbaiki kode
  membuat rebuild konsisten dengan deliverable.
- Bukti: `classes.dex` hasil fix byte-identik dengan asset publish (`sha256 ba9890e5…`);
  header valid (checksum & SHA-1 cocok).

## D-007 — Struktur dokumentasi & bahasa

- Tanggal: 2026-12-22
- Keputusan: `docs/STATUS.md` adalah ekuivalen kanonik `PROJECT_STATUS.md` — tidak dibuat
  file duplikat `PROJECT_STATUS.md`. Dokumen baru (`SESSION_HANDOFF.md`, `CHANGELOG.md`,
  `DECISIONS.md`, `TOOLS_AND_SKILLS.md`) ditulis dalam Bahasa Indonesia. Dokumen lama
  berbahasa Inggris tetap berbahasa Inggris saat diperbarui.
- Alasan: instruksi `Continue.md` meminta dokumentasi baru berbahasa Indonesia tetapi
  mempertahankan bahasa dokumen yang sudah ada, dan melarang duplikasi dokumen ekuivalen.
- Komunikasi, laporan, dan update progres kepada user memakai Bahasa Indonesia.

## D-008 — Tidak menambah MCP server; plugin default dibiarkan

- Tanggal: 2026-12-22
- Keputusan: tidak menginstal GitHub/Filesystem/Documentation/Context7 MCP. Tidak mengubah
  plugin yang aktif (`google`, `hermes-mobile-app-connector`, `qqbot`, `weixin`).
- Alasan: tool bawaan (terminal, filesystem, git, web, skill, memori) sudah cukup; MCP
  filesystem/documentation redundan; `gh` belum terautentikasi sehingga GitHub API via
  `curl` publik sudah cukup untuk memverifikasi rilis; tidak boleh instal integrasi tanpa
  kebutuhan.

## D-009 — APK biner tidak masuk git; `release.apk` lokal dipulihkan

- Tanggal: historis + 2026-12-22
- Keputusan: tetap `.gitignore` semua `*.apk`; simpan `release.apk` di root repo lokal
  (git-ignored) setelah verifikasi SHA-256; artefak uji di `work/verify/` (git-ignored).
- Alasan: blob 78–143 MB permanen di riwayat git; GitHub menolak >100 MiB. `release.apk`
  adalah input wajib build dan sebelumnya tidak ada di mesin ini.

## D-010 — Verifikasi emulator sebagai bukti tambahan, bukan pengganti perangkat

- Tanggal: 2026-12-22
- Keputusan: gunakan AVD `Pixel_10_Pro` untuk menguji perilaku toast/startup dan
  mereproduksi artefak bug, lalu kembalikan emulator ke keadaan semula (install
  `release.apk` pristine, hapus file sementara, matikan emulator).
- Alasan: perangkat fisik tidak terpasang; emulator valid untuk membuktikan perbedaan
  Toast window antara build patch dan pristine.
- Batasan: hasil emulator (arm64 Android 17, 16KB) tidak menggantikan uji perangkat fisik
  arm64/32-bit; patch v7a tetap belum teruji hardware.

## D-011 — Jangan push/commit tanpa izin; pertahankan file user

- Tanggal: 2026-12-22
- Keputusan: perubahan sesi dibiarkan uncommitted; `Continue.md` dan `bug/` (untracked
  milik user) tidak diubah/dihapus. Tidak ada operasi git destruktif.
- Alasan: aturan proyek melarang push tanpa otorisasi eksplisit dan melarang membuang
  perubahan user.

## D-012 — Signing identity permanen baru di luar repo; password di macOS Keychain

- Tanggal: 2026-12-22 (VERIFIED)
- Keputusan: buat keystore permanen baru di
  `~/Library/Application Support/LoklokMod/signing/module.keystore` (PKCS12, alias `pk`,
  RSA 4096, berlaku 10000 hari), dengan password acak kuat yang disimpan hanya di macOS
  Keychain (service `loklok-mod-signing`, account `module.keystore`). Keystore uji lama
  `work/verify/test.keystore` dipertahankan.
- Alasan: keystore asli dinyatakan user tidak tersedia permanen; proyek butuh identitas
  signing yang dapat dipakai ulang untuk pengembangan/testing lokal terotorisasi.
- Aturan turunan: tidak ada password di source/script/log/dokumen; `build.sh` tidak pernah
  auto-generate kunci dan gagal keras bila keystore hilang; `.gitignore` mengecualikan pola
  keystore/kredensial; password diteruskan ke `apksigner` lewat `env:`.
- Bukti: `keytool -list -v` sukses; build dua kali deterministik dengan kunci baru
  (`3cbd8370…`); uji path keystore hilang ditolak.

## D-013 — Auto-deteksi environment build tanpa instalasi dependency

- Tanggal: 2026-12-22 (VERIFIED)
- Keputusan: `scripts/build.sh` otomatis memilih `JAVA_HOME` dari Android Studio JBR bila
  tidak ada Java valid di environment, dan memilih versi build-tools terbaru di
  `$ANDROID_HOME/build-tools` (fallback `~/Library/Android/sdk`, kini `36.0.0`). Override
  tetap bisa lewat `JAVA_HOME`, `ANDROID_HOME`/`ANDROID_SDK_ROOT`, `BUILD_TOOLS`.
- Alasan: Java tidak ada di `PATH`; versi build-tools dapat berubah. Hardcode `35.0.0`
  sebelumnya membuat build gagal. Tidak perlu instal dependency baru.
- Bukti: build tanpa env var berhasil memakai JBR OpenJDK 25 + build-tools 36.0.0.

## D-014 — Batasan kompatibilitas instalasi signing identity baru

- Tanggal: 2026-12-22 (VERIFIED secara teknis; tidak diuji instalasi)
- Keputusan: dokumentasikan bahwa keystore baru adalah signer berbeda dari APK publish
  `87100e…`; instalasi new-key di atas instalasi publish tidak bisa in-place
  (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`) dan butuh uninstall/reinstall. Tidak melakukan
  uninstall/penghapusan data aplikasi pada perangkat/user.
- Alasan: aturan Android tentang signature match + batasan eksekusi user (jangan uninstall
  aplikasi di perangkat terhubung, jangan hapus data aplikasi). Build baru tetap valid
  untuk instalasi bersih atau perangkat yang sudah memakai identitas baru.
- Konsekuensi: backup keystore permanen + password wajib; kehilangan keduanya mengulang
  masalah yang sama.

## D-015 — Physical-device-only via Wireless ADB sebagai runtime testing default & eksklusif

- Tanggal: 2026-12-22
- Keputusan: semua runtime testing memakai perangkat fisik rooted lewat Wireless ADB, target
  eksplisit dengan identitas terverifikasi. Emulator/AVD/`Pixel_10_Pro`/BlueStacks dilarang,
  tidak boleh membuat emulator baru, dan tidak boleh fallback otomatis. Jika tidak ada
  perangkat fisik, lanjutkan analisis offline dan laporkan kebutuhan koneksi.
- Alasan: instruksi user; menghindari hasil emulator yang tidak mewakili perangkat dan
  mencegah perintah tidak sengaja ke target salah.
- Konsekuensi: kebijakan dipersist di `AGENTS.md`, skill `loklok-mod`, `ENVIRONMENT.md`,
  `STATUS.md`, `ANDROID_COMPATIBILITY.md`. Serial/IP/identifier sensitif diredaksi.

## D-016 — Assessment kompatibilitas 16 KB bersifat read-only dan tidak menutupi warning (SUPERSEDED oleh D-018; angka library dikoreksi)

- Tanggal: 2026-12-22 (VERIFIED)
- Keputusan: analisis 16 KB dilakukan read-only (ELF `PT_LOAD`/`PT_GNU_RELRO`, ZIP
  alignment, `aapt2`, `zipalign -c -P 16`, `apksigner`), klasifikasi
  COMPATIBLE/INCOMPATIBLE/UNKNOWN/REQUIRES_SOURCE_REBUILD/REQUIRES_VENDOR_UPDATE. Tidak
  menyembunyikan dialog, tidak mengubah platform protection, tidak mengedit header ELF
  manual; perbaikan hanya lewat rebuild source/vendor update.
- Alasan: hasil membuktikan 24/24 library arm64 tidak strict-compatible (RELRO `p_align=1`
  semua; 2 LOAD 4096; 16 LOAD 16384; 6 LOAD 65536); packaging ZIP sudah lolos. Patch byte
  mod tidak mengubah alignment; klaim root cause tanpa bukti dilarang.
- Konsekuensi: tanpa source code/vendor update, bagian ini tetap terbuka; dokumen
  `docs/ANDROID_COMPATIBILITY.md` menjadi referensi utama.

## D-017 — Perangkat fisik: read-only inventory, tanpa instalasi/uninstall saat konflik signer

- Tanggal: 2026-12-22 (VERIFIED)
- Keputusan: lakukan inventory read-only; sebelum instalasi wajib cek aplikasi terpasang dan
  kompatibilitas signer. Karena aplikasi terpasang memakai signer lama `49f756b4…` (asset
  publish `87100e…`) dan build baru memakai `672352f1…`, instalasi tidak dilakukan dan
  konflik dilaporkan. Jangan uninstall/clear data atau mengubah security setting/perangkat.
- Alasan: aturan safety user; Android menolak update lintas signer dan uninstall akan
  menghapus data.
- Bukti: `dumpsys package` menunjukkan 3.27.1 (3230), base.apk 142 912 332 byte, signer
  digest `49f756b4…`; perangkat tetap tidak berubah setelah assessment.

## D-018 — Koreksi kriteria resmi 16 KB (menggantikan klasifikasi D-016)

- Tanggal: 2026-12-22 Phase 2 (VERIFIED)
- Keputusan: gunakan kriteria resmi
  https://developer.android.com/guide/practices/page-sizes — `PT_LOAD.p_align >= 0x4000`;
  RELRO compliant jika tidak ada RELRO, atau `(VirtAddr+MemSiz) % 0x4000 == 0`, atau RELRO
  mengisi seluruh sisa LOAD segment; `PT_GNU_RELRO.p_align=1` **bukan** kriteria gagal.
  ZIP uncompressed `.so` harus `zipalign -P 16`.
- Alasan: klasifikasi D-016 sebelumnya (24/24 INCOMPATIBLE karena `p_align=1`) salah.
  Hasil terkoreksi: arm64 7 COMPATIBLE / 17 INCOMPATIBLE (2 LOAD <16 KB + 16 RELRO
  non-compliant, union 17); v7a 4/20; `assets/ijm_lib` 8/8 compliant.
- Konsekuensi: `docs/ANDROID_COMPATIBILITY.md` dan `docs/STARTUP_CRASH_ANALYSIS.md` memakai
  matriks resmi; klaim lama dipertahankan sebagai riwayat koreksi. RELRO non-compliance
  dapat menyebabkan SIGSEGV runtime di 16 KB (Phase 2 menyebutnya hipotesis BUG-001; Phase 3
  memisahkannya menjadi BUG-002 dan menilai bukan penjelasan umum BUG-001 — lihat D-021).

## D-019 — BUG-001: startup crash emulator/BlueStacks, koreksi dari kegagalan instalasi (DIPERJELAS/DIPISAH OLEH D-021)

- Tanggal: 2026-12-22 Phase 2 (USER_REPORTED / INCONCLUSIVE)
- Keputusan: registri **BUG-001** — instalasi berhasil di Android Emulator dan BlueStacks;
  splash screen tampil lalu force close saat startup; perangkat fisik normal. Semua
  referensi "kegagalan instalasi" di dokumen dibatalkan/dikoreksi. Jangan klaim root cause
  tanpa logcat/tombstone/exit-info; jangan jalankan emulator/BlueStacks.
- Alasan: koreksi instruksi user; bukti runtime emulator/BlueStacks tidak tersedia di repo.
  Hipotesis: RELRO 16 KB, ABI/ARM translation, anti-emulator `qemu.*`, perbedaan build/signer,
  process termination.
- Konsekuensi: perlu bukti tambahan (hash APK yang diuji, logcat, exit-info, spesifikasi
  lingkungan) sebelum investigasi lanjut.

## D-020 — Baseline startup read-only perangkat fisik sebagai acuan sehat

- Tanggal: 2026-12-22 Phase 2 (VERIFIED)
- Keputusan: perangkat fisik yang ada dipakai sebagai baseline sehat secara read-only:
  verifikasi identitas sebelum sesi, streaming hash APK terpasang, `am force-stop` (tanpa
  clear data)+`am start -W`, observasi ≥60 detik, screenshot, logcat pid aplikasi, exit-info.
  Tidak memakai root/instrumentasi; tidak install/uninstall/replace APK.
- Alasan: membedakan crash emulator/BlueStacks dari perilaku build yang terpasang di fisik
  (`87100e…`, SHA-256 verified) dan memenuhi syarat observasi 60 detik.
- Bukti: COLD `Status ok`, 3396 ms, PID 11202 stabil ±76 detik, foreground Home, tanpa crash
  pid aplikasi; hanya GMS (`gle.android.gms`) yang SIGSEGV di logcat.

## D-021 — Pisahkan BUG-001 (Windows emulator startup FC) dan BUG-002 (16 KB warning)

- Tanggal: 2026-12-22 Phase 3 (USER_CONFIRMED)
- Keputusan: **BUG-001 = Windows Emulator Startup Force Close** (HIGH, OPEN, root cause
  UNCONFIRMED): Windows AMD x86_64, Android Studio Emulator + BlueStacks + emulator lain →
  instalasi sukses, splash tampil, force close; **BUG-002 = Android 16 KB Compatibility
  Warning** (MEDIUM, OPEN): warning 16 KB; aplikasi tetap berfungsi di macOS M4 16 KB.
  Isu dipisah permanen; BUG-002 tidak diasumsikan menyebabkan BUG-001; remediasi 16 KB
  tidak diprioritaskan tanpa bukti.
- Alasan: user mengonfirmasi macOS M4 ARM64 Android Studio Emulator (`Pixel_10_Pro`,
  Android 17/API 37, 16 KB) berjalan normal dengan APK yang sama; Windows AMD x86_64
  emulator gagal; baseline fisik ARM64 normal. Ini membantah hipotesis umum Phase 2 bahwa
  RELRO/16 KB adalah penyebab startup crash.
- Konsekuensi: 16 KB/RELRO menjadi **RULED_OUT** sebagai penjelasan umum A vs B, tetapi
  tetap HYPOTHESIS terbatas hanya bila page size Windows 16 KB dan ada SIGSEGV pada library
  non-compliant. Akses properti `qemu.*` bukan bukti terminasi.

## D-022 — Identitas APK macOS vs Windows dan deprioritaskan build/signer

- Tanggal: 2026-12-22 Phase 3 (USER_CONFIRMED)
- Keputusan: user mengonfirmasi **APK yang sama** diuji di macOS M4 dan Windows AMD. Jangan
  bertanya ulang apakah APK berbeda; jangan mengasumsikan SHA-256 tertentu tanpa verifikasi
  independen; perbedaan build/signer **RULED_OUT** sebagai penjelasan discrepansi A vs B
  dan dideprioritaskan. Checklist Windows tetap meminta hash APK untuk arsip verifikasi.
- Alasan: lingkungan berbeda dengan file APK sama menghasilkan outcome berbeda; perbedaan
  build tidak dapat menjelaskan discrepansi tersebut.
- Konsekuensi: fokus investigasi pada perbedaan lingkungan (host/guest ABI, ARM translation,
  native runtime, API/engine/page size), bukan signing/build.

## D-023 — Hipotesis prioritas Phase 3 dan checklist Windows

- Tanggal: 2026-12-22 Phase 3 (HYPOTHESIS/INCONCLUSIVE; bukti Windows belum ada)
- Keputusan: urutan diagnostik: (1) cross-architecture/guest ABI & ARM translation;
  (2) native runtime/loading compatibility; (3) Android runtime environment differences;
  (4) BUG-002/RELRO (RULED_OUT umum; HYPOTHESIS terbatas); (5) anti-emulator `qemu.*`
  (rendah, bukan bukti); (6) build/signer (RULED_OUT A vs B); (7) process termination/OOM
  (INCONCLUSIVE); (8) Java/SDK exception (INCONCLUSIVE). Buat
  `docs/WINDOWS_DIAGNOSTICS.md` untuk mengumpulkan bukti minimum/opsional dan cara
  interpretasi/kirim. Jangan menjalankan emulator di Mac; physical Wireless ADB tetap
  satu-satunya target runtime lokal.
- Alasan: host AMD x86_64 ≠ guest ABI; guest ABI/page size/API Windows belum diketahui;
  tidak ada logcat/tombstone/exit-info Windows. Korelasi arsitektur saja bukan bukti root
  cause.
- Konsekuensi: Phase 4 menunggu bukti Windows (guest ABI/abilist/native bridge, page size,
  API, hash APK, startup logcat, exit-info, crash records) sebelum klasifikasi/root cause;
  APK dan baseline fisik tidak diubah.

## D-024 — Crash native LambdaTest: Berberis UndefinedInsnThunk, bukan defect MMKV/16 KB

- Tanggal: 2026-12-23 Phase 4 (VERIFIED mekanisme; INCONCLUSIVE opcode persis)
- Keputusan: menerima `bug/lambdatest-crash.txt` sebagai evidence utama; mencatat
  Environment D (host x86_64, guest arm64, Android 17/API 37, image `sdk_gphone16k_x86_64`,
  page 16384, native bridge Berberis). Tiga crash native konsisten (PID 4342/4437/4519)
  adalah `SIGILL SI_QUEUE` dari `berberis::UndefinedInsnThunk` saat translated guest entry
  `liblog.so __android_log_print` dipanggil logging `MMKVInfo` di `libmmkv.so JNI_OnLoad`
  (MMKV v1.2.5, API 37). MMKV bukan defect terbukti; 16 KB RELRO bukan mekanisme; opcode
  persis belum teridentifikasi.
- Alasan: backtrace host/guest + Build ID + disassembly/strings `libmmkv.so` (Build ID
  `1d4d…` cocok `release.apk`) menunjukkan jalur translasi, bukan logika MMKV atau RELRO;
  ExitInfo `reason=5 APP CRASH(NATIVE)`; `reason=4` PID4519 duplikat satu kejadian.
- Konsekuensi: H1 STRONGLY_SUPPORTED/H2 VERIFIED untuk LambdaTest; H4 RULED_OUT untuk crash
  ini; BUG-001 tetap OPEN/HIGH dengan root cause Windows UNCONFIRMED; BUG-002 tetap
  OPEN/MEDIUM terpisah; `docs/NATIVE_CRASH_ANALYSIS.md` dibuat.

## D-025 — Remediasi Phase 4: eskalasi translator/environment, bukan modifikasi APK

- Tanggal: 2026-12-23 Phase 4 (rencana; belum dieksekusi)
- Keputusan: perbaikan tuntas crash translator tidak layak dilakukan di APK tanpa source/
  vendor (translator ARM64 Berberis proprietary; upstream tidak menerima patch eksternal;
  MMKV update belum terbukti memperbaiki). Opsi realistis: gunakan lingkungan ARM64 native
  yang berfungsi (macOS M4 emulator/fisik), update emulator/image resmi, dan eskalasi bug ke
  Android Issue Tracker dengan tombstone/Build ID. Jangan modifikasi APK/third-party binary,
  inject hook, bypass proteksi/integrity, upload diagnostik/APK eksternal, atau memulai
  sesi/kredit cloud baru.
- Alasan: bukti menunjukkan kegagalan di `libndk_translation.so` Berberis pada `liblog`
  system; BUG-002 tidak terbukti terkait; aturan Phase 4 melarang perubahan biner/hook.
- Konsekuensi: Phase 5 fokus pada laporan upstream/data tambahan (jika diizinkan) dan bukti
  Windows; artefak dan APK tetap utuh.

## D-026 — Proyek compatibility-test terisolasi dengan dependency official terverifikasi

- Tanggal: 2026-12-23 Phase 5 (implementasi/build/static VERIFIED; runtime pending)
- Keputusan: membuat proyek Android Gradle terisolasi `compatibility-test/` (Kotlin, C++,
  JNI, NDK 28.2.13676358, CMake 3.22.1, AGP 9.5.3, Gradle 9.6.0) dengan 4 variant (A
  baseline, B MMKV 1.2.5, C MMKV 2.5.0, D native logging) dan varian ABI arm64-v8a/x86_64
  untuk B/C/D; setiap variant memakai application ID unik sesuai spesifikasi; baseline
  ABI-independent. Signing memakai identitas development khusus di
  `compatibility-test/signing/` (Keychain `loklok-compat-test-signing`), bukan keystore
  Loklok. MMKV 1.2.5 diambil dari mirror JCenter Aliyun karena Maven Central/JCenter 404,
  diverifikasi AAR SHA-256 `0dd5f429…` dan `libmmkv.so` arm64 byte-identical dengan APK
  asli; MMKV 2.5.0 dari Maven Central (64-bit only).
- Alasan: memisahkan variabel logging native, MMKV versi lama/baru, dan ARM translation
  secara terkontrol tanpa memakai library proprietary APK; artefak harus reproducible dan
  signing tidak boleh menyentuh identitas produksi.
- Konsekuensi: 7 APK + manifest/checksum/ZIP dibuat dan tervalidasi; pengujian runtime
  perangkat fisik/LambdaTest/Windows masih pending; jangan menandai runtime-verified atau
  mengubah klasifikasi Phase 4 sebelum hasil runtime nyata.

## D-027 — Pending runtime testing Phase 5: no device/authorization, no cloud/emulator

- Tanggal: 2026-12-23 Phase 5 (BOLEH diverifikasi setelah bukti)
- Keputusan: tidak menginstal APK uji ke perangkat atau menjalankan pengujian runtime pada
  Phase 5 build karena `adb devices -l`/mDNS kosong dan tidak ada otorisasi instalasi;
  emulator/AVD/BlueStacks/cloud session/upload tetap dilarang. APK disiapkan untuk manual
  testing eksternal; status artefak = build/static/unit verified, runtime pending.
- Alasan: kebijakan physical-device-only + Wireless ADB + izin instalasi; tidak boleh
  mengklaim hasil runtime tanpa bukti. Pengujian lokal di emulator/cloud melanggar aturan.
- Konsekuensi: Phase 6 harus menjalankan urutan `TESTING.md` pada perangkat fisik (dengan
  izin) atau lingkungan manual eksternal dan mencatat PASS/FAIL/logcat/exit-info sebelum
  kesimpulan causation.

## D-028 — Compatibility preflight & build alignment tooling (Phase 6)

- Tanggal: 2026-12-23 (FIXED_AND_VERIFIED untuk lingkup tooling)
- Keputusan: menambahkan `scripts/compat_preflight.py` (audit read-only APK+device, auto
  toolchain, `aapt2`/`apksigner`/`zipalign`/ELF 16 KB resmi, klasifikasi ABI/translation)
  + `scripts/test_compat_preflight.py` (12 unit test), dan memperbarui `scripts/build.sh`
  untuk `zipalign -P 16` (fallback legacy) + preflight read-only setelah signing.
- Alasan: official Android 16 KB guidance menyarankan `zipalign -P 16`; audit otomatis
  mencegah regresi ABI/signing/alignment dan memberi klasifikasi risiko ARM translation
  sebelum build dianggap siap. Tidak mengubah APK/source proprietary.
- Konsekuensi: preflight audit 9 APK sukses (reproduksi 17 library arm64 noncompliant),
  build.sh temp build dengan keystore dev compatibility-test sukses + zip16KB PASS
  (hash temp `f6af2821…`), artefak asli tetap utuh. Tooling bukan fix crash emulator.

## D-029 — Remediasi aplikasi blocked; physical runtime harness pending (Phase 6)

- Tanggal: 2026-12-23 (BLOCKED_BY_MISSING_SOURCE / BLOCKED_BY_EXTERNAL_RUNTIME)
- Keputusan: tidak memodifikasi APK proprietary/`libmmkv.so`/library vendor untuk
  memilih/membypass translator; tidak membuat aplikasi diagnostik baru. Aplikasi tetap
  hanya ARM64/ARMv7 (0 x86/x86_64 di `lib/`); source app/17 library vendor/packer tidak
  tersedia; crash berada di `libndk_translation.so` Berberis saat menerjemahkan
  `liblog.so`. Remediasi yang didukung adalah lingkungan ARM64 native, update emulator/image
  resmi, atau pengujian eksternal dengan preflight. Menambahkan harness
  `compatibility-test/scripts/run-physical-tests.py` untuk APK Phase 5; perangkat `whyred`
  terverifikasi singkat lalu terputus sebelum instalasi; tidak ada APK uji terinstal.
- Alasan: aturan Phase 6 melarang modifikasi binary proprietary untuk evade, tidak ada
  source; bukti user MMKV 1.2.5 x86_64 PASS di LambdaTest (USER_CONFIRMED) bukan bukti ARM
  translation; runtime Windows/ARM64 translated belum terukur.
- Konsekuensi: BUG-001 tetap OPEN/HIGH root cause Windows UNCONFIRMED; BUG-002 OPEN/MEDIUM;
  harness siap dijalankan ulang saat perangkat terhubung; jangan klaim Windows fixed atau
  runtime ARM64 diagnostic verified.
