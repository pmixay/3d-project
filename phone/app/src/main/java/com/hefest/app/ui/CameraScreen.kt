package com.hefest.app.ui

import android.content.ContentValues
import android.content.Context
import android.os.Build
import android.provider.MediaStore
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CenterFocusStrong
import androidx.compose.material.icons.filled.Lightbulb
import androidx.compose.material.icons.filled.PhotoCamera
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.Connection
import com.hefest.app.data.Gcode
import com.hefest.app.data.GuardState
import com.hefest.app.data.PrinterState
import kotlin.math.roundToInt

@Composable
fun CameraScreen(conn: Connection, p: PrinterState, guard: GuardState?, guardLink: Link, vm: HefestViewModel, back: () -> Unit, toast: (String) -> Unit) {
    val ctx = LocalContext.current
    var aiView by remember { mutableStateOf(true) }
    var lastJpeg by remember { mutableStateOf<ByteArray?>(null) }
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }
    val savedText = stringResource(R.string.photo_saved)
    val failText = stringResource(R.string.photo_failed)

    Column(Modifier.fillMaxSize().background(Color.Black)) {
        TopBar(stringResource(R.string.camera), back)
        Box(
            Modifier
                .fillMaxWidth()
                .weight(1f)
                .pointerInput(Unit) {
                    detectTransformGestures { _, pan, zoom, _ ->
                        scale = (scale * zoom).coerceIn(1f, 5f)
                        offset = if (scale == 1f) Offset.Zero else offset + pan
                    }
                },
            contentAlignment = Alignment.Center,
        ) {
            if (guardLink == Link.OFFLINE) {
                Text(stringResource(R.string.cam_server_off_body, conn.herculesPort), color = C.text, fontSize = 15.sp, modifier = Modifier.padding(24.dp))
            } else {
                LiveCamera(
                    streamUrl = vm.hercules.streamUrl,
                    snapshotUrl = vm.hercules.snapshotUrl(raw = true),
                    stream = aiView,
                    token = conn.herculesToken,
                    modifier = Modifier.fillMaxSize().graphicsLayer {
                        scaleX = scale; scaleY = scale; translationX = offset.x; translationY = offset.y
                    },
                    onFrame = { lastJpeg = it },
                )
            }
            // What the AI thinks, over the picture.
            if (guard != null && guardLink == Link.ONLINE) {
                val (text, color) = guardHeadline(guard, guardLink)
                Pill(text, color, Modifier.align(Alignment.TopStart).padding(12.dp).background(Color.Black.copy(alpha = 0.55f), androidx.compose.foundation.shape.RoundedCornerShape(50)))
            }
            if (p.busy) {
                Text(
                    "${(p.progress * 100).roundToInt()}%  ${p.filename.substringAfterLast('/')}",
                    color = C.text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, maxLines = 1,
                    modifier = Modifier.align(Alignment.BottomStart).padding(12.dp)
                        .background(Color.Black.copy(alpha = 0.55f), androidx.compose.foundation.shape.RoundedCornerShape(8.dp))
                        .padding(horizontal = 10.dp, vertical = 6.dp),
                )
            }
        }
        Column(Modifier.background(C.bg).padding(16.dp)) {
            Choices(listOf(stringResource(R.string.view_ai), stringResource(R.string.view_raw)), if (aiView) 0 else 1, { aiView = it == 0 })
            Text(
                stringResource(if (aiView) R.string.view_ai_note else R.string.view_raw_note),
                color = C.text2, fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp, bottom = 12.dp),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                SecondaryButton(
                    stringResource(if (p.lightOn) R.string.light_off else R.string.light_on),
                    { vm.gcode(Gcode.light(if (p.lightOn) 0.0 else 1.0)) },
                    Modifier.weight(1f), icon = Icons.Default.Lightbulb,
                )
                SecondaryButton(
                    stringResource(R.string.save_photo),
                    { val j = lastJpeg; toast(if (j != null && savePhoto(ctx, j)) savedText else failText) },
                    Modifier.weight(1f), enabled = lastJpeg != null, icon = Icons.Default.PhotoCamera,
                )
            }
            if (scale > 1f) {
                SecondaryButton(stringResource(R.string.reset_zoom), { scale = 1f; offset = Offset.Zero }, Modifier.fillMaxWidth().padding(top = 10.dp), icon = Icons.Default.CenterFocusStrong)
            }
        }
    }
}

/** Saves a camera frame to Pictures/Hefest. */
private fun savePhoto(ctx: Context, jpeg: ByteArray): Boolean = try {
    val values = ContentValues().apply {
        put(MediaStore.Images.Media.DISPLAY_NAME, "hefest_${System.currentTimeMillis()}.jpg")
        put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Hefest")
    }
    val uri = ctx.contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
    uri != null && ctx.contentResolver.openOutputStream(uri)?.use { it.write(jpeg); true } == true
} catch (e: Exception) {
    false
}
