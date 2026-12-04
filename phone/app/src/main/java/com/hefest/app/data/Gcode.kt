package com.hefest.app.data

import kotlin.math.roundToInt

/**
 * The G-code each control sends, with the limits from klipper/printer.cfg.
 * Pure so the limits are unit-tested.
 */
object Gcode {
    /** [extruder] max_temp 290 in printer.cfg; the app stops 10 °C short. */
    const val NOZZLE_MAX = 280
    /** [heater_bed] max_temp 120. */
    const val BED_MAX = 110
    /** [extruder] min_extrude_temp. */
    const val MIN_EXTRUDE_TEMP = 170

    fun nozzle(target: Int) =
        "SET_HEATER_TEMPERATURE HEATER=extruder TARGET=${target.coerceIn(0, NOZZLE_MAX)}"

    fun bed(target: Int) =
        "SET_HEATER_TEMPERATURE HEATER=heater_bed TARGET=${target.coerceIn(0, BED_MAX)}"

    /** Part fan at [percent] 0..100. */
    fun fan(percent: Int): String {
        val p = percent.coerceIn(0, 100)
        return if (p == 0) "M107" else "M106 S${(p * 255 / 100.0).roundToInt()}"
    }

    /** Both LED strips at [level] 0..1. */
    fun light(level: Double): String {
        val v = "%.2f".format(java.util.Locale.US, level.coerceIn(0.0, 1.0))
        return "SET_PIN PIN=led1 VALUE=$v\nSET_PIN PIN=led2 VALUE=$v"
    }

    /** Print speed as a percentage of the sliced speed (M220). */
    fun speed(percent: Int) = "M220 S${percent.coerceIn(10, 300)}"

    /** Relative move of one axis by [mm], restoring absolute mode afterwards. */
    fun jog(axis: Char, mm: Double): String {
        val a = axis.uppercaseChar()
        require(a in "XYZ") { "axis $axis" }
        val feed = if (a == 'Z') 600 else 6000
        val d = "%.2f".format(java.util.Locale.US, mm)
        return "G91\nG1 $a$d F$feed\nG90"
    }

    fun home(axes: String = ""): String =
        if (axes.isEmpty()) "G28" else "G28 " + axes.uppercase().toList().joinToString(" ")

    const val MOTORS_OFF = "M84"

    /** Push filament out of the nozzle ([mm] > 0) or pull it back ([mm] < 0). */
    fun extrude(mm: Int): String {
        val feed = if (mm >= 0) 300 else 1800
        return "M83\nG1 E$mm F$feed"
    }
}

/** Short human durations: "1 h 05 min", "12 min", "40 s". */
object Durations {
    fun format(seconds: Double, h: String = "h", min: String = "min", s: String = "s"): String {
        val total = seconds.coerceAtLeast(0.0).roundToInt()
        val hours = total / 3600
        val minutes = (total % 3600) / 60
        return when {
            hours > 0 -> "$hours $h %02d $min".format(minutes)
            minutes > 0 -> "$minutes $min"
            else -> "$total $s"
        }
    }

    /**
     * Time left from progress so far: the time spent printing scaled by what is
     * left. null until there is enough progress to say anything.
     */
    fun remaining(printDuration: Double, progress: Double): Double? {
        if (progress < 0.01 || printDuration < 30) return null
        return printDuration * (1 - progress) / progress
    }
}
