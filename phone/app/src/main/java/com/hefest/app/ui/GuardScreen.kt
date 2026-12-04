package com.hefest.app.ui

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.Connection
import com.hefest.app.data.GuardState
import com.hefest.app.data.Incident
import java.text.DateFormat
import java.util.Date
import kotlin.math.roundToInt

@Composable
fun GuardScreen(conn: Connection, g: GuardState?, link: Link, incidents: List<Incident>, vm: HefestViewModel, back: () -> Unit) {
    LaunchedEffect(Unit) { vm.refreshIncidents() }
    val tokenHeader = if (conn.herculesToken.isBlank()) emptyMap() else mapOf("X-Hercules-Token" to conn.herculesToken)

    Column(Modifier.fillMaxSize()) {
        TopBar(stringResource(R.string.ai_guard), back) {
            IconButton(onClick = { vm.refreshIncidents() }) { Icon(Icons.Default.Refresh, stringResource(R.string.refresh), tint = C.text) }
        }
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 24.dp)) {
            if (link == Link.OFFLINE || g == null) {
                Card {
                    Text(stringResource(R.string.guard_unreachable), style = androidx.compose.material3.MaterialTheme.typography.titleMedium)
                    Text(stringResource(R.string.cam_server_off_body, conn.herculesPort), color = C.text2, fontSize = 14.sp, modifier = Modifier.padding(top = 4.dp))
                }
                return@Column
            }

            Card {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    val (text, color) = guardHeadline(g, link)
                    Column(Modifier.weight(1f)) {
                        Text(text, fontSize = 20.sp, fontWeight = FontWeight.Bold, color = color)
                        Text(stringResource(R.string.guard_intro), color = C.text2, fontSize = 14.sp, modifier = Modifier.padding(top = 4.dp))
                    }
                    Switch(
                        checked = g.enabled, onCheckedChange = { vm.setMonitoring(it) },
                        colors = SwitchDefaults.colors(checkedTrackColor = C.accent, checkedThumbColor = C.onAccent, uncheckedTrackColor = C.cardHigh, uncheckedThumbColor = C.text, uncheckedBorderColor = C.stroke),
                    )
                }
                if (g.enabled && g.active) {
                    Spacer(Modifier.height(14.dp))
                    RiskBar(g)
                }
                Spacer(Modifier.height(14.dp))
                Fact(stringResource(R.string.camera), if (g.cameraOnline) stringResource(R.string.cam_ok, "%.1f".format(g.cameraFps)) else (g.cameraError.ifBlank { g.cameraState }), if (g.cameraOnline) C.text else C.danger)
                Fact(stringResource(R.string.when_it_acts), policyText(g.pausePolicy), C.text)
                g.growth?.let {
                    Fact(stringResource(R.string.print_growth), "${(it * 100).roundToInt()}%", if (g.stalled) C.danger else C.text)
                }
                if (g.warmup) Fact(stringResource(R.string.state), stringResource(R.string.warming_up), C.text)
            }

            SectionTitle(stringResource(R.string.start_check))
            Card {
                Text(stringResource(R.string.start_check_intro), color = C.text, fontSize = 14.sp)
                Spacer(Modifier.height(12.dp))
                val st = g.startCheckStatus
                if (st != null) {
                    val (label, color) = when (st) {
                        "pass" -> stringResource(R.string.check_pass) to C.ok
                        "warn" -> stringResource(R.string.check_warn) to C.warn
                        "fail" -> stringResource(R.string.check_fail) to C.danger
                        else -> st to C.text
                    }
                    Pill(label, color)
                    g.startCheckReasons.forEach { Text(it, color = C.text, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp)) }
                    Spacer(Modifier.height(10.dp))
                    RemoteImage(vm.hercules.lastCheckUrl + "?t=" + st.hashCode(), Modifier.fillMaxWidth().aspectRatio(16f / 9f).clip(RoundedCornerShape(12.dp)), headers = tokenHeader)
                    Spacer(Modifier.height(12.dp))
                }
                Text(stringResource(R.string.references_n, g.references), color = C.text2, fontSize = 13.sp)
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    PrimaryButton(stringResource(R.string.check_now), { vm.runStartCheck() }, Modifier.weight(1f))
                    SecondaryButton(stringResource(R.string.bed_is_clear), { vm.saveReference() }, Modifier.weight(1f))
                }
                Text(stringResource(R.string.bed_is_clear_note), color = C.text2, fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp))
            }

            SectionTitle(stringResource(R.string.incidents))
            if (incidents.isEmpty()) {
                Card { Text(stringResource(R.string.no_incidents), color = C.text, fontSize = 15.sp) }
            }
            incidents.forEach { inc ->
                IncidentCard(inc, vm, tokenHeader)
                Spacer(Modifier.height(10.dp))
            }
        }
    }
}

@Composable
private fun Fact(label: String, value: String, color: Color) {
    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
        Text(label, color = C.text2, fontSize = 14.sp, modifier = Modifier.weight(1f))
        Text(value, color = color, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun policyText(p: String) = when (p) {
    "auto" -> stringResource(R.string.policy_auto)
    "confirm" -> stringResource(R.string.policy_confirm)
    "notify" -> stringResource(R.string.policy_notify)
    else -> p
}

@Composable
private fun categoryText(c: String) = when (c) {
    "failure" -> stringResource(R.string.cat_failure)
    "camera_offline" -> stringResource(R.string.cat_camera_offline)
    "camera_frozen" -> stringResource(R.string.cat_camera_frozen)
    "camera_obstructed" -> stringResource(R.string.cat_camera_obstructed)
    "bad_lighting" -> stringResource(R.string.cat_bad_lighting)
    "start_check" -> stringResource(R.string.cat_start_check)
    "no_extrusion" -> stringResource(R.string.cat_no_extrusion)
    else -> c
}

@Composable
private fun IncidentCard(inc: Incident, vm: HefestViewModel, headers: Map<String, String>) {
    val open = inc.status == "open"
    Card {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(categoryText(inc.category), color = C.text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
                Text(
                    DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date((inc.startedAt * 1000).toLong())),
                    color = C.text2, fontSize = 13.sp,
                )
            }
            val (label, color) = when {
                open && inc.severity == "critical" -> stringResource(R.string.inc_critical) to C.danger
                open -> stringResource(R.string.inc_open) to C.warn
                inc.status == "dismissed" -> stringResource(R.string.inc_dismissed) to C.text2
                else -> stringResource(R.string.inc_closed) to C.text
            }
            Pill(label, color)
        }
        if (inc.action == "paused") Text(stringResource(R.string.inc_paused), color = C.text, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
        if (inc.action == "awaiting_confirmation" && open) Text(stringResource(R.string.inc_waiting), color = C.warn, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
        if (inc.evidence.isNotEmpty()) {
            Spacer(Modifier.height(10.dp))
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                inc.evidence.take(6).forEach { name ->
                    RemoteImage(vm.hercules.evidenceUrl(inc.id, name), Modifier.width(200.dp).aspectRatio(16f / 9f).clip(RoundedCornerShape(10.dp)), headers = headers)
                }
            }
        }
        if (open) {
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                if (inc.action != "paused" && inc.category != "start_check") {
                    PrimaryButton(stringResource(R.string.pause_print), { vm.pauseForIncident(inc.id) }, Modifier.weight(1f), color = C.danger, icon = Icons.Default.Pause)
                }
                SecondaryButton(stringResource(R.string.false_alarm), { vm.dismissIncident(inc.id) }, Modifier.weight(1f))
            }
        }
    }
}
