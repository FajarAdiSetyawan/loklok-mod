package dev.compatibility.nativelogging

import android.content.Context
import dev.compatibility.core.TestOutcome
import dev.compatibility.core.TestStatus
import dev.compatibility.core.VariantTest

class VariantTestImpl : VariantTest {
    override val variantTitle: String = "D — Native Logging (JNI, no MMKV)"

    override fun run(context: Context, stage: (String, String) -> Unit): TestOutcome {
        stage("TEST_START", "native logging test started; no MMKV dependency")
        return try {
            stage(
                "NATIVE_LOAD_START",
                "calling System.loadLibrary(\"nativelogging\"); JNI_OnLoad logs through __android_log_print"
            )
            NativeBridge.ensureLoaded()
            stage("NATIVE_LOAD_OK", "System.loadLibrary completed; JNI_OnLoad returned")
            stage("JNI_PROBE_START", "calling NativeBridge.probe()")
            val probe = NativeBridge.probe()
            stage("JNI_PROBE_OK", "NativeBridge.probe()=$probe")
            stage("TEST_COMPLETED", "native logging diagnostic completed")
            TestOutcome(
                status = TestStatus.PASS,
                mmkvVersion = "N/A (native logging variant excludes MMKV)",
                jniStatus = "PASS (System.loadLibrary + JNI_OnLoad)",
                storageStatus = "N/A (native logging variant has no storage test)",
                lastStage = "TEST_COMPLETED",
                extra = linkedMapOf(
                    "Native library" to "libnativelogging.so",
                    "Native probe" to probe,
                    "Native log tag" to "CompatDiag"
                )
            )
        } catch (t: Throwable) {
            stage("TEST_FAILED", "Throwable ${t.javaClass.name}: ${t.message}")
            TestOutcome(
                status = TestStatus.FAIL,
                mmkvVersion = "N/A (native logging variant excludes MMKV)",
                jniStatus = "FAIL (${t.javaClass.name}: ${t.message})",
                storageStatus = "N/A",
                lastStage = "TEST_FAILED",
                error = "${t.javaClass.name}: ${t.message}"
            )
        }
    }
}
