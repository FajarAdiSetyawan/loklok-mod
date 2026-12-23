# Artifacts — compatibility-test Phase 5

APK yang sudah diverifikasi beserta manifest dan daftar checksum:

- `arm64-v8a/baseline.apk` — `dev.compatibility.baseline` (ABI-independent)
- `arm64-v8a/mmkv-1.2.5.apk` — `dev.compatibility.mmkvlegacy` (arm64-v8a)
- `arm64-v8a/mmkv-latest.apk` — `dev.compatibility.mmkvlCurrent` (arm64-v8a)
- `arm64-v8a/native-logging.apk` — `dev.compatibility.nativelogging` (arm64-v8a)
- `x86_64/mmkv-1.2.5.apk` — `dev.compatibility.mmkvlegacy` (x86_64)
- `x86_64/mmkv-latest.apk` — `dev.compatibility.mmkvlCurrent` (x86_64)
- `x86_64/native-logging.apk` — `dev.compatibility.nativelogging` (x86_64)
- `build-manifest.json` — toolchain, dependency provenance, hash, ABI, signing, verifikasi.
- `SHA256SUMS.txt` — SHA-256 setiap APK.

Lihat `../TESTING.md` untuk prosedur pengujian dan matriks interpretasi. Jangan
mendistribusikan ulang signing key/password; ZIP hanya berisi APK, manifest, checksum, dan
instruksi.
