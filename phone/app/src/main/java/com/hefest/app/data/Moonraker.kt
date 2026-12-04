package com.hefest.app.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.doubleOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.longOrNull
import kotlinx.serialization.json.put
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException

/** A request Moonraker or Klipper refused; [message] is their own words. */
class PrinterException(message: String) : IOException(message)

/**
 * The printer's Moonraker API (`[server] port: 7125` in klipper/moonraker.conf).
 * Moonraker trusts every private network there, so no key is needed at home.
 * All calls block: run them off the main thread.
 */
class Moonraker(private val base: String, private val apiKey: String = "") {

    private fun url(path: String): HttpUrl.Builder = "$base$path".toHttpUrl().newBuilder()

    private fun request(b: Request.Builder): Request {
        if (apiKey.isNotBlank()) b.header("X-Api-Key", apiKey)
        return b.build()
    }

    private fun call(req: Request): JsonObject {
        Http.client.newCall(req).execute().use { r ->
            val body = r.body?.string().orEmpty()
            val json = runCatching { Json.parseToJsonElement(body).jsonObject }.getOrNull()
            if (!r.isSuccessful) {
                val msg = json?.obj("error")?.str("message") ?: "HTTP ${r.code}"
                throw PrinterException(msg)
            }
            return json ?: throw PrinterException("Not a Moonraker reply")
        }
    }

    private fun get(u: HttpUrl) = call(request(Request.Builder().url(u)))

    private fun post(u: HttpUrl, body: JsonObject? = null) = call(
        request(
            Request.Builder().url(u).post(
                (body?.toString() ?: "{}").toRequestBody("application/json".toMediaType()),
            ),
        ),
    )

    /** Klippy state and its message, which keep working while Klipper itself is down. */
    fun serverInfo(): Pair<KlippyState, String> {
        val r = get(url("/server/info").build()).obj("result")
        return KlippyState.of(r?.str("klippy_state")) to (r?.str("state_message") ?: "")
    }

    fun query(): PrinterState {
        val b = url("/printer/objects/query")
        for (o in QUERY_OBJECTS) b.addQueryParameter(o, null)
        return MoonrakerParser.parse(get(b.build()))
    }

    /** Runs G-code and waits until Klipper has executed it. */
    fun gcode(script: String) {
        post(url("/printer/gcode/script").build(), buildJsonObject { put("script", script) })
    }

    fun pause() { post(url("/printer/print/pause").build()) }
    fun resume() { post(url("/printer/print/resume").build()) }
    fun cancel() { post(url("/printer/print/cancel").build()) }
    fun emergencyStop() { post(url("/printer/emergency_stop").build()) }
    fun firmwareRestart() { post(url("/printer/firmware_restart").build()) }

    fun start(path: String) {
        post(url("/printer/print/start").addQueryParameter("filename", path).build())
    }

    fun files(): List<GcodeFile> =
        MoonrakerParser.files(get(url("/server/files/list").addQueryParameter("root", "gcodes").build()))

    fun metadata(path: String): FileMeta =
        MoonrakerParser.meta(get(url("/server/files/metadata").addQueryParameter("filename", path).build()))

    /** Where a thumbnail named in [FileMeta.thumbnail] for [path] is served. */
    fun thumbnailUrl(path: String, relative: String): String {
        val dir = path.substringBeforeLast('/', "")
        val full = if (dir.isEmpty()) relative else "$dir/$relative"
        return "$base/server/files/gcodes/" + full.split('/').joinToString("/") { Uri.encode(it) }
    }

    companion object {
        /** The objects in klipper/printer.cfg the app reads. */
        val QUERY_OBJECTS = listOf(
            "webhooks", "extruder", "heater_bed", "fan", "heater_fan hotend_fan",
            "output_pin led1", "output_pin led2", "print_stats", "display_status",
            "virtual_sdcard", "gcode_move", "toolhead", "filament_switch_sensor filament_sensor",
            "temperature_sensor EBB42_toolhead", "temperature_sensor EBB42_driver",
            "temperature_sensor SKR3EZ", "temperature_sensor BTT_Pi",
        )
    }
}

/** URL path-segment encoding without pulling in android.net.Uri (keeps the parser JVM-testable). */
internal object Uri {
    fun encode(s: String): String = java.net.URLEncoder.encode(s, "UTF-8").replace("+", "%20")
}

/** Turns Moonraker replies into app models. Pure: unit-tested on the JVM. */
object MoonrakerParser {

    /** temperature_sensor names in printer.cfg; the UI gives each a readable name. */
    val BOARD_SENSORS = listOf("EBB42_toolhead", "EBB42_driver", "SKR3EZ", "BTT_Pi")

    fun parse(reply: JsonObject): PrinterState {
        val st = reply.obj("result")?.obj("status") ?: JsonObject(emptyMap())
        val wh = st.obj("webhooks")
        val ex = st.obj("extruder")
        val bed = st.obj("heater_bed")
        val ps = st.obj("print_stats")
        val info = ps?.obj("info")
        val sd = st.obj("virtual_sdcard")
        val ds = st.obj("display_status")
        val gm = st.obj("gcode_move")
        val th = st.obj("toolhead")
        val fs = st.obj("filament_switch_sensor filament_sensor")
        val job = JobState.of(ps?.str("state"))
        // display_status follows M73 from the slicer; virtual_sdcard is the byte position.
        val progress = ds?.num("progress")?.takeIf { it > 0 } ?: sd?.num("progress") ?: 0.0
        val boards = BOARD_SENSORS.mapNotNull { key ->
            st.obj("temperature_sensor $key")?.num("temperature")?.let { key to it }
        }
        return PrinterState(
            klippy = KlippyState.of(wh?.str("state") ?: "ready"),
            message = wh?.str("state_message").orEmpty(),
            nozzle = heater(ex),
            bed = heater(bed),
            partFan = st.obj("fan")?.num("speed") ?: 0.0,
            hotendFan = st.obj("heater_fan hotend_fan")?.num("speed") ?: 0.0,
            led1 = st.obj("output_pin led1")?.num("value") ?: 0.0,
            led2 = st.obj("output_pin led2")?.num("value") ?: 0.0,
            job = job,
            filename = ps?.str("filename").orEmpty(),
            printDuration = ps?.num("print_duration") ?: 0.0,
            progress = progress.coerceIn(0.0, 1.0),
            currentLayer = info?.num("current_layer")?.toInt(),
            totalLayers = info?.num("total_layer")?.toInt(),
            filamentUsedMm = ps?.num("filament_used") ?: 0.0,
            speedFactor = gm?.num("speed_factor") ?: 1.0,
            flowFactor = gm?.num("extrude_factor") ?: 1.0,
            homedAxes = th?.str("homed_axes").orEmpty(),
            position = (th?.get("position") as? JsonArray)
                ?.map { (it as? JsonPrimitive)?.doubleOrNull ?: 0.0 } ?: listOf(0.0, 0.0, 0.0, 0.0),
            filament = if (fs == null) FilamentSensor() else FilamentSensor(
                enabled = fs.bool("enabled") ?: false,
                detected = fs.bool("filament_detected"),
            ),
            boards = boards,
        )
    }

    private fun heater(o: JsonObject?) = Heater(
        temp = o?.num("temperature") ?: 0.0,
        target = o?.num("target") ?: 0.0,
        power = o?.num("power") ?: 0.0,
    )

    fun files(reply: JsonObject): List<GcodeFile> =
        (reply["result"] as? JsonArray).orEmpty().mapNotNull { e ->
            val o = e as? JsonObject ?: return@mapNotNull null
            val path = o.str("path") ?: o.str("filename") ?: return@mapNotNull null
            if (!path.endsWith(".gcode", true) && !path.endsWith(".g", true) && !path.endsWith(".gco", true)) {
                return@mapNotNull null
            }
            GcodeFile(path, o.num("modified") ?: 0.0, (o["size"] as? JsonPrimitive)?.longOrNull ?: 0L)
        }.sortedByDescending { it.modified }

    fun meta(reply: JsonObject): FileMeta {
        val r = reply.obj("result") ?: return FileMeta()
        val thumbs = (r["thumbnails"] as? JsonArray).orEmpty().mapNotNull { it as? JsonObject }
        // The largest thumbnail looks best on a phone.
        val thumb = thumbs.maxByOrNull { (it.num("width") ?: 0.0) * (it.num("height") ?: 0.0) }
        return FileMeta(
            estimatedTimeS = r.num("estimated_time"),
            filamentMm = r.num("filament_total"),
            layerHeight = r.num("layer_height"),
            thumbnail = thumb?.str("relative_path"),
        )
    }
}

internal fun JsonObject.obj(k: String): JsonObject? = this[k] as? JsonObject
internal fun JsonObject.str(k: String): String? = (this[k] as? JsonPrimitive)?.contentOrNull
internal fun JsonObject.num(k: String): Double? = (this[k] as? JsonPrimitive)?.doubleOrNull
internal fun JsonObject.bool(k: String): Boolean? = (this[k] as? JsonPrimitive)?.contentOrNull?.let {
    when (it) { "true" -> true; "false" -> false; else -> null }
}
internal fun JsonElement?.asObj(): JsonObject? = this as? JsonObject
