package dev.compatibility.core

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import java.io.File

class DiagActivity : Activity() {
    private lateinit var statusView: TextView
    private lateinit var rowsContainer: LinearLayout
    private lateinit var runButton: Button
    private lateinit var footerStatus: TextView
    private var pendingExportReport: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildUi()
        render(DiagRuntime.currentResult)
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(28), dp(20), dp(24))
            setBackgroundColor(Color.parseColor("#FAFAFA"))
        }
        val title = TextView(this).apply {
            text = "Compatibility Diagnostic"
            textSize = 24f
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(Color.parseColor("#1B1B1B"))
        }
        root.addView(title, matchWidth())

        val subtitle = TextView(this).apply {
            text = "Independent native logging, MMKV initialization, and ARM translation test"
            textSize = 13f
            setTextColor(Color.parseColor("#555555"))
            setPadding(0, dp(4), 0, dp(16))
        }
        root.addView(subtitle, matchWidth())

        statusView = TextView(this).apply {
            textSize = 18f
            gravity = Gravity.CENTER
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(Color.WHITE)
            setPadding(dp(12), dp(14), dp(12), dp(14))
        }
        root.addView(statusView, matchWidthWithBottom(dp(14)))

        rowsContainer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        root.addView(rowsContainer, matchWidth())

        runButton = Button(this).apply {
            text = "Run Test Again"
            isAllCaps = false
            textSize = 15f
        }
        root.addView(runButton, matchWidthWithBottomAndTop(0, dp(18)))
        runButton.setOnClickListener { runTestAgain() }

        val copyButton = Button(this).apply {
            text = "Copy Diagnostic Report"
            isAllCaps = false
            textSize = 15f
        }
        root.addView(copyButton, matchWidthWithBottomAndTop(dp(8), 0))
        copyButton.setOnClickListener { copyReport() }

        val exportButton = Button(this).apply {
            text = "Export Diagnostic Report"
            isAllCaps = false
            textSize = 15f
        }
        root.addView(exportButton, matchWidthWithBottomAndTop(dp(8), 0))
        exportButton.setOnClickListener { exportReport() }

        footerStatus = TextView(this).apply {
            text = "Offline diagnostic app. No login, network, analytics, ads, or external services. No credentials are collected."
            textSize = 12f
            setTextColor(Color.parseColor("#666666"))
            setPadding(0, dp(16), 0, 0)
        }
        root.addView(footerStatus, matchWidth())

        val scroll = ScrollView(this).apply {
            isFillViewport = true
            addView(root)
        }
        setContentView(scroll)
    }

    private fun render(result: DiagResult?) {
        if (result == null) {
            statusView.text = "STATUS: NOT EXECUTED"
            statusView.background = badgeBackground(colorFor(TestStatus.NOT_EXECUTED))
            rowsContainer.removeAllViews()
            addRow("Application variant", "unknown (no result yet)")
            addRow("Last completed test stage", DiagRuntime.lastStageName)
            return
        }
        statusView.text = "STATUS: ${result.status.display}"
        statusView.background = badgeBackground(colorFor(result.status))
        rowsContainer.removeAllViews()
        for ((label, value) in result.fields) {
            addRow(label, value)
        }
    }

    private fun addRow(label: String, value: String) {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(10), 0, dp(10))
        }
        val labelView = TextView(this).apply {
            text = label.uppercase()
            textSize = 11f
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(Color.parseColor("#666666"))
        }
        val valueView = TextView(this).apply {
            text = value
            textSize = 15f
            setTextColor(Color.parseColor("#111111"))
            setTextIsSelectable(true)
            setPadding(0, dp(3), 0, 0)
        }
        row.addView(labelView, matchWidth())
        row.addView(valueView, matchWidth())
        rowsContainer.addView(row, matchWidth())

        val divider = View(this).apply {
            setBackgroundColor(Color.parseColor("#E0E0E0"))
        }
        rowsContainer.addView(divider, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)))
    }

    private fun runTestAgain() {
        if (DiagRuntime.isRunning()) {
            Toast.makeText(this, "Test is still running", Toast.LENGTH_SHORT).show()
            return
        }
        runButton.isEnabled = false
        footerStatus.text = "Running diagnostic test on thread DefaultDispatch..."
        DiagRuntime.rerunAsync(this) { result ->
            runOnUiThread {
                render(result)
                runButton.isEnabled = true
                footerStatus.text = "Last run completed at ${result.fields["Last completed test stage"] ?: "unknown stage"}."
            }
        }
    }

    private fun copyReport() {
        val report = DiagRuntime.currentResult?.reportText
        if (report.isNullOrBlank()) {
            Toast.makeText(this, "No diagnostic report available", Toast.LENGTH_SHORT).show()
            return
        }
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText("Compatibility Diagnostic Report", report))
        Toast.makeText(this, "Diagnostic report copied to clipboard", Toast.LENGTH_SHORT).show()
        footerStatus.text = "Diagnostic report copied to clipboard."
    }

    private fun exportReport() {
        val report = DiagRuntime.currentResult?.reportText
        if (report.isNullOrBlank()) {
            Toast.makeText(this, "No diagnostic report available", Toast.LENGTH_SHORT).show()
            return
        }
        pendingExportReport = report
        val safePackage = packageName.replace(Regex("[^A-Za-z0-9._-]"), "_")
        val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "text/plain"
            putExtra(Intent.EXTRA_TITLE, "compatibility-report-$safePackage-${System.currentTimeMillis()}.txt")
        }
        try {
            @Suppress("DEPRECATION")
            startActivityForResult(intent, REQUEST_EXPORT)
        } catch (t: Throwable) {
            Log.e(DiagRuntime.TAG, "[stage=EXPORT_FAILED] SAF unavailable: ${t.javaClass.name}: ${t.message}", t)
            pendingExportReport = null
            exportToAppStorage(report, t)
        }
    }

    @Deprecated("Activity result API is used without androidx to keep dependencies minimal")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != REQUEST_EXPORT) return
        val report = pendingExportReport
        pendingExportReport = null
        if (report == null) {
            Toast.makeText(this, "No report to export", Toast.LENGTH_SHORT).show()
            return
        }
        val uri: Uri? = data?.data
        if (resultCode != RESULT_OK || uri == null) {
            footerStatus.text = "Export canceled."
            return
        }
        try {
            contentResolver.openOutputStream(uri)?.use { stream ->
                stream.write(report.toByteArray(Charsets.UTF_8))
                stream.flush()
            } ?: throw IllegalStateException("openOutputStream returned null")
            Toast.makeText(this, "Diagnostic report exported", Toast.LENGTH_SHORT).show()
            footerStatus.text = "Diagnostic report exported to selected document."
        } catch (t: Throwable) {
            Log.e(DiagRuntime.TAG, "[stage=EXPORT_FAILED] write failed: ${t.javaClass.name}: ${t.message}", t)
            exportToAppStorage(report, t)
        }
    }

    private fun exportToAppStorage(report: String, cause: Throwable?) {
        try {
            val dir = getExternalFilesDir(null) ?: filesDir
            val file = File(dir, "compatibility-report-${System.currentTimeMillis()}.txt")
            file.writeText(report, Charsets.UTF_8)
            Toast.makeText(this, "Report saved to ${file.absolutePath}", Toast.LENGTH_LONG).show()
            footerStatus.text = "Report saved to ${file.absolutePath}"
            if (cause != null) {
                Log.w(DiagRuntime.TAG, "[stage=EXPORT_FALLBACK] ${cause.javaClass.name}: ${cause.message}", cause)
            }
        } catch (t: Throwable) {
            Log.e(DiagRuntime.TAG, "[stage=EXPORT_FAILED] fallback write failed: ${t.javaClass.name}: ${t.message}", t)
            Toast.makeText(this, "Export failed: ${t.javaClass.simpleName}", Toast.LENGTH_LONG).show()
            footerStatus.text = "Export failed: ${t.javaClass.simpleName}"
        }
    }

    private fun badgeBackground(color: Int): GradientDrawable {
        return GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            setColor(color)
            cornerRadius = dp(10).toFloat()
        }
    }

    private fun colorFor(status: TestStatus): Int {
        return when (status) {
            TestStatus.PASS -> Color.parseColor("#2E7D32")
            TestStatus.FAIL -> Color.parseColor("#C62828")
            TestStatus.INCONCLUSIVE -> Color.parseColor("#EF6C00")
            TestStatus.NOT_EXECUTED -> Color.parseColor("#757575")
        }
    }

    private fun matchWidth(): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
    }

    private fun matchWidthWithBottom(bottom: Int): LinearLayout.LayoutParams {
        return matchWidth().apply { bottomMargin = bottom }
    }

    private fun matchWidthWithBottomAndTop(top: Int, bottom: Int): LinearLayout.LayoutParams {
        return matchWidth().apply {
            topMargin = top
            bottomMargin = bottom
        }
    }

    private fun dp(value: Int): Int {
        return (value * resources.displayMetrics.density).toInt()
    }

    companion object {
        private const val REQUEST_EXPORT = 4101
    }
}
