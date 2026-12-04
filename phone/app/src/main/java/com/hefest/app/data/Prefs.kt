package com.hefest.app.data

import android.content.Context

/** Where the printer lives on the network. */
data class Connection(
    val host: String = "",
    val moonrakerPort: Int = 7125,
    val herculesPort: Int = 8090,
    val herculesToken: String = "",
    val apiKey: String = "",
    val name: String = "Hefest",
) {
    val configured: Boolean get() = host.isNotBlank()
    val moonrakerBase: String get() = "http://${hostPart()}:$moonrakerPort"
    val herculesBase: String get() = "http://${hostPart()}:$herculesPort"

    /** IPv6 literals need brackets in a URL. */
    private fun hostPart(): String {
        val h = host.trim().removePrefix("http://").removePrefix("https://").trimEnd('/')
        return if (h.contains(':') && !h.startsWith("[")) "[$h]" else h
    }
}

object Prefs {
    private const val FILE = "hefest"

    fun load(ctx: Context): Connection {
        val p = ctx.getSharedPreferences(FILE, Context.MODE_PRIVATE)
        return Connection(
            host = p.getString("host", "").orEmpty(),
            moonrakerPort = p.getInt("moonraker_port", 7125),
            herculesPort = p.getInt("hercules_port", 8090),
            herculesToken = p.getString("hercules_token", "").orEmpty(),
            apiKey = p.getString("api_key", "").orEmpty(),
            name = p.getString("name", "Hefest").orEmpty().ifBlank { "Hefest" },
        )
    }

    fun save(ctx: Context, c: Connection) {
        ctx.getSharedPreferences(FILE, Context.MODE_PRIVATE).edit()
            .putString("host", c.host.trim())
            .putInt("moonraker_port", c.moonrakerPort)
            .putInt("hercules_port", c.herculesPort)
            .putString("hercules_token", c.herculesToken.trim())
            .putString("api_key", c.apiKey.trim())
            .putString("name", c.name.trim())
            .apply()
    }
}
