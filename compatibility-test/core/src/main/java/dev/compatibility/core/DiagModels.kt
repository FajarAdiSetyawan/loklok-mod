package dev.compatibility.core

import android.content.Context

enum class TestStatus(val display: String) {
    PASS("PASS"),
    FAIL("FAIL"),
    INCONCLUSIVE("INCONCLUSIVE"),
    NOT_EXECUTED("NOT EXECUTED")
}

data class TestOutcome(
    val status: TestStatus,
    val mmkvVersion: String? = null,
    val jniStatus: String? = null,
    val storageStatus: String? = null,
    val lastStage: String? = null,
    val extra: Map<String, String> = emptyMap(),
    val error: String? = null
)

interface VariantTest {
    val variantTitle: String
    fun run(context: Context, stage: (name: String, detail: String) -> Unit): TestOutcome
}

data class DiagResult(
    val status: TestStatus,
    val fields: LinkedHashMap<String, String>,
    val stageHistory: List<String>,
    val reportText: String
)
