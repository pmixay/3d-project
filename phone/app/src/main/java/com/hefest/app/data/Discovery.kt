package com.hefest.app.data

import android.content.Context
import android.net.ConnectivityManager
import android.net.LinkProperties
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.withContext
import okhttp3.Request
import java.net.Inet4Address

/**
 * Finds the printer on the phone's Wi-Fi: asks every address of the /24 network
 * whether it answers Moonraker's /server/info on port 7125.
 */
object Discovery {

    /** The phone's own IPv4 address on the active network, e.g. 192.168.1.23. */
    fun ownAddress(ctx: Context): String? {
        val cm = ctx.getSystemService(ConnectivityManager::class.java) ?: return null
        val lp: LinkProperties = cm.getLinkProperties(cm.activeNetwork) ?: return null
        return lp.linkAddresses.map { it.address }.filterIsInstance<Inet4Address>()
            .firstOrNull { !it.isLoopbackAddress }?.hostAddress
    }

    /** Every other host of [own]'s /24 network. */
    fun candidates(own: String): List<String> {
        val parts = own.split('.')
        if (parts.size != 4) return emptyList()
        val prefix = parts.take(3).joinToString(".")
        return (1..254).map { "$prefix.$it" }.filter { it != own }
    }

    suspend fun scan(ctx: Context, port: Int = 7125, onProgress: (Int) -> Unit = {}): List<String> =
        withContext(Dispatchers.IO) {
            val own = ownAddress(ctx) ?: return@withContext emptyList()
            val hosts = candidates(own)
            val gate = Semaphore(48)
            var done = 0
            coroutineScope {
                hosts.map { h ->
                    async {
                        val ok = gate.withPermit { answers(h, port) }
                        synchronized(this@Discovery) { done++; onProgress(done * 100 / hosts.size) }
                        if (ok) h else null
                    }
                }.awaitAll().filterNotNull()
            }
        }

    private fun answers(host: String, port: Int): Boolean = try {
        Http.probe.newCall(Request.Builder().url("http://$host:$port/server/info").build()).execute().use {
            it.isSuccessful && it.body?.string().orEmpty().contains("klippy_state")
        }
    } catch (e: Exception) {
        false
    }
}
