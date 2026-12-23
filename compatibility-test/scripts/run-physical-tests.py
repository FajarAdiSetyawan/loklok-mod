#!/usr/bin/env python3
"""Run existing Phase 5 compatibility-test APKs on a physical ARM64 Android device.

Safety: explicit --serial, verifies whyred/ARM64/non-emulator, installs only the four
test packages with --install, never uninstalls/clears data, never touches com.woden.celestis,
never uses root/su/Frida. Read-only collection of UI/logcat/exit-info/screenshots.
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
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent  # compatibility-test/
ARTIFACTS = ROOT / "artifacts"
DEFAULT_ADB = Path.home() / "Library/Android/sdk/platform-tools/adb"
EXPECTED_DEVICE = "whyred"
ORIGINAL_APP = "com.woden.celestis"

VARIANTS = [
    {
        "key": "baseline",
        "label": "A — Baseline",
        "package": "dev.compatibility.baseline",
        "apk": "arm64-v8a/baseline.apk",
    },
    {
        "key": "native-logging",
        "label": "D — Native Logging",
        "package": "dev.compatibility.nativelogging",
        "apk": "arm64-v8a/native-logging.apk",
    },
    {
        "key": "mmkv-latest",
        "label": "C — MMKV Latest 2.5.0",
        "package": "dev.compatibility.mmkvlCurrent",
        "apk": "arm64-v8a/mmkv-latest.apk",
    },
    {
        "key": "mmkv-legacy",
        "label": "B — MMKV Legacy 1.2.5",
        "package": "dev.compatibility.mmkvlegacy",
        "apk": "arm64-v8a/mmkv-1.2.5.apk",
    },
]


class Adb:
    def __init__(self, adb_path: Path, serial: str):
        self.adb = adb_path
        self.serial = serial

    def run(self, args: List[str], timeout: int = 60, text: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(self.adb), "-s", self.serial] + args,
            capture_output=True,
            text=text,
            timeout=timeout,
        )

    def shell(self, args: List[str], timeout: int = 60) -> str:
        proc = self.run(["shell"] + args, timeout=timeout)
        if proc.returncode != 0:
            raise RuntimeError(f"adb shell {' '.join(args)} failed: {proc.stderr.strip()}")
        return proc.stdout.strip()

    def getprop(self, name: str) -> str:
        return self.shell(["getprop", name])


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sanitize(text: str, serial: str) -> str:
    if serial and serial in text:
        text = text.replace(serial, "<serial-redacted>")
    return text


def verify_device(adb: Adb) -> Dict[str, Any]:
    devices = adb.run(["devices"])
    connected = []
    for line in devices.stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            connected.append(parts[0])
    if adb.serial not in connected:
        raise RuntimeError("explicit target serial is not connected/authorized")
    props = {
        "device": adb.getprop("ro.product.device"),
        "model": adb.getprop("ro.product.model"),
        "manufacturer": adb.getprop("ro.product.manufacturer"),
        "release": adb.getprop("ro.build.version.release"),
        "sdk": adb.getprop("ro.build.version.sdk"),
        "abilist": adb.getprop("ro.product.cpu.abilist"),
        "qemu": adb.getprop("ro.kernel.qemu"),
        "hardware": adb.getprop("ro.hardware"),
        "nativeBridge": adb.getprop("ro.dalvik.vm.native.bridge"),
    }
    kernel_arch = adb.shell(["uname", "-m"])
    page_size_text = adb.shell(["getconf", "PAGE_SIZE"])
    page_size = int(page_size_text) if page_size_text.isdigit() else None
    if props["device"] != EXPECTED_DEVICE:
        raise RuntimeError(f"unexpected device codename: {props['device']!r} != {EXPECTED_DEVICE}")
    if props["qemu"]:
        raise RuntimeError("target appears to be an emulator (ro.kernel.qemu set); refusing")
    if kernel_arch != "aarch64":
        raise RuntimeError(f"unexpected kernel architecture: {kernel_arch} != aarch64")
    if page_size != 4096:
        raise RuntimeError(f"unexpected page size: {page_size} != 4096")
    if "arm64-v8a" not in props["abilist"].split(","):
        raise RuntimeError("target does not advertise arm64-v8a")
    return {
        "serialRedacted": True,
        "device": props["device"],
        "model": props["model"],
        "manufacturer": props["manufacturer"],
        "release": props["release"],
        "sdk": int(props["sdk"]) if props["sdk"].isdigit() else props["sdk"],
        "kernelArch": kernel_arch,
        "pageSize": page_size,
        "abilist": [x for x in props["abilist"].split(",") if x],
        "hardware": props["hardware"],
        "isEmulator": False,
        "nativeBridge": props["nativeBridge"],
    }


def verify_manifest_hashes() -> Dict[str, str]:
    manifest_path = ARTIFACTS / "build-manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {entry["file"]: entry["sha256"] for entry in data["artifacts"]}
    for variant in VARIANTS:
        apk = ARTIFACTS / variant["apk"]
        if not apk.exists():
            raise RuntimeError(f"missing verified APK: {apk}")
        actual = sha256_file(apk)
        if expected.get(variant["apk"]) != actual:
            raise RuntimeError(f"APK hash differs from build-manifest.json: {variant['apk']}")
    return expected


def is_package_installed(adb: Adb, package: str) -> bool:
    out = adb.shell(["pm", "list", "packages", package])
    return any(line.strip() == f"package:{package}" for line in out.splitlines())


def install_test_apk(adb: Adb, apk: Path) -> Dict[str, Any]:
    proc = adb.run(["install", "-r", str(apk)], timeout=120)
    output = (proc.stdout + "\n" + proc.stderr).strip()
    success = proc.returncode == 0 and "Success" in output
    if not success:
        raise RuntimeError(f"adb install failed for {apk.name}: {output}")
    return {"performed": True, "success": True, "output": output.splitlines()[-1] if output else "Success"}


def parse_am_start(output: str) -> Dict[str, Any]:
    def grab(pattern: str) -> Any:
        m = re.search(pattern, output)
        return m.group(1) if m else None

    status = grab(r"Status:\s*(\w+)")
    launch_state = grab(r"LaunchState:\s*(\w+)")
    total = grab(r"TotalTime:\s*(\d+)")
    wait = grab(r"WaitTime:\s*(\d+)")
    return {
        "status": status,
        "launchState": launch_state,
        "totalTimeMs": int(total) if total else None,
        "waitTimeMs": int(wait) if wait else None,
    }


def parse_compat_logcat(text: str) -> Dict[str, Any]:
    result_line = re.search(
        r"\[stage=TEST_RESULT\] status=(\w+) durationMs=(\d+) stage=(\w+)",
        text,
    )
    stages = []
    for line in text.splitlines():
        m = re.search(r"\[variant=([^\]]+)\]\[stage=([^\]]+)\] (.*?)(?: elapsedMs=(\d+))?$", line)
        if m:
            stages.append(
                {
                    "variant": m.group(1),
                    "stage": m.group(2),
                    "detail": m.group(3),
                    "elapsedMs": int(m.group(4)) if m.group(4) else None,
                }
            )
    return {
        "testStatus": result_line.group(1) if result_line else None,
        "durationMs": int(result_line.group(2)) if result_line else None,
        "lastStage": result_line.group(3) if result_line else None,
        "stages": stages,
    }


def parse_exit_info(text: str) -> List[Dict[str, Any]]:
    records = []
    for line in text.splitlines():
        if "ApplicationExitInfo" in line or "reason=" in line:
            reason = re.search(r"reason=(\d+)", line)
            subreason = re.search(r"subreason=(\d+)", line)
            status = re.search(r"status=(\d+)", line)
            timestamp = re.search(r"timestamp=([^ ,]+)", line)
            if reason or "ApplicationExitInfo" in line:
                records.append(
                    {
                        "reason": int(reason.group(1)) if reason else None,
                        "subreason": int(subreason.group(1)) if subreason else None,
                        "status": int(status.group(1)) if status else None,
                        "timestamp": timestamp.group(1) if timestamp else None,
                        "line": line.strip()[:300],
                    }
                )
    return records


def run_single(adb: Adb, variant: Dict[str, Any], run_number: int, out_dir: Path) -> Dict[str, Any]:
    package = variant["package"]
    component = f"{package}/dev.compatibility.core.DiagActivity"
    adb.shell(["am", "force-stop", package])
    adb.run(["logcat", "-c"])
    start = time.monotonic()
    proc = adb.run(["shell", "am", "start", "-W", "-n", component], timeout=60)
    start_output = proc.stdout.strip()
    if proc.returncode != 0:
        raise RuntimeError(f"am start failed for {package}: {proc.stderr.strip()}")
    time.sleep(3.0)
    wall_ms = int((time.monotonic() - start) * 1000)
    launch = parse_am_start(start_output)
    pid_text = adb.shell(["pidof", package])
    pid = pid_text.strip().split()[0] if pid_text.strip() else None
    logcat_proc = adb.run(["logcat", "-d", "-v", "threadtime", "-s", "CompatDiag:I"], timeout=60)
    logcat_text = logcat_proc.stdout
    parsed_log = parse_compat_logcat(logcat_text)
    crash_proc = adb.run(["logcat", "-d", "-v", "threadtime", "-b", "crash"], timeout=60)
    crash_text = crash_proc.stdout
    crash_relevant = [
        line.strip()
        for line in crash_text.splitlines()
        if package in line or "Fatal signal" in line or "UndefinedInsnThunk" in line
    ]
    exit_proc = adb.run(["shell", "dumpsys", "activity", "exit-info", package], timeout=60)
    exit_text = exit_proc.stdout
    exit_records = parse_exit_info(exit_text)
    resumed = ""
    try:
        resumed_proc = adb.run(
            ["shell", "dumpsys activity activities | grep -E 'mResumedActivity|topResumedActivity' | head -5"],
            timeout=30,
        )
        resumed = resumed_proc.stdout.strip()
    except Exception:
        resumed = ""
    safe = lambda text: sanitize(text, adb.serial)
    logcat_dir = out_dir / "logcat"
    exit_dir = out_dir / "exit-info"
    ui_dir = out_dir / "ui"
    for directory in (logcat_dir, exit_dir, ui_dir):
        directory.mkdir(parents=True, exist_ok=True)
    (logcat_dir / f"{variant['key']}-run{run_number}.txt").write_text(safe(logcat_text), encoding="utf-8")
    (exit_dir / f"{variant['key']}-run{run_number}.txt").write_text(safe(exit_text), encoding="utf-8")
    ui_dump = ""
    if run_number == 1:
        try:
            ui_proc = adb.run(["shell", "uiautomator", "dump", "/dev/tty"], timeout=30)
            ui_dump = ui_proc.stdout
            if ui_dump.strip():
                (ui_dir / f"{variant['key']}-run1.txt").write_text(safe(ui_dump), encoding="utf-8")
        except Exception:
            ui_dump = ""
        try:
            shot = adb.run(["exec-out", "screencap", "-p"], timeout=60, text=False)
            if shot.returncode == 0 and shot.stdout.startswith(b"\x89PNG"):
                shots_dir = out_dir / "screenshots"
                shots_dir.mkdir(parents=True, exist_ok=True)
                (shots_dir / f"{variant['key']}-run1.png").write_bytes(shot.stdout)
        except Exception:
            pass
    alive_after = bool(adb.shell(["pidof", package]).strip())
    no_crash = not any(package in line for line in crash_relevant) and not any(
        rec.get("reason") in {4, 5} for rec in exit_records
    )
    passed = (
        proc.returncode == 0
        and launch.get("status") == "ok"
        and launch.get("launchState") == "COLD"
        and bool(pid)
        and alive_after
        and parsed_log.get("testStatus") == "PASS"
        and parsed_log.get("lastStage") == "TEST_COMPLETED"
        and no_crash
    )
    return {
        "run": run_number,
        "timestampUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "launch": launch,
        "wallMs": wall_ms,
        "pidAlive": bool(pid),
        "aliveAfterCollection": alive_after,
        "testStatus": parsed_log.get("testStatus"),
        "durationMs": parsed_log.get("durationMs"),
        "lastStage": parsed_log.get("lastStage"),
        "stageSequence": [s["stage"] for s in parsed_log.get("stages", [])],
        "stages": parsed_log.get("stages", []),
        "crashLines": crash_relevant[:20],
        "exitInfo": exit_records[:10],
        "resumedOutput": safe(resumed),
        "uiDumpCaptured": bool(ui_dump.strip()),
        "passed": passed,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Physical-device runtime test for Phase 5 APKs")
    parser.add_argument("--serial", required=True, help="Explicit ADB serial (redacted in reports)")
    parser.add_argument("--out", default=str(ROOT / "reports/phase6-physical"), help="Output directory")
    parser.add_argument("--runs", type=int, default=3, help="Cold starts per variant")
    parser.add_argument("--install", action="store_true", help="Install existing verified artifacts first")
    args = parser.parse_args(argv)
    adb_path = DEFAULT_ADB if DEFAULT_ADB.exists() else (Path(shutil.which("adb")) if shutil.which("adb") else None)
    if not adb_path:
        print("ERROR: adb not found", file=sys.stderr)
        return 2
    adb = Adb(adb_path, args.serial)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        target = verify_device(adb)
    except Exception as exc:
        print(f"ERROR: device verification failed: {exc}", file=sys.stderr)
        return 2
    manifest_hashes = verify_manifest_hashes()
    original_before = is_package_installed(adb, ORIGINAL_APP)
    report: Dict[str, Any] = {
        "schemaVersion": 1,
        "tool": "compatibility-test/scripts/run-physical-tests.py",
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target": target,
        "originalApplication": {
            "package": ORIGINAL_APP,
            "installedBefore": original_before,
            "installedAfter": None,
        },
        "safety": {
            "uninstallPerformed": False,
            "clearDataPerformed": False,
            "rootOrSuUsed": False,
            "onlyTestPackagesTouched": True,
            "serialRedactedInReports": True,
        },
        "variants": [],
    }
    for variant in VARIANTS:
        apk_path = ARTIFACTS / variant["apk"]
        install_info = {"performed": False}
        installed_before = is_package_installed(adb, variant["package"])
        if args.install:
            try:
                install_info = install_test_apk(adb, apk_path)
            except Exception as exc:
                print(f"ERROR: install failed for {variant['package']}: {exc}", file=sys.stderr)
                return 2
        elif not installed_before:
            print(f"ERROR: {variant['package']} not installed; pass --install with authorization", file=sys.stderr)
            return 2
        runs = []
        for run in range(1, args.runs + 1):
            try:
                result = run_single(adb, variant, run, out_dir)
            except Exception as exc:
                print(f"ERROR: run {run} failed for {variant['package']}: {exc}", file=sys.stderr)
                return 2
            runs.append(result)
            print(
                f"{variant['key']} run {run}: launch={result['launch'].get('launchState')} "
                f"total={result['launch'].get('totalTimeMs')}ms status={result['testStatus']} "
                f"duration={result['durationMs']}ms stage={result['lastStage']} passed={result['passed']}"
            )
        report["variants"].append(
            {
                "key": variant["key"],
                "label": variant["label"],
                "package": variant["package"],
                "apk": variant["apk"],
                "apkSha256": manifest_hashes[variant["apk"]],
                "install": install_info,
                "runs": runs,
                "passCount": sum(1 for r in runs if r["passed"]),
                "allPass": all(r["passed"] for r in runs),
            }
        )
    report["originalApplication"]["installedAfter"] = is_package_installed(adb, ORIGINAL_APP)
    report["summary"] = {
        "variantCount": len(report["variants"]),
        "allVariantsPass": all(v["allPass"] for v in report["variants"]),
        "totalRuns": sum(len(v["runs"]) for v in report["variants"]),
        "passedRuns": sum(v["passCount"] for v in report["variants"]),
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Physical ARM64 Device Runtime Test Report — Phase 6",
        "",
        f"Generated (UTC): {report['generatedAtUtc']}",
        f"Target: {target['manufacturer']} {target['model']} (`{target['device']}`), Android {target['release']} (API {target['sdk']}), kernel `{target['kernelArch']}`, page size `{target['pageSize']}` bytes (serial redacted)",
        "",
        "| Variant | Package | APK SHA-256 (prefix) | Passed runs | Status |",
        "|---|---|---|---|---|",
    ]
    for v in report["variants"]:
        lines.append(
            f"| {v['label']} | `{v['package']}` | `{v['apkSha256'][:16]}…` | {v['passCount']}/{len(v['runs'])} | {'PASS' if v['allPass'] else 'FAIL'} |"
        )
    lines += ["", "## Per-run results", ""]
    for v in report["variants"]:
        for r in v["runs"]:
            lines.append(
                f"- {v['key']} run {r['run']}: launch={r['launch'].get('launchState')}, TotalTime={r['launch'].get('totalTimeMs')} ms, testStatus={r['testStatus']}, durationMs={r['durationMs']}, lastStage={r['lastStage']}, pidAlive={r['pidAlive']}, passed={r['passed']}"
            )
    lines += [
        "",
        f"Original application `{ORIGINAL_APP}` installed before/after: {original_before}/{report['originalApplication']['installedAfter']} (not modified).",
        "",
    ]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"report json: {out_dir / 'report.json'}")
    print(f"report md: {out_dir / 'report.md'}")
    print(f"summary: {report['summary']}")
    return 0 if report["summary"]["allVariantsPass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
