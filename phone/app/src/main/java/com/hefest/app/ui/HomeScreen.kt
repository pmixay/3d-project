package com.hefest.app.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AcUnit
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.Thermostat
import androidx.compose.material.icons.filled.Videocam
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.Connection
import com.hefest.app.data.Durations
import com.hefest.app.data.GuardLevel
import com.hefest.app.data.GuardState
import com.hefest.app.data.JobState
import com.hefest.app.data.KlippyState
import com.hefest.app.data.PrinterState
import kotlin.math.roundToInt

enum class Sheet { NOZZLE, BED, FAN, SPEED, LIGHT, MOTION }

enum class Screen { HOME, CAMERA, FILES, GUARD, SETTINGS }

@Composable
fun HomeScreen(
    conn: Connection,
    p: PrinterState,
    link: Link,
    guard: GuardState?,
    guardLink: Link,
    vm: HefestViewModel,
    open: (Screen) -> Unit,
    sheet: (Sheet) -> Unit,
) {
    var confirmStop by remember { mutableStateOf(false) }
    val online = link == Link.ONLINE
    val ready = online && p.klippy == KlippyState.READY

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(bottom = 24.dp),
    ) {
        // Header: name, state, settings.
        Row(Modifier.fillMaxWidth().padding(start = 20.dp, end = 8.dp, top = 12.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(conn.name, fontSize = 26.sp, fontWeight = FontWeight.Bold, color = C.text)
                Spacer(Modifier.height(6.dp))
                val (label, color) = stateLabel(p, link)
                Pill(label, color)
            }
            IconButton(onClick = { open(Screen.CAMERA) }) { Icon(Icons.Default.Videocam, stringResource(R.string.camera), tint = C.text) }
            IconButton(onClick = { open(Screen.SETTINGS) }) { Icon(Icons.Default.Settings, stringResource(R.string.settings), tint = C.text) }
        }

        // The printer, with nozzle and bed temperatures over it.
        Box(Modifier.fillMaxWidth().height(340.dp)) {
            Image(
                painterResource(R.drawable.render_printer), stringResource(R.string.app_name),
                modifier = Modifier.align(Alignment.Center).padding(vertical = 12.dp).fillMaxHeight(),
                contentScale = ContentScale.Fit,
            )
            TempChip(
                icon = Icons.Default.Thermostat, label = stringResource(R.string.nozzle_short),
                temp = p.nozzle.temp, target = p.nozzle.target, color = C.hot,
                modifier = Modifier.align(Alignment.TopStart).padding(start = 16.dp, top = 40.dp),
                onClick = { if (ready) sheet(Sheet.NOZZLE) },
            )
            TempChip(
                icon = Icons.Default.Thermostat, label = stringResource(R.string.bed_short),
                temp = p.bed.temp, target = p.bed.target, color = C.hot,
                modifier = Modifier.align(Alignment.BottomEnd).padding(end = 16.dp, bottom = 56.dp),
                onClick = { if (ready) sheet(Sheet.BED) },
            )
        }

        Column(Modifier.padding(horizontal = 16.dp)) {
            JobCard(p, link, conn, vm, open, onStop = { confirmStop = true })

            Spacer(Modifier.height(12.dp))
            CameraCard(vm, guard, guardLink, conn, onClick = { open(Screen.CAMERA) })

            Spacer(Modifier.height(12.dp))
            GuardCard(guard, guardLink, onClick = { open(Screen.GUARD) })

            SectionTitle(stringResource(R.string.controls))
            Controls(p, ready, vm, sheet)

            SectionTitle(stringResource(R.string.electronics))
            Electronics(p)
        }
    }

    if (confirmStop) {
        AlertDialog(
            onDismissRequest = { confirmStop = false },
            containerColor = C.cardHigh,
            title = { Text(stringResource(R.string.stop_title), color = C.text) },
            text = { Text(stringResource(R.string.stop_body), color = C.text) },
            confirmButton = {
                TextButton(onClick = { confirmStop = false; vm.cancel() }) {
                    Text(stringResource(R.string.stop_print), color = C.danger, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = { TextButton(onClick = { confirmStop = false }) { Text(stringResource(R.string.keep_printing), color = C.text) } },
        )
    }
}

@Composable
fun stateLabel(p: PrinterState, link: Link): Pair<String, Color> = when {
    link == Link.CONNECTING -> stringResource(R.string.state_connecting) to C.text2
    link == Link.OFFLINE -> stringResource(R.string.state_offline) to C.danger
    p.klippy == KlippyState.SHUTDOWN || p.klippy == KlippyState.ERROR -> stringResource(R.string.state_error) to C.danger
    p.klippy == KlippyState.STARTUP -> stringResource(R.string.state_starting) to C.warn
    p.klippy != KlippyState.READY -> stringResource(R.string.state_klipper_off) to C.danger
    p.job == JobState.PRINTING -> stringResource(R.string.state_printing) to C.accent
    p.job == JobState.PAUSED -> stringResource(R.string.state_paused) to C.warn
    else -> stringResource(R.string.state_online) to C.ok
}

@Composable
private fun TempChip(icon: ImageVector, label: String, temp: Double, target: Double, color: Color, modifier: Modifier, onClick: () -> Unit) {
    Row(
        modifier
            .clip(RoundedCornerShape(50))
            .background(C.cardHigh.copy(alpha = 0.92f))
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icon, null, tint = if (target > 0) color else C.text, modifier = Modifier.size(18.dp))
        Spacer(Modifier.width(6.dp))
        Column {
            Text(label, fontSize = 11.sp, color = C.text2)
            Row(verticalAlignment = Alignment.Bottom) {
                Text("${temp.roundToInt()}", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = C.text)
                Text(" / ${target.roundToInt()} °C", fontSize = 12.sp, color = C.text2, modifier = Modifier.padding(bottom = 2.dp))
            }
        }
    }
}

@Composable
private fun JobCard(p: PrinterState, link: Link, conn: Connection, vm: HefestViewModel, open: (Screen) -> Unit, onStop: () -> Unit) {
    Card {
        when {
            link == Link.OFFLINE -> {
                Text(stringResource(R.string.offline_title), style = androidx.compose.material3.MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(4.dp))
                Text(stringResource(R.string.offline_body, conn.host), color = C.text2, fontSize = 14.sp)
                Spacer(Modifier.height(12.dp))
                SecondaryButton(stringResource(R.string.check_address), { open(Screen.SETTINGS) }, Modifier.fillMaxWidth())
            }
            link == Link.CONNECTING -> {
                Text(stringResource(R.string.state_connecting), style = androidx.compose.material3.MaterialTheme.typography.titleMedium)
                Text(conn.host, color = C.text2, fontSize = 14.sp)
            }
            p.klippy != KlippyState.READY -> {
                Text(stringResource(R.string.klipper_not_ready), style = androidx.compose.material3.MaterialTheme.typography.titleMedium)
                if (p.message.isNotBlank()) {
                    Spacer(Modifier.height(4.dp))
                    Text(p.message.trim(), color = C.text, fontSize = 14.sp, maxLines = 6, overflow = TextOverflow.Ellipsis)
                }
                Spacer(Modifier.height(12.dp))
                PrimaryButton(stringResource(R.string.restart_firmware), { vm.firmwareRestart() }, Modifier.fillMaxWidth())
            }
            p.busy -> {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(p.filename.substringAfterLast('/'), style = androidx.compose.material3.MaterialTheme.typography.titleMedium, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        val layer = if (p.currentLayer != null && p.totalLayers != null && p.totalLayers > 0)
                            stringResource(R.string.layer_of, p.currentLayer, p.totalLayers) else null
                        Text(layer ?: stringResource(if (p.job == JobState.PAUSED) R.string.state_paused else R.string.state_printing), color = C.text2, fontSize = 14.sp)
                    }
                    Text("${(p.progress * 100).roundToInt()}%", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = C.text)
                }
                Spacer(Modifier.height(12.dp))
                Bar(p.progress.toFloat(), if (p.job == JobState.PAUSED) C.warn else C.accent)
                Spacer(Modifier.height(10.dp))
                Row {
                    LabeledValue(stringResource(R.string.elapsed), dur(p.printDuration), Modifier.weight(1f))
                    LabeledValue(stringResource(R.string.left), Durations.remaining(p.printDuration, p.progress)?.let { dur(it) } ?: stringResource(R.string.estimating), Modifier.weight(1f))
                    LabeledValue(stringResource(R.string.speed), "${(p.speedFactor * 100).roundToInt()}%", Modifier.weight(1f))
                }
                Spacer(Modifier.height(14.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    if (p.job == JobState.PAUSED) {
                        PrimaryButton(stringResource(R.string.resume), { vm.resume() }, Modifier.weight(1f), icon = Icons.Default.PlayArrow)
                    } else {
                        SecondaryButton(stringResource(R.string.pause), { vm.pause() }, Modifier.weight(1f), icon = Icons.Default.Pause)
                    }
                    SecondaryButton(stringResource(R.string.stop), onStop, Modifier.weight(1f), color = C.danger, icon = Icons.Default.Close)
                }
            }
            else -> {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(stringResource(R.string.ready_title), style = androidx.compose.material3.MaterialTheme.typography.titleMedium)
                        val last = p.filename.substringAfterLast('/')
                        val sub = when {
                            last.isEmpty() -> stringResource(R.string.ready_body)
                            p.job == JobState.COMPLETE -> stringResource(R.string.last_done, last)
                            p.job == JobState.CANCELLED -> stringResource(R.string.last_cancelled, last)
                            p.job == JobState.ERROR -> stringResource(R.string.last_failed, last)
                            else -> stringResource(R.string.ready_body)
                        }
                        Text(sub, color = C.text2, fontSize = 14.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    }
                }
                Spacer(Modifier.height(12.dp))
                PrimaryButton(stringResource(R.string.choose_file), { open(Screen.FILES) }, Modifier.fillMaxWidth(), icon = Icons.Default.Folder)
            }
        }
    }
}

@Composable
fun dur(s: Double) = Durations.format(s, stringResource(R.string.unit_h), stringResource(R.string.unit_min), stringResource(R.string.unit_s))

@Composable
private fun LabeledValue(label: String, value: String, modifier: Modifier = Modifier) {
    Column(modifier) {
        Text(label, color = C.text2, fontSize = 13.sp)
        Text(value, color = C.text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
    }
}

@Composable
private fun CameraCard(vm: HefestViewModel, guard: GuardState?, guardLink: Link, conn: Connection, onClick: () -> Unit) {
    Card(onClick = onClick, padding = 0) {
        Box(Modifier.fillMaxWidth().aspectRatio(16f / 9f)) {
            if (guardLink == Link.OFFLINE) {
                Column(Modifier.matchParentSize().background(Color.Black).padding(16.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(stringResource(R.string.cam_server_off), color = C.text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                    Text(stringResource(R.string.cam_server_off_body, conn.herculesPort), color = C.text2, fontSize = 13.sp, modifier = Modifier.padding(top = 4.dp))
                }
            } else {
                LiveCamera(
                    streamUrl = vm.hercules.base + "/stream.mjpg?w=640",
                    snapshotUrl = vm.hercules.snapshotUrl(false),
                    stream = true, token = conn.herculesToken,
                    modifier = Modifier.matchParentSize(), contentScale = ContentScale.Crop,
                )
            }
            Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                Pill(stringResource(R.string.live), C.text, Modifier.background(Color.Black.copy(alpha = 0.5f), RoundedCornerShape(50)))
                if (guard != null && guard.cameraFps > 0) {
                    Spacer(Modifier.width(6.dp))
                    Pill(stringResource(R.string.fps, "%.1f".format(guard.cameraFps)), C.text, Modifier.background(Color.Black.copy(alpha = 0.5f), RoundedCornerShape(50)))
                }
            }
        }
    }
}

@Composable
fun guardHeadline(g: GuardState?, link: Link): Pair<String, Color> = when {
    link == Link.OFFLINE || g == null -> stringResource(R.string.guard_unreachable) to C.text2
    !g.enabled -> stringResource(R.string.guard_off) to C.warn
    g.openIncident != null || g.level == GuardLevel.CRITICAL -> stringResource(R.string.guard_alert) to C.danger
    g.level == GuardLevel.WARNING -> stringResource(R.string.guard_suspicious) to C.warn
    !g.cameraOnline -> stringResource(R.string.guard_no_camera) to C.danger
    g.active -> stringResource(R.string.guard_watching) to C.ok
    else -> stringResource(R.string.guard_waiting) to C.accent
}

@Composable
private fun GuardCard(g: GuardState?, link: Link, onClick: () -> Unit) {
    Card(onClick = onClick) {
        CardTitle(stringResource(R.string.ai_guard), chevron = true)
        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            val (text, color) = guardHeadline(g, link)
            Icon(Icons.Default.Shield, null, tint = color, modifier = Modifier.size(26.dp))
            Spacer(Modifier.width(10.dp))
            Text(text, fontSize = 18.sp, fontWeight = FontWeight.Bold, color = C.text, modifier = Modifier.weight(1f))
        }
        if (g != null && link == Link.ONLINE && g.enabled && g.active) {
            Spacer(Modifier.height(12.dp))
            RiskBar(g)
        }
    }
}

/** The detector's score against its warning and alert thresholds. */
@Composable
fun RiskBar(g: GuardState) {
    val max = g.criticalAt * 1.3
    val color = when {
        g.score >= g.criticalAt -> C.danger
        g.score >= g.warnAt -> C.warn
        else -> C.ok
    }
    Bar((g.score / max).toFloat(), color)
    Spacer(Modifier.height(6.dp))
    Text(
        stringResource(R.string.risk_score, "%.2f".format(g.score), "%.2f".format(g.warnAt)),
        color = C.text2, fontSize = 13.sp,
    )
}

@Composable
private fun Controls(p: PrinterState, ready: Boolean, vm: HefestViewModel, sheet: (Sheet) -> Unit) {
    val gap = 12.dp
    // The nozzle card spans the bed and fan cards. Its height follows theirs, measured,
    // because intrinsic sizing takes the head render's full bitmap height.
    val density = androidx.compose.ui.platform.LocalDensity.current
    var rightHeight by remember { mutableStateOf(0.dp) }
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(gap)) {
        // Nozzle and extruder, with the Hefest head.
        Card(
            Modifier.weight(1f).then(if (rightHeight > 0.dp) Modifier.height(rightHeight) else Modifier),
            onClick = { if (ready) sheet(Sheet.NOZZLE) },
        ) {
            CardTitle(stringResource(R.string.nozzle_extruder), chevron = true)
            Row(Modifier.fillMaxWidth().padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Reading("${p.nozzle.temp.roundToInt()}", "°C")
                    Text("/ ${p.nozzle.target.roundToInt()} °C", color = C.text2, fontSize = 14.sp)
                }
                Image(painterResource(R.drawable.render_head), null, Modifier.height(112.dp), contentScale = ContentScale.Fit)
            }
        }
        Column(
            Modifier.weight(1f).onSizeChanged { rightHeight = with(density) { it.height.toDp() } },
            verticalArrangement = Arrangement.spacedBy(gap),
        ) {
            Card(Modifier.fillMaxWidth(), onClick = { if (ready) sheet(Sheet.BED) }) {
                CardTitle(stringResource(R.string.heatbed), chevron = true)
                Spacer(Modifier.height(6.dp))
                Reading("${p.bed.temp.roundToInt()}", "°C", "${p.bed.target.roundToInt()}", big = 24)
            }
            Card(Modifier.fillMaxWidth(), onClick = { if (ready) sheet(Sheet.FAN) }) {
                CardTitle(stringResource(R.string.part_fan), chevron = true)
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.AcUnit, null, tint = if (p.partFan > 0) C.accent else C.text, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                    Reading("${(p.partFan * 100).roundToInt()}", "%", big = 24)
                }
            }
        }
    }
    Spacer(Modifier.height(gap))
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(gap)) {
        Card(Modifier.weight(1f), onClick = { if (ready) sheet(Sheet.SPEED) }) {
            CardTitle(stringResource(R.string.speed), chevron = true)
            Spacer(Modifier.height(6.dp))
            Text(speedName(p.speedFactor), fontSize = 20.sp, fontWeight = FontWeight.Bold, color = C.text)
        }
        Card(Modifier.weight(1f), onClick = { if (ready) sheet(Sheet.LIGHT) }) {
            CardTitle(stringResource(R.string.light))
            Spacer(Modifier.height(2.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    if (p.lightOn) "${(p.light * 100).roundToInt()}%" else stringResource(R.string.off),
                    fontSize = 20.sp, fontWeight = FontWeight.Bold, color = C.text, modifier = Modifier.weight(1f),
                )
                Switch(
                    checked = p.lightOn, enabled = ready,
                    onCheckedChange = { vm.gcode(com.hefest.app.data.Gcode.light(if (it) 1.0 else 0.0)) },
                    colors = SwitchDefaults.colors(checkedTrackColor = C.accent, checkedThumbColor = C.onAccent, uncheckedTrackColor = C.cardHigh, uncheckedThumbColor = C.text, uncheckedBorderColor = C.stroke),
                )
            }
        }
    }
    Spacer(Modifier.height(gap))
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(gap)) {
        Card(Modifier.weight(1f), onClick = { if (ready) sheet(Sheet.MOTION) }) {
            CardTitle(stringResource(R.string.motion), chevron = true)
            Spacer(Modifier.height(6.dp))
            Text(
                if (p.homedAxes.isEmpty()) stringResource(R.string.not_homed) else p.homedAxes.uppercase(),
                fontSize = 20.sp, fontWeight = FontWeight.Bold, color = C.text,
            )
        }
        Card(Modifier.weight(1f)) {
            CardTitle(stringResource(R.string.filament))
            Spacer(Modifier.height(6.dp))
            val (t, c) = when {
                !p.filament.enabled && p.filament.detected == null -> stringResource(R.string.sensor_missing) to C.text
                !p.filament.enabled -> stringResource(R.string.sensor_off) to C.warn
                p.filament.detected == true -> stringResource(R.string.filament_loaded) to C.ok
                else -> stringResource(R.string.filament_empty) to C.danger
            }
            Text(t, fontSize = 20.sp, fontWeight = FontWeight.Bold, color = c)
        }
    }
}

@Composable
fun speedName(f: Double): String {
    val pct = (f * 100).roundToInt()
    val name = when (pct) {
        50 -> stringResource(R.string.speed_quiet)
        100 -> stringResource(R.string.speed_normal)
        125 -> stringResource(R.string.speed_fast)
        150 -> stringResource(R.string.speed_max)
        else -> null
    }
    return name ?: "$pct%"
}

@Composable
private fun Electronics(p: PrinterState) {
    Card {
        if (p.boards.isEmpty()) {
            Text(stringResource(R.string.no_board_temps), color = C.text2, fontSize = 14.sp)
        }
        p.boards.forEachIndexed { i, (key, t) ->
            if (i > 0) Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(boardName(key), color = C.text, fontSize = 15.sp, modifier = Modifier.weight(1f))
                Text("${t.roundToInt()} °C", color = if (t >= 70) C.warn else C.text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
            }
        }
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(stringResource(R.string.hotend_fan), color = C.text, fontSize = 15.sp, modifier = Modifier.weight(1f))
            Text("${(p.hotendFan * 100).roundToInt()}%", color = C.text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun boardName(key: String) = when (key) {
    "EBB42_toolhead" -> stringResource(R.string.board_toolhead)
    "EBB42_driver" -> stringResource(R.string.board_toolhead_driver)
    "SKR3EZ" -> stringResource(R.string.board_main)
    "BTT_Pi" -> stringResource(R.string.board_host)
    else -> key
}
