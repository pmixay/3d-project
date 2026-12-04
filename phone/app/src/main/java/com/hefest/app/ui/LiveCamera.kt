package com.hefest.app.ui

import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.VideocamOff
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.Http
import com.hefest.app.data.MjpegReader
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext
import okhttp3.Request
import kotlin.coroutines.coroutineContext

enum class CamState { CONNECTING, LIVE, FAILED }

/**
 * The printer camera, live. [stream] true reads the Hercules MJPEG stream (with
 * the AI's boxes drawn in); false polls the raw camera snapshot instead.
 * [onFrame] gets each JPEG (for "save photo").
 */
@Composable
fun LiveCamera(
    streamUrl: String,
    snapshotUrl: String,
    stream: Boolean,
    token: String,
    modifier: Modifier = Modifier,
    contentScale: ContentScale = ContentScale.Fit,
    onFrame: (ByteArray) -> Unit = {},
) {
    var frame by remember { mutableStateOf<ImageBitmap?>(null) }
    var state by remember { mutableStateOf(CamState.CONNECTING) }

    LaunchedEffect(streamUrl, snapshotUrl, stream) {
        state = CamState.CONNECTING
        withContext(Dispatchers.IO) {
            while (isActive) {
                try {
                    if (stream) readStream(streamUrl, token) { jpg ->
                        decode(jpg)?.let { frame = it; state = CamState.LIVE; onFrame(jpg) }
                    } else {
                        val jpg = fetch(snapshotUrl, token)
                        if (jpg != null) decode(jpg)?.let { frame = it; state = CamState.LIVE; onFrame(jpg) }
                        else if (frame == null) state = CamState.FAILED
                        delay(700)
                        continue
                    }
                } catch (e: Exception) {
                    coroutineContext.ensureActive()
                }
                if (frame == null) state = CamState.FAILED
                delay(2000) // reconnect
            }
        }
    }

    Box(modifier.background(Color.Black), contentAlignment = Alignment.Center) {
        frame?.let { Image(it, null, contentScale = contentScale, modifier = Modifier.matchParentSize()) }
        if (frame == null) {
            when (state) {
                CamState.FAILED -> Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Icon(Icons.Default.VideocamOff, null, tint = C.text, modifier = Modifier.size(32.dp))
                    Text(
                        stringResource(R.string.cam_unavailable),
                        color = C.text, fontSize = 14.sp, textAlign = TextAlign.Center,
                        modifier = Modifier.padding(top = 8.dp, start = 16.dp, end = 16.dp),
                    )
                }
                else -> CircularProgressIndicator(color = C.accent, strokeWidth = 3.dp, modifier = Modifier.size(28.dp))
            }
        }
    }
}

private fun decode(jpg: ByteArray): ImageBitmap? =
    BitmapFactory.decodeByteArray(jpg, 0, jpg.size)?.asImageBitmap()

private fun request(url: String, token: String) = Request.Builder().url(url).apply {
    if (token.isNotBlank()) header("X-Hercules-Token", token)
}.build()

private fun fetch(url: String, token: String): ByteArray? =
    Http.client.newCall(request(url, token)).execute().use { if (it.isSuccessful) it.body?.bytes() else null }

/** Reads frames until the stream ends or the caller's coroutine is cancelled. */
private suspend fun readStream(url: String, token: String, onJpeg: (ByteArray) -> Unit) {
    val call = Http.stream.newCall(request(url, token))
    // Closing the call is the only way to unblock a read in progress.
    val handle = coroutineContext[kotlinx.coroutines.Job]?.invokeOnCompletion { call.cancel() }
    try {
        call.execute().use { resp ->
            if (!resp.isSuccessful) return
            val reader = MjpegReader(resp.body?.byteStream() ?: return)
            while (coroutineContext.isActive) {
                onJpeg(reader.next() ?: return)
            }
        }
    } finally {
        handle?.dispose()
    }
}
