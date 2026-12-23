package dev.compatibility.mmkvlcurrent

import dev.compatibility.core.BaseCompatApplication
import dev.compatibility.core.VariantTest

class CompatApplication : BaseCompatApplication() {
    override fun createVariantTest(): VariantTest = VariantTestImpl()
}
