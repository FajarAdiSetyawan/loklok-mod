# FINDINGS

Static facts about this APK, each with how it was verified. Offsets are byte offsets
inside the **uncompressed payload** of the named entry, not inside the APK file.

## Why byte patches instead of smali

`apktool d` works, but `apktool b` on this tree has already produced a build that crashed
at runtime with `IncompatibleClassChangeError` ("Found interface X, but class was
expected"). R8-optimized output loses synthetic access-bridge relationships in a
disassemble/reassemble round-trip even though `class_defs` and access flags look untouched.

So the rule here is: **never rebuild the dex from smali.** Change bytes in place, and only
in ways that keep the dex structurally identical. That is what an equal-length string
rename does — the `string_data_item` uleb128 length prefix stays the same length, so no
offset, index or table shifts. The dex header's SHA-1 (offset 12, over bytes from offset
32) and adler32 (offset 8, over bytes from offset 12) must then be recomputed, in that
order. `scripts/apply_patches.py` does this since 2026-12-22; before that fix it renamed
the string without refreshing the header (the published accepted build *does* have a
refreshed header — verified: the fixed script reproduces the published `classes.dex`
byte for byte, `sha256 ba9890e5…`).

## Patch 1 — keygate, `classes.dex`

| | |
|---|---|
| Entry | `classes.dex` (150 728 bytes uncompressed) |
| Anchor | `Lcom/dpmods/dpdialog;` at offset 52 878, exactly 1 occurrence |
| Replace | `Lcom/dpmods/dpdxalog;` (equal length, 21 bytes) |

The mod resolves its dialog class by name from native code. After the rename the lookup
misses. The caller handles the miss without aborting, so the app, playback and the mod's
other hooks keep working — the gate simply never appears. This is why the app still starts
normally; a throw inside the packer's init would have killed the process.

Verified on device 2026-10-07: overlay absent after 45 s of interactive use (the gate
normally fires 15–45 s after launch, once Home is interactive).

## Patch 2 — toast, `libprotect.so`

| Entry | Size | Anchor | Offset |
|---|---|---|---|
| `lib/arm64-v8a/libprotect.so` | 615 272 | `makeText` | `0xEE07` (60 935) |
| `lib/armeabi-v7a/libprotect.so` | 487 152 | `makeText` | `0x10523` (66 851) |

Replace with `makeTexT` (equal length, 8 bytes), 1 occurrence each.

Counter-intuitive and worth stating plainly: the toast text and its reflection targets are
**not in the dex**. They live in `libprotect.so`, which also holds `Toast`,
`com/kimochi/mod` and the mod's certificate PEM. Renaming `makeText` makes the mod's
reflection lookup for `android.widget.Toast.makeText` miss; the mod catches the miss and
soft-fails, so the toast is skipped without breaking init.

Verified on device 2026-10-23 across two cold starts, arm64. Published release asset
`87100e…` contains only the arm64 toast patch (v7a `makeText` still present, verified
2026-12-22); the current repo script patches both ABIs. Fresh build verified on the
Android 17 / 16KB emulator 2026-12-22: zero Toast windows during startup, while pristine
`release.apk` triggers a Toast window for ~2.7 s under the same harness. The v7a patch is
still untested on 32-bit hardware.

There is one other `makeText` in the APK: `assets/audience_network/classes2.dex` (Meta
Audience Network SDK, 1 occurrence). It is unrelated to the mod and is deliberately not
patched. The APK contains only two ABIs (`arm64-v8a`, `armeabi-v7a`); there is no x86
library to patch.

### Why the toast text cannot be replaced, only removed

The brand string is VM-encrypted. Searches of the dex, `resources.arsc`, every native lib
and the iJiami payloads found no plaintext form, in both raw and UTF-16. The deliverable
therefore removes the toast instead of rebranding it.

## Why the container must be re-copied

The APK zip is deliberately malformed: entries overlap, and `META-INF/services` contains a
name that is invalid in cp437. Consequences (re-verified 2026-12-22):

- `apktool` and `apksigner` reject the file (`apksigner verify` → `ApkFormatException:
  Malformed ZIP entry: res/anim/a0.xml`).
- `unzip -t` and `zipalign -c -v 4` on this host **do pass** with current tools — so their
  acceptance is not a validity proof; use `apksigner`/structural checks.

`scripts/rawcopy.py` walks the central directory, tolerates padding and signature gaps,
decompresses each entry to verify its CRC, then re-emits a clean zip. Untouched entries are
copied using their **original raw compressed bytes**, not recompressed — recompression is
what previously bloated builds.

### The 82 MB illusion and the size floor

`release.apk` is 78–82 MB, but the sum of `csize` across its 5 030 entries is ~142 MB. The
difference is overlap obfuscation — physically shared byte ranges. Any clean, signable
rebuild therefore has a hard floor near **142 MB** all-ABI, or **~134 MB** arm64-only
(drop `lib/armeabi-v7a`, `lib/x86*`, and non-arm64 `assets/ijm_lib`).

A consequence worth knowing: forcing `ZIP_STORED` on `.so` or `ijm_lib` entries produced a
167 MB build with no benefit on Android 14. Keep each entry's original `compress_type`.

## App's own paywall strings (for reference only)

Inside `resources.arsc` (6 611 504 bytes, stored uncompressed) the VIP dialog strings are
UTF-8, not UTF-16:

| String | Offset |
|---|---|
| `Activate VIP` | `0x3DE8F` |
| `Current quality is a VIP benefit` | `0x44D48` |
| `Try again later` | `0x49DE2` |
| `Watch Ad` | `0x4AE2A` |
| `Watch ads to enjoy for free` | `0x44C2F` |

Editing these changes wording only; the dialog still appears, because the decision is made
server-side. See [DEAD-ENDS.md](DEAD-ENDS.md).

## Packer behaviour

iJiami uses a **VM interpreter**, not `InMemoryDexClassLoader`. A full heap scan for the
`dex\n035` magic found no app dex in memory, and no app dex exists on disk. The real gate
logic therefore cannot be read or patched statically — this is the reason several
approaches below are closed rather than merely untried.

## Kompatibilitas 16 KB page size (2026-12-22, read-only; Phase 2 corrected)

Detail lengkap dan matriks 48 library ada di
[STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md) bagian 3; ringkasan juga di
[ANDROID_COMPATIBILITY.md](ANDROID_COMPATIBILITY.md). Ringkasan terverifikasi dengan
kriteria resmi (https://developer.android.com/guide/practices/page-sizes):

- `extractNativeLibs=true`; seluruh 48 `lib/**/*.so` (24 `arm64-v8a` + 24 `armeabi-v7a`)
  dikompresi (deflated), tidak ada `.so` stored; `zipalign -c -P 16 -v 4` lolos untuk
  `release.apk` maupun `work/verify/patched-permanent.apk`. ZIP alignment **COMPATIBLE**.
- **Koreksi kriteria:** `PT_GNU_RELRO.p_align=1` bukan alasan gagal. Library compliant jika
  semua `PT_LOAD.p_align >= 0x4000` dan RELRO memenuhi salah satu: tidak ada RELRO;
  `(VirtAddr + MemSiz) % 0x4000 == 0`; atau RELRO mengisi seluruh sisa LOAD segment.
- ELF `arm64-v8a`: **7 COMPATIBLE** (`libadt_ops.so`, `libbarhopper_v3.so`, `libmmkv.so`,
  `libmod.so`, `libnms.so`, `libprotect.so`, `libsigner.so`) dan **17 INCOMPATIBLE**
  (`libBugly_Native.so`, `libC++_Shared.so`, `libapminsighta.so`, `libapminsightb.so`,
  `libapplovin-native-crash-reporter.so`, `libbuffer_pgl.so`, `libcipherdb.so`,
  `libconscrypt_jni.so`, `libfile_lock_pgl.so`, `libfine.so`, `libhyphenate.so`,
  `libimage_processing_util_jni.so`, `libpglarmor.so`, `libsls_producer.so`,
  `libsurface_util_jni.so`, `libtt_ugen_layout.so`, `libyyeva.so`). Dua library LOAD
  `<16 KB` (`libC++_Shared.so`, `libfine.so`); 16 library RELRO non-compliant (termasuk
  `libC++_Shared.so`, gabungan union 17).
- ELF `armeabi-v7a`: **4 COMPATIBLE** (`libbuffer.so`, `libfile_lock.so`, `libmod.so`,
  `libprotect.so`), **20 INCOMPATIBLE**. `assets/ijm_lib` (8 file, termasuk x86/x86_64)
  **8/8 compliant** menurut kriteria ELF, tetapi bukan library JNI `lib/`.
- Klaim lama "24/24 INCOMPATIBLE" (semua karena `p_align=1`) **dibatalkan**. Dialog emulator
  16 KB menampilkan 24 library termasuk 7 yang officially compliant → perilaku dialog
  emulator dicatat `INCONCLUSIVE`, tidak menggeser klasifikasi resmi.
- RELRO non-compliance dapat memicu **SIGSEGV** saat runtime di perangkat 16 KB (dokumentasi
  resmi); pada perangkat fisik 4 KB tidak terjadi. `libC++_Shared.so` (INCOMPATIBLE) terlihat
  dimuat saat startup di perangkat fisik (`nativeloader ... libC++_Shared.so ...: ok`).
- APK tidak memiliki `lib/x86` atau `lib/x86_64`; `aapt2 badging` melaporkan `native-code:
  'arm64-v8a' 'armeabi-v7a'`. minSdk 23, targetSdk 35, compileSdk 36.
- Perbandingan `release.apk` vs `patched-permanent.apk`: isi berbeda hanya `classes.dex`,
  dua `libprotect.so`, `META-INF/MANIFEST.MF`, dan signature (`ANDROID.*` → `PK.*`); semua
  library native lain identik, sehingga status 16 KB shared library sama untuk kedua APK.
- Perangkat fisik terhubung (Redmi Note 5 Pro, Android 15/API 35) ber-page-size 4096 dan
  sudah terpasang build publish `87100e…` (SHA-256 verified; signer `49f756b4…`) — tidak
  bisa update in-place dengan keystore permanen baru (`672352f1…`); tidak ada
  uninstall/instalasi dilakukan.
- **BUG-001 Phase 2 (HISTORIS, diperjelas Phase 3):** instalasi berhasil di emulator, splash
  tampil, lalu force close saat startup; perangkat fisik normal (baseline COLD `Status ok`,
  3396 ms, stabil >76 detik, tanpa crash pid aplikasi). Detail terkoreksi Phase 3 di bawah
  dan `STARTUP_CRASH_ANALYSIS.md`.

## Startup crash Windows vs macOS dan BUG-001/BUG-002 (2026-12-22 Phase 3)

Status: lihat detail & hipotesis di [STARTUP_CRASH_ANALYSIS.md](STARTUP_CRASH_ANALYSIS.md);
checklist bukti Windows di [WINDOWS_DIAGNOSTICS.md](WINDOWS_DIAGNOSTICS.md).

- **BUG-001 — Windows Emulator Startup Force Close** (HIGH, OPEN, root cause UNCONFIRMED):
  Windows **AMD x86_64**, Android Studio Emulator + **BlueStacks** + emulator lain →
  instalasi SUCCESS, splash DISPLAYED, startup FAILED/force close; semua emulator Windows
  yang dicoba menunjukkan gejala sama. Guest ABI, API, page size Windows **UNKNOWN**; belum
  ada logcat/tombstone/exit-info Windows.
- **Environment A macOS M4 (USER_CONFIRMED):** Apple Silicon M4, host ARM64, Android Studio
  Emulator `Pixel_10_Pro`, Android 17/API 37, ARM64 system image, page size 16 KB →
  instalasi/splash/startup SUCCESS, aplikasi berfungsi; warning 16 KB PRESENT, force close NO.
- **APK yang sama** dipakai di macOS M4 dan Windows AMD (USER_CONFIRMED); jangan bertanya
  ulang apakah APK berbeda. SHA-256 kedua instalasi belum diverifikasi independen; jangan
  mengasumsikan sama dengan `87100e…` perangkat fisik. **H6 (perbedaan build/signer)
  RULED_OUT** sebagai penjelasan discrepansi A vs B.
- **BUG-002 — Android 16 KB Compatibility Warning** (MEDIUM, OPEN): warning pada system
  image 16 KB; aplikasi tetap berfungsi di macOS M4 16 KB. Dipisah permanen dari BUG-001;
  **jangan mengasumsikan BUG-002 menyebabkan BUG-001** dan jangan prioritaskan remediasi
  16 KB sampai ada bukti keterkaitan. Warning/RELRO 16 KB **RULED_OUT** sebagai penjelasan
  umum A vs B karena macOS M4 16 KB dengan APK sama berfungsi; tetap HYPOTHESIS untuk
  Windows hanya bila page size guest 16 KB dan ada bukti SIGSEGV library non-compliant.
- **Native inventory (VERIFIED offline):** 56 `.so` dalam APK — 24 `lib/arm64-v8a`,
  24 `lib/armeabi-v7a`, 0 `lib/x86`, 0 `lib/x86_64`, 8 payload packer `assets/ijm_lib`
  (`arm64-v8a`, `armeabi`, `x86`, `x86_64` × `libexec.so`/`libexecmain.so`). `lib/` ARM-only;
  `assets/ijm_lib` membawa payload x86/x86_64 packer tetapi bukan library JNI `lib/`.
- **Host vs guest:** host Windows AMD x86_64 tidak otomatis berarti guest ABI x86_64;
  guest ABI harus diukur (`ro.product.cpu.abilist*`, `ro.dalvik.vm.native.bridge`).
  macOS M4 guest ARM64 cocok dengan library `arm64-v8a`; Windows guest ABI/translation
  belum diketahui. Hipotesis prioritas: (1) cross-architecture/guest ABI & ARM translation
  (HYPOTHESIS), (2) native loading/runtime compatibility (HYPOTHESIS), (3) Android runtime
  environment differences (INCONCLUSIVE), (4) BUG-002/RELRO (RULED_OUT umum; HYPOTHESIS
  terbatas Windows 16 KB), (5) anti-emulator `qemu.*` (HYPOTHESIS rendah; akses properti
  bukan bukti terminasi), (6) build/signer (RULED_OUT untuk A vs B), (7) process termination/
  OOM (INCONCLUSIVE), (8) Java/SDK exception (INCONCLUSIVE).
- **Tidak dapat diperbaiki tanpa source** jika penyebabnya library ARM-only yang tidak
  tersedia untuk x86/x86_64 atau translasi ARM yang tidak mendukung; butuh rebuild source/
  vendor update, bukan patch byte mod; jangan bypass security/integrity.
- **Rekomendasi Phase 4:** kumpulkan bukti Windows minimum via `WINDOWS_DIAGNOSTICS.md`
  (environment, guest ABI/page size/API, hash APK, logcat startup, exit-info, crash
  records), lalu klasifikasikan crash (Java/native/translation/termination) berdasarkan log.
  Tidak menjalankan emulator di Mac; baseline fisik tidak diulang tanpa alasan.

## Phase 4 — Crash native LambdaTest (2026-12-23, evidence baru)

Detail lengkap: [NATIVE_CRASH_ANALYSIS.md](NATIVE_CRASH_ANALYSIS.md). Sumber utama:
`bug/lambdatest-crash.txt` (immutable).

- **Environment D (VERIFIED runtime):** host ABI `x86_64`, guest `arm64`, Android 17/API 37,
  image `sdk_gphone16k_x86_64` (`google/sdk_gphone16k_x86_64/emu64xa16k:17/CP31.260623.009/15923651:userdebug/dev-keys`),
  page size 16384, native bridge `/system/lib64/libndk_translation.so` dengan simbol
  Berberis (`BuildId 062a896d948cc468a865033a6bc04fa7`), `libnative_bridge_vdso.so`.
- **Tiga crash native konsisten (PID 4342/4437/4519, `DefaultDispatch`, uptime 3 s/2 s/2 s):**
  `Fatal signal 4 (SIGILL), code -1 (SI_QUEUE)`, fault addr kosong, ESR 0. Host backtrace:
  `libc.so raise+165` → `libndk_translation.so berberis::UndefinedInsnThunk+13` →
  `/memfd:exec`. Guest backtrace: `liblog.so __android_log_print+0/+4` → `libmmkv.so 0x22b90`
  → `libmmkv.so JNI_OnLoad+948` → `libnative_bridge_vdso.so`. Build ID sama di ketiganya;
  hanya offset JIT, PC guest (+0/+4), PID/TID, alamat, dan uptime berbeda.
- **ExitInfo:** `reason=5 APP CRASH(NATIVE)` untuk 4342/4437/4519; PID 4519 punya record
  `reason=4 APP CRASH(EXCEPTION)` timestamp sama = duplikat satu kejadian, bukan crash Java
  terpisah. PID 4254 `EXIT_SELF` bukan crash; PID 3393 `reason=5` tanpa tombstone di file =
  exit record tambahan, bukan kejadian keempat terverifikasi.
- **Mekanisme langsung (VERIFIED):** translator Berberis gagal pada instruksi guest
  undefined di entry `liblog __android_log_print` yang dipanggil dari logging
  `MMKVInfo("current API level = %d", ...)` di `libmmkv.so JNI_OnLoad`; thunk memicu SIGILL
  software (`SI_QUEUE`), proses mati. **Penyebab opcode persis: INCONCLUSIVE.**
- **MMKV:** `release.apk` `libmmkv.so` Build ID `1d4d460b8122bc59765ac014d2cea4a6342c6d14`
  cocok dengan tombstone; string `v1.2.5` + `native-bridge.cpp` line 103 (upstream v1.2.5)
  + argumen register mendukung **MMKV v1.2.5** (bukan klaim dari Build ID saja). MMKV hanya
  pemanggil logging; **tidak terbukti defective**; update MMKV belum terbukti memperbaiki.
- **16 KB/BUG-002:** `libmmkv.so arm64` COMPATIBLE (LOAD 65536, RELRO end aligned); crash
  LambdaTest adalah SIGILL translator, bukan SIGSEGV RELRO; `libmmkv.so` bukan bagian 17
  library non-compliant. **BUG-002 tetap OPEN/MEDIUM terpisah**; tidak cukup bukti
  menggabungkan BUG-001 dan BUG-002.
- **H1–H8 Phase 4:** H1 cross-architecture/translation **STRONGLY_SUPPORTED** (LambdaTest),
  HYPOTHESIS/INCONCLUSIVE (Windows); H2 native runtime crash **VERIFIED** (LambdaTest),
  INCONCLUSIVE (Windows); H3 environment **INCONCLUSIVE**; H4 RELRO/16 KB **RULED_OUT**
  untuk crash ini (Windows INCONCLUSIVE); H5 `qemu.*` RULED_OUT LambdaTest / HYPOTHESIS
  rendah Windows; H6 build/signer RULED_OUT; H7 OOM/process termination RULED_OUT
  LambdaTest; H8 Java/SDK RULED_OUT LambdaTest; Windows semua belum terkonfirmasi.
- **BUG-001 tetap OPEN/HIGH dengan root cause Windows UNCONFIRMED**; LambdaTest dicatat
  sebagai related reproducible environment dengan confirmed native crash; jangan menyalin
  root cause LambdaTest ke Windows tanpa log Windows.
- **Remediasi:** tidak layak fix tuntas dalam APK tanpa source/vendor; opsi realistis =
  environment ARM64 native, update emulator/image, eskalasi bug translator ke Google
  (closed-source ARM64 backend; tidak menerima patch eksternal); jangan modifikasi APK/
  library/proteksi atau upload diagnostik tanpa izin.
