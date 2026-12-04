package com.hefest.app.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class HerculesParserTest {

    @Test
    fun readsTheMonitorStatus() {
        val g = HerculesParser.status(Json.parseToJsonElement("""
            {"monitoring":{"enabled":true,"active":true,"reason":"printing","pause_policy":"confirm"},
             "camera":{"state":"online","fps":4.8,"error":null},
             "analysis":{"assessment":{"level":"warning","score":0.41,"warmup":false}},
             "thresholds":{"warn":0.38,"critical":0.665},
             "open_failure_incident":7,
             "growth":{"relative":0.9,"stalled":false},
             "start_check":{"references":2,"last":{"status":"pass","reasons":[]}}}
        """).jsonObject)
        assertTrue(g.enabled && g.active && g.cameraOnline)
        assertEquals(GuardLevel.WARNING, g.level)
        assertEquals(0.41, g.score, 1e-9)
        assertEquals(7, g.openIncident)
        assertEquals("pass", g.startCheckStatus)
        assertEquals("", g.cameraError)
    }

    @Test
    fun readsIncidents() {
        val list = HerculesParser.incidents(Json.parseToJsonElement("""
            [{"id":3,"category":"failure","severity":"critical","status":"open","started_at":1000.5,
              "action":"awaiting_confirmation","message":"","evidence":["start.jpg","peak.jpg"],"peak_score":0.9},
             {"category":"broken"}]
        """).jsonArray)
        assertEquals(1, list.size)
        assertEquals(listOf("start.jpg", "peak.jpg"), list[0].evidence)
    }
}
