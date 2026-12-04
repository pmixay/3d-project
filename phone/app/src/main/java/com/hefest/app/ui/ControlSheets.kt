package com.hefest.app.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowLeft
import androidx.compose.material.icons.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material.icons.filled.PowerSettingsNew
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.Gcode
import com.hefest.app.data.PrinterState
import kotlin.math.roundToInt

@Composable
fun SheetContent(sheet: Sheet, p: PrinterState, vm: HefestViewModel) {
    Column(
        Modifier
            .fillMaxWidth()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 20.dp)
            .padding(bottom = 24.dp)
            .navigationBarsPadding(),
    ) {
        when (sheet) {
            Sheet.NOZZLE -> NozzleSheet(p, vm)
            Sheet.BED -> BedSheet(p, vm)
            Sheet.FAN -> FanSheet(p, vm)
            Sheet.SPEED -> SpeedSheet(p, vm)
            Sheet.LIGHT -> LightSheet(p, vm)
            Sheet.MOTION -> MotionSheet(p, vm)
        }
    }
}

@Composable
private fun SheetTitle(text: String) {
    Text(text, fontSize = 20.sp, fontWeight = FontWeight.Bold, color = C.text, modifier = Modifier.padding(bottom = 16.dp))
}

/** A temperature field with presets and a Set button. */
@Composable
private fun TempSetter(current: Double, target: Double, max: Int, presets: List<Pair<String, Int>>, onSet: (Int) -> Unit) {
    var text by remember { mutableStateOf(if (target > 0) target.roundToInt().toString() else "") }
    val value = text.toIntOrNull()
    val valid = value != null && value in 0..max
    Row(verticalAlignment = Alignment.CenterVertically) {
        Reading("${current.roundToInt()}", "°C", "${target.roundToInt()}", big = 34)
    }
    Spacer(Modifier.height(14.dp))
    Row(verticalAlignment = Alignment.CenterVertically) {
        OutlinedTextField(
            value = text,
            onValueChange = { s -> text = s.filter { it.isDigit() }.take(3) },
            label = { Text(stringResource(R.string.target_temp)) },
            suffix = { Text("°C", color = C.text) },
            singleLine = true,
            isError = text.isNotEmpty() && !valid,
            supportingText = { Text(stringResource(R.string.max_temp, max), color = C.text2) },
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number, imeAction = ImeAction.Done),
            keyboardActions = KeyboardActions(onDone = { if (valid) onSet(value!!) }),
            colors = fieldColors(),
            modifier = Modifier.weight(1f),
        )
        Spacer(Modifier.width(10.dp))
        PrimaryButton(stringResource(R.string.set), { if (valid) onSet(value!!) }, enabled = valid, modifier = Modifier.padding(bottom = 22.dp))
    }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        presets.forEach { (label, t) ->
            Box(
                Modifier
                    .weight(1f)
                    .height(52.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(C.cardHigh)
                    .border(1.dp, C.stroke, RoundedCornerShape(12.dp))
                    .clickable { text = if (t == 0) "" else t.toString(); onSet(t) },
                contentAlignment = Alignment.Center,
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(label, color = C.text, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                    if (t > 0) Text("$t °C", color = C.text2, fontSize = 12.sp)
                }
            }
        }
    }
}

@Composable
fun fieldColors() = OutlinedTextFieldDefaults.colors(
    focusedBorderColor = C.accent, unfocusedBorderColor = C.stroke,
    focusedLabelColor = C.accent, unfocusedLabelColor = C.text2,
    focusedTextColor = C.text, unfocusedTextColor = C.text, cursorColor = C.accent,
)

@Composable
private fun NozzleSheet(p: PrinterState, vm: HefestViewModel) {
    SheetTitle(stringResource(R.string.nozzle_extruder))
    Row(verticalAlignment = Alignment.CenterVertically) {
        Image(painterResource(R.drawable.render_head), null, Modifier.height(150.dp), contentScale = ContentScale.Fit)
        Spacer(Modifier.width(16.dp))
        Column(Modifier.weight(1f)) {
            Text(stringResource(R.string.head_name), color = C.text, fontWeight = FontWeight.SemiBold, fontSize = 16.sp)
            Text(stringResource(R.string.head_desc), color = C.text2, fontSize = 13.sp)
        }
    }
    Spacer(Modifier.height(16.dp))
    TempSetter(
        p.nozzle.temp, p.nozzle.target, Gcode.NOZZLE_MAX,
        listOf(stringResource(R.string.off) to 0, "PLA" to 215, "PETG" to 240, "ABS" to 255),
    ) { vm.gcode(Gcode.nozzle(it)) }

    Spacer(Modifier.height(22.dp))
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(stringResource(R.string.extruder), color = C.text, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, modifier = Modifier.weight(1f))
        Text(stringResource(R.string.extrude_step, 10), color = C.text2, fontSize = 14.sp)
    }
    Spacer(Modifier.height(8.dp))
    val hot = p.nozzle.temp >= Gcode.MIN_EXTRUDE_TEMP
    if (!hot) {
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(bottom = 10.dp)) {
            Icon(Icons.Default.Warning, null, tint = C.warn, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
            Text(stringResource(R.string.heat_first, Gcode.MIN_EXTRUDE_TEMP), color = C.text, fontSize = 14.sp)
        }
    }
    val busy = p.busy
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        SecondaryButton(stringResource(R.string.retract), { vm.gcode(Gcode.extrude(-10)) }, Modifier.weight(1f), enabled = hot && !busy, icon = Icons.Default.KeyboardArrowUp)
        SecondaryButton(stringResource(R.string.extrude), { vm.gcode(Gcode.extrude(10)) }, Modifier.weight(1f), enabled = hot && !busy, icon = Icons.Default.KeyboardArrowDown)
    }
    if (busy) Text(stringResource(R.string.not_while_printing), color = C.text2, fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp))
}

@Composable
private fun BedSheet(p: PrinterState, vm: HefestViewModel) {
    SheetTitle(stringResource(R.string.heatbed))
    TempSetter(
        p.bed.temp, p.bed.target, Gcode.BED_MAX,
        listOf(stringResource(R.string.off) to 0, "PLA" to 60, "PETG" to 75, "ABS" to 95),
    ) { vm.gcode(Gcode.bed(it)) }
    Spacer(Modifier.height(16.dp))
    Text(stringResource(R.string.bed_note), color = C.text2, fontSize = 14.sp)
}

@Composable
private fun FanSheet(p: PrinterState, vm: HefestViewModel) {
    SheetTitle(stringResource(R.string.part_fan))
    var v by remember { mutableFloatStateOf((p.partFan * 100).toFloat()) }
    Reading("${v.roundToInt()}", "%", big = 34)
    Slider(
        value = v, onValueChange = { v = it }, valueRange = 0f..100f, steps = 9,
        onValueChangeFinished = { vm.gcode(Gcode.fan(v.roundToInt())) },
        colors = sliderColors(),
    )
    Spacer(Modifier.height(8.dp))
    Choices(listOf("0%", "50%", "100%"), when (v.roundToInt()) { 0 -> 0; 50 -> 1; 100 -> 2; else -> -1 }, { i ->
        v = listOf(0f, 50f, 100f)[i]; vm.gcode(Gcode.fan(v.roundToInt()))
    })
}

@Composable
fun sliderColors() = SliderDefaults.colors(thumbColor = C.accent, activeTrackColor = C.accent, inactiveTrackColor = C.cardHigh, activeTickColor = C.onAccent, inactiveTickColor = C.stroke)

@Composable
private fun SpeedSheet(p: PrinterState, vm: HefestViewModel) {
    SheetTitle(stringResource(R.string.speed))
    val levels = listOf(50, 100, 125, 150)
    val names = listOf(R.string.speed_quiet, R.string.speed_normal, R.string.speed_fast, R.string.speed_max)
    val current = (p.speedFactor * 100).roundToInt()
    levels.forEachIndexed { i, pct ->
        val on = pct == current
        Row(
            Modifier
                .fillMaxWidth()
                .padding(bottom = 10.dp)
                .clip(RoundedCornerShape(14.dp))
                .background(if (on) C.accent else C.cardHigh)
                .clickable { vm.gcode(Gcode.speed(pct)) }
                .padding(horizontal = 16.dp, vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(stringResource(names[i]), color = if (on) C.onAccent else C.text, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, modifier = Modifier.weight(1f))
            Text("$pct%", color = if (on) C.onAccent else C.text, fontSize = 16.sp)
        }
    }
    if (current !in levels) Text(stringResource(R.string.speed_custom, current), color = C.text2, fontSize = 14.sp)
}

@Composable
private fun LightSheet(p: PrinterState, vm: HefestViewModel) {
    SheetTitle(stringResource(R.string.light))
    var v by remember { mutableFloatStateOf((p.light * 100).toFloat()) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(if (v > 0) "${v.roundToInt()}%" else stringResource(R.string.off), fontSize = 30.sp, fontWeight = FontWeight.Bold, color = C.text, modifier = Modifier.weight(1f))
        Switch(
            checked = v > 0,
            onCheckedChange = { on -> v = if (on) 100f else 0f; vm.gcode(Gcode.light(v / 100.0)) },
            colors = SwitchDefaults.colors(checkedTrackColor = C.accent, checkedThumbColor = C.onAccent, uncheckedTrackColor = C.cardHigh, uncheckedThumbColor = C.text, uncheckedBorderColor = C.stroke),
        )
    }
    Spacer(Modifier.height(8.dp))
    Text(stringResource(R.string.brightness), color = C.text2, fontSize = 14.sp)
    Slider(
        value = v, onValueChange = { v = it }, valueRange = 0f..100f,
        onValueChangeFinished = { vm.gcode(Gcode.light(v / 100.0)) },
        colors = sliderColors(),
    )
    Text(stringResource(R.string.light_note), color = C.text2, fontSize = 13.sp)
}

@Composable
private fun MotionSheet(p: PrinterState, vm: HefestViewModel) {
    SheetTitle(stringResource(R.string.motion))
    var stepIdx by remember { mutableIntStateOf(1) }
    var confirmEstop by remember { mutableStateOf(false) }
    val steps = listOf(1.0, 10.0, 50.0)
    val step = steps[stepIdx]
    val blocked = p.busy

    if (blocked) {
        Text(stringResource(R.string.not_while_printing), color = C.warn, fontSize = 14.sp, modifier = Modifier.padding(bottom = 12.dp))
    } else if (p.homedAxes.length < 3) {
        Text(stringResource(R.string.home_first), color = C.text, fontSize = 14.sp, modifier = Modifier.padding(bottom = 12.dp))
    }

    Text(stringResource(R.string.position_is, "%.1f".format(p.position.getOrElse(0) { 0.0 }), "%.1f".format(p.position.getOrElse(1) { 0.0 }), "%.1f".format(p.position.getOrElse(2) { 0.0 })), color = C.text, fontSize = 15.sp)
    Spacer(Modifier.height(12.dp))
    Text(stringResource(R.string.step), color = C.text2, fontSize = 14.sp)
    Spacer(Modifier.height(6.dp))
    Choices(steps.map { "${it.roundToInt()} mm" }, stepIdx, { stepIdx = it })
    Spacer(Modifier.height(18.dp))

    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        // X/Y pad. Printer Y+ is away from the front, so "up" on the pad.
        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
            val xy = !blocked && p.homed('x') && p.homed('y')
            JogKey(Icons.Default.KeyboardArrowUp, "Y+", xy) { vm.gcode(Gcode.jog('Y', step)) }
            Row(verticalAlignment = Alignment.CenterVertically) {
                JogKey(Icons.Default.KeyboardArrowLeft, "X-", xy) { vm.gcode(Gcode.jog('X', -step)) }
                Box(Modifier.size(64.dp).padding(6.dp).clip(RoundedCornerShape(14.dp)).background(C.accentDeep).clickable(enabled = !blocked) { vm.gcode(Gcode.home("xy")) }, contentAlignment = Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icons.Default.Home, null, tint = C.text, modifier = Modifier.size(20.dp))
                        Text("XY", color = C.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    }
                }
                JogKey(Icons.Default.KeyboardArrowRight, "X+", xy) { vm.gcode(Gcode.jog('X', step)) }
            }
            JogKey(Icons.Default.KeyboardArrowDown, "Y-", xy) { vm.gcode(Gcode.jog('Y', -step)) }
        }
        // Z: the bed moves; Z+ lowers the bed away from the nozzle.
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            val z = !blocked && p.homed('z')
            JogKey(Icons.Default.KeyboardArrowUp, "Z+", z) { vm.gcode(Gcode.jog('Z', step.coerceAtMost(10.0))) }
            Box(Modifier.size(64.dp).padding(6.dp).clip(RoundedCornerShape(14.dp)).background(C.accentDeep).clickable(enabled = !blocked) { vm.gcode(Gcode.home("z")) }, contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Icon(Icons.Default.Home, null, tint = C.text, modifier = Modifier.size(20.dp))
                    Text("Z", color = C.text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                }
            }
            JogKey(Icons.Default.KeyboardArrowDown, "Z-", z) { vm.gcode(Gcode.jog('Z', -step.coerceAtMost(10.0))) }
        }
    }
    Spacer(Modifier.height(18.dp))
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        PrimaryButton(stringResource(R.string.home_all), { vm.gcode(Gcode.home()) }, Modifier.weight(1f), enabled = !blocked, icon = Icons.Default.Home)
        SecondaryButton(stringResource(R.string.motors_off), { vm.gcode(Gcode.MOTORS_OFF) }, Modifier.weight(1f), enabled = !blocked)
    }
    Spacer(Modifier.height(10.dp))
    SecondaryButton(stringResource(R.string.emergency_stop), { confirmEstop = true }, Modifier.fillMaxWidth(), color = C.danger, icon = Icons.Default.PowerSettingsNew)

    if (confirmEstop) {
        AlertDialog(
            onDismissRequest = { confirmEstop = false },
            containerColor = C.cardHigh,
            title = { Text(stringResource(R.string.estop_title), color = C.text) },
            text = { Text(stringResource(R.string.estop_body), color = C.text) },
            confirmButton = { TextButton(onClick = { confirmEstop = false; vm.emergencyStop() }) { Text(stringResource(R.string.emergency_stop), color = C.danger, fontWeight = FontWeight.Bold) } },
            dismissButton = { TextButton(onClick = { confirmEstop = false }) { Text(stringResource(R.string.cancel), color = C.text) } },
        )
    }
}

@Composable
private fun JogKey(icon: ImageVector, label: String, enabled: Boolean, onClick: () -> Unit) {
    Box(
        Modifier
            .size(64.dp)
            .padding(6.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(if (enabled) C.cardHigh else C.card)
            .border(1.dp, C.stroke, RoundedCornerShape(14.dp))
            .clickable(enabled = enabled, onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Icon(icon, null, tint = if (enabled) C.text else C.text2, modifier = Modifier.size(22.dp))
            Text(label, color = if (enabled) C.text else C.text2, fontSize = 11.sp, fontWeight = FontWeight.Bold)
        }
    }
}

