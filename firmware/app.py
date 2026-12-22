import time

from keypad import Event, KeyMatrix

from actions import HID
from encoders import QuadratureDecoder
from input_state import DebouncedContact
from keymaps import MODES
from matrix_config import (
    COLS,
    ENC1_SWAP,
    ENC2_SWAP,
    ENCODERS,
    KEY_DEBOUNCE_MS,
    KEY_NAMES,
    LOGICAL,
    MAX_EVENTS,
    PUSH_NAMES,
    ROWS,
    SCAN_INTERVAL,
    STEPS_PER_DETENT,
)
from ticks import ticks_diff, ticks_ms
from ui import UI

MODE_HOLD_MS = 500

KEY_INDEX = {name: index for index, name in enumerate(KEY_NAMES)}

ENC_INDEX = {}
for _enc_name, _a_name, _b_name in ENCODERS:
    ENC_INDEX[_a_name] = (_enc_name, 0)
    ENC_INDEX[_b_name] = (_enc_name, 1)


class App:
    def __init__(self):
        self.matrix = KeyMatrix(
            row_pins=ROWS,
            column_pins=COLS,
            columns_to_anodes=True,
            interval=SCAN_INTERVAL,
            max_events=MAX_EVENTS,
            debounce_threshold=1,
        )
        self.hid = HID()
        self.ui = UI()
        self.mode_index = 0
        self.active = {}
        self.contacts = {
            name: DebouncedContact(name, KEY_DEBOUNCE_MS)
            for name in KEY_NAMES + PUSH_NAMES
        }
        self.encoder_raw = {name: [0, 0] for name, _, _ in ENCODERS}
        self.decoders = {
            "ENC1": QuadratureDecoder(STEPS_PER_DETENT, ENC1_SWAP),
            "ENC2": QuadratureDecoder(STEPS_PER_DETENT, ENC2_SWAP),
        }
        self.push_down_at = {name: None for name in PUSH_NAMES}
        self.suppress_pushes = False
        self.chord_start = None
        self.chord_fired = False
        self.event = Event()
        self._seed()
        self.ui.set_mode(self.mode)

    @property
    def mode(self):
        return MODES[self.mode_index]

    def _seed(self):
        now = ticks_ms()
        self.matrix.events.clear()
        self.matrix.reset()
        while self.matrix.events.get_into(self.event):
            name = LOGICAL[self.event.key_number]
            if name is None:
                continue
            if name in self.contacts:
                self.contacts[name].seed(self.event.pressed, now)
            else:
                enc, index = ENC_INDEX[name]
                self.encoder_raw[enc][index] = 1 if self.event.pressed else 0
        for contact in self.contacts.values():
            contact.seed(contact.raw, now)
        for enc_name, _, _ in ENCODERS:
            self.decoders[enc_name].reset(*self.encoder_raw[enc_name])
        for name in PUSH_NAMES:
            self.push_down_at[name] = None

    def _apply(self, name, pressed):
        if name in KEY_INDEX:
            if pressed:
                action = self.mode.keys[KEY_INDEX[name]]
                action.press(self.hid)
                self.active[name] = action
            else:
                action = self.active.pop(name, None)
                if action is not None:
                    action.release(self.hid)
            return

        if pressed:
            self.push_down_at[name] = ticks_ms()
            return
        down = self.push_down_at[name]
        self.push_down_at[name] = None
        if down is None or self.suppress_pushes:
            return
        if name == "ENC1_PUSH":
            self.mode.enc1_push.trigger(self.hid)
        else:
            self.mode.enc2_push.trigger(self.hid)

    def _advance_contacts(self, now):
        for name, contact in self.contacts.items():
            changed = contact.advance(now)
            if changed is not None:
                self._apply(name, changed)

    def _handle_event(self, event):
        name = LOGICAL[event.key_number]
        if name is None:
            return
        if name in self.contacts:
            changed = self.contacts[name].update(event.timestamp, event.pressed)
            if changed is not None:
                self._apply(name, changed)
            return
        enc, index = ENC_INDEX[name]
        self.encoder_raw[enc][index] = 1 if event.pressed else 0
        detent = self.decoders[enc].update(*self.encoder_raw[enc])
        if detent:
            self._encoder_action(enc, detent)

    def _encoder_action(self, enc, detent):
        if enc == "ENC1":
            action = self.mode.enc1_cw if detent > 0 else self.mode.enc1_ccw
        else:
            action = self.mode.enc2_cw if detent > 0 else self.mode.enc2_ccw
        action.trigger(self.hid)

    def _next_mode(self):
        self.mode_index = (self.mode_index + 1) % len(MODES)
        self.ui.set_mode(self.mode)

    def _tick_chord(self, now):
        push1 = self.contacts["ENC1_PUSH"].stable
        push2 = self.contacts["ENC2_PUSH"].stable
        if push1 and push2:
            if self.chord_start is None:
                self.chord_start = now
            elif (
                not self.chord_fired
                and ticks_diff(now, self.chord_start) >= MODE_HOLD_MS
            ):
                self.chord_fired = True
                self.suppress_pushes = True
                self._next_mode()
            return
        if not push1 and not push2:
            self.chord_fired = False
            self.suppress_pushes = False
        self.chord_start = None

    def _resync(self):
        for action in self.active.values():
            action.release(self.hid)
        self.active.clear()
        for name in PUSH_NAMES:
            self.push_down_at[name] = None
        self.suppress_pushes = False
        self.chord_start = None
        self.chord_fired = False
        self.matrix.events.clear()
        self.matrix.reset()
        now = ticks_ms()
        while self.matrix.events.get_into(self.event):
            name = LOGICAL[self.event.key_number]
            if name is None:
                continue
            if name in self.contacts:
                self.contacts[name].seed(self.event.pressed, now)
            else:
                enc, index = ENC_INDEX[name]
                self.encoder_raw[enc][index] = 1 if self.event.pressed else 0
        for enc_name, _, _ in ENCODERS:
            self.decoders[enc_name].reset(*self.encoder_raw[enc_name])

    def run(self):
        while True:
            if self.matrix.events.overflowed:
                self._resync()
            while self.matrix.events.get_into(self.event):
                self._handle_event(self.event)
            now = ticks_ms()
            self._advance_contacts(now)
            self._tick_chord(now)
            self.ui.tick(now)
            time.sleep(0.0005)


def main():
    App().run()
