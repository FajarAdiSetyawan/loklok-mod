package dev.compatibility.baseline

import android.content.Context
import dev.compatibility.core.TestOutcome
import dev.compatibility.core.TestStatus
import dev.compatibility.core.VariantTest

class VariantTestImpl : VariantTest {
    override val variantTitle: String = "A — Baseline"

    override fun run(context: Context, stage: (String, String) -> Unit): TestOutcome {
        stage("BASELINE_START", "minimal baseline application; no MMKV and no custom native library")
        stage("BASELINE_COMPLETE", "Android runtime diagnostics collected without native dependencies")
        stage("TEST_COMPLETED", "baseline diagnostic completed")
        return TestOutcome(
            status = TestStatus.PASS,
            mmkvVersion = "N/A (baseline: no MMKV)",
            jniStatus = "N/A (no custom native library)",
            storageStatus = "N/A (baseline has no storage test)",
            lastStage = "TEST_COMPLETED"
        )
    }
}
