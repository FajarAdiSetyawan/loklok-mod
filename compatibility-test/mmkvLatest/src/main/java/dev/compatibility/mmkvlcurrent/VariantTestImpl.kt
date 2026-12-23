package dev.compatibility.mmkvlcurrent

import android.content.Context
import com.tencent.mmkv.MMKV
import dev.compatibility.core.TestChecks
import dev.compatibility.core.TestOutcome
import dev.compatibility.core.TestStatus
import dev.compatibility.core.VariantTest

class VariantTestImpl : VariantTest {
    override val variantTitle: String = "C — MMKV Latest (official 2.5.0)"

    @Volatile
    private var initialized = false

    override fun run(context: Context, stage: (String, String) -> Unit): TestOutcome {
        stage("TEST_START", "MMKV latest test started; dependency=com.tencent:mmkv:2.5.0")
        var rootDir: String? = null
        var version = "unavailable"
        try {
            if (!initialized) {
                stage(
                    "MMKV_INIT_START",
                    "calling MMKV.initialize(context); native JNI_OnLoad will run"
                )
                rootDir = MMKV.initialize(context)
                initialized = true
                stage("MMKV_INIT_OK", "MMKV.initialize returned rootDir=$rootDir")
            } else {
                stage("MMKV_INIT_SKIP", "MMKV already initialized in this process; reusing instance")
                rootDir = runCatching { MMKV.getRootDir() }.getOrNull()
            }

            version = try {
                MMKV.version() ?: "unknown"
            } catch (t: Throwable) {
                stage("MMKV_VERSION_FAILED", "MMKV.version() threw ${t.javaClass.name}: ${t.message}")
                "unknown (${t.javaClass.simpleName})"
            }
            stage("MMKV_VERSION", "MMKV.version()=$version")

            val mmapId = "compat_diag"
            val mmkv = MMKV.mmkvWithID(mmapId)
                ?: throw IllegalStateException("MMKV.mmkvWithID($mmapId) returned null")
            val expected = "latest-2.5.0-${System.currentTimeMillis()}"
            stage("STORAGE_WRITE_START", "encoding key=compat_token in mmapID=$mmapId")
            val wrote = mmkv.encode("compat_token", expected)
            stage("STORAGE_READ_START", "decoding key=compat_token from mmapID=$mmapId")
            val decoded = mmkv.decodeString("compat_token")
            val roundtripOk = TestChecks.roundTripVerified(wrote, expected, decoded)
            val storageStatus = if (roundtripOk) "PASS (roundtrip verified)" else "FAIL (write=$wrote, decoded=${decoded ?: "null"})"
            val finalStage = if (roundtripOk) "TEST_COMPLETED" else "TEST_FAILED"
            stage(finalStage, "write=$wrote; readMatch=${TestChecks.roundTripVerified(wrote, expected, decoded)}; decoded=$decoded")
            return TestOutcome(
                status = TestChecks.statusForRoundTrip(wrote, expected, decoded),
                mmkvVersion = version,
                jniStatus = "PASS (libmmkv loaded through MMKV.initialize)",
                storageStatus = storageStatus,
                lastStage = finalStage,
                extra = linkedMapOf(
                    "MMKV root dir" to (rootDir ?: "N/A"),
                    "MMKV mmapID" to mmapId,
                    "Expected token" to expected,
                    "Decoded token" to (decoded ?: "null")
                )
            )
        } catch (t: Throwable) {
            stage("TEST_FAILED", "Throwable ${t.javaClass.name}: ${t.message}")
            return TestOutcome(
                status = TestStatus.FAIL,
                mmkvVersion = version,
                jniStatus = if (initialized) "PASS (initialize completed)" else "FAIL (initialize threw before completion)",
                storageStatus = "FAIL (not verified)",
                lastStage = "TEST_FAILED",
                error = "${t.javaClass.name}: ${t.message}",
                extra = mapOf("MMKV root dir" to (rootDir ?: "N/A"))
            )
        }
    }
}
