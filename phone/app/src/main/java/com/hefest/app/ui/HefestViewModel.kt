package com.hefest.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.hefest.app.R
import com.hefest.app.data.Connection
import com.hefest.app.data.Discovery
import com.hefest.app.data.FileMeta
import com.hefest.app.data.GcodeFile
import com.hefest.app.data.GuardState
import com.hefest.app.data.Hercules
import com.hefest.app.data.Incident
import com.hefest.app.data.KlippyState
import com.hefest.app.data.Moonraker
import com.hefest.app.data.PrinterState
import com.hefest.app.data.Prefs
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Whether the app can reach a server right now. */
enum class Link { CONNECTING, ONLINE, OFFLINE }

class HefestViewModel(app: Application) : AndroidViewModel(app) {

    private val _conn = MutableStateFlow(Prefs.load(app))
    val conn: StateFlow<Connection> = _conn

    private val _printer = MutableStateFlow(PrinterState())
    val printer: StateFlow<PrinterState> = _printer
    private val _link = MutableStateFlow(Link.CONNECTING)
    val link: StateFlow<Link> = _link

    private val _guard = MutableStateFlow<GuardState?>(null)
    val guard: StateFlow<GuardState?> = _guard
    private val _guardLink = MutableStateFlow(Link.CONNECTING)
    val guardLink: StateFlow<Link> = _guardLink
    private val _incidents = MutableStateFlow<List<Incident>>(emptyList())
    val incidents: StateFlow<List<Incident>> = _incidents

    private val _files = MutableStateFlow<List<GcodeFile>?>(null)
    val files: StateFlow<List<GcodeFile>?> = _files
    private val _meta = MutableStateFlow<Map<String, FileMeta>>(emptyMap())
    val meta: StateFlow<Map<String, FileMeta>> = _meta

    /** One-line messages for a snackbar (errors from the printer, confirmations). */
    private val _messages = MutableSharedFlow<String>(extraBufferCapacity = 8)
    val messages: SharedFlow<String> = _messages

    /** True while a command is running, so buttons can show it. */
    private val _working = MutableStateFlow(false)
    val working: StateFlow<Boolean> = _working

    private var moon = Moonraker(_conn.value.moonrakerBase, _conn.value.apiKey)
    var hercules = Hercules(_conn.value.herculesBase, _conn.value.herculesToken)
        private set

    private var pollJob: Job? = null
    private var guardJob: Job? = null

    /** Polls while the app is on screen; stops when it leaves (no background traffic). */
    fun setVisible(visible: Boolean) {
        pollJob?.cancel(); guardJob?.cancel()
        if (!visible || !_conn.value.configured) return
        pollJob = viewModelScope.launch(Dispatchers.IO) {
            while (isActive) {
                refreshPrinter()
                delay(if (_link.value == Link.ONLINE) 1500 else 4000)
            }
        }
        guardJob = viewModelScope.launch(Dispatchers.IO) {
            var n = 0
            while (isActive) {
                refreshGuard(withIncidents = n % 5 == 0)
                n++
                delay(if (_guardLink.value == Link.ONLINE) 3000 else 8000)
            }
        }
    }

    private fun refreshPrinter() {
        try {
            _printer.value = moon.query()
            _link.value = Link.ONLINE
        } catch (e: Exception) {
            // Klipper down but Moonraker up: show Klipper's own message.
            try {
                val (state, msg) = moon.serverInfo()
                _printer.value = PrinterState(klippy = state, message = msg)
                _link.value = Link.ONLINE
            } catch (e2: Exception) {
                _link.value = Link.OFFLINE
            }
        }
    }

    private fun refreshGuard(withIncidents: Boolean) {
        try {
            _guard.value = hercules.status()
            _guardLink.value = Link.ONLINE
            if (withIncidents) _incidents.value = hercules.incidents()
        } catch (e: Exception) {
            _guardLink.value = Link.OFFLINE
        }
    }

    fun refreshIncidents() = io { _incidents.value = hercules.incidents() }

    private fun say(text: String) { _messages.tryEmit(text) }
    private fun str(id: Int, vararg args: Any) = getApplication<Application>().getString(id, *args)

    /** Runs [block] off the main thread, reports a failure, then refreshes. */
    private fun io(done: Int? = null, block: () -> Unit) {
        viewModelScope.launch {
            _working.value = true
            val err = withContext(Dispatchers.IO) { runCatching(block).exceptionOrNull() }
            _working.value = false
            if (err != null) say(err.message ?: str(R.string.err_generic)) else if (done != null) say(str(done))
            withContext(Dispatchers.IO) { refreshPrinter() }
        }
    }

    fun gcode(script: String, done: Int? = null) = io(done) { moon.gcode(script) }
    fun pause() = io(R.string.msg_paused) { moon.pause() }
    fun resume() = io(R.string.msg_resumed) { moon.resume() }
    fun cancel() = io(R.string.msg_cancelled) { moon.cancel() }
    fun emergencyStop() = io(R.string.msg_estop) { moon.emergencyStop() }
    fun firmwareRestart() = io(R.string.msg_restarting) { moon.firmwareRestart() }
    fun startPrint(path: String) = io(R.string.msg_started) { moon.start(path) }

    fun loadFiles() = viewModelScope.launch(Dispatchers.IO) {
        try {
            _files.value = moon.files()
        } catch (e: Exception) {
            _files.value = emptyList()
            say(e.message ?: str(R.string.err_generic))
        }
    }

    fun loadMeta(path: String) {
        if (_meta.value.containsKey(path)) return
        viewModelScope.launch(Dispatchers.IO) {
            val m = runCatching { moon.metadata(path) }.getOrDefault(FileMeta())
            _meta.value = _meta.value + (path to m)
        }
    }

    fun thumbnailUrl(path: String): String? =
        _meta.value[path]?.thumbnail?.let { moon.thumbnailUrl(path, it) }

    fun setMonitoring(on: Boolean) = io { hercules.setMonitoring(on); refreshGuard(false) }
    fun dismissIncident(id: Int) = io(R.string.msg_dismissed) { hercules.dismiss(id); _incidents.value = hercules.incidents() }
    fun pauseForIncident(id: Int) = io(R.string.msg_paused) { hercules.pauseFor(id); _incidents.value = hercules.incidents() }
    fun runStartCheck() = io(R.string.msg_check_done) { hercules.runStartCheck(); refreshGuard(false) }
    fun saveReference() = io(R.string.msg_reference_saved) { hercules.saveReference(); refreshGuard(false) }

    fun saveConnection(c: Connection) {
        Prefs.save(getApplication(), c)
        _conn.value = c
        moon = Moonraker(c.moonrakerBase, c.apiKey)
        hercules = Hercules(c.herculesBase, c.herculesToken)
        _link.value = Link.CONNECTING
        _guardLink.value = Link.CONNECTING
        _guard.value = null
        _files.value = null
        _meta.value = emptyMap()
        setVisible(true)
    }

    /** Tests an address before saving it: the Klipper state on success, null if nothing answers. */
    suspend fun probe(c: Connection): KlippyState? = withContext(Dispatchers.IO) {
        runCatching { Moonraker(c.moonrakerBase, c.apiKey).serverInfo().first }.getOrNull()
    }

    suspend fun scan(onProgress: (Int) -> Unit): List<String> =
        Discovery.scan(getApplication(), _conn.value.moonrakerPort, onProgress)
}
