"""Headless system harness for the Blitzypad firmware.

The harness runs the real firmware modules against a virtual clock, ideal
switch matrix, quadrature rotaries, fake HID devices, and a fake OLED.
No GUI and no hardware are involved.
"""

import os
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for path in (ROOT, HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

import hardware


class HIDLog:
    def __init__(self):
        self.keyboard = []
        self.consumer = []
        self.layout = []

    def clear(self):
        self.keyboard.clear()
        self.consumer.clear()
        self.layout.clear()


class Sim:
    def __init__(self, display=True):
        self.world = hardware.World()
        self.clock = hardware.Clock(self.world)
        self.world.clock = self.clock
        self.display_enabled = display
        self.display = None
        self.hid = HIDLog()
        self.enabled_devices = ()
        self.rotaries = {}
        self.app = None

    def build(self):
        import matrix_config

        columns = len(matrix_config.COLS)
        for index, name in enumerate(matrix_config.LOGICAL):
            if name is None:
                continue
            row, col = divmod(index, columns)
            self.world.add_switch(name, row, col)
        for name, a_name, b_name in matrix_config.ENCODERS:
            self.rotaries[name] = hardware.Rotary(self.world, a_name, b_name)

    def press(self, name):
        self.world.set(name, True)

    def release(self, name):
        self.world.set(name, False)

    def at(self, at_ms, action):
        self.world.schedule(at_ms, action)

    def tap(self, name, at_ms, down_ms=20):
        self.at(at_ms, lambda: self.press(name))
        self.at(at_ms + down_ms, lambda: self.release(name))

    def turn(self, encoder, detents, at_ms):
        self.at(at_ms, lambda: self.rotaries[encoder].turn(detents))

    def _reset(self):
        self.clock.now_ms = 0.0
        self.clock.end_ms = None
        self.world.pending.clear()
        self.world.matrices.clear()
        for switch in self.world.switches.values():
            switch.closed = False
        for rotary in self.rotaries.values():
            rotary.reset()
        self.hid.clear()
        self.display = None
        self.app = None

    def run(self, duration_ms, scenario=None):
        self._reset()
        from app import App

        self.app = App()
        if scenario is not None:
            scenario(self)
        self.clock.end_ms = duration_ms
        try:
            self.app.run()
        except hardware.SimulationDone:
            pass
        finally:
            self.clock.end_ms = None
        return self


def create_sim(display=True):
    sim = Sim(display=display)
    import fakes

    fakes.install(sim)
    sim.build()
    return sim


def codes(log, kind=None):
    return [code for _, event, code in log if kind is None or event == kind]
