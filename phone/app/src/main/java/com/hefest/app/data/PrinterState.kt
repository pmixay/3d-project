package com.hefest.app.data

/** One heater: what it reads now and what it is set to. */
data class Heater(val temp: Double = 0.0, val target: Double = 0.0, val power: Double = 0.0) {
    val heating: Boolean get() = target > 0.0
}

/** Klipper's own idea of whether it can take commands. */
enum class KlippyState { READY, STARTUP, SHUTDOWN, ERROR, DISCONNECTED, UNKNOWN;

    companion object {
        fun of(s: String?): KlippyState = when (s?.lowercase()) {
            "ready" -> READY
            "startup" -> STARTUP
            "shutdown" -> SHUTDOWN
            "error" -> ERROR
            "disconnected" -> DISCONNECTED
            else -> UNKNOWN
        }
    }
}

/** print_stats.state. */
enum class JobState { STANDBY, PRINTING, PAUSED, COMPLETE, CANCELLED, ERROR;

    companion object {
        fun of(s: String?): JobState = when (s?.lowercase()) {
            "printing" -> PRINTING
            "paused" -> PAUSED
            "complete" -> COMPLETE
            "cancelled" -> CANCELLED
            "error" -> ERROR
            else -> STANDBY
        }
    }
}

/** The filament runout switch on the mainboard. null [detected] = sensor not reported. */
data class FilamentSensor(val enabled: Boolean = false, val detected: Boolean? = null)

/** Everything the app shows about the printer, from one Moonraker objects query. */
data class PrinterState(
    val klippy: KlippyState = KlippyState.UNKNOWN,
    val message: String = "",
    val nozzle: Heater = Heater(),
    val bed: Heater = Heater(),
    /** Part-cooling blower, 0..1. */
    val partFan: Double = 0.0,
    /** Hotend heatsink fan, 0..1 (Klipper drives it by itself). */
    val hotendFan: Double = 0.0,
    /** The two LED strips, 0..1 each. */
    val led1: Double = 0.0,
    val led2: Double = 0.0,
    val job: JobState = JobState.STANDBY,
    val filename: String = "",
    /** Seconds actually spent printing (pauses excluded). */
    val printDuration: Double = 0.0,
    /** 0..1. */
    val progress: Double = 0.0,
    val currentLayer: Int? = null,
    val totalLayers: Int? = null,
    val filamentUsedMm: Double = 0.0,
    /** M220 speed factor, 1.0 = 100 %. */
    val speedFactor: Double = 1.0,
    val flowFactor: Double = 1.0,
    val homedAxes: String = "",
    val position: List<Double> = listOf(0.0, 0.0, 0.0, 0.0),
    val filament: FilamentSensor = FilamentSensor(),
    /** Board and host temperatures: printer.cfg sensor name to °C. */
    val boards: List<Pair<String, Double>> = emptyList(),
) {
    val lightOn: Boolean get() = led1 > 0.0 || led2 > 0.0
    val light: Double get() = maxOf(led1, led2)
    val busy: Boolean get() = job == JobState.PRINTING || job == JobState.PAUSED
    fun homed(axis: Char): Boolean = homedAxes.contains(axis.lowercaseChar())
}

/** A G-code file on the printer. */
data class GcodeFile(
    val path: String,
    val modified: Double,
    val size: Long,
)

/** Slicer metadata for one file; any field can be missing. */
data class FileMeta(
    val estimatedTimeS: Double? = null,
    val filamentMm: Double? = null,
    val layerHeight: Double? = null,
    val thumbnail: String? = null,
)
