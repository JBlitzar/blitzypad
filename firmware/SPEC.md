# Firmware spec: Blitzypad v2

Status: draft for review. Target: Seeed XIAO RP2040 running CircuitPython.

## 1. Scope

Build a CircuitPython HID firmware for the v2 board:

- 4x4 diode matrix with 8 key switches and two rotary encoders whose A, B, and push contacts are also matrix contacts.
- 128x32 SSD1306 OLED on I2C.
- USB HID keyboard and consumer control.
- Mode and action model with an OLED status display.

This replaces the current firmware. `firmware/code.py` is a stub, so `firmware/main.py` never runs. `main.py` is also wired for the old direct-GPIO board (5 keys, 1 encoder, 128x64 OLED) and does not scan a matrix. Keep `main.py` as reference until the new app is verified, then delete it.

Non-goals: RGB LEDs (none on v2), battery, wireless, mass-storage behavior.

## 2. Hardware interface

### 2.1 Pin map

| Function | CircuitPython pin | GPIO | XIAO pin |
|---|---|---|---|
| COL0 | `board.A0` / `board.D0` | 26 | P0 |
| COL1 | `board.A1` / `board.D1` | 27 | P1 |
| COL2 | `board.A2` / `board.D2` | 28 | P2 |
| COL3 | `board.A3` / `board.D3` | 29 | P3 |
| ROW0 | `board.D10` / `board.MOSI` | 3 | P10 |
| ROW1 | `board.D9` / `board.MISO` | 4 | P9 |
| ROW2 | `board.D8` / `board.SCK` | 2 | P8 |
| ROW3 | `board.D7` / `board.RX` | 1 | P7 |
| OLED SDA | `board.SDA` / `board.D4` | 6 | P4 |
| OLED SCL | `board.SCL` / `board.D5` | 7 | P5 |

GPIO0 (`board.D6` / TX) is unused.

### 2.2 Matrix contacts

Key number in `keypad.KeyMatrix` is `row * 4 + col`, with the rows and columns ordered as above.

| Logical input | Switch | Row, col | Diode |
|---|---|---|---|
| K0 | SW14 | ROW2, COL0 | D22 |
| K1 | SW15 | ROW2, COL1 | D23 |
| K2 | SW16 | ROW2, COL2 | D24 |
| K3 | SW17 | ROW2, COL3 | D25 |
| K4 | SW18 | ROW3, COL0 | D26 |
| K5 | SW19 | ROW3, COL1 | D27 |
| K6 | SW23 | ROW3, COL2 | D28 |
| K7 | SW24 | ROW3, COL3 | D29 |
| ENC1_A | SW9 A | ROW0, COL0 | D11 |
| ENC1_B | SW9 B | ROW0, COL1 | D12 |
| ENC1_PUSH | SW9 S1/S2 | ROW0, COL2 | D13 |
| ENC2_A | SW21 A | ROW1, COL0 | D18 |
| ENC2_B | SW21 B | ROW1, COL1 | D17 |
| ENC2_PUSH | SW21 S1/S2 | ROW0, COL3 | D19 |

Notes:

- Diodes are COL2ROW: anode on the column, cathode toward the row. Use `columns_to_anodes=True`.
- ROW0 and ROW1 are encoder commons, not spare key rows.
- ENC2_PUSH is on ROW0, not ROW1. This is intentional as drawn. Firmware must use this table, not assume one row per encoder.
- The second encoder's pushbutton shares ROW0 with ENC1's contacts. No ghosting occurs because each contact has its own diode.

### 2.3 OLED

- SSD1306, 128x32, address 0x3C (try 0x3D if init fails).
- SDA GPIO6, SCL GPIO7, 400 kHz.
- No reset pin.

## 3. Scanning

Use `keypad.KeyMatrix` for native tick-driven scanning:

```python
from keypad import KeyMatrix

matrix = KeyMatrix(
    row_pins=(board.D10, board.D9, board.D8, board.D7),
    column_pins=(board.A0, board.A1, board.A2, board.A3),
    columns_to_anodes=True,
    interval=0.001,
    max_events=128,
    debounce_threshold=1,
)
```

- `interval=0.001` (one full scan per 1 kHz supervisor tick). The `keypad` interval is tick-quantized (`interval_ticks = interval * 1024`); values below 0.001 truncate to 0 and still scan once per tick, so 0.0005 does not increase the rate.
- `debounce_threshold=1` keeps the events raw; debounce per input class in software.
- Drain `matrix.events` every loop and process events in timestamp order.
- Feed each A/B transition to the decoder immediately. Do not collapse a batch of events into the final matrix state before decoding, or quadrature states are lost.
- On `matrix.events.overflowed`, call `matrix.events.clear()` and then `matrix.reset()`, which re-emits presses for contacts that are still closed, then resync the logical state. Log the overflow.

Why native scanning: the encoder contacts are only visible when their row is scanned, so the scan cadence directly limits encoder resolution. `keypad` is native C rather than a Python loop, which removes most per-scan overhead. On RP2040, `keypad_tick()` runs from the 1 kHz supervisor tick alarm (`supervisor_tick` is called by the alarm callback in `ports/raspberrypi/supervisor/port.c`), not from the VM background-task hook. Scans therefore continue during a blocking I2C transfer such as an OLED refresh. The main loop still cannot process events until the blocking call returns; a 10 ms refresh queues about ten scans, well under the 128-event queue. A long block can delay handling and overflow the queue, which the loop resyncs. It does not stop the scanner.

Debounce:

- Keys and pushbuttons: accept a new state after it has been stable for 8 ms.
- Encoder A/B: no debounce. The decoder ignores invalid transitions, and bounce on one contact produces one step forward then one back, which cancels.
- Pushbuttons: 8 ms, then press or release the mapped action.

## 4. Logical inputs and encoders

The 14 logical inputs are listed in section 2.2. Keys and pushbuttons are simple on/off inputs. Each encoder is a quadrature pair:

- ENC1: A = ROW0/COL0, B = ROW0/COL1.
- ENC2: A = ROW1/COL0, B = ROW1/COL1.

Decoder:

- `state = (a << 1) | b`, with closed = 1.
- Use the transition table from the current `main.py` (`00->01->11->10->00` is +1, the reverse is -1).
- `steps_per_detent=2` per encoder; make it a constant and tune against the actual part (EC11E).
- `update(a, b)` returns -1, 0, or +1. Call it on every A/B change in event order.
- Initialize from the first observed state. Never emit a detent at boot.
- Provide `INVERT_ENC1` and `INVERT_ENC2` constants to swap A/B if the physical direction is reversed.
- The pushbutton is an ordinary key action. It does not use the decoder.

## 5. Actions, modes, HID

### 5.1 Actions

Replace the current `InputAction.perform(..., btn_value)` contract with three explicit operations:

- `press()` for key-down.
- `release()` for key-up.
- `trigger()` for one-shot events such as encoder detents and consumer codes.

Action types:

- Keycode: press on key-down, release on key-up.
- Shortcut (list of keycodes): press all on key-down, release all on key-up.
- Consumer control: send once on press or detent.
- Macro: type on press or detent.
- Callback: run on press or detent.

### 5.2 Modes

A mode maps the 14 logical inputs to actions:

```python
Mode(
    name,
    keys=(K0, K1, K2, K3, K4, K5, K6, K7),
    enc1_ccw, enc1_cw, enc1_push,
    enc2_ccw, enc2_cw, enc2_push,
)
```

Mode switching:

- Hold both encoder pushbuttons for 500 ms to cycle to the next mode.
- Latch the gesture until both buttons are released.
- While both are down, suppress the individual push actions.
- This avoids sacrificing a key and makes accidental mode changes unlikely.

Default modes: Nav (default), Media, Coding, Blender, Figma, Null. Nav should be fully specified in `keymaps.py`; the others are data tables ported from the current `MAPS`, extended from 6 to 12 actions.

Nav mode:

| Input | Action |
|---|---|
| K0 | Up arrow |
| K1 | Right arrow |
| K2 | Left arrow |
| K3 | Down arrow |
| K4 | Home |
| K5 | End |
| K6 | Page Up |
| K7 | Page Down |
| ENC1 CCW / CW | Volume down / up |
| ENC1 push | Mute |
| ENC2 CCW / CW | Option+Left / Option+Right (word navigation on macOS) |
| ENC2 push | Play/Pause |

The current modes use macOS modifiers (`OPTION`, `COMMAND`). Keep that for the main profile; a Windows/Linux profile can replace them with `CONTROL` and `GUI`.

Null mode maps every input to a no-op. It is useful as a lock state.

### 5.3 HID

- `boot.py` calls `usb_hid.enable((Keyboard, ConsumerControl))`. Keep CIRCUITPY enabled during development.
- `Keyboard` is 6KRO. A mode that presses more than six keycodes will drop keys. This is a HID limit, not a matrix limit.
- Macros use `KeyboardLayoutUS`.
- Do not block the main loop with `time.sleep`. Macros may block briefly while typing; the keypad queue buffers events.

## 6. OLED UI

- Use `displayio.I2CDisplay` plus `adafruit_displayio_ssd1306.SSD1306(width=128, height=32)`.
- Build a `displayio.Group` with:
  - row 0: mode name;
  - rows 1-2: a 4x2 legend of the eight key labels;
  - row 3: encoder hints (for example `E1 vol   E2 word`).
- Update only when the mode or a label changes, and at most 2 Hz. A full 128x32 frame over 400 kHz I2C is about 10 ms of blocking transfer. The tick ISR keeps scanning during the transfer, but the main loop cannot process events until it returns. At 10 Hz that delays handling 10 percent of the time; the 128-event queue absorbs a 10 ms block. Prefer on-change updates.
- Wrap init and writes in try/except. If the display is missing or fails, log it and run HID-only.

## 7. Main loop

```
init matrix, HID, display
drain events
wait up to 1 s for all contacts to be released
loop:
    for event in matrix.events, in order:
        map (row, col) to logical input
        if encoder contact:
            decoder.update(...)
            if detent: trigger encoder action
        elif key or push:
            debounce
            on change: press/release action
    check both-push mode gesture
    if display dirty and 100 ms elapsed: refresh
```

Startup rule: ignore any contact that is already closed at boot until it has been released. Booting with a key held must not produce a phantom press.

## 8. Files and dependencies

| File | Purpose |
|---|---|
| `code.py` | Entry point; imports `app` and calls `app.main()`. |
| `app.py` | Main loop, mode state, mode-switch gesture. |
| `matrix_config.py` | Pins, logical map, debounce and scan constants. |
| `encoders.py` | Quadrature decoder. |
| `actions.py` | Action types and HID wrapper. |
| `keymaps.py` | Mode tables. |
| `ui.py` | OLED layout and refresh. |
| `boot.py` | HID device enable. |

Dependencies, installed under `lib/` on the board:

- `adafruit_hid`
- `adafruit_display_text`
- `adafruit_displayio_ssd1306`
- `i2cdisplaybus` (or use `displayio.I2CDisplay` and drop it)

Delete the empty `firmware/adafruit_hid/` directory. If copied to the board root it shadows the real library. `kmk/` and `neopixel.py` are unused by this design; do not deploy them. Keep each module under roughly 200 lines.

## 9. Bring-up and acceptance tests

1. Matrix test: print the logical input for every contact. Verify all 14, including both encoder A/B pairs and both pushes.
2. Encoder test: one full revolution produces the datasheet detent count for the fitted part, direction is consistent, and a fast turn at 5 rev/s loses no steps.
3. Ghost test: hold all eight keys. The matrix layer reports all eight, even though HID may report only six.
4. HID test: every action in every mode produces the intended host output.
5. OLED test: mode name and legend update; removing the display does not break HID.
6. Boot test: hold a key during reset. No phantom press; the key works after release and re-press.
7. Interference test: turn both encoders while holding keys. No phantom keys and no missed detents.
8. Blocking test: turn an encoder while the OLED refreshes. No missed detents. If steps are lost, reduce the refresh rate or refresh only on mode changes.

## 10. Decisions to confirm

- Keymap content and the mode set. The architecture is independent of the tables.
- Mode gesture (both encoder pushes for 500 ms).
- Encoder part and `steps_per_detent`. The README says EC12E, the PCB footprint is EC11E-Switch, and the detent and pulse counts differ between variants. Confirm the fitted part and its datasheet before tuning.
- OLED content and refresh rate.
- Custom app versus KMK. This spec assumes custom. KMK's encoder module reads dedicated pins, so matrixed encoder contacts would need a custom KMK module anyway.

Pin map is from the current schematic. Re-check it if the schematic changes.

## 11. Stack alternatives

CircuitPython with `keypad` (this spec):

- Fastest path. No C toolchain, live REPL, easy keymap edits.
- Native C scanning with correct diode-orientation support; the scan logic is sound for this board.
- Latency risk: the 1 kHz tick ISR keeps scanning during blocking calls, but the main loop cannot process events until the call returns. The event queue absorbs short blocks; overflow triggers resync. A quadrature state that changes twice between 1 ms scans is still lost, regardless of blocking.
- 6KRO HID, no VIA/Vial, garbage collection pauses possible.

QMK on RP2040:

- Deterministic scan loop, layers, macros, VIA/Vial, mature USB HID, no garbage collector.
- No official XIAO RP2040 board in QMK mainline; you need a custom board or a community port. Community QMK ports for the XIAO RP2040 exist.
- The matrixed encoders still need a custom decoder driven from matrix state. QMK's encoder module expects dedicated pins. QMK's matrix scan is also main-loop or timer driven, so scan rate and blocking still matter, but you control them.
- Cost: board port, C build and debug, and a rewrite of the mode and OLED code into QMK layers and modules.

Pico SDK plus TinyUSB:

- Maximum control, no framework constraints.
- Most work: USB HID descriptors, matrix scan, debounce, encoder decoding, OLED driver, keymap engine. Not justified for an 8-key pad unless the goal is to learn the stack.

Bare-metal C from scratch is not recommended for this board. The work is large and QMK already covers the hard parts.

Recommendation: use CircuitPython for bring-up and the first working pad. Port to QMK only if you hit missed detents under load, need NKRO or VIA, or want a daily driver with layers. For 8 keys and 2 encoders, the CircuitPython design is adequate, and the matrix and scan logic are already correct.
