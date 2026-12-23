package dev.compatibility.core

import android.content.Context
import android.os.Build
import android.os.Process
import android.os.SystemClock
import android.system.Os
import android.system.OsConstants
import android.util.Log
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.concurrent.atomic.AtomicBoolean

object DiagRuntime {
    const val TAG = "CompatDiag"
    private const val PREFS = "compat_diag"
    private const val KEY_LAST_STAGE = "last_stage"
    private const val KEY_LAST_COMPLETED = "last_run_completed"
    private const val KEY_LAST_REPORT = "last_report"
    private const val STARTUP_WAIT_MS = 4000L

    private val stageLock = Any()
    private val stageHistory = ArrayList<String>()
    private val running = AtomicBoolean(false)

    @Volatile
    private var variantTest: VariantTest? = null

    @Volatile
    var currentResult: DiagResult? = null
        private set

    @Volatile
    var lastStageName: String = "NOT_EXECUTED"
        private set

    private var runStartElapsed = 0L
    private var previousStage: String? = null
    private var previousWasIncomplete = false

    fun runStartup(context: Context, test: VariantTest) {
        val appContext = context.applicationContext
        variantTest = test
        val prefs = appContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val prevCompleted = prefs.getBoolean(KEY_LAST_COMPLETED, true)
        val prevStage = prefs.getString(KEY_LAST_STAGE, null)
        previousStage = prevStage
        previousWasIncomplete = !prevCompleted && !prevStage.isNullOrBlank()
        if (previousWasIncomplete) {
            Log.w(
                TAG,
                "[variant=${appContext.packageName}][stage=PREVIOUS_RUN_INCOMPLETE] previous run did not complete; last persisted stage=$prevStage"
            )
        }
        if (!running.compareAndSet(false, true)) return
        beginRun(appContext, test)
        val thread = Thread({
            executeTestBody(appContext, test)
        }, "DefaultDispatch")
        thread.start()
        try {
            thread.join(STARTUP_WAIT_MS)
        } catch (ie: InterruptedException) {
            Thread.currentThread().interrupt()
        }
        if (thread.isAlive) {
            recordStage(
                appContext,
                "STARTUP_TIMEOUT",
                "test thread still alive after ${STARTUP_WAIT_MS} ms; last stage=$lastStageName"
            )
            val outcome = TestOutcome(
                status = TestStatus.INCONCLUSIVE,
                lastStage = lastStageName,
                error = "Timeout after ${STARTUP_WAIT_MS} ms"
            )
            finalizeResult(
                appContext,
                test,
                outcome,
                previousIncomplete = previousWasIncomplete,
                previousStage = previousStage,
                markCompleted = false
            )
            running.set(false)
        }
    }

    fun isRunning(): Boolean = running.get()

    fun rerunAsync(context: Context, callback: (DiagResult) -> Unit) {
        val appContext = context.applicationContext
        val test = variantTest ?: return
        if (!running.compareAndSet(false, true)) return
        previousWasIncomplete = false
        previousStage = null
        beginRun(appContext, test)
        val thread = Thread({
            val result = executeTestBody(appContext, test)
            callback(result)
        }, "DefaultDispatch")
        thread.start()
    }

    private fun beginRun(context: Context, test: VariantTest) {
        runStartElapsed = SystemClock.elapsedRealtime()
        synchronized(stageLock) { stageHistory.clear() }
        lastStageName = "APP_START"
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putBoolean(KEY_LAST_COMPLETED, false)
            .commit()
        recordStage(context, "APP_START", "variant=${test.variantTitle}; package=${context.packageName}")
    }

    private fun executeTestBody(context: Context, test: VariantTest): DiagResult {
        val outcome = try {
            test.run(context) { name, detail -> recordStage(context, name, detail) }
        } catch (t: Throwable) {
            recordStage(context, "TEST_FAILED", "Throwable ${t.javaClass.name}: ${t.message}")
            Log.e(TAG, "[stage=TEST_FAILED] ${t.javaClass.name}: ${t.message}", t)
            TestOutcome(
                status = TestStatus.FAIL,
                lastStage = "TEST_FAILED",
                error = "${t.javaClass.name}: ${t.message}"
            )
        }
        val result = finalizeResult(
            context,
            test,
            outcome,
            previousIncomplete = previousWasIncomplete,
            previousStage = previousStage,
            markCompleted = true
        )
        running.set(false)
        return result
    }

    fun recordStage(context: Context, name: String, detail: String) {
        val elapsed = if (runStartElapsed == 0L) 0L else SystemClock.elapsedRealtime() - runStartElapsed
        lastStageName = name
        val line = "+${elapsed}ms $name: $detail"
        synchronized(stageLock) { stageHistory.add(line) }
        Log.i(TAG, "[variant=${context.packageName}][stage=$name] $detail elapsedMs=$elapsed")
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putString(KEY_LAST_STAGE, name)
            .commit()
    }

    private fun finalizeResult(
        context: Context,
        test: VariantTest,
        outcome: TestOutcome,
        previousIncomplete: Boolean,
        previousStage: String?,
        markCompleted: Boolean
    ): DiagResult {
        val durationMs = maxOf(0L, SystemClock.elapsedRealtime() - runStartElapsed)
        val fields = LinkedHashMap<String, String>()
        fields["Application variant"] = test.variantTitle
        fields["Test status"] = outcome.status.display + (outcome.error?.let { " — $it" } ?: "")
        fields["Android version"] = Build.VERSION.RELEASE ?: "unknown"
        fields["API level"] = Build.VERSION.SDK_INT.toString()
        fields["Supported ABIs"] = Build.SUPPORTED_ABIS?.joinToString(", ") ?: "unknown"
        fields["Primary ABI"] = primaryAbi(context)
        fields["Process architecture"] = processArchitecture()
        fields["Runtime page size"] = runtimePageSize()
        fields["MMKV version"] = outcome.mmkvVersion ?: "N/A"
        fields["JNI initialization"] = outcome.jniStatus ?: "N/A"
        fields["Storage verification"] = outcome.storageStatus ?: "N/A"
        fields["Startup duration"] = "$durationMs ms"
        val lastStage = outcome.lastStage ?: lastStageName
        fields["Last completed test stage"] = lastStage
        if (previousIncomplete) {
            fields["Previous run last stage"] = previousStage ?: "unknown"
        }
        for ((key, value) in outcome.extra) {
            if (!fields.containsKey(key)) fields[key] = value
        }
        val stages = synchronized(stageLock) { stageHistory.toList() }
        val timestamp = utcTimestamp()
        val packageInfo = packageVersion(context)
        val report = buildString {
            appendLine("Compatibility Diagnostic Report")
            appendLine("Timestamp (UTC): $timestamp")
            appendLine("Package: ${context.packageName} $packageInfo")
            appendLine("----------------------------------------")
            for ((key, value) in fields) appendLine("$key: $value")
            appendLine("----------------------------------------")
            appendLine("Stage history:")
            if (stages.isEmpty()) appendLine("(none)") else stages.forEach { appendLine(it) }
        }.trimEnd()
        val result = DiagResult(outcome.status, fields, stages, report)
        currentResult = result
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putBoolean(KEY_LAST_COMPLETED, markCompleted)
            .putString(KEY_LAST_REPORT, report)
            .commit()
        Log.i(TAG, "[stage=TEST_RESULT] status=${outcome.status.display} durationMs=$durationMs stage=$lastStage")
        return result
    }

    @Suppress("DEPRECATION")
    private fun primaryAbi(context: Context): String {
        return try {
            val info = context.applicationInfo
            val value = try {
                info.javaClass.getField("primaryCpuAbi").get(info) as? String
            } catch (_: Throwable) {
                null
            }
            value?.takeIf { it.isNotBlank() } ?: "N/A"
        } catch (_: Throwable) {
            "N/A"
        }
    }

    private fun processArchitecture(): String {
        val machine = runCatching { Os.uname().machine }.getOrNull() ?: "unknown"
        val bits = if (Process.is64Bit()) "64-bit" else "32-bit"
        return "$machine ($bits process)"
    }

    private fun runtimePageSize(): String {
        return runCatching {
            "${Os.sysconf(OsConstants._SC_PAGESIZE)} bytes"
        }.getOrElse { "unknown (${it.javaClass.simpleName})" }
    }

    @Suppress("DEPRECATION")
    private fun packageVersion(context: Context): String {
        return try {
            val info = context.packageManager.getPackageInfo(context.packageName, 0)
            val code = if (Build.VERSION.SDK_INT >= 28) info.longVersionCode else info.versionCode.toLong()
            "v${info.versionName} ($code)"
        } catch (_: Throwable) {
            "version unknown"
        }
    }

    private fun utcTimestamp(): String {
        val format = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        format.timeZone = TimeZone.getTimeZone("UTC")
        return format.format(Date())
    }
}
