from adafruit_hid.consumer_control_code import ConsumerControlCode as CC
from adafruit_hid.keycode import Keycode as KC

from actions import (
    ConsumerAction,
    KeyAction,
    MacroAction,
    NoOpAction,
    ShortcutAction,
)

# Change these to KC.CONTROL and KC.ALT for Windows/Linux.
CMD = KC.COMMAND
ALT = KC.OPTION

NONE = NoOpAction()


class Mode:
    def __init__(
        self,
        name,
        labels,
        hint,
        keys,
        enc1_ccw,
        enc1_cw,
        enc1_push,
        enc2_ccw,
        enc2_cw,
        enc2_push,
    ):
        self.name = name
        self.labels = labels
        self.hint = hint
        self.keys = keys
        self.enc1_ccw = enc1_ccw
        self.enc1_cw = enc1_cw
        self.enc1_push = enc1_push
        self.enc2_ccw = enc2_ccw
        self.enc2_cw = enc2_cw
        self.enc2_push = enc2_push


NAV = Mode(
    "NAV",
    ("UP", "RGT", "LFT", "DWN", "HOME", "END", "PGUP", "PGDN"),
    "E1 VOL  E2 WORD",
    (
        KeyAction(KC.UP_ARROW),
        KeyAction(KC.RIGHT_ARROW),
        KeyAction(KC.LEFT_ARROW),
        KeyAction(KC.DOWN_ARROW),
        KeyAction(KC.HOME),
        KeyAction(KC.END),
        KeyAction(KC.PAGE_UP),
        KeyAction(KC.PAGE_DOWN),
    ),
    ConsumerAction(CC.VOLUME_DECREMENT),
    ConsumerAction(CC.VOLUME_INCREMENT),
    ConsumerAction(CC.MUTE),
    ShortcutAction((ALT, KC.LEFT_ARROW)),
    ShortcutAction((ALT, KC.RIGHT_ARROW)),
    ConsumerAction(CC.PLAY_PAUSE),
)

MEDIA = Mode(
    "MEDIA",
    ("PLAY", "NEXT", "PREV", "MUTE", "VOL+", "VOL-", "STOP", "PLAY"),
    "E1 VOL  E2 TRACK",
    (
        ConsumerAction(CC.PLAY_PAUSE),
        ConsumerAction(CC.SCAN_NEXT_TRACK),
        ConsumerAction(CC.SCAN_PREVIOUS_TRACK),
        ConsumerAction(CC.MUTE),
        ConsumerAction(CC.VOLUME_INCREMENT),
        ConsumerAction(CC.VOLUME_DECREMENT),
        ConsumerAction(CC.STOP),
        ConsumerAction(CC.PLAY_PAUSE),
    ),
    ConsumerAction(CC.VOLUME_DECREMENT),
    ConsumerAction(CC.VOLUME_INCREMENT),
    ConsumerAction(CC.MUTE),
    ConsumerAction(CC.SCAN_PREVIOUS_TRACK),
    ConsumerAction(CC.SCAN_NEXT_TRACK),
    ConsumerAction(CC.PLAY_PAUSE),
)

CODING = Mode(
    "CODE",
    ("INC", "FOR", "VEC", "PRNT", "UNDO", "REDO", "SAVE", "RUN"),
    "E1 ZOOM  E2 WORD",
    (
        MacroAction(
            "#include <iostream>\n#include <vector>\nusing namespace std;\n\n"
            "int main() {\n    cin.tie(0);\n    ios_base::sync_with_stdio(false);\n"
            "    return 0;\n}\n"
        ),
        MacroAction("for (int i = 0; i < n; i++) {\n"),
        MacroAction("vector<int> vec;\n"),
        MacroAction(
            "void print_vec(const vector<int>& vec) {\n"
            "    for (int x : vec) cout << x << ' ';\n"
            "    cout << '\\n';\n"
            "}\n"
        ),
        ShortcutAction((CMD, KC.Z)),
        ShortcutAction((CMD, KC.SHIFT, KC.Z)),
        ShortcutAction((CMD, KC.S)),
        ShortcutAction((CMD, KC.R)),
    ),
    ShortcutAction((CMD, KC.MINUS)),
    ShortcutAction((CMD, KC.EQUALS)),
    ShortcutAction((CMD, KC.S)),
    ShortcutAction((ALT, KC.LEFT_ARROW)),
    ShortcutAction((ALT, KC.RIGHT_ARROW)),
    NONE,
)

BLENDER = Mode(
    "BLENDER",
    ("CAM", "GRAB", "ROT", "RENDR", "TAB", "BTAB", "UNDO", "REDO"),
    "E1 VOL  E2 FRAME",
    (
        ShortcutAction((KC.CONTROL, KC.ALT, KC.KEYPAD_ZERO)),
        KeyAction(KC.G),
        KeyAction(KC.R),
        KeyAction(KC.F12),
        KeyAction(KC.TAB),
        ShortcutAction((KC.SHIFT, KC.TAB)),
        ShortcutAction((KC.CONTROL, KC.Z)),
        ShortcutAction((KC.CONTROL, KC.SHIFT, KC.Z)),
    ),
    ConsumerAction(CC.VOLUME_DECREMENT),
    ConsumerAction(CC.VOLUME_INCREMENT),
    ConsumerAction(CC.MUTE),
    KeyAction(KC.LEFT_ARROW),
    KeyAction(KC.RIGHT_ARROW),
    KeyAction(KC.SPACE),
)

FIGMA = Mode(
    "FIGMA",
    ("PEN", "PENC", "MOVE", "FRAME", "TAB", "BTAB", "GRP", "UNGRP"),
    "E1 ZOOM  E2 NUDGE",
    (
        KeyAction(KC.P),
        ShortcutAction((KC.SHIFT, KC.P)),
        KeyAction(KC.V),
        ShortcutAction((KC.SHIFT, KC.TWO)),
        KeyAction(KC.TAB),
        ShortcutAction((KC.SHIFT, KC.TAB)),
        ShortcutAction((CMD, KC.G)),
        ShortcutAction((CMD, KC.SHIFT, KC.G)),
    ),
    ShortcutAction((CMD, KC.MINUS)),
    ShortcutAction((CMD, KC.EQUALS)),
    ShortcutAction((CMD, KC.ZERO)),
    ShortcutAction((KC.SHIFT, KC.LEFT_ARROW)),
    ShortcutAction((KC.SHIFT, KC.RIGHT_ARROW)),
    ShortcutAction((CMD, KC.D)),
)

NULL_MODE = Mode(
    "NULL",
    ("-", "-", "-", "-", "-", "-", "-", "-"),
    "ALL INPUTS OFF",
    (NONE,) * 8,
    NONE,
    NONE,
    NONE,
    NONE,
    NONE,
    NONE,
)

MODES = (NAV, MEDIA, CODING, BLENDER, FIGMA, NULL_MODE)
