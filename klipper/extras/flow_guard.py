# Flow guard: watches the filament with an encoder wheel and tells the faults apart
#
# Part of the Hefest printer project (filament sensor v2).  The encoder gives one
# signal change per "mm_per_edge" of filament.  While a print job runs, the module
# compares the filament that really passed the sensor with what the extruder was
# told to feed:
#   JAM       the extruder keeps feeding but the filament has stopped;
#   LOW FLOW  the filament moves, but clearly less than commanded.
# On a fault it pauses the print and then runs a short self-test (pull the filament
# back, push it forward) to name the most likely cause: the extruder does not grip,
# or the path ahead is blocked (nozzle clog / tangled spool).  Running out of
# filament is left to the stock [filament_switch_sensor] on the microswitch.
#
# Install: copy this file to ~/klipper/klippy/extras/ and restart Klipper.
#
# Derived from Klipper's filament_motion_sensor.py,
# Copyright (C) 2021 Joshua Wherrett <thejoshw.code@gmail.com>
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import logging

CHECK_INTERVAL = .250
STARTUP_QUIET_TIME = 2.
SPEED_WINDOW = 2.

FAULT_TEXT = {
    'jam': "JAM: the extruder is feeding but the filament does not move",
    'low_flow': "LOW FLOW: less filament passes the sensor than the extruder feeds",
}
DIAGNOSIS_TEXT = {
    'runout': "RUNOUT: the runout switch shows no filament",
    'extruder': ("EXTRUDER: the extruder cannot move the filament in either"
                 " direction. Check the lever and its tension, clean the gears"
                 " (ground filament), check the motor and its cable. A clogged"
                 " nozzle can grind the filament this way: check it too"),
    'blocked': ("BLOCKED: the filament moves back but cannot be pushed forward."
                " Look at the spool: if the filament is tangled or stuck,"
                " free it. If the spool is free, the nozzle is clogged"),
    'partial': ("PARTIAL CLOG: at slow feed only part of the filament passes."
                " Nozzle partly clogged, nozzle too cold, or the gears slip"),
    'clear': ("CLEAR NOW: at slow feed the filament moves freely. The spool"
              " was snagged for a moment, or the print asks for more flow than"
              " the hotend can melt (lower the speed or raise the temperature)"),
    'not_tested': "not tested",
}


class FlowGuard:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.reactor = self.printer.get_reactor()
        self.gcode = self.printer.lookup_object('gcode')
        # Read config
        self.extruder_name = config.get('extruder', 'extruder')
        self.mm_per_edge = config.getfloat('mm_per_edge', 2.089, above=0.)
        self.stall_length = config.getfloat(
            'stall_length', 10., above=2. * self.mm_per_edge)
        self.start_grace = config.getfloat('start_grace', 5., minval=0.)
        self.window_length = config.getfloat(
            'window_length', 30., above=5. * self.mm_per_edge)
        self.min_flow = config.getfloat('min_flow', .6, minval=0., maxval=.95)
        self.low_windows = config.getint('low_windows', 2, minval=1)
        self.print_jobs_only = config.getboolean('print_jobs_only', True)
        self.pause_on_fault = config.getboolean('pause_on_fault', True)
        self.pause_delay = config.getfloat('pause_delay', .5, above=0.)
        self.test_after_pause = config.getboolean('test_after_pause', True)
        self.test_length = config.getfloat(
            'test_length', 12., above=3. * self.mm_per_edge)
        self.test_speed = config.getfloat('test_speed', 3., above=0.)
        self.runout_sensor_name = config.get('runout_sensor', None)
        if self.pause_on_fault:
            self.printer.load_object(config, 'pause_resume')
        gcode_macro = self.printer.load_object(config, 'gcode_macro')
        self.fault_gcode = gcode_macro.load_template(config, 'fault_gcode', '')
        # Encoder input (config option "debounce_delay" applies to it)
        buttons = self.printer.load_object(config, 'buttons')
        buttons.register_debounce_button(
            config.get('encoder_pin'), self._encoder_event, config)
        # Printer objects (looked up when ready)
        self.extruder = self.estimated_print_time = None
        self.print_stats = self.pause_resume = self.idle_timeout = None
        self.runout_sensor = None
        self.check_timer = None
        # State
        self.enabled = config.getboolean('enabled', True)
        self.min_event_systime = self.reactor.NEVER
        self.active = False       # a print job is being watched right now
        self.busy = False         # a self-test or a fault handler is running
        self.edges = 0            # all signal changes since start
        self.high_pos = 0.        # furthest extruder position seen
        self.stall_pos = 0.       # a jam is declared when high_pos passes this
        self.win_start = 0.
        self.win_edges = 0
        self.low_count = 0
        self.last_flow = None     # passed / commanded, last full window
        self.worst_flow = None
        self.speed_log = []       # (time, edges) for the speed readout
        self.state = 'idle'       # idle, watching, fault, testing
        self.fault = ''
        self.diagnosis = ''
        self.message = ''
        self.fault_count = 0
        # Register commands and event handlers
        self.printer.register_event_handler('klippy:ready', self._handle_ready)
        self.gcode.register_command(
            'FLOW_GUARD_STATUS', self.cmd_FLOW_GUARD_STATUS,
            desc=self.cmd_FLOW_GUARD_STATUS_help)
        self.gcode.register_command(
            'FLOW_GUARD_TEST', self.cmd_FLOW_GUARD_TEST,
            desc=self.cmd_FLOW_GUARD_TEST_help)
        self.gcode.register_command(
            'FLOW_GUARD_CALIBRATE', self.cmd_FLOW_GUARD_CALIBRATE,
            desc=self.cmd_FLOW_GUARD_CALIBRATE_help)
        self.gcode.register_command(
            'SET_FLOW_GUARD', self.cmd_SET_FLOW_GUARD,
            desc=self.cmd_SET_FLOW_GUARD_help)

    # ----- setup -----
    def _handle_ready(self):
        self.extruder = self.printer.lookup_object(self.extruder_name)
        self.estimated_print_time = (
            self.printer.lookup_object('mcu').estimated_print_time)
        self.print_stats = self.printer.lookup_object('print_stats', None)
        self.pause_resume = self.printer.lookup_object('pause_resume', None)
        self.idle_timeout = self.printer.lookup_object('idle_timeout')
        if self.runout_sensor_name is not None:
            self.runout_sensor = self.printer.lookup_object(
                self.runout_sensor_name, None)
            if self.runout_sensor is None:
                logging.info("flow_guard: runout sensor '%s' not found"
                             % (self.runout_sensor_name,))
        now = self.reactor.monotonic()
        self.min_event_systime = now + STARTUP_QUIET_TIME
        self.check_timer = self.reactor.register_timer(
            self._check_event, now + STARTUP_QUIET_TIME)

    # ----- helpers -----
    def _extruder_pos(self, eventtime):
        print_time = self.estimated_print_time(eventtime)
        return self.extruder.find_past_position(print_time)

    def _job_running(self, eventtime):
        if self.pause_resume is not None and self.pause_resume.is_paused:
            return False
        if self.print_jobs_only and self.print_stats is not None:
            state = self.print_stats.get_status(eventtime)['state']
            return state == 'printing'
        return self.idle_timeout.get_status(eventtime)['state'] == 'Printing'

    def _filament_present(self, eventtime):
        if self.runout_sensor is None:
            return True
        return bool(self.runout_sensor.get_status(eventtime).get(
            'filament_detected', True))

    def _rebase(self, pos, grace=0.):
        # Start measuring from the current extruder position
        self.high_pos = pos
        self.stall_pos = pos + self.stall_length + grace
        self.win_start = pos
        self.win_edges = 0
        self.low_count = 0

    def _filament_speed(self, eventtime):
        log = self.speed_log
        if len(log) < 2 or eventtime - log[-1][0] > 2. * CHECK_INTERVAL:
            return 0.
        dt = log[-1][0] - log[0][0]
        if dt <= 0.:
            return 0.
        return (log[-1][1] - log[0][1]) * self.mm_per_edge / dt

    # ----- encoder -----
    def _encoder_event(self, eventtime, state):
        if eventtime < self.min_event_systime:
            return
        self.edges += 1
        if not self.active:
            return
        self.win_edges += 1
        # The filament moved: a jam is now at least stall_length away
        try:
            pos = max(self.high_pos, self._extruder_pos(eventtime))
        except Exception:
            pos = self.high_pos
        self.stall_pos = max(self.stall_pos, pos + self.stall_length)

    # ----- periodic check -----
    def _check_event(self, eventtime):
        try:
            self._check(eventtime)
        except Exception:
            # Never take the printer down because of the sensor
            logging.exception("flow_guard: check failed, sensor switched off")
            self.enabled = self.active = False
            self.state = 'idle'
            self.message = "internal error, sensor switched off (see klippy.log)"
            try:
                self.gcode.respond_info("flow_guard: " + self.message)
            except Exception:
                pass
        return eventtime + CHECK_INTERVAL

    def _check(self, eventtime):
        self.speed_log.append((eventtime, self.edges))
        while self.speed_log[-1][0] - self.speed_log[0][0] > SPEED_WINDOW:
            self.speed_log.pop(0)
        if self.busy:
            return
        if not (self.enabled and self._job_running(eventtime)):
            if self.active:
                self.active = False
                if self.state == 'watching':
                    self.state = 'idle'
            return
        pos = self._extruder_pos(eventtime)
        if not self.active:
            # A job started or was resumed: forget the old fault
            self.active = True
            self.state = 'watching'
            self.fault = self.diagnosis = self.message = ''
            self._rebase(pos, self.start_grace)
            return
        if pos > self.high_pos:
            self.high_pos = pos
        # Jam: no signal change over stall_length of commanded feed
        if self.high_pos >= self.stall_pos:
            self._raise_fault(eventtime, 'jam')
            return
        # Flow: filament passed against filament commanded, window by window
        commanded = self.high_pos - self.win_start
        if commanded >= self.window_length:
            flow = self.win_edges * self.mm_per_edge / commanded
            self.last_flow = flow
            if self.worst_flow is None or flow < self.worst_flow:
                self.worst_flow = flow
            self.win_start = self.high_pos
            self.win_edges = 0
            if self.min_flow and flow < self.min_flow:
                self.low_count += 1
                if self.low_count >= self.low_windows:
                    self._raise_fault(eventtime, 'low_flow')
            else:
                self.low_count = 0

    # ----- faults -----
    def _raise_fault(self, eventtime, fault):
        self.active = False
        self.busy = True
        self.state = 'fault'
        self.fault = fault
        self.diagnosis = ''
        self.fault_count += 1
        self.message = FAULT_TEXT[fault]
        if fault == 'low_flow' and self.last_flow is not None:
            self.message += " (%d%% of the commanded amount)" % (
                round(self.last_flow * 100.),)
        logging.info("flow_guard: %s, Time %.2f" % (self.message, eventtime))
        self.reactor.register_callback(self._fault_handler)

    def _fault_handler(self, eventtime):
        try:
            self._handle_fault(eventtime)
        except Exception:
            logging.exception("flow_guard: fault handler failed")
        self.busy = False

    def _handle_fault(self, eventtime):
        # Pausing from inside an event requires that the pause portion
        # of pause_resume execute immediately (as filament_switch_sensor).
        prefix = ""
        if self.pause_on_fault:
            self.pause_resume.send_pause_command()
            prefix = "PAUSE\n"
            self.reactor.pause(eventtime + self.pause_delay)
        self.gcode.respond_info("Flow guard: " + self.message)
        try:
            self.gcode.run_script(
                prefix + self.fault_gcode.render() + "\nM400")
        except Exception:
            logging.exception("flow_guard: fault script error")
        now = self.reactor.monotonic()
        if not self._filament_present(now):
            self._set_diagnosis('runout')
        elif self.test_after_pause and self.pause_on_fault:
            try:
                self.gcode.run_script("FLOW_GUARD_TEST")
            except Exception:
                logging.exception("flow_guard: self-test failed")
                self._set_diagnosis('not_tested')
        else:
            self._set_diagnosis('not_tested')

    def _set_diagnosis(self, diagnosis, detail=""):
        self.diagnosis = diagnosis
        text = DIAGNOSIS_TEXT[diagnosis]
        if diagnosis != 'not_tested':
            self.gcode.respond_info(
                "Flow guard diagnosis - %s%s" % (text, detail))
        logging.info("flow_guard: diagnosis %s%s" % (diagnosis, detail))

    # ----- self-test -----
    def _test_move(self, distance, speed):
        # Feed "distance" of filament, return what share of it passed the wheel
        start = self.edges
        self.gcode.run_script_from_command(
            "G1 E%.3f F%.1f\nM400\nG4 P300" % (distance, speed * 60.))
        expected = abs(distance) / self.mm_per_edge
        return (self.edges - start) / expected

    def _run_test(self, gcmd):
        length, speed = self.test_length, self.test_speed
        gcode = self.gcode
        gcode.run_script_from_command(
            "SAVE_GCODE_STATE NAME=_flow_guard_test\nM83")
        try:
            back = self._test_move(-length, speed)
            fwd = self._test_move(length, speed)
            push = self._test_move(length, min(speed, 2.))
        finally:
            gcode.run_script_from_command(
                "RESTORE_GCODE_STATE NAME=_flow_guard_test")
        detail = " (back %d%%, forward %d%%, push %d%%)" % (
            round(back * 100.), round(fwd * 100.), round(push * 100.))
        if back < .5 and fwd < .5:
            return 'extruder', detail
        if push >= .7:
            return 'clear', detail
        if push >= .3:
            return 'partial', detail
        return 'blocked', detail

    cmd_FLOW_GUARD_TEST_help = (
        "Pull the filament back and push it forward to find out why it"
        " stopped (hot nozzle, print paused or not running)")
    def cmd_FLOW_GUARD_TEST(self, gcmd):
        eventtime = self.reactor.monotonic()
        if self.state == 'testing':
            raise gcmd.error("Flow guard: a test is already running")
        if self._job_running(eventtime) and self.fault == '':
            raise gcmd.error("Flow guard: pause the print before the test")
        if not self._filament_present(eventtime):
            self._set_diagnosis('runout')
            return
        heater = self.extruder.get_heater()
        if not heater.can_extrude:
            raise gcmd.error(
                "Flow guard: heat the nozzle before the test")
        prev_state, prev_busy = self.state, self.busy
        self.state = 'testing'
        self.busy = True
        try:
            diagnosis, detail = self._run_test(gcmd)
        finally:
            self.state, self.busy = prev_state, prev_busy
        self._set_diagnosis(diagnosis, detail)

    cmd_FLOW_GUARD_CALIBRATE_help = (
        "Feed LENGTH mm of filament and report mm_per_edge (hot nozzle)")
    def cmd_FLOW_GUARD_CALIBRATE(self, gcmd):
        length = gcmd.get_float('LENGTH', 50., above=10.)
        speed = gcmd.get_float('SPEED', 2., above=0.)
        if self._job_running(self.reactor.monotonic()):
            raise gcmd.error("Flow guard: not while printing")
        if not self.extruder.get_heater().can_extrude:
            raise gcmd.error("Flow guard: heat the nozzle first")
        prev_busy = self.busy
        self.busy = True
        start = self.edges
        try:
            self.gcode.run_script_from_command(
                "SAVE_GCODE_STATE NAME=_flow_guard_test\nM83\n"
                "G1 E%.3f F%.1f\nM400\nG4 P300\n"
                "RESTORE_GCODE_STATE NAME=_flow_guard_test"
                % (length, speed * 60.))
        finally:
            self.busy = prev_busy
        count = self.edges - start
        if count < 5:
            raise gcmd.error(
                "Flow guard: only %d signal changes in %.0f mm - check the"
                " wheel, the idler spring and the sensor wiring"
                % (count, length))
        gcmd.respond_info(
            "Flow guard: %d signal changes in %.1f mm -> mm_per_edge: %.3f"
            " (now %.3f). Put the new value into [flow_guard] if it differs"
            " by more than 5%%" % (count, length, length / count,
                                   self.mm_per_edge))

    # ----- status -----
    cmd_SET_FLOW_GUARD_help = (
        "Switch the flow guard on or off, change its limits")
    def cmd_SET_FLOW_GUARD(self, gcmd):
        self.enabled = bool(gcmd.get_int('ENABLE', int(self.enabled)))
        self.stall_length = gcmd.get_float(
            'STALL_LENGTH', self.stall_length, above=2. * self.mm_per_edge)
        self.min_flow = gcmd.get_float(
            'MIN_FLOW', self.min_flow, minval=0., maxval=.95)
        if not self.enabled:
            self.active = False
            if self.state == 'watching':
                self.state = 'idle'
        gcmd.respond_info(
            "Flow guard: %s, stall_length %.1f mm, min_flow %d%%"
            % ("on" if self.enabled else "off", self.stall_length,
               round(self.min_flow * 100.)))

    def get_status(self, eventtime):
        return {
            'enabled': bool(self.enabled),
            'state': self.state,
            'fault': self.fault,
            'diagnosis': self.diagnosis,
            'message': self.message,
            'fault_count': self.fault_count,
            'edges': self.edges,
            'filament_speed': round(self._filament_speed(eventtime), 2),
            'flow': self.last_flow,
            'worst_flow': self.worst_flow,
        }

    cmd_FLOW_GUARD_STATUS_help = "Report what the flow guard sees"
    def cmd_FLOW_GUARD_STATUS(self, gcmd):
        eventtime = self.reactor.monotonic()
        sts = self.get_status(eventtime)
        def pct(value):
            return "-" if value is None else "%d%%" % (round(value * 100.),)
        lines = [
            "Flow guard: %s, state %s" % (
                "on" if sts['enabled'] else "off", sts['state']),
            "signal changes: %d, filament speed now: %.2f mm/s" % (
                sts['edges'], sts['filament_speed']),
            "flow in the last window: %s, worst so far: %s" % (
                pct(sts['flow']), pct(sts['worst_flow'])),
            "runout switch: %s" % (
                "not configured" if self.runout_sensor is None else
                "filament" if self._filament_present(eventtime) else
                "NO filament",),
        ]
        if sts['fault']:
            lines.append("last fault: " + sts['message'])
        if sts['diagnosis']:
            lines.append("diagnosis: " + DIAGNOSIS_TEXT[sts['diagnosis']])
        gcmd.respond_info("\n".join(lines))


def load_config(config):
    return FlowGuard(config)
