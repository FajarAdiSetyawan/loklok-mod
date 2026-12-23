package dev.compatibility.core

import android.app.Application

abstract class BaseCompatApplication : Application() {
    protected abstract fun createVariantTest(): VariantTest

    override fun onCreate() {
        super.onCreate()
        DiagRuntime.runStartup(this, createVariantTest())
    }
}
