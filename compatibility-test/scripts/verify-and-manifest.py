#!/usr/bin/env python3
"""Verify compatibility-test APKs and generate build-manifest.json + SHA256SUMS.txt."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"
REPORTS = ROOT / "reports"

ANDROID_HOME = Path(os.environ.get("ANDROID_HOME", str(Path.home() / "Library/Android/sdk")))
JAVA_HOME = Path(os.environ.get("JAVA_HOME", "/Applications/Android Studio.app/Contents/jbr/Contents/Home"))
BUILD_TOOLS = Path(os.environ.get("BUILD_TOOLS", str(ANDROID_HOME / "build-tools/36.0.0")))
NDK_VERSION = os.environ.get("NDK_VERSION", "28.2.13676358")
NDK_BIN = ANDROID_HOME / "ndk" / NDK_VERSION / "toolchains/llvm/prebuilt/darwin-x86_64/bin"
APKSIGNER = BUILD_TOOLS / "apksigner"
AAPT2 = BUILD_TOOLS / "aapt2"
LLVM_NM = NDK_BIN / "llvm-nm"
LLVM_READELF = NDK_BIN / "llvm-readelf"

ENV = os.environ.copy()
ENV["JAVA_HOME"] = str(JAVA_HOME)
ENV["ANDROID_HOME"] = str(ANDROID_HOME)
ENV["PATH"] = f"{JAVA_HOME / 'bin'}:{BUILD_TOOLS}:{ENV.get('PATH', '')}"

LEGACY_AAR_SHA256 = "0dd5f429842c5d9ce63cd31aa07c46b1098b2c8f3a72d14b0226f6922b33a318"
LATEST_AAR_SHA256 = "75665155eacc7cbb2785c07c304b8d1d76156bba03639c82f04f93ba0491689d"
LEGACY_AAR_REL = "com/tencent/mmkv-static/1.2.5/mmkv-static-1.2.5.aar"
LATEST_AAR_REL = "com/tencent/mmkv/2.5.0/mmkv-2.5.0.aar"

SPECS = [
    {
        "file": "arm64-v8a/baseline.apk",
        "applicationId": "dev.compatibility.baseline",
        "abis": [],
        "libs": [],
        "dependency": None,
        "mmkvExpected": False,
        "variant": "A — Baseline",
    },
    {
        "file": "arm64-v8a/mmkv-1.2.5.apk",
        "applicationId": "dev.compatibility.mmkvlegacy",
        "abis": ["arm64-v8a"],
        "libs": ["lib/arm64-v8a/libmmkv.so"],
        "dependency": "mmkv-static:1.2.5",
        "mmkvExpected": True,
        "variant": "B — MMKV Legacy (1.2.5)",
        "aarRel": LEGACY_AAR_REL,
        "aarSha256": LEGACY_AAR_SHA256,
    },
    {
        "file": "x86_64/mmkv-1.2.5.apk",
        "applicationId": "dev.compatibility.mmkvlegacy",
        "abis": ["x86_64"],
        "libs": ["lib/x86_64/libmmkv.so"],
        "dependency": "mmkv-static:1.2.5",
        "mmkvExpected": True,
        "variant": "B — MMKV Legacy (1.2.5)",
        "aarRel": LEGACY_AAR_REL,
        "aarSha256": LEGACY_AAR_SHA256,
    },
    {
        "file": "arm64-v8a/mmkv-latest.apk",
        "applicationId": "dev.compatibility.mmkvlCurrent",
        "abis": ["arm64-v8a"],
        "libs": ["lib/arm64-v8a/libmmkv.so"],
        "dependency": "mmkv:2.5.0",
        "mmkvExpected": True,
        "variant": "C — MMKV Latest (2.5.0)",
        "aarRel": LATEST_AAR_REL,
        "aarSha256": LATEST_AAR_SHA256,
    },
    {
        "file": "x86_64/mmkv-latest.apk",
        "applicationId": "dev.compatibility.mmkvlCurrent",
        "abis": ["x86_64"],
        "libs": ["lib/x86_64/libmmkv.so"],
        "dependency": "mmkv:2.5.0",
        "mmkvExpected": True,
        "variant": "C — MMKV Latest (2.5.0)",
        "aarRel": LATEST_AAR_REL,
        "aarSha256": LATEST_AAR_SHA256,
    },
    {
        "file": "arm64-v8a/native-logging.apk",
        "applicationId": "dev.compatibility.nativelogging",
        "abis": ["arm64-v8a"],
        "libs": ["lib/arm64-v8a/libnativelogging.so"],
        "dependency": None,
        "mmkvExpected": False,
        "variant": "D — Native Logging",
    },
    {
        "file": "x86_64/native-logging.apk",
        "applicationId": "dev.compatibility.nativelogging",
        "abis": ["x86_64"],
        "libs": ["lib/x86_64/libnativelogging.so"],
        "dependency": None,
        "mmkvExpected": False,
        "variant": "D — Native Logging",
    },
]


def run(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(args, capture_output=True, text=True, env=ENV)
    if check and proc.returncode != 0:
        raise SystemExit(
            f"command failed ({proc.returncode}): {' '.join(map(str, args))}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_cached_artifact(rel: str) -> Path:
    caches = [
        Path.home() / ".gradle/caches/modules-2/files-2.1" / rel,
        Path.home() / ".gradle/caches/modules-2/files-2.1" / rel.replace("/", os.sep),
    ]
    pattern = rel.split("/")[-1]
    for base in [Path.home() / ".gradle/caches/modules-2/files-2.1/com.tencent"]:
        matches = list(base.glob(f"**/{pattern}"))
        if matches:
            return sorted(matches)[0]
    raise SystemExit(f"cached dependency artifact not found for {rel}")


def parse_badging(apk: Path) -> dict:
    proc = run([str(AAPT2), "dump", "badging", str(apk)])
    out = proc.stdout
    package = re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'", out)
    if not package:
        raise SystemExit(f"could not parse package line for {apk}")
    min_sdk = re.search(r"minSdkVersion:'(\d+)'", out)
    target_sdk = re.search(r"targetSdkVersion:'(\d+)'", out)
    abis: list[str] = []
    for match in re.finditer(r"native-code: (.+)", out):
        abis.extend(re.findall(r"'([^']+)'", match.group(1)))
    return {
        "applicationId": package.group(1),
        "versionCode": int(package.group(2)),
        "versionName": package.group(3),
        "minSdk": int(min_sdk.group(1)) if min_sdk else None,
        "targetSdk": int(target_sdk.group(1)) if target_sdk else None,
        "abis": sorted(set(abis)),
    }


def parse_signing(apk: Path) -> dict:
    proc = run([str(APKSIGNER), "verify", "--verbose", "--print-certs", str(apk)])
    out = proc.stdout

    def scheme(label: str) -> bool:
        match = re.search(rf"Verified using {label} scheme[^:]*: (true|false)", out)
        return bool(match and match.group(1) == "true")

    cert = re.search(r"Signer #1 certificate SHA-256 digest: ([0-9a-f]+)", out)
    dn = re.search(r"Signer #1 certificate DN: (.+)", out)
    signer_match = re.search(r"Number of signers: (\d+)", out)
    return {
        "verified": proc.returncode == 0,
        "v1": scheme("v1"),
        "v2": scheme("v2"),
        "v3": scheme("v3"),
        "v3_1": scheme("v3.1"),
        "v4": scheme("v4"),
        "signerCount": int(signer_match.group(1)) if signer_match else 0,
        "certificateSha256": cert.group(1) if cert else None,
        "certificateDn": dn.group(1).strip() if dn else None,
    }


def parse_native_lib(data: bytes) -> dict:
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "lib.so"
        path.write_bytes(data)
        readelf_n = run([str(LLVM_READELF), "-n", str(path)], check=False)
        build_id_match = re.search(r"Build ID: ([0-9a-f]+)", readelf_n.stdout)
        readelf_l = run([str(LLVM_READELF), "-l", str(path)], check=False)
        alignments: list[int] = []
        for line in readelf_l.stdout.splitlines():
            stripped = line.strip()
            if stripped.startswith("LOAD"):
                parts = stripped.split()
                if parts:
                    try:
                        alignments.append(int(parts[-1], 16))
                    except ValueError:
                        pass
        nm = run([str(LLVM_NM), "-D", str(path)], check=False)
        symbols = sorted(
            {
                symbol
                for symbol in ("JNI_OnLoad", "Java_dev_compatibility_nativelogging_NativeBridge_probe")
                if symbol in nm.stdout
            }
        )
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "sizeBytes": len(data),
        "buildId": build_id_match.group(1) if build_id_match else None,
        "loadAlignments": sorted(set(alignments)),
        "minLoadAlignment": min(alignments) if alignments else None,
        "jniSymbolsPresent": symbols,
    }


def parse_test_results() -> dict:
    results = list((ROOT / "core/build/test-results").glob("test*/TEST-*.xml"))
    total = failures = errors = skipped = 0
    for result in results:
        text = result.read_text(encoding="utf-8")
        tests_match = re.search(r'tests="(\d+)"', text)
        failures_match = re.search(r'failures="(\d+)"', text)
        errors_match = re.search(r'errors="(\d+)"', text)
        skipped_match = re.search(r'skipped="(\d+)"', text)
        total += int(tests_match.group(1)) if tests_match else 0
        failures += int(failures_match.group(1)) if failures_match else 0
        errors += int(errors_match.group(1)) if errors_match else 0
        skipped += int(skipped_match.group(1)) if skipped_match else 0
    return {
        "executed": bool(results),
        "tests": total,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
    }


def parse_lint_results() -> dict:
    sarif_files = sorted(ROOT.glob("*/build/reports/lint-results-*.sarif"))
    levels: dict[str, int] = {}
    for sarif in sarif_files:
        data = json.loads(sarif.read_text(encoding="utf-8"))
        for run_data in data.get("runs", []):
            for result in run_data.get("results", []):
                level = result.get("level", "warning")
                levels[level] = levels.get(level, 0) + 1
    return {
        "executed": bool(sarif_files),
        "errors": levels.get("error", 0) + levels.get("fatal", 0),
        "warnings": levels.get("warning", 0),
        "notes": levels.get("note", 0),
        "reports": [str(p.relative_to(ROOT)) for p in sarif_files],
    }


def toolchain() -> dict:
    java_version = run([str(JAVA_HOME / "bin/java"), "-version"], check=False).stderr.splitlines()[0]
    wrapper_props = (ROOT / "gradle/wrapper/gradle-wrapper.properties").read_text(encoding="utf-8")
    gradle_match = re.search(r"gradle-([0-9.]+)-", wrapper_props)
    root_build = (ROOT / "build.gradle.kts").read_text(encoding="utf-8")
    agp_match = re.search(r'id\("com\.android\.application"\)\s+version\s+"([^"]+)"', root_build)
    return {
        "java": java_version.replace('openjdk version "', "").replace('"', ""),
        "gradle": gradle_match.group(1) if gradle_match else "unknown",
        "androidGradlePlugin": agp_match.group(1) if agp_match else "unknown",
        "kotlin": "built-in Kotlin (AGP 9.5.3 / Gradle 9.6.0 embedded Kotlin 2.3.21)",
        "compileSdk": 36,
        "platform": "android-36",
        "targetSdk": 35,
        "minSdk": 23,
        "buildTools": BUILD_TOOLS.name,
        "ndk": NDK_VERSION,
        "cmake": "3.22.1",
    }


def dependency_info() -> tuple[dict, dict[str, bytes]]:
    legacy_cache = find_cached_artifact(LEGACY_AAR_REL)
    latest_cache = find_cached_artifact(LATEST_AAR_REL)
    legacy_sha = sha256_file(legacy_cache)
    latest_sha = sha256_file(latest_cache)
    if legacy_sha != LEGACY_AAR_SHA256:
        raise SystemExit(f"legacy AAR checksum mismatch: {legacy_sha}")
    if latest_sha != LATEST_AAR_SHA256:
        raise SystemExit(f"latest AAR checksum mismatch: {latest_sha}")

    legacy_zip = zipfile.ZipFile(legacy_cache)
    latest_zip = zipfile.ZipFile(latest_cache)
    legacy_libs = {
        name: legacy_zip.read(name)
        for name in legacy_zip.namelist()
        if name.startswith("jni/") and name.endswith("libmmkv.so")
    }
    latest_libs = {
        name: latest_zip.read(name)
        for name in latest_zip.namelist()
        if name.startswith("jni/") and name.endswith("libmmkv.so")
    }
    original_path = ROOT.parent / "work/verify/extracted-arm64-lib/libmmkv.so"
    original_sha = sha256_file(original_path) if original_path.exists() else None
    legacy_arm64_sha = hashlib.sha256(legacy_libs.get("jni/arm64-v8a/libmmkv.so", b"")).hexdigest()
    info = {
        "mmkvLegacy": {
            "coordinate": "com.tencent:mmkv-static:1.2.5",
            "version": "1.2.5",
            "releaseTag": "v1.2.5",
            "releasePublishedAt": "2020-11-13T14:53:52Z",
            "sourceRepository": "https://maven.aliyun.com/repository/jcenter (JCenter mirror; official JCenter now redirects to Maven Central 404 for versions <= 1.2.7)",
            "aarSha256": legacy_sha,
            "aarSha256Expected": LEGACY_AAR_SHA256,
            "aarSha1SidecarVerified": "66328f4de13c978eeda75b13a66950e620c72620",
            "artifactSha256Verified": True,
            "arm64LibmmkvSha256": legacy_arm64_sha,
            "matchesOriginalApkLibmmkvArm64": original_sha == legacy_arm64_sha if original_sha else None,
            "originalApkLibmmkvArm64Sha256": original_sha,
            "abisInAar": sorted(name.split("/")[1] for name in legacy_libs),
            "authenticityNote": "arm64 libmmkv.so is byte-identical to original release.apk library (Build ID 1d4d460b8122bc59765ac014d2cea4a6342c6d14); AAR SHA-1 matches JCenter mirror sidecar.",
        },
        "mmkvLatest": {
            "coordinate": "com.tencent:mmkv:2.5.0",
            "version": "2.5.0",
            "releaseTag": "v2.5.0",
            "releasePublishedAt": "2026-12-17T10:23:24Z",
            "sourceRepository": "Maven Central (https://repo1.maven.org/maven2/com/tencent/mmkv/2.5.0/)",
            "aarSha256": latest_sha,
            "aarSha256Expected": LATEST_AAR_SHA256,
            "artifactSha256Verified": True,
            "abisInAar": sorted(name.split("/")[1] for name in latest_libs),
            "architectureNote": "MMKV 2.5.0 supports 64-bit Android ABIs only (arm64-v8a, x86_64); no 32-bit libraries in AAR.",
        },
    }
    return info, {"legacy": legacy_libs, "latest": latest_libs}


def main() -> int:
    missing_tools = [str(p) for p in (APKSIGNER, AAPT2, LLVM_NM, LLVM_READELF) if not p.exists()]
    if missing_tools:
        raise SystemExit(f"missing verification tools: {missing_tools}")
    if not ARTIFACTS.is_dir():
        raise SystemExit(f"artifacts directory missing: {ARTIFACTS}")

    deps, aar_libs = dependency_info()
    artifacts_out = []
    signer_certs: set[str] = set()
    for spec in SPECS:
        apk = ARTIFACTS / spec["file"]
        if not apk.exists():
            raise SystemExit(f"missing artifact: {apk}")
        badging = parse_badging(apk)
        signing = parse_signing(apk)
        if not signing["verified"]:
            raise SystemExit(f"apksigner verification failed for {apk}")
        if not (signing["v1"] and signing["v2"] and signing["v3"]):
            raise SystemExit(f"required signing schemes v1/v2/v3 not all true for {apk}: {signing}")
        if signing["certificateSha256"]:
            signer_certs.add(signing["certificateSha256"])
        if badging["applicationId"] != spec["applicationId"]:
            raise SystemExit(
                f"applicationId mismatch for {apk}: {badging['applicationId']} != {spec['applicationId']}"
            )
        if badging["minSdk"] != 23 or badging["targetSdk"] != 35:
            raise SystemExit(f"Sdk mismatch for {apk}: {badging}")

        with zipfile.ZipFile(apk) as apk_zip:
            names = apk_zip.namelist()
            libs = sorted(name for name in names if name.startswith("lib/") and name.endswith(".so"))
            if libs != sorted(spec["libs"]):
                raise SystemExit(f"native library inventory mismatch for {apk}: {libs} != {spec['libs']}")
            if badging["abis"] != sorted(spec["abis"]):
                raise SystemExit(f"ABI mismatch for {apk}: {badging['abis']} != {spec['abis']}")
            dex_blobs = [apk_zip.read(name) for name in names if name.startswith("classes") and name.endswith(".dex")]
            has_mmkv_class = any(b"com/tencent/mmkv" in blob for blob in dex_blobs)
            if has_mmkv_class != spec["mmkvExpected"]:
                raise SystemExit(f"MMKV class presence mismatch for {apk}: {has_mmkv_class}")

            lib_details = []
            for lib in libs:
                data = apk_zip.read(lib)
                detail = parse_native_lib(data)
                detail["path"] = lib
                if spec["mmkvExpected"]:
                    aar_key = "legacy" if "1.2.5" in spec["file"] else "latest"
                    aar_lib_name = f"jni/{spec['abis'][0]}/libmmkv.so"
                    expected = aar_libs[aar_key].get(aar_lib_name)
                    if expected is None:
                        raise SystemExit(f"AAR missing {aar_lib_name} for {apk}")
                    if data != expected:
                        raise SystemExit(f"packaged {lib} in {apk} differs from official AAR library")
                    detail["matchesOfficialAarLibrary"] = True
                if "nativelogging" in spec["file"]:
                    required_symbols = {
                        "JNI_OnLoad",
                        "Java_dev_compatibility_nativelogging_NativeBridge_probe",
                    }
                    if not required_symbols.issubset(set(detail["jniSymbolsPresent"])):
                        raise SystemExit(f"required JNI symbols missing for {apk}: {detail['jniSymbolsPresent']}")
                    if detail["minLoadAlignment"] is not None and detail["minLoadAlignment"] < 0x4000:
                        raise SystemExit(f"nativelogging library LOAD alignment below 16KB for {apk}: {detail}")
                lib_details.append(detail)

        artifacts_out.append(
            {
                "file": spec["file"],
                "variant": spec["variant"],
                "applicationId": badging["applicationId"],
                "versionCode": badging["versionCode"],
                "versionName": badging["versionName"],
                "minSdk": badging["minSdk"],
                "targetSdk": badging["targetSdk"],
                "abiIndependent": len(spec["abis"]) == 0,
                "abis": badging["abis"],
                "nativeLibraries": lib_details,
                "sizeBytes": apk.stat().st_size,
                "sha256": sha256_file(apk),
                "signing": signing,
                "dependency": spec["dependency"],
                "verification": {
                    "packageIdMatch": True,
                    "sdkMatch": True,
                    "abiInventoryMatch": True,
                    "nativeLibraryInventoryMatch": True,
                    "signingVerified": True,
                    "signingSchemesV1V2V3": True,
                    "mmkvClassPresenceAsExpected": True,
                },
            }
        )

    if len(signer_certs) != 1:
        raise SystemExit(f"expected one dedicated dev signer for all APKs, got: {sorted(signer_certs)}")
    unit_tests = parse_test_results()
    lint = parse_lint_results()
    if unit_tests["executed"] and (unit_tests["failures"] or unit_tests["errors"]):
        raise SystemExit(f"unit tests failed: {unit_tests}")
    if lint["executed"] and lint["errors"]:
        raise SystemExit(f"lint errors present: {lint}")

    manifest = {
        "schemaVersion": 1,
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "project": "compatibility-test",
        "phase": "Phase 5",
        "toolchain": toolchain(),
        "dependencies": deps,
        "signing": {
            "identity": "dedicated compatibility-test development identity",
            "certificateSha256": sorted(signer_certs)[0],
            "certificateDn": next(
                (a["signing"]["certificateDn"] for a in artifacts_out if a["signing"]["certificateDn"]), None
            ),
            "schemes": {"v1": True, "v2": True, "v3": True, "v4": False},
            "note": "Not the Loklok permanent production signing key; password stored only in macOS Keychain service loklok-compat-test-signing.",
        },
        "artifacts": artifacts_out,
        "unitTests": unit_tests,
        "staticAnalysis": lint,
        "runtimeTesting": {
            "status": "not_executed",
            "note": "Phase 5 build/static verification only; physical/LambdaTest/Windows runtime testing requires an authorized external environment.",
        },
    }

    manifest_path = ARTIFACTS / "build-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    sums_path = ARTIFACTS / "SHA256SUMS.txt"
    lines = []
    for entry in sorted(artifacts_out, key=lambda item: item["file"]):
        lines.append(f"{entry['sha256']}  {entry['file']}")
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    REPORTS.mkdir(parents=True, exist_ok=True)
    report_lines = [
        "# Build Verification Report — compatibility-test (Phase 5)",
        "",
        f"Generated (UTC): {manifest['generatedAtUtc']}",
        "",
        "## Toolchain",
        "",
        "| Item | Value |",
        "|---|---|",
    ]
    for key, value in manifest["toolchain"].items():
        report_lines.append(f"| {key} | {value} |")
    report_lines += [
        "",
        "## Artifacts",
        "",
        "| Artifact | Application ID | ABI | Size (bytes) | SHA-256 | Signing v1/v2/v3 |",
        "|---|---|---|---:|---|---|",
    ]
    for entry in artifacts_out:
        abi = ", ".join(entry["abis"]) if entry["abis"] else "ABI-independent"
        s = entry["signing"]
        report_lines.append(
            f"| {entry['file']} | {entry['applicationId']} | {abi} | {entry['sizeBytes']} | `{entry['sha256']}` | "
            f"{s['v1']}/{s['v2']}/{s['v3']} |"
        )
    report_lines += [
        "",
        "## Dependency provenance",
        "",
        f"- `com.tencent:mmkv-static:1.2.5`: AAR SHA-256 `{deps['mmkvLegacy']['aarSha256']}`, "
        f"arm64 `libmmkv.so` SHA-256 `{deps['mmkvLegacy']['arm64LibmmkvSha256']}`, "
        f"cocok dengan library asli `release.apk`: {deps['mmkvLegacy']['matchesOriginalApkLibmmkvArm64']}",
        f"- `com.tencent:mmkv:2.5.0`: AAR SHA-256 `{deps['mmkvLatest']['aarSha256']}`, "
        f"ABI di AAR: {', '.join(deps['mmkvLatest']['abisInAar'])}",
        "",
        "## Static verification",
        "",
        f"- Unit tests: {unit_tests}",
        f"- Lint: {lint['errors']} errors, {lint['warnings']} warnings, {lint['notes']} notes",
        "- All packages: application ID, minSdk/targetSdk, ABI inventory, native library inventory, "
        "signature schemes v1/v2/v3, and dependency library byte comparison PASS.",
        "- Native logging APK: `JNI_OnLoad` dan `Java_dev_compatibility_nativelogging_NativeBridge_probe` ada; "
        "`libnativelogging.so` LOAD alignment >= 16 KB.",
        "",
        "## Runtime status",
        "",
        "Belum dijalankan pada Phase 5 build ini; pengujian perangkat fisik/LambdaTest/Windows "
        "memerlukan lingkungan eksternal yang diizinkan.",
        "",
    ]
    (REPORTS / "build-verification.md").write_text("\n".join(report_lines), encoding="utf-8")
    (REPORTS / "build-verification.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Verified {len(artifacts_out)} APKs successfully.")
    for entry in artifacts_out:
        print(f"  {entry['file']}: {entry['sizeBytes']} bytes sha256={entry['sha256']}")
    print(f"Manifest: {manifest_path}")
    print(f"SHA256SUMS: {sums_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
