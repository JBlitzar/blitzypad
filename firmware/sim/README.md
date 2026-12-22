# Headless system harness

Runs the real firmware modules against a virtual clock and a logic-level model of the board. No GUI, no hardware, no USB stack.

## Run

From the repository root:

```bash
uv run --no-project python firmware/sim/run.py
```

Exit code is 0 when every scenario passes and 1 otherwise. `python -m unittest` also works from this directory.

## What it models

- Ideal normally-open switches in a 4x4 COL2ROW matrix.
- Uniform diodes: a closed contact connects its column to its row, with no reverse conduction and no ghosting.
- Two quadrature rotaries with A, B, and push contacts in the matrix. A/B are modeled as independent row/column switches; with ideal diodes that gives the same scan result as their shared common row.
- The `keypad.KeyMatrix` event model: 1 ms scan, one-scan debounce, fixed event queue, overflow flag.
- The real RP2040 scan source: `keypad_tick()` runs from the 1 kHz supervisor tick alarm, so the scanner keeps running during blocking I2C. The harness scans during the modeled 10 ms OLED refresh.
- The firmware's 8 ms contact debounce, encoder decoding, mode chord, and HID actions.
- A 128x32 SSD1306 whose refresh blocks for 10 ms, with captured text frames.
- USB HID reports, captured as symbolic key, consumer, and layout writes.

## What it does not model

- Electrical behavior: diode drops, pull-ups, noise, a reversed diode, or ghosting through multiple contacts. Each contact is modeled independently, so those paths are not represented.
- The encoder shared common as an explicit node, or whether a diode sits before or after its switch. Both are series paths here, so the logical result is the same.
- The C implementation of `keypad`, PIO, GPIO, or the USB stack. The `keypad` model mirrors the observed C behavior, but it is a model.
- Interrupt preemption, keypad lock contention, or GC pauses. The scanner is a virtual-clock model, not an ISR.
- Adafruit HID byte reports or USB timing. Actions are recorded as symbolic codes.
- Real I2C traffic or OLED font rendering. Only frame text and refresh timing are captured.
- Physical key positions and encoder direction. Those still need a board check.

## Scenarios

`test_system.py` covers boot HID setup, the schematic matrix table, NAV keys and encoder push, mode chords and push suppression, both encoder directions, a key tap and encoder detent inside the OLED refresh window, the full six-mode cycle, debounced bounce, queue overflow resync, missing display, and the CODING macros.
