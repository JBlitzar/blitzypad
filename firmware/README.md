# Firmware

CircuitPython firmware for the v2 board. Design notes are in `SPEC.md`.

## Install

1. Flash the current CircuitPython build for the Seeeduino XIAO RP2040.
2. Copy these files to the CIRCUITPY root:

   `boot.py  code.py  app.py  actions.py  encoders.py  input_state.py  keymaps.py  matrix_config.py  ticks.py  ui.py  i2cdisplaybus.py`

3. Install these libraries under `CIRCUITPY/lib/`:

   `adafruit_hid  adafruit_display_text  adafruit_displayio_ssd1306`

4. Reset the board.

`boot.py` enables the keyboard and consumer-control HID devices. Without it, `adafruit_hid` fails at import.

## Defaults

- Matrix: COL2ROW, 1 ms scan, 8 ms key debounce.
- Mode: NAV. Hold both encoder pushbuttons for 500 ms to cycle modes.
- Keymap and modes: `keymaps.py`.
- Encoder direction: `ENC1_SWAP` and `ENC2_SWAP` in `matrix_config.py`.
- Key debounce: `KEY_DEBOUNCE_MS` in `matrix_config.py`.
- Quadrature steps per detent: `STEPS_PER_DETENT` in `matrix_config.py`.

The default keymap uses macOS modifiers (`COMMAND`, `OPTION`). Change `CMD` and `ALT` in `keymaps.py` for Windows or Linux.

## Verification

Run the host checks from the repository root:

```bash
uv run --no-project python firmware/tests/test_logic.py
uv run --no-project python firmware/sim/run.py
```

`sim/run.py` runs the real firmware modules against ideal matrix, rotary, HID, and OLED models. It exits nonzero on failure. See `sim/README.md`.

## Limits

- The OLED refresh blocks I2C for about 10 ms and runs at most every 500 ms.
- CircuitPython HID is 6KRO.
- Long macros can delay event handling. Scanning continues in the tick ISR; the 128-event queue resyncs on overflow.
- The OLED is optional. If it is missing or fails to initialize, the pad still works over USB.
