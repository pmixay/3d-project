package com.hefest.app.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.hefest.app.R
import com.hefest.app.data.FileMeta
import com.hefest.app.data.GcodeFile
import com.hefest.app.data.PrinterState
import java.text.DateFormat
import java.util.Date
import kotlin.math.roundToInt

@Composable
fun FilesScreen(p: PrinterState, files: List<GcodeFile>?, meta: Map<String, FileMeta>, vm: HefestViewModel, back: () -> Unit) {
    var chosen by remember { mutableStateOf<GcodeFile?>(null) }
    LaunchedEffect(Unit) { vm.loadFiles() }

    Column(Modifier.fillMaxSize()) {
        TopBar(stringResource(R.string.files), back) {
            IconButton(onClick = { vm.loadFiles() }) { Icon(Icons.Default.Refresh, stringResource(R.string.refresh), tint = C.text) }
        }
        when {
            files == null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = C.accent) }
            files.isEmpty() -> Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
                Text(stringResource(R.string.no_files), color = C.text, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)
                Text(stringResource(R.string.no_files_body), color = C.text2, fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
            }
            else -> LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(files, key = { it.path }) { f ->
                    LaunchedEffect(f.path) { vm.loadMeta(f.path) }
                    FileRow(f, meta[f.path], vm.thumbnailUrl(f.path)) { chosen = f }
                }
            }
        }
    }

    chosen?.let { f ->
        val m = meta[f.path]
        AlertDialog(
            onDismissRequest = { chosen = null },
            containerColor = C.cardHigh,
            title = { Text(f.path.substringAfterLast('/'), color = C.text, maxLines = 2, overflow = TextOverflow.Ellipsis) },
            text = {
                Column {
                    vm.thumbnailUrl(f.path)?.let {
                        RemoteImage(it, Modifier.fillMaxWidth().aspectRatio(1f).clip(RoundedCornerShape(12.dp)), ContentScale.Fit)
                        Spacer(Modifier.height(12.dp))
                    }
                    m?.estimatedTimeS?.let { Text(stringResource(R.string.est_time, dur(it)), color = C.text) }
                    m?.filamentMm?.let { Text(stringResource(R.string.filament_m, "%.1f".format(it / 1000)), color = C.text) }
                    if (p.busy) Text(stringResource(R.string.busy_cant_start), color = C.warn, modifier = Modifier.padding(top = 8.dp))
                    else Text(stringResource(R.string.start_note), color = C.text2, fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp))
                }
            },
            confirmButton = {
                TextButton(enabled = !p.busy, onClick = { vm.startPrint(f.path); chosen = null; back() }) {
                    Icon(Icons.Default.PlayArrow, null, tint = if (p.busy) C.text2 else C.accent)
                    Text(stringResource(R.string.print), color = if (p.busy) C.text2 else C.accent, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = { TextButton(onClick = { chosen = null }) { Text(stringResource(R.string.cancel), color = C.text) } },
        )
    }
}

@Composable
private fun FileRow(f: GcodeFile, m: FileMeta?, thumb: String?, onClick: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .clip(CardShape)
            .clickable(onClick = onClick)
            .padding(0.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Card(Modifier.fillMaxWidth(), onClick = onClick, padding = 12) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                RemoteImage(thumb, Modifier.size(64.dp).clip(RoundedCornerShape(10.dp)), ContentScale.Fit)
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text(f.path.substringAfterLast('/'), color = C.text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    val parts = buildList {
                        m?.estimatedTimeS?.let { add(dur(it)) }
                        m?.filamentMm?.let { add("${(it / 1000).roundToInt()} m") }
                        add(DateFormat.getDateInstance(DateFormat.SHORT).format(Date((f.modified * 1000).toLong())))
                    }
                    Text(parts.joinToString(",  "), color = C.text2, fontSize = 13.sp, maxLines = 1)
                }
            }
        }
    }
}
