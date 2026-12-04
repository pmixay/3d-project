package com.hefest.app.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class GcodeTest {
    @Test fun heatersAreClampedToThePrinterLimits() {
        assertEquals("SET_HEATER_TEMPERATURE HEATER=extruder TARGET=280", Gcode.nozzle(500))
        assertEquals("SET_HEATER_TEMPERATURE HEATER=heater_bed TARGET=0", Gcode.bed(-5))
    }
    @Test fun fanZeroTurnsItOff() {
        assertEquals("M107", Gcode.fan(0))
        assertEquals("M106 S255", Gcode.fan(100))
        assertEquals("M106 S128", Gcode.fan(50))
    }
    @Test fun lightSetsBothStrips() {
        assertEquals("SET_PIN PIN=led1 VALUE=0.50\nSET_PIN PIN=led2 VALUE=0.50", Gcode.light(0.5))
    }
    @Test fun jogIsRelativeThenBackToAbsolute() {
        assertEquals("G91\nG1 Z-1.00 F600\nG90", Gcode.jog('z', -1.0))
        assertEquals("G28 X Y", Gcode.home("xy"))
    }
    @Test fun durations() {
        assertEquals("1 h 05 min", Durations.format(3900.0))
        assertEquals("12 min", Durations.format(720.0))
        assertEquals("40 s", Durations.format(40.0))
        assertNull(Durations.remaining(10.0, 0.5))
        assertEquals(600.0, Durations.remaining(600.0, 0.5)!!, 1e-9)
    }
}
