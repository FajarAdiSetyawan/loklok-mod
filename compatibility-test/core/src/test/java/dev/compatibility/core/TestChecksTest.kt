package dev.compatibility.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TestChecksTest {
    @Test
    fun roundTripVerifiedOnlyWhenWriteSucceedsAndValueMatches() {
        assertTrue(TestChecks.roundTripVerified(true, "token-123", "token-123"))
        assertFalse(TestChecks.roundTripVerified(false, "token-123", "token-123"))
        assertFalse(TestChecks.roundTripVerified(true, "token-123", "token-124"))
        assertFalse(TestChecks.roundTripVerified(true, "token-123", null))
        assertFalse(TestChecks.roundTripVerified(true, "token-123", ""))
    }

    @Test
    fun statusFollowsRoundTripVerification() {
        assertEquals(TestStatus.PASS, TestChecks.statusForRoundTrip(true, "a", "a"))
        assertEquals(TestStatus.FAIL, TestChecks.statusForRoundTrip(true, "a", "b"))
        assertEquals(TestStatus.FAIL, TestChecks.statusForRoundTrip(false, "a", "a"))
    }

    @Test
    fun statusDisplayLabelsAreStable() {
        assertEquals("PASS", TestStatus.PASS.display)
        assertEquals("FAIL", TestStatus.FAIL.display)
        assertEquals("INCONCLUSIVE", TestStatus.INCONCLUSIVE.display)
        assertEquals("NOT EXECUTED", TestStatus.NOT_EXECUTED.display)
    }
}
