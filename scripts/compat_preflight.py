#!/usr/bin/env python3
"""Compatibility preflight/audit for APKs and Android runtime environments.

Read-only: inspects APK structure/ELF alignment/signing and optionally a connected
device via ADB (explicit --serial required). Does not modify APKs or devices.
"""

from __future__ import annotations

import argparse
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
from typing import Any, Dict, List, Optional, Tuple

ANDROID_HOME_DEFAULT = Path.home() / "Library/Android/sdk"
JBR_DEFAULT = Path("/Applications/Android Studio.app/Contents/jbr/Contents/Home")
PAGE_16K = 0x4000


def run(cmd: List[str], env: Optional[Dict[str, str]] = None, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_toolchain() -> Dict[str, Any]:
    java_home = Path(os.environ.get("JAVA_HOME", "")) if os.environ.get("JAVA_HOME") else JBR_DEFAULT
    if not (java_home / "bin/java").exists():
        java_home = JBR_DEFAULT
    android_home = Path(
        os.environ.get("ANDROID_HOME")
        or os.environ.get("ANDROID_SDK_ROOT")
        or str(ANDROID_HOME_DEFAULT)
    )
    build_tools_dir = None
    bt_env = os.environ.get("BUILD_TOOLS")
    if bt_env and Path(bt_env).is_dir():
        build_tools_dir = Path(bt_env)
    bt_root = android_home / "build-tools"
    if build_tools_dir is None and bt_root.is_dir():
        versions = sorted(
            [p for p in bt_root.iterdir() if p.is_dir() and re.match(r"^[0-9]+(\.[0-9]+)*$", p.name)],
            key=lambda p: [int(x) for x in p.name.split(".")],
        )
        if versions:
            build_tools_dir = versions[-1]
    ndk_root = android_home / "ndk"
    ndk_version = "28.2.13676358" if (ndk_root / "28.2.13676358").is_dir() else None
    if ndk_version is None and ndk_root.is_dir():
        versions = sorted([p.name for p in ndk_root.iterdir() if p.is_dir()])
        ndk_version = versions[-1] if versions else None
    ndk_bin = None
    if ndk_version:
        candidates = list((ndk_root / ndk_version / "toolchains/llvm/prebuilt").glob("*/bin"))
        ndk_bin = candidates[0] if candidates else None
    cmake_root = android_home / "cmake"
    cmake_version = "3.22.1" if (cmake_root / "3.22.1").is_dir() else None
    adb = android_home / "platform-tools/adb"
    if not adb.exists():
        found = shutil.which("adb")
        adb = Path(found) if found else None

    def version_of(cmd: List[str]) -> Optional[str]:
        try:
            proc = run(cmd, timeout=15)
            text = (proc.stdout or proc.stderr).strip()
            return text.splitlines()[0] if text else None
        except Exception:
            return None

    toolchain = {
        "javaHome": str(java_home),
        "javaVersion": version_of([str(java_home / "bin/java"), "-version"]),
        "androidHome": str(android_home),
        "buildTools": build_tools_dir.name if build_tools_dir else None,
        "sdkPlatforms": sorted([p.name for p in (android_home / "platforms").iterdir() if p.is_dir()])
        if (android_home / "platforms").is_dir()
        else [],
        "ndkVersion": ndk_version,
        "ndkBin": str(ndk_bin) if ndk_bin else None,
        "cmakeVersion": cmake_version,
        "adb": str(adb) if adb else None,
        "adbVersion": version_of([str(adb), "version"]) if adb else None,
        "python": sys.version.split()[0],
        "tools": {},
    }
    tools = {
        "aapt2": str(build_tools_dir / "aapt2") if build_tools_dir else None,
        "apksigner": str(build_tools_dir / "apksigner") if build_tools_dir else None,
        "zipalign": str(build_tools_dir / "zipalign") if build_tools_dir else None,
        "llvm-readelf": str(ndk_bin / "llvm-readelf") if ndk_bin else None,
        "llvm-nm": str(ndk_bin / "llvm-nm") if ndk_bin else None,
        "apkanalyzer": str(android_home / "cmdline-tools/latest/bin/apkanalyzer") if (android_home / "cmdline-tools/latest/bin/apkanalyzer").exists() else None,
        "jadx": shutil.which("jadx"),
        "apktool": shutil.which("apktool"),
        "ghidra": shutil.which("ghidra"),
        "frida": shutil.which("frida"),
        "frida-ps": shutil.which("frida-ps"),
        "ripgrep": shutil.which("rg"),
    }
    toolchain["tools"] = {k: {"path": v, "available": bool(v and Path(v).exists()) if v else False} for k, v in tools.items()}
    return toolchain


def parse_badging(aapt2: Path, apk: Path, env: Dict[str, str]) -> Dict[str, Any]:
    proc = run([str(aapt2), "dump", "badging", str(apk)], env=env, timeout=90)
    out = proc.stdout
    package = re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'", out)
    min_sdk = re.search(r"minSdkVersion:'(\d+)'", out)
    target_sdk = re.search(r"targetSdkVersion:'(\d+)'", out)
    launch = re.search(r"launchable-activity: name='([^']+)'", out)
    abis: List[str] = []
    for match in re.finditer(r"native-code: (.+)", out):
        abis.extend(re.findall(r"'([^']+)'", match.group(1)))
    return {
        "applicationId": package.group(1) if package else None,
        "versionCode": int(package.group(2)) if package else None,
        "versionName": package.group(3) if package else None,
        "minSdk": int(min_sdk.group(1)) if min_sdk else None,
        "targetSdk": int(target_sdk.group(1)) if target_sdk else None,
        "launchableActivity": launch.group(1) if launch else None,
        "abis": sorted(set(abis)),
    }


def parse_signing(apksigner: Path, apk: Path, env: Dict[str, str]) -> Dict[str, Any]:
    try:
        proc = run([str(apksigner), "verify", "--verbose", "--print-certs", str(apk)], env=env, timeout=120)
    except Exception as exc:
        return {"verified": False, "error": f"{exc.__class__.__name__}: {exc}"}
    out = proc.stdout + "\n" + proc.stderr
    schemes = {}
    for label, key in [("v1", "v1"), ("v2", "v2"), ("v3", "v3"), ("v3.1", "v3_1"), ("v4", "v4")]:
        match = re.search(rf"Verified using {re.escape(label)} scheme[^:]*: (true|false)", out)
        schemes[key] = bool(match and match.group(1) == "true")
    cert = re.search(r"Signer #1 certificate SHA-256 digest: ([0-9a-f]+)", out)
    dn = re.search(r"Signer #1 certificate DN: (.+)", out)
    signer_match = re.search(r"Number of signers: (\d+)", out)
    result = {
        "verified": proc.returncode == 0,
        "schemes": schemes,
        "signerCount": int(signer_match.group(1)) if signer_match else 0,
        "certificateSha256": cert.group(1) if cert else None,
        "certificateDn": dn.group(1).strip() if dn else None,
    }
    if proc.returncode != 0:
        result["error"] = (proc.stderr or proc.stdout).strip()[:300]
    return result


def check_zip_alignment(zipalign: Path, apk: Path) -> Dict[str, Any]:
    try:
        proc = run([str(zipalign), "-c", "-P", "16", "-v", "4", str(apk)], timeout=90)
        return {"verified16KB": proc.returncode == 0, "exitCode": proc.returncode}
    except Exception as exc:
        return {"verified16KB": False, "error": f"{exc.__class__.__name__}: {exc}"}


def elf_16kb_assessment(segments: List[Dict[str, Any]]) -> Dict[str, Any]:
    loads = [s for s in segments if s["type"] == "LOAD"]
    relro = next((s for s in segments if s["type"] == "GNU_RELRO"), None)
    load_aligns = [s["align"] for s in loads]
    load_align_ok = bool(loads) and all(a >= PAGE_16K for a in load_aligns)
    relro_compliant = True
    relro_reason = "NO_RELRO"
    if relro is not None:
        relro_end = relro["vaddr"] + relro["memsz"]
        if relro_end % PAGE_16K == 0:
            relro_compliant = True
            relro_reason = "RELRO_END_16K_ALIGNED"
        else:
            relro_compliant = False
            relro_reason = "RELRO_END_UNALIGNED_AND_WRITABLE_DATA_FOLLOWS_IN_LOAD"
            for load in loads:
                load_end = load["vaddr"] + load["memsz"]
                if load["vaddr"] <= relro["vaddr"] < load_end and relro_end == load_end:
                    relro_compliant = True
                    relro_reason = "RELRO_FILLS_REMAINING_LOAD"
                    break
    return {
        "loadAlignOk": load_align_ok,
        "minLoadAlign": min(load_aligns) if load_aligns else None,
        "loadAligns": sorted(set(load_aligns)),
        "relroCompliant": relro_compliant,
        "relroReason": relro_reason,
        "compatible16KB": load_align_ok and relro_compliant,
    }


def parse_elf_segments(readelf: Path, path: Path) -> List[Dict[str, Any]]:
    proc = run([str(readelf), "-lW", str(path)], timeout=30)
    segments = []
    for line in proc.stdout.splitlines():
        tokens = line.split()
        if not tokens or tokens[0] not in {"LOAD", "GNU_RELRO"}:
            continue
        if len(tokens) < 8:
            continue
        try:
            segments.append(
                {
                    "type": tokens[0],
                    "vaddr": int(tokens[2], 16),
                    "memsz": int(tokens[5], 16),
                    "flags": " ".join(tokens[6:-1]),
                    "align": int(tokens[-1], 16),
                }
            )
        except ValueError:
            continue
    return segments


def inspect_native_libraries(apk: Path, readelf: Path, nm: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    libs: List[Dict[str, Any]] = []
    with zipfile.ZipFile(apk) as zf:
        names = sorted(n for n in zf.namelist() if n.startswith("lib/") and n.endswith(".so"))
        with tempfile.TemporaryDirectory() as tmp:
            for name in names:
                abi = name.split("/")[1]
                data = zf.read(name)
                target = Path(tmp) / ("lib.so")
                target.write_bytes(data)
                segments = parse_elf_segments(readelf, target)
                assessment = elf_16kb_assessment(segments)
                readelf_n = run([str(readelf), "-n", str(target)], timeout=30)
                build_id = re.search(r"Build ID: ([0-9a-f]+)", readelf_n.stdout)
                nm_out = run([str(nm), "-D", str(target)], timeout=30)
                jni_symbols = sorted(
                    {
                        s
                        for s in ("JNI_OnLoad", "Java_dev_compatibility_nativelogging_NativeBridge_probe")
                        if s in nm_out.stdout
                    }
                )
                libs.append(
                    {
                        "path": name,
                        "abi": abi,
                        "size": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "buildId": build_id.group(1) if build_id else None,
                        "requires16KB": abi in {"arm64-v8a", "x86_64"},
                        "elf16KB": assessment,
                        "jniSymbols": jni_symbols,
                    }
                )
    # assets/ijm_lib payloads (packer) are not lib/ JNI libraries; record separately.
    with zipfile.ZipFile(apk) as zf:
        ijm = sorted(n for n in zf.namelist() if n.startswith("assets/ijm_lib/") and n.endswith(".so"))
    summary = {
        "nativeLibraryCount": len(libs),
        "abis": sorted({lib["abi"] for lib in libs}),
        "compatible16KB": all(
            lib["elf16KB"]["compatible16KB"] for lib in libs if lib["requires16KB"]
        )
        if libs
        else True,
        "incompatible16KB": [
            lib["path"]
            for lib in libs
            if lib["requires16KB"] and not lib["elf16KB"]["compatible16KB"]
        ],
        "packerAssetPayloads": ijm,
    }
    return libs, summary


def classify_abi_profile(abis: List[str]) -> Dict[str, Any]:
    abi_set = set(abis)
    if not abi_set:
        return {"profile": "ABI_INDEPENDENT", "hasArm64": False, "hasArm32": False, "hasX8664": False, "hasX86": False}
    return {
        "profile": "NATIVE_LIBS",
        "hasArm64": "arm64-v8a" in abi_set,
        "hasArm32": bool(abi_set & {"armeabi-v7a", "armeabi"}),
        "hasX8664": "x86_64" in abi_set,
        "hasX86": "x86" in abi_set,
    }


def assess_x86_64_host(abis: List[str]) -> Dict[str, Any]:
    prof = classify_abi_profile(abis)
    if prof["profile"] == "ABI_INDEPENDENT":
        return {"status": "COMPATIBLE_ABI_INDEPENDENT", "risk": "NONE", "note": "No native libraries; no ARM translation dependency."}
    if prof["hasX8664"]:
        return {"status": "COMPATIBLE_X86_64_NATIVE", "risk": "LOW", "note": "x86_64 native library packaged; no ARM translation needed for x86_64 runtime."}
    if prof["hasArm64"] or prof["hasArm32"]:
        return {
            "status": "X86_64_REQUIRES_ARM_TRANSLATION",
            "risk": "HIGH_KNOWN_RISK",
            "note": "ARM-only native libraries on x86_64 runtime require ARM translation; Phase 4 Berberis UndefinedInsnThunk/SIGILL risk. Verify with device/emulator logs; x86_64 diagnostic PASS does not prove ARM translation works.",
        }
    return {"status": "UNSUPPORTED_ABI_PROFILE", "risk": "HIGH", "note": "No compatible ABI for x86_64 runtime."}


def assess_device(abis: List[str], device: Dict[str, Any]) -> Dict[str, Any]:
    prof = classify_abi_profile(abis)
    kernel_arch = (device.get("kernelArch") or "").lower()
    is_arm64_native = kernel_arch == "aarch64"
    is_x86_64 = kernel_arch in {"x86_64", "amd64"}
    bridge = (device.get("nativeBridge") or "").strip()
    if prof["profile"] == "ABI_INDEPENDENT":
        return {"status": "COMPATIBLE_ABI_INDEPENDENT", "note": "No native libraries."}
    if is_arm64_native:
        if prof["hasArm64"]:
            return {"status": "COMPATIBLE_ARM64_NATIVE", "note": "ARM64 native device with matching arm64-v8a libraries."}
        if prof["hasArm32"]:
            return {"status": "COMPATIBLE_ARM32_NATIVE", "note": "ARM64 device with 32-bit ARM libraries (if device supports armeabi-v7a)."}
        return {"status": "INCOMPATIBLE_DEVICE_ABI", "note": "No ARM library for native ARM64 device."}
    if is_x86_64:
        if prof["hasX8664"]:
            return {"status": "COMPATIBLE_X86_64_NATIVE", "note": "x86_64 runtime with native x86_64 libraries."}
        if prof["hasArm64"] or prof["hasArm32"]:
            if bridge and ("ndk_translation" in bridge or "houdini" in bridge or "native_bridge" in bridge):
                return {
                    "status": "X86_64_ARM_TRANSLATION_REQUIRED",
                    "risk": "HIGH_KNOWN_RISK",
                    "note": f"ARM-only libraries on x86_64 runtime with native bridge {bridge}; Phase 4 Berberis UndefinedInsnThunk/SIGILL risk. Not equivalent to native ARM64.",
                }
            return {
                "status": "X86_64_ARM_TRANSLATION_NEEDED_BRIDGE_UNKNOWN",
                "risk": "UNKNOWN",
                "note": "ARM-only libraries on x86_64 runtime; native bridge property empty/unknown; verify emulator translator before testing.",
            }
        return {"status": "INCOMPATIBLE_DEVICE_ABI", "note": "No x86_64/ARM library for this runtime."}
    return {"status": "UNKNOWN_DEVICE_ARCH", "note": f"Kernel architecture not recognized: {kernel_arch or 'unknown'}."}


def inspect_apk(
    apk: Path,
    toolchain: Dict[str, Any],
    env: Dict[str, str],
) -> Dict[str, Any]:
    tools = toolchain["tools"]
    issues: List[str] = []
    badging = parse_badging(Path(tools["aapt2"]["path"]), apk, env)
    signing = parse_signing(Path(tools["apksigner"]["path"]), apk, env)
    zip_alignment = check_zip_alignment(Path(tools["zipalign"]["path"]), apk)
    libs, lib_summary = inspect_native_libraries(apk, Path(tools["llvm-readelf"]["path"]), Path(tools["llvm-nm"]["path"]))
    if not signing.get("verified"):
        issues.append("SIGNING_VERIFICATION_FAILED")
    if not zip_alignment.get("verified16KB", False):
        issues.append("ZIP_NOT_16KB_ALIGNED")
    if lib_summary["incompatible16KB"]:
        issues.append(f"16KB_ELF_NONCOMPLIANT:{len(lib_summary['incompatible16KB'])}")
    if not badging.get("applicationId"):
        issues.append("BADGING_UNPARSABLE")
    return {
        "path": str(apk),
        "sizeBytes": apk.stat().st_size,
        "sha256": sha256_file(apk),
        "badging": badging,
        "abiProfile": classify_abi_profile(badging["abis"]),
        "nativeLibraries": libs,
        "nativeSummary": lib_summary,
        "zipAlignment": zip_alignment,
        "signing": signing,
        "compatibility": {
            "x86_64Host": assess_x86_64_host(badging["abis"]),
            "arm64Device": "verify with --device" if not badging else "requires device profile",
        },
        "issues": issues,
    }


def adb_shell(adb: Path, serial: str, args: List[str], timeout: int = 30) -> str:
    proc = run([str(adb), "-s", serial, "shell"] + args, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"adb shell {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def inspect_device(adb: Path, serial: str) -> Dict[str, Any]:
    devices_proc = run([str(adb), "devices"], timeout=30)
    lines = [line.split() for line in devices_proc.stdout.splitlines()[1:] if line.strip()]
    connected = any(len(parts) >= 2 and parts[0] == serial and parts[1] == "device" for parts in lines)
    if not connected:
        raise RuntimeError(f"device serial not connected/authorized: {serial}")
    props = {
        "device": adb_shell(adb, serial, ["getprop", "ro.product.device"]),
        "model": adb_shell(adb, serial, ["getprop", "ro.product.model"]),
        "manufacturer": adb_shell(adb, serial, ["getprop", "ro.product.manufacturer"]),
        "release": adb_shell(adb, serial, ["getprop", "ro.build.version.release"]),
        "sdk": adb_shell(adb, serial, ["getprop", "ro.build.version.sdk"]),
        "abilist": adb_shell(adb, serial, ["getprop", "ro.product.cpu.abilist"]),
        "abilist64": adb_shell(adb, serial, ["getprop", "ro.product.cpu.abilist64"]),
        "abilist32": adb_shell(adb, serial, ["getprop", "ro.product.cpu.abilist32"]),
        "abi": adb_shell(adb, serial, ["getprop", "ro.product.cpu.abi"]),
        "qemu": adb_shell(adb, serial, ["getprop", "ro.kernel.qemu"]),
        "nativeBridge": adb_shell(adb, serial, ["getprop", "ro.dalvik.vm.native.bridge"]),
        "hardware": adb_shell(adb, serial, ["getprop", "ro.hardware"]),
    }
    page_size_text = adb_shell(adb, serial, ["getconf", "PAGE_SIZE"])
    kernel_arch = adb_shell(adb, serial, ["uname", "-m"])
    try:
        page_size = int(page_size_text)
    except ValueError:
        page_size = None
    return {
        "serialRedacted": True,
        "device": props["device"],
        "model": props["model"],
        "manufacturer": props["manufacturer"],
        "release": props["release"],
        "sdk": int(props["sdk"]) if props["sdk"].isdigit() else props["sdk"],
        "abilist": [x for x in props["abilist"].split(",") if x],
        "abilist64": [x for x in props["abilist64"].split(",") if x],
        "abilist32": [x for x in props["abilist32"].split(",") if x],
        "primaryAbi": props["abi"],
        "kernelArch": kernel_arch,
        "pageSize": page_size,
        "isEmulator": bool(props["qemu"]),
        "qemuProperty": props["qemu"],
        "nativeBridge": props["nativeBridge"],
        "hardware": props["hardware"],
    }


def build_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Compatibility Preflight Report",
        "",
        f"Generated (UTC): {report['generatedAtUtc']}",
        "",
        "## Toolchain",
        "",
        f"- JDK: {report['toolchain'].get('javaVersion')}",
        f"- Build-tools: {report['toolchain'].get('buildTools')}",
        f"- NDK: {report['toolchain'].get('ndkVersion')}",
        f"- CMake: {report['toolchain'].get('cmakeVersion')}",
        "",
    ]
    device = report.get("device")
    if device:
        lines += [
            "## Device (serial redacted)",
            "",
            f"- {device['manufacturer']} {device['model']} (`{device['device']}`), Android {device['release']} (API {device['sdk']})",
            f"- Kernel arch: `{device['kernelArch']}`, page size: `{device['pageSize']}` bytes, emulator: `{device['isEmulator']}`",
            f"- ABI list: `{', '.join(device['abilist'])}`; native bridge: `{device['nativeBridge'] or 'none'}`",
            "",
        ]
    lines += [
        "## APKs",
        "",
        "| APK | Package | ABI(s) | 16KB ELF | Zip 16KB | x86_64 host | Device | Issues |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for apk in report["apks"]:
        badging = apk["badging"]
        compat = apk["compatibility"]
        lines.append(
            f"| `{apk['path']}` | `{badging.get('applicationId')}` | {', '.join(badging.get('abis') or []) or 'ABI-independent'} | "
            f"{'PASS' if apk['nativeSummary']['compatible16KB'] else 'WARN'} | "
            f"{'PASS' if apk['zipAlignment'].get('verified16KB') else 'WARN'} | "
            f"{compat['x86_64Host']['status']} | {compat.get('device', {}).get('status', 'n/a')} | {', '.join(apk['issues']) or '-'} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only APK/device compatibility preflight")
    parser.add_argument("--apk", action="append", default=[], help="APK path to inspect (repeatable)")
    parser.add_argument("--device", action="store_true", help="Inspect a connected Android device via ADB")
    parser.add_argument("--serial", help="Explicit ADB serial for --device (required)")
    parser.add_argument("--json-out", help="Write JSON report")
    parser.add_argument("--md-out", help="Write Markdown report")
    parser.add_argument("--toolchain-only", action="store_true", help="Only print toolchain detection")
    args = parser.parse_args(argv)

    toolchain = detect_toolchain()
    env = os.environ.copy()
    if toolchain.get("javaHome"):
        env["JAVA_HOME"] = toolchain["javaHome"]
        env["PATH"] = f"{Path(toolchain['javaHome']) / 'bin'}:{env.get('PATH', '')}"
    if toolchain.get("androidHome"):
        env["ANDROID_HOME"] = toolchain["androidHome"]
    if args.toolchain_only:
        print(json.dumps(toolchain, indent=2))
        return 0

    report: Dict[str, Any] = {
        "schemaVersion": 1,
        "tool": "scripts/compat_preflight.py",
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "toolchain": toolchain,
        "apks": [],
        "device": None,
        "summary": {},
    }
    missing_core = [
        name
        for name in ("aapt2", "apksigner", "zipalign", "llvm-readelf", "llvm-nm")
        if not toolchain["tools"].get(name, {}).get("available")
    ]
    if missing_core:
        print(f"ERROR: missing core verification tools: {', '.join(missing_core)}", file=sys.stderr)
        return 2

    device = None
    if args.device:
        if not args.serial:
            print("ERROR: --device requires explicit --serial", file=sys.stderr)
            return 2
        if not toolchain.get("adb"):
            print("ERROR: adb not found", file=sys.stderr)
            return 2
        try:
            device = inspect_device(Path(toolchain["adb"]), args.serial)
        except Exception as exc:
            print(f"ERROR: device inspection failed: {exc}", file=sys.stderr)
            return 2
        report["device"] = device

    for path_text in args.apk:
        apk_path = Path(path_text)
        if not apk_path.exists():
            print(f"ERROR: APK not found: {apk_path}", file=sys.stderr)
            return 2
        item = inspect_apk(apk_path, toolchain, env)
        if device is not None:
            item["compatibility"]["device"] = assess_device(item["badging"]["abis"], device)
        report["apks"].append(item)

    report["summary"] = {
        "apkCount": len(report["apks"]),
        "allZipAligned16KB": all(a["zipAlignment"].get("verified16KB", False) for a in report["apks"]) if report["apks"] else None,
        "allSigningVerified": all(a["signing"].get("verified", False) for a in report["apks"]) if report["apks"] else None,
        "incompatible16KBTotal": sum(len(a["nativeSummary"]["incompatible16KB"]) for a in report["apks"]),
        "translationRequiredOnX86_64": [
            a["path"] for a in report["apks"] if a["compatibility"]["x86_64Host"]["status"] == "X86_64_REQUIRES_ARM_TRANSLATION"
        ],
    }

    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md_out).write_text(build_markdown(report), encoding="utf-8")

    print(f"toolchain: JDK={toolchain.get('javaVersion')} build-tools={toolchain.get('buildTools')} NDK={toolchain.get('ndkVersion')} CMake={toolchain.get('cmakeVersion')}")
    if device:
        print(f"device: {device['manufacturer']} {device['model']} ({device['device']}) Android {device['release']} API {device['sdk']} kernel={device['kernelArch']} page={device['pageSize']} emulator={device['isEmulator']} bridge={device['nativeBridge'] or 'none'}")
    for item in report["apks"]:
        compat = item["compatibility"]["x86_64Host"]
        dev = item["compatibility"].get("device")
        print(f"apk: {item['path']} pkg={item['badging'].get('applicationId')} abis={','.join(item['badging'].get('abis') or []) or 'ABI-independent'} 16kb={'PASS' if item['nativeSummary']['compatible16KB'] else 'WARN'} zip16kb={'PASS' if item['zipAlignment'].get('verified16KB') else 'WARN'} x86_64={compat['status']} device={(dev['status'] if dev else 'n/a')} issues={item['issues'] or '-'}")
    if args.json_out:
        print(f"json: {args.json_out}")
    if args.md_out:
        print(f"md: {args.md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
