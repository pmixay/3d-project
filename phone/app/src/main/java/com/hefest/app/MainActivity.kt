package com.hefest.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Snackbar
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.toArgb
import com.hefest.app.ui.C
import com.hefest.app.ui.CameraScreen
import com.hefest.app.ui.FilesScreen
import com.hefest.app.ui.GuardScreen
import com.hefest.app.ui.HefestTheme
import com.hefest.app.ui.HefestViewModel
import com.hefest.app.ui.HomeScreen
import com.hefest.app.ui.Screen
import com.hefest.app.ui.SettingsScreen
import com.hefest.app.ui.Sheet
import com.hefest.app.ui.SheetContent
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private val vm: HefestViewModel by viewModels()

    @OptIn(ExperimentalMaterial3Api::class)
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(C.bg.toArgb()),
            navigationBarStyle = SystemBarStyle.dark(C.bg.toArgb()),
        )
        super.onCreate(savedInstanceState)
        setContent {
            HefestTheme {
                val conn by vm.conn.collectAsState()
                val printer by vm.printer.collectAsState()
                val link by vm.link.collectAsState()
                val guard by vm.guard.collectAsState()
                val guardLink by vm.guardLink.collectAsState()
                val incidents by vm.incidents.collectAsState()
                val files by vm.files.collectAsState()
                val meta by vm.meta.collectAsState()

                // A simple back stack. The first run starts on the connect page.
                val stack = remember { mutableStateListOf(if (conn.configured) Screen.HOME else Screen.SETTINGS) }
                val screen = stack.last()
                fun open(s: Screen) { if (stack.last() != s) stack.add(s) }
                fun back() { if (stack.size > 1) stack.removeAt(stack.lastIndex) }
                BackHandler(enabled = stack.size > 1) { back() }

                var sheet by remember { mutableStateOf<Sheet?>(null) }
                val snack = remember { SnackbarHostState() }
                val scope = rememberCoroutineScope()
                LaunchedEffect(Unit) { vm.messages.collect { snack.currentSnackbarData?.dismiss(); snack.showSnackbar(it) } }

                Box(Modifier.fillMaxSize().background(C.bg).statusBarsPadding().navigationBarsPadding()) {
                    when (screen) {
                        Screen.HOME -> HomeScreen(conn, printer, link, guard, guardLink, vm, ::open) { sheet = it }
                        Screen.CAMERA -> CameraScreen(conn, printer, guard, guardLink, vm, ::back) { t -> scope.launch { snack.showSnackbar(t) } }
                        Screen.FILES -> FilesScreen(printer, files, meta, vm, ::back)
                        Screen.GUARD -> GuardScreen(conn, guard, guardLink, incidents, vm, ::back)
                        Screen.SETTINGS -> SettingsScreen(conn, vm, !conn.configured, ::back) {
                            // After a successful save the connect page always lands on Home.
                            stack.clear(); stack.add(Screen.HOME)
                        }
                    }
                    SnackbarHost(snack, Modifier.align(Alignment.BottomCenter)) {
                        Snackbar(containerColor = C.cardHigh, contentColor = C.text) { Text(it.visuals.message) }
                    }
                }

                sheet?.let { s ->
                    ModalBottomSheet(
                        onDismissRequest = { sheet = null },
                        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
                        containerColor = C.card,
                        contentColor = C.text,
                    ) { SheetContent(s, printer, vm) }
                }
            }
        }
    }

    override fun onResume() { super.onResume(); vm.setVisible(true) }
    override fun onPause() { vm.setVisible(false); super.onPause() }
}
