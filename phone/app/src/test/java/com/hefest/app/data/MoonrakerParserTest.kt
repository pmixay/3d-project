package com.hefest.app.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MoonrakerParserTest {

    private fun json(s: String) = Json.parseToJsonElement(s).jsonObject

    @Test
    fun parsesAPrintInProgress() {
        val st = MoonrakerParser.parse(json("""
            {"result":{"eventtime":1.0,"status":{
              "webhooks":{"state":"ready","state_message":"Printer is ready"},
              "extruder":{"temperature":214.6,"target":215.0,"power":0.41},
              "heater_bed":{"temperature":59.9,"target":60.0},
              "fan":{"speed":0.5},
              "output_pin led1":{"value":1.0},"output_pin led2":{"value":0.0},
              "print_stats":{"state":"printing","filename":"cube.gcode","print_duration":600.0,
                "filament_used":1234.5,"info":{"current_layer":12,"total_layer":80}},
              "display_status":{"progress":0.25},
              "virtual_sdcard":{"progress":0.2},
              "gcode_move":{"speed_factor":1.25,"extrude_factor":1.0},
              "toolhead":{"homed_axes":"xyz","position":[10.0,20.0,3.4,0.0]},
              "filament_switch_sensor filament_sensor":{"enabled":true,"filament_detected":true},
              "temperature_sensor BTT_Pi":{"temperature":48.2}
            }}}
        """))
        assertEquals(KlippyState.READY, st.klippy)
        assertEquals(214.6, st.nozzle.temp, 1e-9)
        assertEquals(60.0, st.bed.target, 1e-9)
        assertEquals(JobState.PRINTING, st.job)
        assertEquals(0.25, st.progress, 1e-9)
        assertEquals(12, st.currentLayer)
        assertEquals(80, st.totalLayers)
        assertTrue(st.lightOn)
        assertTrue(st.homed('Z'))
        assertEquals(true, st.filament.detected)
        assertEquals(listOf("BTT_Pi" to 48.2), st.boards)
        assertEquals(1.25, st.speedFactor, 1e-9)
    }

    @Test
    fun fallsBackToFilePositionWithoutSlicerProgress() {
        val st = MoonrakerParser.parse(json("""
            {"result":{"status":{"display_status":{"progress":0.0},"virtual_sdcard":{"progress":0.4}}}}
        """))
        assertEquals(0.4, st.progress, 1e-9)
        assertEquals(JobState.STANDBY, st.job)
        assertNull(st.filament.detected)
    }

    @Test
    fun keepsOnlyGcodeFilesNewestFirst() {
        val files = MoonrakerParser.files(json("""
            {"result":[{"path":"a.gcode","modified":1,"size":10},
                       {"path":"notes.txt","modified":3,"size":1},
                       {"path":"sub/b.gcode","modified":2,"size":20}]}
        """))
        assertEquals(listOf("sub/b.gcode", "a.gcode"), files.map { it.path })
    }

    @Test
    fun picksTheLargestThumbnail() {
        val m = MoonrakerParser.meta(json("""
            {"result":{"estimated_time":3600,"filament_total":5000,"thumbnails":[
              {"width":32,"height":32,"relative_path":".thumbs/a-32x32.png"},
              {"width":300,"height":300,"relative_path":".thumbs/a-300x300.png"}]}}
        """))
        assertEquals(".thumbs/a-300x300.png", m.thumbnail)
        assertEquals(3600.0, m.estimatedTimeS!!, 1e-9)
    }
}
