import usb_hid
from adafruit_hid.consumer_control import ConsumerControl
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS


class HID:
    def __init__(self):
        self.keyboard = Keyboard(usb_hid.devices)
        self.consumer = ConsumerControl(usb_hid.devices)
        self.layout = KeyboardLayoutUS(self.keyboard)


class Action:
    def press(self, hid):
        pass

    def release(self, hid):
        pass

    def trigger(self, hid):
        pass


class KeyAction(Action):
    def __init__(self, keycode):
        self.keycode = keycode

    def press(self, hid):
        hid.keyboard.press(self.keycode)

    def release(self, hid):
        hid.keyboard.release(self.keycode)

    def trigger(self, hid):
        hid.keyboard.press(self.keycode)
        hid.keyboard.release(self.keycode)


class ShortcutAction(Action):
    def __init__(self, keycodes):
        self.keycodes = tuple(keycodes)

    def press(self, hid):
        for keycode in self.keycodes:
            hid.keyboard.press(keycode)

    def release(self, hid):
        for keycode in reversed(self.keycodes):
            hid.keyboard.release(keycode)

    def trigger(self, hid):
        self.press(hid)
        self.release(hid)


class ConsumerAction(Action):
    def __init__(self, code):
        self.code = code

    def press(self, hid):
        hid.consumer.send(self.code)

    def trigger(self, hid):
        self.press(hid)


class MacroAction(Action):
    def __init__(self, text):
        self.text = text

    def press(self, hid):
        hid.layout.write(self.text)

    def trigger(self, hid):
        self.press(hid)


class CallbackAction(Action):
    def __init__(self, callback):
        self.callback = callback

    def press(self, hid):
        self.callback()

    def trigger(self, hid):
        self.press(hid)


class NoOpAction(Action):
    pass
