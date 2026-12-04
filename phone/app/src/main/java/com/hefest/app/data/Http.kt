package com.hefest.app.data

import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit

/** One shared HTTP client: the printer is on the local network, so timeouts stay short. */
object Http {
    val client: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(3, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS) // G-code like G28 answers only when done
        .writeTimeout(5, TimeUnit.SECONDS)
        .retryOnConnectionFailure(true)
        .build()

    /** For the endless camera stream: no read timeout between frames beyond 15 s. */
    val stream: OkHttpClient = client.newBuilder()
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    /** For scanning the network: one quick try per address. */
    val probe: OkHttpClient = client.newBuilder()
        .connectTimeout(600, TimeUnit.MILLISECONDS)
        .readTimeout(1200, TimeUnit.MILLISECONDS)
        .retryOnConnectionFailure(false)
        .build()
}
