#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -z "${JAVA_HOME:-}" ]; then
  if [ -x "/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/java" ]; then
    export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
  else
    echo "ERROR: JAVA_HOME not set and Android Studio JBR not found." >&2
    exit 1
  fi
fi
export JAVA_HOME
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/build-tools/36.0.0:$ANDROID_HOME/platform-tools:$PATH"

KEYSTORE="${COMPAT_KEYSTORE:-$ROOT/signing/compat-test-dev.keystore}"
case "$KEYSTORE" in
  *LoklokMod*module.keystore*|*work/verify/test.keystore*)
    echo "ERROR: refusing to use a Loklok production/project keystore for compatibility tests." >&2
    exit 1
    ;;
esac
if [ ! -f "$KEYSTORE" ]; then
  echo "ERROR: dedicated compatibility-test signing keystore missing: $KEYSTORE" >&2
  echo "This project uses a separate development identity; it never uses or regenerates Loklok keys." >&2
  exit 1
fi
if [ -z "${COMPAT_STORE_PASSWORD:-}" ]; then
  if command -v security >/dev/null 2>&1; then
    COMPAT_STORE_PASSWORD="$(security find-generic-password -s loklok-compat-test-signing -a compat-test-dev.keystore -w)" || {
      echo "ERROR: macOS Keychain item loklok-compat-test-signing/compat-test-dev.keystore missing." >&2
      exit 1
    }
  else
    echo "ERROR: COMPAT_STORE_PASSWORD not set and macOS Keychain unavailable." >&2
    exit 1
  fi
fi
export COMPAT_KEYSTORE="$KEYSTORE"
export COMPAT_STORE_PASSWORD
export COMPAT_KEY_ALIAS="${COMPAT_KEY_ALIAS:-compatdev}"
export COMPAT_KEY_PASSWORD="${COMPAT_KEY_PASSWORD:-$COMPAT_STORE_PASSWORD}"

mkdir -p reports artifacts/arm64-v8a artifacts/x86_64

./gradlew \
  :baseline:assembleRelease \
  :mmkvlegacy:assembleRelease \
  :mmkvLatest:assembleRelease \
  :nativelogging:assembleRelease \
  test lint --console=plain 2>&1 | tee reports/gradle-build.log

cp baseline/build/outputs/apk/release/baseline-release.apk artifacts/arm64-v8a/baseline.apk
cp mmkvlegacy/build/outputs/apk/arm64/release/mmkvlegacy-arm64-release.apk artifacts/arm64-v8a/mmkv-1.2.5.apk
cp mmkvlegacy/build/outputs/apk/x8664/release/mmkvlegacy-x8664-release.apk artifacts/x86_64/mmkv-1.2.5.apk
cp mmkvLatest/build/outputs/apk/arm64/release/mmkvLatest-arm64-release.apk artifacts/arm64-v8a/mmkv-latest.apk
cp mmkvLatest/build/outputs/apk/x8664/release/mmkvLatest-x8664-release.apk artifacts/x86_64/mmkv-latest.apk
cp nativelogging/build/outputs/apk/arm64/release/nativelogging-arm64-release.apk artifacts/arm64-v8a/native-logging.apk
cp nativelogging/build/outputs/apk/x8664/release/nativelogging-x8664-release.apk artifacts/x86_64/native-logging.apk

python3 scripts/verify-and-manifest.py 2>&1 | tee reports/verify.log
python3 scripts/package-artifacts.py 2>&1 | tee reports/package.log
