package com.hefest.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Wifi
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.Connection
import com.hefest.app.data.KlippyState
import kotlinx.coroutines.launch

@Composable
fun SettingsScreen(conn: Connection, vm: HefestViewModel, firstRun: Boolean, back: () -> Unit, done: () -> Unit) {
    var name by remember { mutableStateOf(conn.name) }
    var host by remember { mutableStateOf(conn.host) }
    var mPort by remember { mutableStateOf(conn.moonrakerPort.toString()) }
    var hPort by remember { mutableStateOf(conn.herculesPort.toString()) }
    var token by remember { mutableStateOf(conn.herculesToken) }
    var result by remember { mutableStateOf<Pair<String, Color>?>(null) }
    var scanning by remember { mutableStateOf(false) }
    var progress by remember { mutableIntStateOf(0) }
    var found by remember { mutableStateOf<List<String>?>(null) }
    val scope = rememberCoroutineScope()

    val okText = stringResource(R.string.test_ok)
    val klipperOffText = stringResource(R.string.test_klipper_off)
    val failText = stringResource(R.string.test_fail)

    fun current() = Connection(
        host = host.trim(),
        moonrakerPort = mPort.toIntOrNull() ?: 7125,
        herculesPort = hPort.toIntOrNull() ?: 8090,
        herculesToken = token.trim(),
        apiKey = conn.apiKey,
        name = name.trim().ifBlank { "Hefest" },
    )

    Column(Modifier.fillMaxSize().imePadding()) {
        // The first run has nowhere to go back to.
        TopBar(stringResource(if (firstRun) R.string.connect_title else R.string.settings), if (firstRun) null else back)
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 24.dp)) {
            if (firstRun) {
                Text(stringResource(R.string.connect_intro), color = C.text, fontSize = 15.sp, modifier = Modifier.padding(bottom = 14.dp))
            }
            Card {
                CardTitle(stringResource(R.string.printer_on_network))
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(host, { host = it.trim() }, label = { Text(stringResource(R.string.address)) }, placeholder = { Text("192.168.1.50", color = C.text2) }, singleLine = true, colors = fieldColors(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(10.dp))
                SecondaryButton(
                    if (scanning) stringResource(R.string.scanning, progress) else stringResource(R.string.find_on_wifi),
                    {
                        scanning = true; found = null; progress = 0
                        scope.launch {
                            found = vm.scan { progress = it }
                            scanning = false
                        }
                    },
                    Modifier.fillMaxWidth(), enabled = !scanning, icon = Icons.Default.Wifi,
                )
                found?.let { list ->
                    Spacer(Modifier.height(10.dp))
                    if (list.isEmpty()) Text(stringResource(R.string.scan_none), color = C.text, fontSize = 14.sp)
                    list.forEach { ip ->
                        Row(
                            Modifier.fillMaxWidth().padding(top = 6.dp).clip(RoundedCornerShape(12.dp))
                                .background(if (ip == host) C.accent else C.cardHigh)
                                .clickable { host = ip; result = null }
                                .padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text(ip, color = if (ip == host) C.onAccent else C.text, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                            Text(stringResource(R.string.klipper_found), color = if (ip == host) C.onAccent else C.text, fontSize = 13.sp)
                        }
                    }
                }
            }

            Spacer(Modifier.height(12.dp))
            Card {
                CardTitle(stringResource(R.string.details))
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(name, { name = it }, label = { Text(stringResource(R.string.printer_name)) }, singleLine = true, colors = fieldColors(), modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedTextField(mPort, { mPort = it.filter(Char::isDigit).take(5) }, label = { Text(stringResource(R.string.port_klipper)) }, singleLine = true, colors = fieldColors(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                    OutlinedTextField(hPort, { hPort = it.filter(Char::isDigit).take(5) }, label = { Text(stringResource(R.string.port_camera)) }, singleLine = true, colors = fieldColors(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                }
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(token, { token = it }, label = { Text(stringResource(R.string.camera_token)) }, supportingText = { Text(stringResource(R.string.camera_token_note), color = C.text2) }, singleLine = true, colors = fieldColors(), modifier = Modifier.fillMaxWidth())
            }

            Spacer(Modifier.height(16.dp))
            result?.let { (t, c) -> Text(t, color = c, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(bottom = 10.dp)) }
            PrimaryButton(
                stringResource(R.string.save_connect),
                {
                    val c = current()
                    scope.launch {
                        val state = vm.probe(c)
                        result = when (state) {
                            null -> failText to C.danger
                            KlippyState.READY -> okText to C.ok
                            else -> klipperOffText to C.warn
                        }
                        if (state != null) {
                            vm.saveConnection(c)
                            done()
                        }
                    }
                },
                Modifier.fillMaxWidth(), enabled = host.isNotBlank(),
            )
            if (!firstRun) {
                Spacer(Modifier.height(8.dp))
                Text(stringResource(R.string.save_note), color = C.text2, fontSize = 13.sp)
            }

            SectionTitle(stringResource(R.string.about))
            Card {
                Text(stringResource(R.string.about_body), color = C.text, fontSize = 14.sp)
            }
        }
    }
}
