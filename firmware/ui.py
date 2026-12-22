import board
import busio
import displayio
import terminalio

from ticks import ticks_diff

REFRESH_MS = 500


class UI:
    def __init__(self):
        self.ok = False
        self.dirty = False
        self.last = 0
        self.display = None
        self.label = None
        try:
            import adafruit_displayio_ssd1306
            import i2cdisplaybus
            from adafruit_display_text import bitmap_label

            i2c = busio.I2C(board.SCL, board.SDA, frequency=400000)
            display = None
            for address in (0x3C, 0x3D):
                try:
                    display_bus = i2cdisplaybus.I2CDisplayBus(i2c, device_address=address)
                    display = adafruit_displayio_ssd1306.SSD1306(
                        display_bus, width=128, height=32
                    )
                    break
                except Exception:
                    continue
            if display is None:
                raise RuntimeError("no SSD1306 at 0x3C or 0x3D")

            display.auto_refresh = False
            label = bitmap_label.Label(
                terminalio.FONT, text="", color=0xFFFFFF, line_spacing=0.9
            )
            label.x = 0
            label.y = 0
            group = displayio.Group()
            group.append(label)
            display.root_group = group
            self.display = display
            self.label = label
            self.ok = True
        except Exception as exc:
            print("display unavailable:", exc)

    def set_mode(self, mode):
        if not self.ok:
            return
        row0 = "".join(text.ljust(5) for text in mode.labels[:4])
        row1 = "".join(text.ljust(5) for text in mode.labels[4:])
        self.label.text = f"{mode.name}\n{row0}\n{row1}\n{mode.hint}"
        self.dirty = True

    def tick(self, now):
        if not self.ok or not self.dirty:
            return
        if ticks_diff(now, self.last) < REFRESH_MS:
            return
        try:
            # A full 128x32 frame blocks for about 10 ms at 400 kHz.
            self.display.refresh()
            self.last = now
            self.dirty = False
        except Exception:
            self.ok = False
