# Compatibility Preflight Report

Generated (UTC): 2026-12-23T03:53:32Z

## Toolchain

- JDK: openjdk version "25.0.4.1" 2026-08-18
- Build-tools: 36.0.0
- NDK: 28.2.13676358
- CMake: 3.22.1

## APKs

| APK | Package | ABI(s) | 16KB ELF | Zip 16KB | x86_64 host | Device | Issues |
|---|---|---|---|---|---|---|---|
| `release.apk` | `com.woden.celestis` | arm64-v8a, armeabi-v7a | WARN | PASS | X86_64_REQUIRES_ARM_TRANSLATION | n/a | SIGNING_VERIFICATION_FAILED, 16KB_ELF_NONCOMPLIANT:17 |
| `work/verify/patched-permanent.apk` | `com.woden.celestis` | arm64-v8a, armeabi-v7a | WARN | PASS | X86_64_REQUIRES_ARM_TRANSLATION | n/a | 16KB_ELF_NONCOMPLIANT:17 |
| `compatibility-test/artifacts/arm64-v8a/baseline.apk` | `dev.compatibility.baseline` | ABI-independent | PASS | PASS | COMPATIBLE_ABI_INDEPENDENT | n/a | - |
| `compatibility-test/artifacts/arm64-v8a/mmkv-1.2.5.apk` | `dev.compatibility.mmkvlegacy` | arm64-v8a | PASS | PASS | X86_64_REQUIRES_ARM_TRANSLATION | n/a | - |
| `compatibility-test/artifacts/arm64-v8a/mmkv-latest.apk` | `dev.compatibility.mmkvlCurrent` | arm64-v8a | PASS | PASS | X86_64_REQUIRES_ARM_TRANSLATION | n/a | - |
| `compatibility-test/artifacts/arm64-v8a/native-logging.apk` | `dev.compatibility.nativelogging` | arm64-v8a | PASS | PASS | X86_64_REQUIRES_ARM_TRANSLATION | n/a | - |
| `compatibility-test/artifacts/x86_64/mmkv-1.2.5.apk` | `dev.compatibility.mmkvlegacy` | x86_64 | WARN | PASS | COMPATIBLE_X86_64_NATIVE | n/a | 16KB_ELF_NONCOMPLIANT:1 |
| `compatibility-test/artifacts/x86_64/mmkv-latest.apk` | `dev.compatibility.mmkvlCurrent` | x86_64 | PASS | PASS | COMPATIBLE_X86_64_NATIVE | n/a | - |
| `compatibility-test/artifacts/x86_64/native-logging.apk` | `dev.compatibility.nativelogging` | x86_64 | PASS | PASS | COMPATIBLE_X86_64_NATIVE | n/a | - |
