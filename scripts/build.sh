#!/usr/bin/env bash
# End-to-end rebuild of the patched Loklok APK from a pristine original.
#
#   ./scripts/build.sh release.apk out/patched.apk
#
# Environment:
#   JAVA_HOME    optional; auto-detects Android Studio JBR when unset/missing
#   ANDROID_HOME / ANDROID_SDK_ROOT   optional; defaults to ~/Library/Android/sdk
#   BUILD_TOOLS  optional; auto-detects the newest installed build-tools version
#   KEYSTORE     optional; defaults to the permanent local keystore outside the repo:
#                ~/Library/Application Support/LoklokMod/signing/module.keystore
#   KEYSTORE_ALIAS            optional; default "pk"
#   KEYSTORE_PASS             optional; otherwise read from macOS Keychain
#   KEYSTORE_KEYCHAIN_SERVICE optional; default "loklok-mod-signing"
#   KEYSTORE_KEYCHAIN_ACCOUNT optional; default "module.keystore"
#
# No password is hardcoded and no signing key is generated automatically. A missing
# permanent keystore is a hard error: restore the backup instead of minting a new key.
# Android only allows in-place updates from an APK signed with the same key.
set -euo pipefail

SRC="${1:?usage: build.sh <original.apk> <output.apk>}"
OUT="${2:?usage: build.sh <original.apk> <output.apk>}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# --- Java: use JAVA_HOME if valid, else Android Studio's bundled JBR ---
if [ -z "${JAVA_HOME:-}" ] || [ ! -x "${JAVA_HOME}/bin/java" ]; then
  for cand in \
    "/Applications/Android Studio.app/Contents/jbr/Contents/Home" \
    "$HOME/Applications/Android Studio.app/Contents/jbr/Contents/Home"; do
    if [ -x "$cand/bin/java" ]; then
      export JAVA_HOME="$cand"
      break
    fi
  done
fi
if [ -z "${JAVA_HOME:-}" ] || [ ! -x "${JAVA_HOME}/bin/java" ]; then
  echo "error: Java not found; set JAVA_HOME (Android Studio JBR works)" >&2
  exit 1
fi
export PATH="${JAVA_HOME}/bin:${PATH}"

# --- Android SDK build-tools: auto-detect newest installed version ---
if [ -z "${BUILD_TOOLS:-}" ]; then
  SDK_ROOT="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Library/Android/sdk}}"
  if [ -d "$SDK_ROOT/build-tools" ]; then
    LATEST="$(ls -1 "$SDK_ROOT/build-tools" 2>/dev/null \
      | grep -E '^[0-9]+(\.[0-9]+)*$' \
      | sort -t. -k1,1n -k2,2n -k3,3n -k4,4n | tail -n 1)"
    if [ -n "$LATEST" ]; then
      BUILD_TOOLS="$SDK_ROOT/build-tools/$LATEST"
    fi
  fi
fi
if [ -z "${BUILD_TOOLS:-}" ] || [ ! -x "$BUILD_TOOLS/zipalign" ] || [ ! -x "$BUILD_TOOLS/apksigner" ]; then
  echo "error: Android build-tools with zipalign/apksigner not found" >&2
  echo "       set BUILD_TOOLS=/path/to/build-tools/<ver> or ANDROID_HOME" >&2
  exit 1
fi
echo "using JDK: $JAVA_HOME"
echo "using build-tools: $BUILD_TOOLS"

# --- Permanent keystore outside the repository; never auto-generate ---
DEFAULT_KS="$HOME/Library/Application Support/LoklokMod/signing/module.keystore"
KS="${KEYSTORE:-$DEFAULT_KS}"
KS_ALIAS="${KEYSTORE_ALIAS:-pk}"
if [ ! -f "$KS" ]; then
  echo "error: signing keystore not found: $KS" >&2
  echo "refusing to generate a new signing key automatically." >&2
  echo "restore the permanent keystore backup, or set KEYSTORE=... explicitly for a throwaway keystore." >&2
  exit 1
fi

# --- Password: env override for explicit temporary keystores, else macOS Keychain ---
if [ -z "${KEYSTORE_PASS:-}" ]; then
  KC_SERVICE="${KEYSTORE_KEYCHAIN_SERVICE:-loklok-mod-signing}"
  KC_ACCOUNT="${KEYSTORE_KEYCHAIN_ACCOUNT:-module.keystore}"
  if command -v security >/dev/null 2>&1; then
    if PW="$(security find-generic-password -s "$KC_SERVICE" -a "$KC_ACCOUNT" -w 2>/dev/null)"; then
      KEYSTORE_PASS="$PW"
      unset PW
    else
      echo "error: no KEYSTORE_PASS set and Keychain item not found (service=$KC_SERVICE account=$KC_ACCOUNT)" >&2
      exit 1
    fi
  else
    echo "error: KEYSTORE_PASS not set and macOS 'security' tool unavailable" >&2
    exit 1
  fi
fi
# Pass the password to apksigner through the environment, never on the command line.
export LOKLOK_KS_PASS="$KEYSTORE_PASS"
unset KEYSTORE_PASS

WORK="$(mktemp -d)"
cleanup() {
  rm -rf "$WORK"
  unset LOKLOK_KS_PASS || true
}
trap cleanup EXIT

echo "== 1/5 apply byte patches =="
python3 "$ROOT/scripts/apply_patches.py" "$SRC" "$WORK/patch"

echo "== 2/5 tolerant re-copy (original compressed bytes preserved) =="
python3 "$ROOT/scripts/rawcopy.py" "$SRC" "$WORK/clean.apk" "$WORK/patch/replace.json"

echo "== 3/5 zipalign (16 KB shared-library alignment when supported) =="
ZIPALIGN_HELP="$("$BUILD_TOOLS/zipalign" -h 2>&1 || true)"
if printf '%s\n' "$ZIPALIGN_HELP" | grep -Fq -- "-P <pagesize_kb>"; then
  "$BUILD_TOOLS/zipalign" -P 16 -f 4 "$WORK/clean.apk" "$WORK/aligned.apk"
else
  echo "note: zipalign -P 16 unsupported; falling back to legacy -p 4"
  "$BUILD_TOOLS/zipalign" -p -f 4 "$WORK/clean.apk" "$WORK/aligned.apk"
fi

echo "== 4/5 sign =="
mkdir -p "$(dirname "$OUT")"
"$BUILD_TOOLS/apksigner" sign \
  --ks "$KS" \
  --ks-key-alias "$KS_ALIAS" \
  --ks-pass "env:LOKLOK_KS_PASS" \
  --key-pass "env:LOKLOK_KS_PASS" \
  --out "$OUT" "$WORK/aligned.apk"

"$BUILD_TOOLS/apksigner" verify --print-certs "$OUT" | head -5
echo
echo "== 5/5 compatibility preflight (read-only; warnings do not fail the build) =="
python3 "$ROOT/scripts/compat_preflight.py" --apk "$OUT"
echo
echo "built: $OUT"
shasum -a 256 "$OUT"
