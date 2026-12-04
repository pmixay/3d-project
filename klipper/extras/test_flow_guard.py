"""Tests of flow_guard.py against a simulated printer.

Klipper itself is not needed: the few Klipper objects the module talks to (reactor, gcode, buttons,
extruder, print_stats, pause_resume, idle_timeout) are replaced by small stand-ins with the same calls
as in Klipper v0.14.0, and a simulated filament answers the extruder: free, jammed, slipping, blocked
ahead, or not gripped at all.

Run:  python3 test_flow_guard.py
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow_guard  # noqa: E402

MM = 2.089


class Filament:
    """What the filament does when the extruder turns.  mode:
    free       follows the extruder;
    slip       follows forward moves only by the factor 'flow';
    blocked    moves back freely, forward only up to the point where it was blocked (clog / tangle);
    no_grip    does not move at all (gears slip, motor dead)."""

    def __init__(self, world):
        self.world = world
        self.mode = "free"
        self.flow = 1.0
        self.pos = 0.0            # real position of the filament at the sensor
        self.limit = None         # for 'blocked'
        self.acc = 0.0            # travel since the last signal change

    def block(self):
        self.mode, self.limit = "blocked", self.pos

    def feed(self, d):
        if self.mode == "no_grip":
            moved = 0.0
        elif self.mode == "slip" and d > 0:
            moved = d * self.flow
        elif self.mode == "blocked" and d > 0:
            moved = max(0.0, min(d, self.limit - self.pos))
        else:
            moved = d
        self.pos += moved
        self.acc += abs(moved)
        while self.acc >= MM:
            self.acc -= MM
            self.world.edge()


class Reactor:
    NOW, NEVER = 0.0, 9e15

    def __init__(self):
        self.time = 100.0
        self.timers = []
        self.callbacks = []

    def monotonic(self):
        return self.time

    def register_timer(self, cb, waketime=NEVER):
        t = [cb, waketime]
        self.timers.append(t)
        return t

    def register_callback(self, cb, waketime=NOW):
        self.callbacks.append((waketime, cb))

    def pause(self, waketime):
        self.time = max(self.time, waketime)

    def run_until(self, t):
        while True:
            due = [x for x in self.callbacks if x[0] <= self.time]
            for x in due:
                self.callbacks.remove(x)
                x[1](self.time)
            fired = bool(due)
            for timer in self.timers:
                if timer[1] <= self.time:
                    timer[1] = timer[0](self.time)
                    fired = True
            if not fired:
                if self.time >= t:
                    return
                self.time = min(t, self.time + 0.05)


class Gcode:
    def __init__(self, world):
        self.world = world
        self.commands = {}
        self.info = []
        self.scripts = []

    def register_command(self, cmd, func, when_not_ready=False, desc=None):
        self.commands[cmd] = func

    def respond_info(self, msg, log=True):
        self.info.append(msg)

    def run_script(self, script):
        self.scripts.append(script)
        for line in script.split("\n"):
            self.world.run_line(line.strip())

    run_script_from_command = run_script


class Gcmd:
    error = RuntimeError

    def __init__(self, world, params=None):
        self.world, self.params = world, params or {}

    def get_float(self, name, default=None, **kw):
        return float(self.params.get(name, default))

    def get_int(self, name, default=None, **kw):
        return int(self.params.get(name, default))

    def respond_info(self, msg):
        self.world.gcode.info.append(msg)


class Config:
    def __init__(self, world, values):
        self.world, self.values = world, values

    def get_printer(self):
        return self.world

    def get_name(self):
        return "flow_guard"

    def get(self, name, default=None):
        return self.values.get(name, default)

    def getfloat(self, name, default=None, **kw):
        return float(self.values.get(name, default))

    def getint(self, name, default=None, **kw):
        return int(self.values.get(name, default))

    def getboolean(self, name, default=None):
        return bool(self.values.get(name, default))


class World:
    """The printer: also plays the roles of Klipper's 'printer' object and of most of its modules."""

    def __init__(self, **cfg):
        self.reactor = Reactor()
        self.gcode = Gcode(self)
        self.filament = Filament(self)
        self.e_pos = 0.0
        self.print_state = "standby"
        self.is_paused = False             # pause_resume
        self.pause_sent = 0
        self.can_extrude = True            # heater
        self.runout_present = True
        self.encoder_cb = None
        self.ready_cb = None
        self.fail_extruder = False
        values = {"encoder_pin": "PA0", "runout_sensor": "filament_switch_sensor filament_sensor"}
        values.update(cfg)
        self.guard = flow_guard.load_config(Config(self, values))
        self.ready_cb()
        self.reactor.run_until(self.reactor.time + 3.0)

    # --- Klipper 'printer' ---
    def get_reactor(self):
        return self.reactor

    def lookup_object(self, name, default=RuntimeError):
        if name == "gcode":
            return self.gcode
        if name in ("extruder", "mcu", "print_stats", "pause_resume", "idle_timeout", "toolhead"):
            return self
        if name == "filament_switch_sensor filament_sensor":
            return RunoutSensor(self)
        if default is RuntimeError:
            raise RuntimeError("unknown object " + name)
        return default

    def load_object(self, config, name):
        return self

    def register_event_handler(self, event, cb):
        assert event == "klippy:ready"
        self.ready_cb = cb

    # --- buttons, gcode_macro ---
    def register_debounce_button(self, pin, cb, config):
        self.encoder_cb = cb

    def load_template(self, config, option, default=None):
        return Template(config.get(option, default))

    # --- mcu, extruder, heater ---
    def estimated_print_time(self, eventtime):
        return eventtime

    def find_past_position(self, print_time):
        if self.fail_extruder:
            raise RuntimeError("boom")
        return self.e_pos

    def get_heater(self):
        return self

    # --- print_stats / idle_timeout / pause_resume ---
    def get_status(self, eventtime):
        return {"state": self.print_state}

    def send_pause_command(self):
        self.pause_sent += 1

    # --- simulation ---
    def edge(self):
        self.encoder_cb(self.reactor.time, True)

    def extrude(self, d, speed=5.0, step=0.05):
        """Feed d mm (negative: retract) at the given speed while the reactor runs."""
        sign = 1 if d >= 0 else -1
        left = abs(d)
        while left > 1e-9:
            s = min(step, left)
            self.e_pos += sign * s
            self.filament.feed(sign * s)
            left -= s
            self.reactor.run_until(self.reactor.time + s / speed)

    def run_line(self, line):
        m = re.match(r"G1 E(-?[\d.]+) F([\d.]+)", line)
        if m:
            self.extrude(float(m.group(1)), float(m.group(2)) / 60.0)
        elif line == "PAUSE":
            self.is_paused = True
            self.print_state = "paused"
        elif line.startswith("FLOW_GUARD_TEST"):
            self.gcode.commands["FLOW_GUARD_TEST"](Gcmd(self))
        elif line.startswith("G4"):
            self.reactor.run_until(self.reactor.time + 0.3)

    def start_print(self):
        self.print_state = "printing"
        self.is_paused = False
        self.reactor.run_until(self.reactor.time + 0.5)

    def said(self, text):
        return any(text in m for m in self.gcode.info)


class RunoutSensor:
    def __init__(self, world):
        self.world = world

    def get_status(self, eventtime):
        return {"filament_detected": self.world.runout_present, "enabled": True}


class Template:
    def __init__(self, text):
        self.text = text

    def render(self):
        return self.text


class FlowGuardTest(unittest.TestCase):
    def test_normal_print_no_fault(self):
        w = World()
        w.start_print()
        w.extrude(400.0, speed=6.0)
        self.assertEqual(w.guard.state, "watching")
        self.assertEqual(w.guard.fault_count, 0)
        self.assertAlmostEqual(w.guard.last_flow, 1.0, delta=0.08)
        self.assertGreater(w.guard.get_status(w.reactor.time)["filament_speed"], 4.5)

    def test_retractions_do_not_trip(self):
        w = World()
        w.start_print()
        for _ in range(120):
            w.extrude(3.0, speed=4.0)
            w.extrude(-0.8, speed=30.0)
            w.reactor.run_until(w.reactor.time + 0.3)      # travel move
            w.extrude(0.8, speed=30.0)
        self.assertEqual(w.guard.fault_count, 0)

    def test_long_travel_without_extrusion(self):
        w = World()
        w.start_print()
        w.extrude(20.0)
        w.reactor.run_until(w.reactor.time + 120.0)        # heating, long travel, waiting
        w.extrude(20.0)
        self.assertEqual(w.guard.fault_count, 0)

    def test_blocked_path_is_a_jam_then_diagnosed_blocked(self):
        w = World()
        w.start_print()
        w.extrude(100.0)
        w.filament.block()                                 # nozzle clog or tangled spool
        start = w.e_pos
        w.extrude(30.0)
        g = w.guard
        self.assertEqual(g.fault, "jam")
        self.assertEqual(w.pause_sent, 1)
        self.assertTrue(w.is_paused)
        self.assertEqual(g.diagnosis, "blocked")
        self.assertTrue(w.said("JAM"))
        self.assertTrue(w.said("BLOCKED"))
        self.assertEqual(g.fault_count, 1)
        # it was caught within stall_length plus one check period of feed
        fed_before_pause = [s for s in w.gcode.scripts if s.startswith("PAUSE")]
        self.assertEqual(len(fed_before_pause), 1)
        self.assertLess(g.high_pos - start, g.stall_length + 2.0)

    def test_extruder_not_gripping(self):
        w = World()
        w.start_print()
        w.extrude(60.0)
        w.filament.mode = "no_grip"
        w.extrude(30.0)
        self.assertEqual(w.guard.fault, "jam")
        self.assertEqual(w.guard.diagnosis, "extruder")
        self.assertTrue(w.said("EXTRUDER"))

    def test_low_flow_partial_clog(self):
        w = World()
        w.start_print()
        w.extrude(60.0)
        w.filament.mode, w.filament.flow = "slip", 0.4
        w.extrude(120.0)
        g = w.guard
        self.assertEqual(g.fault, "low_flow")
        self.assertEqual(g.diagnosis, "partial")
        self.assertTrue(w.said("LOW FLOW"))
        self.assertEqual(w.pause_sent, 1)

    def test_low_flow_that_is_fine_at_slow_feed(self):
        w = World()
        w.start_print()
        w.extrude(60.0)
        w.filament.mode, w.filament.flow = "slip", 0.45
        orig = w.run_line

        def run_line(line):                                # the flow recovers once the print is paused
            if line == "PAUSE":
                w.filament.mode = "free"
            orig(line)
        w.run_line = run_line
        w.extrude(120.0)
        self.assertEqual(w.guard.fault, "low_flow")
        self.assertEqual(w.guard.diagnosis, "clear")

    def test_slightly_low_flow_is_tolerated(self):
        w = World()
        w.start_print()
        w.filament.mode, w.filament.flow = "slip", 0.8
        w.extrude(300.0)
        self.assertEqual(w.guard.fault_count, 0)
        self.assertAlmostEqual(w.guard.worst_flow, 0.8, delta=0.1)

    def test_one_bad_window_is_not_enough(self):
        w = World()
        w.start_print()
        w.extrude(31.0)
        w.filament.mode, w.filament.flow = "slip", 0.45
        w.extrude(31.0)
        w.filament.mode = "free"
        w.extrude(150.0)
        self.assertEqual(w.guard.fault_count, 0)

    def test_runout_is_named_without_a_test(self):
        w = World()
        w.start_print()
        w.extrude(50.0)
        w.filament.mode = "no_grip"
        w.runout_present = False
        w.extrude(30.0)
        self.assertEqual(w.guard.fault, "jam")
        self.assertEqual(w.guard.diagnosis, "runout")
        self.assertFalse(any("G1 E-" in s for s in w.gcode.scripts))

    def test_idle_and_paused_are_not_watched(self):
        w = World()
        w.filament.mode = "no_grip"
        w.extrude(80.0)                                    # loading by hand, no print job
        self.assertEqual(w.guard.fault_count, 0)
        w.start_print()
        w.filament.mode = "free"
        w.extrude(20.0)
        w.is_paused, w.print_state = True, "paused"
        w.filament.mode = "no_grip"
        w.extrude(-60.0)                                   # filament change while paused
        w.extrude(60.0)
        self.assertEqual(w.guard.fault_count, 0)
        w.filament.mode = "free"
        w.start_print()                                    # resume
        w.extrude(100.0)
        self.assertEqual(w.guard.fault_count, 0)

    def test_resume_after_fault_starts_clean(self):
        w = World()
        w.start_print()
        w.extrude(50.0)
        w.filament.block()
        w.extrude(20.0)
        self.assertEqual(w.guard.fault, "jam")
        w.filament.mode = "free"                           # the user fixed it
        w.start_print()
        w.extrude(200.0)
        self.assertEqual(w.guard.fault, "")
        self.assertEqual(w.guard.fault_count, 1)
        self.assertEqual(w.guard.state, "watching")

    def test_start_grace(self):
        w = World()
        w.start_print()
        w.filament.mode = "no_grip"
        w.extrude(13.0)                                    # slack in the tube after loading: 10 + 5 mm allowed
        self.assertEqual(w.guard.fault_count, 0)
        w.extrude(4.0)
        self.assertEqual(w.guard.fault, "jam")

    def test_disabled(self):
        w = World()
        w.gcode.commands["SET_FLOW_GUARD"](Gcmd(w, {"ENABLE": 0}))
        w.start_print()
        w.filament.mode = "no_grip"
        w.extrude(100.0)
        self.assertEqual(w.guard.fault_count, 0)

    def test_warn_only(self):
        w = World(pause_on_fault=False)
        w.start_print()
        w.filament.mode = "no_grip"
        w.extrude(30.0)
        self.assertEqual(w.pause_sent, 0)
        self.assertFalse(w.is_paused)
        self.assertTrue(w.said("JAM"))
        self.assertFalse(any("G1 E-" in s for s in w.gcode.scripts))

    def test_manual_test_needs_hot_nozzle_and_no_running_job(self):
        w = World()
        w.can_extrude = False
        with self.assertRaises(RuntimeError):
            w.gcode.commands["FLOW_GUARD_TEST"](Gcmd(w))
        w.can_extrude = True
        w.start_print()
        with self.assertRaises(RuntimeError):
            w.gcode.commands["FLOW_GUARD_TEST"](Gcmd(w))
        w.print_state = "standby"
        w.gcode.commands["FLOW_GUARD_TEST"](Gcmd(w))
        self.assertEqual(w.guard.diagnosis, "clear")

    def test_calibrate(self):
        w = World(mm_per_edge=2.3)
        w.gcode.commands["FLOW_GUARD_CALIBRATE"](Gcmd(w, {"LENGTH": 100}))
        msg = [m for m in w.gcode.info if "mm_per_edge" in m][-1]
        value = float(re.search(r"mm_per_edge: ([\d.]+)", msg).group(1))
        self.assertAlmostEqual(value, MM, delta=0.06)

    def test_status_command(self):
        w = World()
        w.start_print()
        w.extrude(100.0)
        w.gcode.commands["FLOW_GUARD_STATUS"](Gcmd(w))
        self.assertTrue(w.said("state watching"))
        self.assertIn("flow", w.guard.get_status(w.reactor.time))

    def test_internal_error_switches_the_sensor_off_quietly(self):
        w = World()
        w.start_print()
        w.extrude(20.0)
        w.fail_extruder = True
        w.reactor.run_until(w.reactor.time + 2.0)          # must not raise
        self.assertFalse(w.guard.enabled)
        self.assertEqual(sum("internal error" in m for m in w.gcode.info), 1)
        w.fail_extruder = False
        w.filament.mode = "no_grip"
        w.extrude(50.0)
        self.assertEqual(w.guard.fault_count, 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
