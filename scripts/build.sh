#!/usr/bin/env bash
# End-to-end rebuild of the patched Loklok APK from a pristine original.
#
#   ./scripts/build.sh release.apk out/patched.apk
#
# Requires apksigner + zipalign from the Android SDK build-tools (not on PATH by
# default). Override with BUILD_TOOLS=/path/to/build-tools/<ver>.
#
# Signing: the keystore is NOT tracked in git. On first run this script generates one
# at work/build/module.keystore (alias pk, password premiumkill) and reuses it after
# that. BACK IT UP — Android only allows in-place updates from an APK signed with the
# same key. A fresh keystore means an uninstall/reinstall.
set -euo pipefail

SRC="${1:?usage: build.sh <original.apk> <output.apk>}"
OUT="${2:?usage: build.sh <original.apk> <output.apk>}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_TOOLS="${BUILD_TOOLS:-$HOME/Library/Android/sdk/build-tools/35.0.0}"
KS="${KEYSTORE:-$ROOT/work/build/module.keystore}"
KS_PASS="${KEYSTORE_PASS:-premiumkill}"
KS_ALIAS="${KEYSTORE_ALIAS:-pk}"

for tool in apksigner zipalign; do
  [ -x "$BUILD_TOOLS/$tool" ] || { echo "missing $BUILD_TOOLS/$tool (set BUILD_TOOLS)"; exit 1; }
done

if [ ! -f "$KS" ]; then
  echo "== 0/4 no keystore at $KS — generating a throwaway one =="
  echo "   back this file up or in-place updates will stop working."
  mkdir -p "$(dirname "$KS")"
  keytool -genkeypair -keystore "$KS" -storetype PKCS12 \
    -alias "$KS_ALIAS" -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$KS_PASS" -keypass "$KS_PASS" \
    -dname "CN=PremiumKill, O=Pentest, C=ID" >/dev/null 2>&1 \
    || { echo "keytool failed; cannot create $KS"; exit 1; }
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== 1/4 apply byte patches =="
python3 "$ROOT/scripts/apply_patches.py" "$SRC" "$WORK/patch"

echo "== 2/4 tolerant re-copy (original compressed bytes preserved) =="
python3 "$ROOT/scripts/rawcopy.py" "$SRC" "$WORK/clean.apk" "$WORK/patch/replace.json"

echo "== 3/4 zipalign =="
"$BUILD_TOOLS/zipalign" -p -f 4 "$WORK/clean.apk" "$WORK/aligned.apk"

echo "== 4/4 sign =="
mkdir -p "$(dirname "$OUT")"
"$BUILD_TOOLS/apksigner" sign \
  --ks "$KS" \
  --ks-key-alias "$KS_ALIAS" \
  --ks-pass "pass:$KS_PASS" \
  --key-pass "pass:$KS_PASS" \
  --out "$OUT" "$WORK/aligned.apk"

"$BUILD_TOOLS/apksigner" verify --print-certs "$OUT" | head -5
echo
echo "built: $OUT"
shasum -a 256 "$OUT"
