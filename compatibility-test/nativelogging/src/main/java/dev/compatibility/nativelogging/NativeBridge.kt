package dev.compatibility.nativelogging

object NativeBridge {
    init {
        System.loadLibrary("nativelogging")
    }

    fun ensureLoaded() {
        // Accessing this object triggers the init block and System.loadLibrary.
    }

    external fun probe(): String
}
