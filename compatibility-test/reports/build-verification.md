# Build Verification Report — compatibility-test (Phase 5)

Generated (UTC): 2026-12-23T03:10:30Z

## Toolchain

| Item | Value |
|---|---|
| java | 25.0.4.1 2026-08-18 |
| gradle | 9.6.0 |
| androidGradlePlugin | 9.5.3 |
| kotlin | built-in Kotlin (AGP 9.5.3 / Gradle 9.6.0 embedded Kotlin 2.3.21) |
| compileSdk | 36 |
| platform | android-36 |
| targetSdk | 35 |
| minSdk | 23 |
| buildTools | 36.0.0 |
| ndk | 28.2.13676358 |
| cmake | 3.22.1 |

## Artifacts

| Artifact | Application ID | ABI | Size (bytes) | SHA-256 | Signing v1/v2/v3 |
|---|---|---|---:|---|---|
| arm64-v8a/baseline.apk | dev.compatibility.baseline | ABI-independent | 661691 | `9945eaf229318a846827fafce4f8779d90a467a6b283693a9840cd1e8b0f6bc1` | True/True/True |
| arm64-v8a/mmkv-1.2.5.apk | dev.compatibility.mmkvlegacy | arm64-v8a | 1237806 | `04b7001f6a19f17f3c7ca54fc264efc0d1f0bbc0181dd8a6cdac880c22644967` | True/True/True |
| x86_64/mmkv-1.2.5.apk | dev.compatibility.mmkvlegacy | x86_64 | 1279002 | `743833b68731dd790708483bc464ec3129a55c03f93ff615049a1d173c388f3e` | True/True/True |
| arm64-v8a/mmkv-latest.apk | dev.compatibility.mmkvlCurrent | arm64-v8a | 1853091 | `ff65c85f321e88916af4b6aa34eebc18afe3fa0781e48ef1d7c1486e9bdd99de` | True/True/True |
| x86_64/mmkv-latest.apk | dev.compatibility.mmkvlCurrent | x86_64 | 1836560 | `e994f064c24ba7a466d85e4c08fdc87c213fc2dc44f3e8851d6c931614ed223b` | True/True/True |
| arm64-v8a/native-logging.apk | dev.compatibility.nativelogging | arm64-v8a | 682563 | `622ef492977f9f96bac5c89e7c1a9367acb57b80ae1168fe2392aeb49fac147d` | True/True/True |
| x86_64/native-logging.apk | dev.compatibility.nativelogging | x86_64 | 682542 | `e7b08b343531d841387cb0c351ad7099ede4216806e6abc36b9b2ae4999499c2` | True/True/True |

## Dependency provenance

- `com.tencent:mmkv-static:1.2.5`: AAR SHA-256 `0dd5f429842c5d9ce63cd31aa07c46b1098b2c8f3a72d14b0226f6922b33a318`, arm64 `libmmkv.so` SHA-256 `279bb70adddc9ad5cc2861b3cd951052fccd300a2068f651ada898758dc0c9fc`, cocok dengan library asli `release.apk`: True
- `com.tencent:mmkv:2.5.0`: AAR SHA-256 `75665155eacc7cbb2785c07c304b8d1d76156bba03639c82f04f93ba0491689d`, ABI di AAR: arm64-v8a, x86_64

## Static verification

- Unit tests: {'executed': True, 'tests': 3, 'failures': 0, 'errors': 0, 'skipped': 0}
- Lint: 0 errors, 47 warnings, 0 notes
- All packages: application ID, minSdk/targetSdk, ABI inventory, native library inventory, signature schemes v1/v2/v3, and dependency library byte comparison PASS.
- Native logging APK: `JNI_OnLoad` dan `Java_dev_compatibility_nativelogging_NativeBridge_probe` ada; `libnativelogging.so` LOAD alignment >= 16 KB.

## Runtime status

Belum dijalankan pada Phase 5 build ini; pengujian perangkat fisik/LambdaTest/Windows memerlukan lingkungan eksternal yang diizinkan.
