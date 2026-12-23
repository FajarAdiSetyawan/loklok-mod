#!/usr/bin/env python3
"""Unit tests for pure compatibility classification in compat_preflight.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compat_preflight as cp  # noqa: E402


class Elf16KBTests(unittest.TestCase):
    def test_load_16kb_without_relro_is_compatible(self):
        result = cp.elf_16kb_assessment([
            {"type": "LOAD", "vaddr": 0, "memsz": 0x4000, "align": 0x4000},
        ])
        self.assertTrue(result["loadAlignOk"])
        self.assertTrue(result["relroCompliant"])
        self.assertTrue(result["compatible16KB"])

    def test_load_4kb_is_not_compatible(self):
        result = cp.elf_16kb_assessment([
            {"type": "LOAD", "vaddr": 0, "memsz": 0x4000, "align": 0x1000},
        ])
        self.assertFalse(result["loadAlignOk"])
        self.assertFalse(result["compatible16KB"])

    def test_relro_end_16kb_aligned_is_compliant(self):
        result = cp.elf_16kb_assessment([
            {"type": "LOAD", "vaddr": 0x10000, "memsz": 0x8000, "align": 0x4000},
            {"type": "GNU_RELRO", "vaddr": 0x12000, "memsz": 0x2000, "align": 1},
        ])
        self.assertTrue(result["relroCompliant"])
        self.assertTrue(result["compatible16KB"])
        self.assertEqual(result["relroReason"], "RELRO_END_16K_ALIGNED")

    def test_relro_unaligned_with_writable_data_is_not_compliant(self):
        result = cp.elf_16kb_assessment([
            {"type": "LOAD", "vaddr": 0x10000, "memsz": 0x8000, "align": 0x4000},
            {"type": "GNU_RELRO", "vaddr": 0x12000, "memsz": 0x1000, "align": 1},
        ])
        self.assertFalse(result["relroCompliant"])
        self.assertFalse(result["compatible16KB"])

    def test_relro_filling_remaining_load_is_compliant(self):
        result = cp.elf_16kb_assessment([
            {"type": "LOAD", "vaddr": 0x10000, "memsz": 0x7800, "align": 0x4000},
            {"type": "GNU_RELRO", "vaddr": 0x12000, "memsz": 0x5800, "align": 1},
        ])
        self.assertTrue(result["relroCompliant"])
        self.assertEqual(result["relroReason"], "RELRO_FILLS_REMAINING_LOAD")


class AbiAssessmentTests(unittest.TestCase):
    def test_x86_64_host_requires_translation_for_arm_only(self):
        result = cp.assess_x86_64_host(["arm64-v8a", "armeabi-v7a"])
        self.assertEqual(result["status"], "X86_64_REQUIRES_ARM_TRANSLATION")
        self.assertEqual(result["risk"], "HIGH_KNOWN_RISK")

    def test_x86_64_host_native_is_compatible(self):
        self.assertEqual(cp.assess_x86_64_host(["x86_64"])["status"], "COMPATIBLE_X86_64_NATIVE")

    def test_abi_independent_is_compatible(self):
        self.assertEqual(cp.assess_x86_64_host([])["status"], "COMPATIBLE_ABI_INDEPENDENT")

    def test_arm64_native_device_with_arm64_libs(self):
        device = {"kernelArch": "aarch64", "nativeBridge": "0", "abilist": ["arm64-v8a"]}
        self.assertEqual(cp.assess_device(["arm64-v8a"], device)["status"], "COMPATIBLE_ARM64_NATIVE")

    def test_arm_only_on_x86_64_with_translation_is_high_risk(self):
        device = {
            "kernelArch": "x86_64",
            "nativeBridge": "libndk_translation.so",
            "abilist": ["x86_64", "arm64-v8a"],
        }
        result = cp.assess_device(["arm64-v8a"], device)
        self.assertEqual(result["status"], "X86_64_ARM_TRANSLATION_REQUIRED")
        self.assertEqual(result["risk"], "HIGH_KNOWN_RISK")

    def test_native_x86_64_on_x86_64_runtime_is_compatible(self):
        device = {"kernelArch": "x86_64", "nativeBridge": "libndk_translation.so", "abilist": ["x86_64"]}
        self.assertEqual(cp.assess_device(["x86_64"], device)["status"], "COMPATIBLE_X86_64_NATIVE")

    def test_x86_64_only_on_arm64_device_is_incompatible(self):
        device = {"kernelArch": "aarch64", "nativeBridge": "0", "abilist": ["arm64-v8a"]}
        self.assertEqual(cp.assess_device(["x86_64"], device)["status"], "INCOMPATIBLE_DEVICE_ABI")


if __name__ == "__main__":
    unittest.main()
