package dev.compatibility.core

object TestChecks {
    fun roundTripVerified(wrote: Boolean, expected: String, decoded: String?): Boolean {
        return wrote && decoded == expected
    }

    fun statusForRoundTrip(wrote: Boolean, expected: String, decoded: String?): TestStatus {
        return if (roundTripVerified(wrote, expected, decoded)) TestStatus.PASS else TestStatus.FAIL
    }
}
