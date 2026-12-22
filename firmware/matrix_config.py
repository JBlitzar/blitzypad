import board

ROWS = (board.D10, board.D9, board.D8, board.D7)
COLS = (board.A0, board.A1, board.A2, board.A3)

SCAN_INTERVAL = 0.001
MAX_EVENTS = 128
KEY_DEBOUNCE_MS = 8

KEY_NAMES = ("K0", "K1", "K2", "K3", "K4", "K5", "K6", "K7")
PUSH_NAMES = ("ENC1_PUSH", "ENC2_PUSH")

# Row-major, key_number = row * 4 + col.
LOGICAL = (
    "ENC1_A", "ENC1_B", "ENC1_PUSH", "ENC2_PUSH",
    "ENC2_A", "ENC2_B", None, None,
    "K0", "K1", "K2", "K3",
    "K4", "K5", "K6", "K7",
)

ENCODERS = (
    ("ENC1", "ENC1_A", "ENC1_B"),
    ("ENC2", "ENC2_A", "ENC2_B"),
)

# Swap A and B if a knob reports the wrong direction.
ENC1_SWAP = False
ENC2_SWAP = False

STEPS_PER_DETENT = 2
