# TOOLS AND SKILLS

Penilaian tool, skill, plugin, dan MCP untuk proyek `loklok-mod`. Diverifikasi 2026-12-22
pada profil Hermes default (`~/.hermes`, Hermes Agent v1.0.8 stable, macOS 27.3 arm64).

## 1. Lingkungan Hermes

| Item | Nilai terverifikasi |
|---|---|
| Versi Hermes | v1.0.8 · stable (`/Applications/Hermes Agent.app/Contents/Resources/...`) |
| Profil aktif | `default` (`~/.hermes/`) |
| Model | `deepseek-ai/deepseek-v4.1-flash-1214` via provider `hive` |
| Config | `~/.hermes/config.yaml` (`_config_version: 60`) |
| Plugin aktif | `google`, `hermes-mobile-app-connector`, `qqbot`, `weixin` (official pinned) |
| MCP server | **tidak ada** (`mcp_servers` tidak terkonfigurasi di `config.yaml`) |
| Skill project-specific | `loklok-mod` v1.5.0 (dibuat sesi ini, kategori `projects`; diperbarui Phase 4) |
| Cron job | tidak ada job aktif; hanya ticker (`~/.hermes/cron/`) |
| Memori persisten | direktori `~/.hermes/memories` kosong sebelum sesi ini |

## 2. Kapabilitas bawaan Hermes — hasil verifikasi

| Kapabilitas | Status | Bukti verifikasi |
|---|---|---|
| Terminal execution | INSTALLED | perintah shell, build, antml, emulator dijalankan |
| Filesystem operations | INSTALLED | `read_file`, `write_file`, `patch`, `search_files` dipakai |
| Git integration | INSTALLED | `git status`, `git log`, `git diff` via terminal |
| Persistent memory | INSTALLED | tool `memory` tersedia (belum diisi; fakta proyek disimpan di repo/skill) |
| Session management | INSTALLED | sesi Hermes desktop berjalan; `session_search` tersedia |
| Context compression | INSTALLED | fitur bawaan Hermes Agent |
| Documentation management | INSTALLED | dokumen repo `docs/` + skill via `skill_manage` |
| Web/HTTP retrieval | INSTALLED | `curl` + `web_extract`/`web_search` tersedia; rilis GitHub diverifikasi via API |
| Emulator/device tooling | INSTALLED (eksternal) | `adb` Wireless ADB ke perangkat fisik; emulator/AVD dilarang untuk runtime testing (policy 2026-12-22) |

## 3. Daftar tool & skill proyek

| Tool / Skill | Kategori | Fungsi | Status | Versi | Lokasi konfigurasi | Kompatibilitas | Hasil verifikasi |
|---|---|---|---|---|---|---|---|
| `terminal` / shell | Bawaan Hermes | Eksekusi perintah, build, adb | INSTALLED | Hermes v1.0.8 | `~/.hermes/config.yaml` | Kompatibel | Berhasil (build, adb, git) |
| `read_file`/`write_file`/`patch`/`search_files` | Bawaan Hermes | Operasi file & dokumentasi | INSTALLED | Hermes v1.0.8 | bawaan | Kompatibel | Berhasil |
| `skill_manage` / `skill_view` | Bawaan Hermes | Kelola skill prosedural | INSTALLED | Hermes v1.0.8 | `~/.hermes/skills/` | Kompatibel | Skill `loklok-mod` dibuat |
| `git` CLI | Sistem | Versi & histori repo | INSTALLED | 2.54.0 (Apple) | `/usr/bin/git` | Kompatibel | `git status/log` berhasil |
| `python3` | Sistem | Script patch & verifikasi | INSTALLED | 3.9.6 (`/usr/bin/python3`) | PATH | Kompatibel (stdlib saja) | Build & verifikasi berhasil |
| `apksigner` / `zipalign` / `aapt2` | Android SDK | Align, sign, resource | INSTALLED | build-tools 36.0.0 (auto-detected terbaru) | `~/Library/Android/sdk/build-tools/36.0.0` | Kompatibel; `build.sh` auto-detect versi terbaru | `apksigner verify` v1/v2/v3 true |
| `keytool` / Java | Android Studio JBR | Signing & apksigner | INSTALLED (auto-detect) | OpenJDK 25.0.4.1 | `/Applications/Android Studio.app/Contents/jbr/Contents/Home` | Kompatibel; `build.sh` auto-detect JBR | Build berhasil tanpa set `JAVA_HOME` |
| macOS Keychain (`security`) | Sistem macOS | Simpan password signing | INSTALLED | macOS 27.3 | login keychain; item `loklok-mod-signing` / `module.keystore` | Kompatibel | `build.sh` berhasil membaca password |
| `adb` | Android SDK | Wireless ADB ke perangkat fisik | INSTALLED (tidak di PATH) | 1.0.41 / 37.0.3 | `~/Library/Android/sdk/platform-tools/adb` | Kompatibel | Terhubung via mDNS `_adb-tls-connect._tcp` + `adb connect`; inventory read-only berhasil |
| Android Emulator + AVD `Pixel_10_Pro` | Android SDK | Verifikasi runtime (HISTORIS) | INSTALLED (DILARANG dipakai) | Android 17/API 37, 16KB | `~/.android/avd/` | Tidak dipakai untuk runtime testing; policy physical-device-only | Bukti historis 2026-12-22; jangan dijalankan lagi |
| `apktool` CLI | Sistem | Decode APK | MISSING | — | tidak ada | Tidak tersedia | `command -v apktool` kosong |
| `jadx` CLI | Sistem | Decompile dex | MISSING | — | tidak ada | Tidak tersedia | `command -v jadx` kosong |
| Skill `apktool` | Skill terpasang | Panduan apktool/jadx (Bahasa Mandarin) | INSTALLED (dependensi MISSING) | 0.0.2 | `~/.hermes/skills/apktool/` | Tidak lengkap: bin `apktool`/`jadx`/`java` tidak di PATH | `skill_view` terbaca; CLI tidak tersedia |
| Skill `loklok-mod` | Skill proyek (baru) | Prosedur build/verifikasi/handoff/Phase 4–6 diagnosis | INSTALLED | 1.7.0 (2026-12-23) | `~/.hermes/skills/projects/loklok-mod/` | Kompatibel | Diperbarui Phase 3/4/5/6 via `skill_manage` |
| Plugin `google` | Plugin resmi | Integrasi Google | INSTALLED | pin `035163eb` | `~/.hermes/plugins/` | Tidak relevan untuk proyek | Terdaftar di config |
| Plugin `hermes-mobile-app-connector` | Plugin resmi | Konektor aplikasi mobile | INSTALLED | pin `104633df` | `~/.hermes/plugins/` | Tidak relevan | Terdaftar di config |
| Plugin `qqbot` | Plugin resmi | Integrasi QQ | INSTALLED | pin `29d4315d` | `~/.hermes/plugins/` | Tidak relevan | Terdaftar di config |
| Plugin `weixin` | Plugin resmi | Integrasi Weixin | INSTALLED | pin `29d4315d` | `~/.hermes/plugins/` | Tidak relevan | Terdaftar di config |
| GitHub MCP | MCP | Operasi GitHub | OPTIONAL | — | tidak dikonfigurasi | `gh` belum login; `curl` API publik cukup | Rilis diverifikasi via REST API |
| Filesystem MCP | MCP | Akses file | REDUNDANT | — | tidak dikonfigurasi | — | Tool file bawaan sudah cukup |
| Documentation MCP | MCP | Pencarian dokumentasi | REDUNDANT | — | tidak dikonfigurasi | — | Dokumen repo + web tool cukup |
| Context7 MCP | MCP | Dokumentasi library | OPTIONAL | — | tidak dikonfigurasi | Tidak perlu untuk proyek ini | Tidak diperlukan |

## 4. Evaluasi skill khusus proyek (usulan `Continue.md`)

| Usulan skill | Kebutuhan | Keputusan |
|---|---|---|
| `project-context-recovery` | Alur baca dokumen + git status tiap sesi | Digabung ke skill `loklok-mod` (tidak perlu skill terpisah) |
| `project-documentation` | Update STATUS/HANDOFF/CHANGELOG/DECISIONS | Digabung ke `loklok-mod` |
| `android-artifact-inventory` | Inventaris asset/artefak & hash | Digabung ke `loklok-mod` |
| `android-build-environment` | Path JDK/build-tools/adb/emulator | Tercatat di `docs/ENVIRONMENT.md` + `loklok-mod` |
| `artifact-integrity-verification` | Verifikasi hash, anchor, header dex | Digabung ke `loklok-mod` |
| `dependency-management` | Audit tool/plugin/MCP | Tercatat di dokumen ini; tidak perlu skill khusus |
| `session-handoff` | Prosedur serah-terima | Tercatat di `SESSION_HANDOFF.md` + `loklok-mod` |
| `technical-reporting` | Format laporan teknis | Digabung ke `loklok-mod` (Bahasa Indonesia) |

Satu skill konsolidasi `loklok-mod` dipilih agar tidak ada delapan skill kecil yang
duplikatif dan membebani indeks skill.

## 5. Penilaian akhir

| Skill / Plugin | Function | Status | Recommendation |
|---|---|---|---|
| Terminal & filesystem bawaan | Eksekusi perintah, baca/tulis file | INSTALLED | Pertahankan; sudah terverifikasi |
| Git bawaan | Kontrol versi & histori | INSTALLED | Pertahankan; commit/push hanya dengan izin |
| Memori persisten & sesi | Konteks lintas sesi | INSTALLED | Gunakan secukupnya; fakta proyek di repo/skill |
| `skill_manage` | Skill prosedural | INSTALLED | Pertahankan; update skill bila ada pelajaran baru |
| Skill `loklok-mod` | Prosedur proyek (context recovery, build, verifikasi, handoff) | INSTALLED | Pertahankan sebagai skill utama proyek |
| Skill `apktool` | Panduan decode APK/jadx | INSTALLED (dependensi MISSING) | Opsional; jangan andalkan sampai `apktool`/`jadx`/Java di PATH |
| `apktool` / `jadx` CLI | Decode APK & dex | MISSING | Tidak wajib untuk build/patch; pasang hanya bila user minta analisis statik |
| Android build-tools 36.0.0 | `zipalign`/`apksigner`/`aapt2` | INSTALLED | Pertahankan; `build.sh` auto-detect versi terbaru (override `BUILD_TOOLS` tersedia) |
| Android Studio JBR 25 | Java/keytool untuk signing | INSTALLED | Pertahankan; `build.sh` auto-detect JBR (override `JAVA_HOME` tersedia) |
| `adb` + perangkat fisik (Wireless ADB) | Verifikasi runtime default & eksklusif | INSTALLED | Pertahankan; selalu target eksplisit + verifikasi identitas; jangan pakai emulator/AVD/BlueStacks; jangan uninstall/clear data |
| Android Emulator / AVD / BlueStacks | Verifikasi runtime | INSTALLED (DILARANG) | Jangan dijalankan; fallback otomatis ke emulator dilarang; jika tidak ada perangkat fisik, lanjutkan analisis offline dan laporkan |
| Plugin `google`, `hermes-mobile-app-connector`, `qqbot`, `weixin` | Integrasi lain (bawaan) | INSTALLED | Tidak relevan dengan proyek; biarkan (jangan hapus tanpa alasan) |
| GitHub MCP | Operasi GitHub terautentikasi | OPTIONAL | Tidak diperlukan sekarang; `curl` API publik cukup untuk verifikasi rilis |
| Filesystem MCP | Akses file eksternal | REDUNDANT | Jangan pasang; tool bawaan sudah cukup |
| Documentation MCP | Pencarian dokumentasi | REDUNDANT | Jangan pasang |
| Context7 MCP | Dokumentasi library | OPTIONAL | Tidak diperlukan untuk proyek APK ini |
| Keystore permanen baru (`~/Library/Application Support/LoklokMod/signing/module.keystore`) | Signing lokal terotorisasi (identitas baru) | INSTALLED | Pertahankan; backup file + password Keychain; tidak kompatibel in-place dengan APK publish |
| Keystore asli `work/build/module.keystore` | Signing in-place update APK publish | MISSING (unavailable permanen) | Jangan dicari lagi; build baru butuh uninstall/reinstall untuk menggantikan instalasi publish |
| Perangkat fisik Xiaomi Redmi Note 5 Pro via Wireless ADB | Runtime testing / compatibility diagnostics | INSTALLED (terhubung) | Satu-satunya target runtime; read-only, jangan uninstall/clear data; page size 4096 |
| Tooling analisis 16 KB (`aapt2`, `zipalign -P 16`, parser ELF) | Diagnostik kompatibilitas | INSTALLED | Pertahankan; hasil ada di `docs/ANDROID_COMPATIBILITY.md` |

## 6. Catatan instalasi & keamanan

- Tidak ada instalasi, upgrade, atau penghapusan dependency yang dilakukan sesi ini
  (sesuai aturan assessment awal); hanya memakai tool yang sudah ada.
- Tidak ada API key/kredensial yang ditulis ke dokumentasi atau repo.
- Tidak ada MCP/plugin baru yang diinstal; tidak ada kode pihak ketiga tak terverifikasi
  yang dijalankan.
- `gh` CLI ada tetapi belum terautentikasi; verifikasi rilis memakai `curl` ke GitHub REST
  API publik.

## 7. Phase 3 — diagnostik eksternal Windows (tanpa menjalankan emulator di host ini)

- Checklist untuk user Windows: `docs/WINDOWS_DIAGNOSTICS.md` (minimum required,
  optional supporting, expected diagnostic results, cara return evidence). Mencakup host
  processor architecture, emulator product/version, Android version/API, guest ABI/abilist,
  page size, APK SHA-256, app version, startup logcat, exit-info, Java/native crash records,
  dropbox crash.
- Phase 4 evidence LambdaTest: `bug/lambdatest-crash.txt` immutable; tiga crash native
  (PID 4342/4437/4519) dengan SIGILL SI_QUEUE; Berberis `UndefinedInsnThunk` di
  `libndk_translation.so`; guest `liblog __android_log_print` dipanggil `libmmkv JNI_OnLoad`;
  MMKV v1.2.5/Build ID `1d4d…`; page size 16384; `libmmkv.so` arm64 COMPATIBLE 16 KB.
  Detail: `docs/NATIVE_CRASH_ANALYSIS.md`. Tidak ada upload/cloud session baru pada Phase 4.
- Status tool lokal tetap sama: physical Wireless ADB eksklusif; Android Emulator/AVD/
  BlueStacks di Mac **DILARANG**; tidak ada dependency baru.
- Phase 3 knowledge: macOS M4 ARM64 Android Studio Emulator 16 KB dengan APK sama berjalan
  normal (warning 16 KB = BUG-002); Windows AMD x86_64 emulator (Android Studio + BlueStacks
  + lainnya) install sukses, splash lalu force close (BUG-001, root cause UNCONFIRMED);
  BUG-001 dan BUG-002 terpisah; guest ABI Windows belum diukur; host AMD x86_64 tidak
  otomatis berarti guest x86_64.
- Skill `loklok-mod` v1.7.0 memuat aturan Phase 3/4/5/6; jangan bertanya ulang apakah APK macOS vs
  Windows berbeda (USER_CONFIRMED sama); jangan menganggap akses properti `qemu.*` sebagai
  bukti terminasi; jangan memprioritaskan remediasi 16 KB tanpa bukti keterkaitan.
- Phase 5 tooling: `compatibility-test/` — 7 APK + manifest/SHA256SUMS + ZIP lokal;
  build/verify/package via `./scripts/build-all.sh`; unit test 3/3, lint 0 error/47 warning;
  signing development khusus (bukan keystore Loklok); runtime testing pending (tidak ada
  perangkat/otorisasi); lihat `docs/PHASE5_COMPATIBILITY_TEST.md` dan
  `compatibility-test/TESTING.md`.
- Phase 6 tooling: `scripts/compat_preflight.py` (+ unit test 12/12), `scripts/build.sh`
  (`zipalign -P 16` + preflight; diuji output sementara dengan keystore dev compatibility),
  `compatibility-test/scripts/run-physical-tests.py` (harness perangkat; device terputus
  sebelum instalasi); Frida/JADX/Ghidra/Apktool/apkanalyzer tidak tersedia; tidak ada MCP
  lokal yang dipakai. Bukti user MMKV 1.2.5 x86_64 PASS di LambdaTest (USER_CONFIRMED)
  bukan bukti ARM translation; lihat `docs/NATIVE_CRASH_ANALYSIS.md` 10B.
