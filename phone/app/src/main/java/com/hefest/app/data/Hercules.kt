package com.hefest.app.data

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.put
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody

/** How worried the AI is right now (ai/hercules/temporal.py LEVELS). */
enum class GuardLevel { OK, WARNING, CRITICAL, UNKNOWN;

    companion object {
        fun of(s: String?) = when (s) {
            "ok" -> OK
            "warning" -> WARNING
            "critical" -> CRITICAL
            else -> UNKNOWN
        }
    }
}

/** The Hercules AI monitor's /api/status, trimmed to what the phone shows. */
data class GuardState(
    val enabled: Boolean = false,
    /** Analysing frames right now (the monitor only watches while printing). */
    val active: Boolean = false,
    val reason: String = "",
    val pausePolicy: String = "",
    /** online | stalled | offline | ... (ai/hercules/camera.py). */
    val cameraState: String = "",
    val cameraError: String = "",
    val cameraFps: Double = 0.0,
    val level: GuardLevel = GuardLevel.UNKNOWN,
    val score: Double = 0.0,
    val warmup: Boolean = false,
    val warnAt: Double = 0.38,
    val criticalAt: Double = 0.665,
    val openIncident: Int? = null,
    /** Print growth relative to normal; null before the clog check has data. */
    val growth: Double? = null,
    val stalled: Boolean = false,
    val startCheckStatus: String? = null,
    val startCheckReasons: List<String> = emptyList(),
    val references: Int = 0,
) {
    val cameraOnline: Boolean get() = cameraState == "online"
}

/** One incident from /api/incidents. */
data class Incident(
    val id: Int,
    val category: String,
    val severity: String,
    val status: String,
    val startedAt: Double,
    val action: String,
    val message: String,
    val evidence: List<String>,
    val peakScore: Double,
)

/**
 * The Hercules AI camera server on the printer (ai/hercules/web.py, port 8090):
 * the live view, the failure detector's state and its incidents.
 */
class Hercules(val base: String, private val token: String = "") {

    val streamUrl: String get() = "$base/stream.mjpg?w=960"
    fun snapshotUrl(raw: Boolean) = "$base/snapshot.jpg" + if (raw) "?raw=1" else ""
    fun evidenceUrl(id: Int, name: String) = "$base/incidents/$id/$name"
    val lastCheckUrl: String get() = "$base/start_check/last_check.jpg"

    private fun req(path: String) = Request.Builder().url("$base$path").apply {
        if (token.isNotBlank()) header("X-Hercules-Token", token)
    }

    private fun call(r: Request): JsonObject? {
        Http.client.newCall(r).execute().use { resp ->
            val body = resp.body?.string().orEmpty()
            val json = runCatching { Json.parseToJsonElement(body) }.getOrNull()
            if (!resp.isSuccessful) {
                val o = json as? JsonObject
                throw PrinterException(o?.str("error") ?: o?.str("detail") ?: "HTTP ${resp.code}")
            }
            return json as? JsonObject
        }
    }

    private fun getArray(path: String): JsonArray {
        Http.client.newCall(req(path).build()).execute().use { resp ->
            if (!resp.isSuccessful) throw PrinterException("HTTP ${resp.code}")
            return Json.parseToJsonElement(resp.body?.string().orEmpty()) as? JsonArray ?: JsonArray(emptyList())
        }
    }

    private fun post(path: String, body: JsonObject = JsonObject(emptyMap())) =
        call(req(path).post(body.toString().toRequestBody("application/json".toMediaType())).build())

    fun status(): GuardState = HerculesParser.status(call(req("/api/status").build()) ?: JsonObject(emptyMap()))
    fun incidents(limit: Int = 30): List<Incident> = HerculesParser.incidents(getArray("/api/incidents?limit=$limit"))
    fun dismiss(id: Int) { post("/api/incidents/$id/dismiss") }
    fun pauseFor(id: Int) { post("/api/incidents/$id/pause") }
    fun setMonitoring(on: Boolean) { post("/api/monitoring", buildJsonObject { put("enabled", on) }) }
    fun runStartCheck(): JsonObject? = post("/api/start_check/run")
    fun saveReference() { post("/api/start_check/reference") }
}

object HerculesParser {

    fun status(o: JsonObject): GuardState {
        val mon = o.obj("monitoring")
        val cam = o.obj("camera")
        val a = o.obj("analysis")?.obj("assessment")
        val th = o.obj("thresholds")
        val g = o.obj("growth")
        val sc = o.obj("start_check")
        val last = sc?.obj("last")
        return GuardState(
            enabled = mon?.bool("enabled") ?: false,
            active = mon?.bool("active") ?: false,
            reason = mon?.str("reason").orEmpty(),
            pausePolicy = mon?.str("pause_policy").orEmpty(),
            cameraState = cam?.str("state").orEmpty(),
            cameraError = cam?.str("error").orEmpty(),
            cameraFps = cam?.num("fps") ?: 0.0,
            level = GuardLevel.of(a?.str("level")),
            score = a?.num("score") ?: 0.0,
            warmup = a?.bool("warmup") ?: false,
            warnAt = th?.num("warn") ?: 0.38,
            criticalAt = th?.num("critical") ?: 0.665,
            openIncident = o.num("open_failure_incident")?.toInt(),
            growth = g?.num("relative"),
            stalled = g?.bool("stalled") ?: false,
            startCheckStatus = last?.str("status"),
            startCheckReasons = (last?.get("reasons") as? JsonArray).orEmpty()
                .mapNotNull { (it as? JsonPrimitive)?.content },
            references = sc?.num("references")?.toInt() ?: 0,
        )
    }

    fun incidents(arr: JsonArray): List<Incident> = arr.mapNotNull { e ->
        val o = e as? JsonObject ?: return@mapNotNull null
        Incident(
            id = o.num("id")?.toInt() ?: return@mapNotNull null,
            category = o.str("category").orEmpty(),
            severity = o.str("severity").orEmpty(),
            status = o.str("status").orEmpty(),
            startedAt = o.num("started_at") ?: 0.0,
            action = o.str("action").orEmpty(),
            message = o.str("message").orEmpty(),
            evidence = (o["evidence"] as? JsonArray).orEmpty().mapNotNull { (it as? JsonPrimitive)?.content },
            peakScore = o.num("peak_score") ?: 0.0,
        )
    }
}
