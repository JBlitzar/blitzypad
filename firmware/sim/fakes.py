"""CircuitPython module fakes for the headless harness."""

import sys
import time
import types

_sim = None
_original_sleep = None
_installed = False


class _Dynamic:
    def __getattr__(self, name):
        return name


class _Event:
    def __init__(self, key_number=0, pressed=False, timestamp=0):
        self.key_number = key_number
        self.pressed = pressed
        self.timestamp = timestamp


class _EventQueue:
    def __init__(self, max_events):
        self.max_events = max_events
        self.overflowed = False
        self._items = []

    def get_into(self, event):
        if not self._items:
            return False
        item = self._items.pop(0)
        event.key_number = item.key_number
        event.pressed = item.pressed
        event.timestamp = item.timestamp
        return True

    def clear(self):
        self._items.clear()

    def push(self, event):
        if len(self._items) >= self.max_events:
            self.overflowed = True
            return
        self._items.append(event)


class _KeyMatrix:
    def __init__(
        self,
        row_pins,
        column_pins,
        *,
        columns_to_anodes=True,
        interval=0.001,
        max_events=64,
        debounce_threshold=1,
    ):
        self.rows = len(tuple(row_pins))
        self.columns = len(tuple(column_pins))
        self.interval_ms = interval * 1000
        self.debounce_threshold = debounce_threshold
        self.events = _EventQueue(max_events)
        self._last = [0] * (self.rows * self.columns)
        self._count = [0] * len(self._last)
        self._last_scan = None
        _sim.world.matrices.append(self)

    def reset(self):
        self.events.clear()
        self.events.overflowed = False
        self._last = [0] * len(self._last)
        self._count = [0] * len(self._count)
        self._last_scan = None
        self.scan(_sim.clock.now_ms)

    def scan(self, now_ms):
        if self._last_scan is not None and now_ms - self._last_scan < self.interval_ms:
            return
        self._last_scan = now_ms
        for row in range(self.rows):
            for col in range(self.columns):
                index = row * self.columns + col
                raw = 1 if _sim.world.connected(row, col) else 0
                if raw == self._last[index]:
                    self._count[index] = 0
                    continue
                self._count[index] += 1
                if self._count[index] >= self.debounce_threshold:
                    self._last[index] = raw
                    self._count[index] = 0
                    self.events.push(_Event(index, bool(raw), int(now_ms)))


class _I2C:
    def __init__(self, *args, **kwargs):
        pass


class _I2CDisplayBus:
    def __init__(self, *args, **kwargs):
        if not _sim.display_enabled:
            raise OSError("no display")


class _Group:
    def __init__(self, *args, **kwargs):
        self.children = []

    def append(self, child):
        self.children.append(child)


class _Label:
    def __init__(self, font, text="", **kwargs):
        self.text = text
        self.x = 0
        self.y = 0


class _Display:
    def __init__(self, *args, **kwargs):
        self.auto_refresh = True
        self.root_group = None
        self.frames = []
        _sim.display = self

    def refresh(self):
        children = self.root_group.children if self.root_group else ()
        text = "\n".join(getattr(child, "text", "") for child in children)
        self.frames.append((_sim.clock.ticks_ms(), text))
        # The real keypad scanner runs from the 1 kHz tick alarm and keeps
        # scanning while the I2C transfer blocks.
        _sim.clock.sleep(0.010)


class _Keyboard:
    def __init__(self, *args, **kwargs):
        pass

    def press(self, *codes):
        for code in codes:
            _sim.hid.keyboard.append((_sim.clock.ticks_ms(), "press", code))

    def release(self, *codes):
        for code in codes:
            _sim.hid.keyboard.append((_sim.clock.ticks_ms(), "release", code))


class _ConsumerControl:
    def __init__(self, *args, **kwargs):
        pass

    def send(self, code):
        _sim.hid.consumer.append((_sim.clock.ticks_ms(), "send", code))


class _KeyboardLayoutUS:
    def __init__(self, *args, **kwargs):
        pass

    def write(self, text):
        _sim.hid.layout.append((_sim.clock.ticks_ms(), "write", text))


class _Device:
    KEYBOARD = object()
    CONSUMER_CONTROL = object()


def _module(name, **attributes):
    module = types.ModuleType(name)
    for key, value in attributes.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def _install_modules():
    _module(
        "board",
        **{
            name: name
            for name in ("D10", "D9", "D8", "D7", "A0", "A1", "A2", "A3", "SCL", "SDA")
        },
    )
    _module("busio", I2C=_I2C)
    _module("displayio", Group=_Group, release_displays=lambda: None)
    _module("terminalio", FONT=object())
    _module("i2cdisplaybus", I2CDisplayBus=_I2CDisplayBus)
    _module("adafruit_displayio_ssd1306", SSD1306=_Display)
    _module("keypad", Event=_Event, KeyMatrix=_KeyMatrix)
    _module("supervisor", ticks_ms=lambda: _sim.clock.ticks_ms(), ticks_diff=lambda a, b: a - b)
    _module(
        "usb_hid",
        Device=_Device,
        devices=[_Device.KEYBOARD, _Device.CONSUMER_CONTROL],
        enable=lambda devices=None, **kwargs: setattr(
            _sim, "enabled_devices", tuple(devices) if devices is not None else ()
        ),
    )

    hid = _module("adafruit_hid")
    hid.__path__ = []
    _module("adafruit_hid.keyboard", Keyboard=_Keyboard)
    _module("adafruit_hid.keyboard_layout_us", KeyboardLayoutUS=_KeyboardLayoutUS)
    _module("adafruit_hid.consumer_control", ConsumerControl=_ConsumerControl)
    _module("adafruit_hid.keycode", Keycode=_Dynamic())
    _module("adafruit_hid.consumer_control_code", ConsumerControlCode=_Dynamic())

    display_text = _module("adafruit_display_text")
    display_text.__path__ = []
    _module("adafruit_display_text.bitmap_label", Label=_Label)


def install(sim):
    global _sim, _original_sleep, _installed
    _sim = sim
    if _original_sleep is None:
        _original_sleep = time.sleep
        time.sleep = _sleep
    if not _installed:
        _install_modules()
        _installed = True


def restore():
    global _original_sleep
    if _original_sleep is not None:
        time.sleep = _original_sleep
        _original_sleep = None


def _sleep(seconds):
    _sim.clock.sleep(seconds)
