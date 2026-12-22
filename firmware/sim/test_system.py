import importlib
import unittest

from harness import codes, create_sim


def frame_modes(frames):
    return [text.split("\n", 1)[0] for _, text in frames]


def chord(sim, at):
    sim.at(at, lambda: sim.press("ENC1_PUSH"))
    sim.at(at, lambda: sim.press("ENC2_PUSH"))
    sim.at(at + 600, lambda: sim.release("ENC1_PUSH"))
    sim.at(at + 600, lambda: sim.release("ENC2_PUSH"))


class BlitzypadSystemTests(unittest.TestCase):
    def test_boot_enables_keyboard_and_consumer(self):
        sim = create_sim()
        import boot
        import usb_hid

        importlib.reload(boot)
        self.assertEqual(
            sim.enabled_devices,
            (usb_hid.Device.KEYBOARD, usb_hid.Device.CONSUMER_CONTROL),
        )

    def test_matrix_table_matches_schematic(self):
        create_sim()
        from matrix_config import COLS, LOGICAL

        # Derived from the U1 pin nets and D11/D12/D13/D17/D18/D19/D22-D29.
        # ENC2 push returns on R1C while its A/B contacts share R2C.
        expected = {
            (0, 0): "ENC1_A",
            (0, 1): "ENC1_B",
            (0, 2): "ENC1_PUSH",
            (0, 3): "ENC2_PUSH",
            (1, 0): "ENC2_A",
            (1, 1): "ENC2_B",
            (2, 0): "K0",
            (2, 1): "K1",
            (2, 2): "K2",
            (2, 3): "K3",
            (3, 0): "K4",
            (3, 1): "K5",
            (3, 2): "K6",
            (3, 3): "K7",
        }
        actual = {
            divmod(index, len(COLS)): name
            for index, name in enumerate(LOGICAL)
            if name is not None
        }
        self.assertEqual(actual, expected)

    def test_nav_keys_push_and_oled(self):
        sim = create_sim()

        def scenario(s):
            s.tap("K0", 0)
            s.tap("K1", 60)
            s.tap("ENC1_PUSH", 200)

        sim.run(1200, scenario)

        self.assertEqual(sim.app.mode.name, "NAV")
        self.assertEqual(codes(sim.hid.keyboard, "press"), ["UP_ARROW", "RIGHT_ARROW"])
        self.assertEqual(codes(sim.hid.keyboard, "release"), ["UP_ARROW", "RIGHT_ARROW"])
        self.assertEqual(codes(sim.hid.consumer), ["MUTE"])
        self.assertIsNotNone(sim.display)
        self.assertEqual(frame_modes(sim.display.frames), ["NAV"])
        self.assertGreaterEqual(sim.display.frames[0][0], 500)
        self.assertIn("UP", sim.display.frames[0][1])

    def test_tap_inside_oled_refresh(self):
        sim = create_sim()

        # The first NAV frame refreshes at 500 ms and blocks for 10 ms.
        sim.run(700, lambda s: s.tap("K0", 500.5, down_ms=9))

        self.assertEqual(codes(sim.hid.keyboard, "press"), ["UP_ARROW"])
        self.assertEqual(codes(sim.hid.keyboard, "release"), ["UP_ARROW"])
        self.assertEqual(frame_modes(sim.display.frames), ["NAV"])

    def test_encoder_detent_inside_oled_refresh(self):
        sim = create_sim()

        # Both quadrature transitions land inside the same 10 ms refresh.
        sim.run(700, lambda s: s.turn("ENC1", 1, 499))

        self.assertEqual(codes(sim.hid.consumer), ["VOLUME_INCREMENT"])
        self.assertEqual(frame_modes(sim.display.frames), ["NAV"])

    def test_chord_changes_mode_and_suppresses_pushes(self):
        sim = create_sim()

        def scenario(s):
            s.press("ENC1_PUSH")
            s.press("ENC2_PUSH")
            s.at(600, lambda: s.release("ENC1_PUSH"))
            s.at(600, lambda: s.release("ENC2_PUSH"))
            s.tap("ENC2_PUSH", 800)

        sim.run(1500, scenario)

        self.assertEqual(sim.app.mode.name, "MEDIA")
        self.assertEqual(codes(sim.hid.consumer), ["PLAY_PAUSE"])
        self.assertEqual(frame_modes(sim.display.frames), ["NAV", "MEDIA"])

    def test_encoders_step_modes_and_direction(self):
        sim = create_sim()

        def scenario(s):
            s.turn("ENC1", 2, 0)
            s.turn("ENC1", -2, 100)
            s.turn("ENC2", 1, 200)
            s.turn("ENC2", -1, 300)

        sim.run(600, scenario)

        self.assertEqual(
            codes(sim.hid.consumer),
            [
                "VOLUME_INCREMENT",
                "VOLUME_INCREMENT",
                "VOLUME_DECREMENT",
                "VOLUME_DECREMENT",
            ],
        )
        self.assertEqual(
            codes(sim.hid.keyboard, "press"),
            ["OPTION", "RIGHT_ARROW", "OPTION", "LEFT_ARROW"],
        )
        self.assertEqual(
            codes(sim.hid.keyboard, "release"),
            ["RIGHT_ARROW", "OPTION", "LEFT_ARROW", "OPTION"],
        )

    def test_media_keys_send_consumer_codes(self):
        sim = create_sim()

        def scenario(s):
            chord(s, 0)
            s.tap("K0", 700)
            s.tap("K1", 800)
            s.tap("K4", 900)

        sim.run(1100, scenario)

        self.assertEqual(sim.app.mode.name, "MEDIA")
        self.assertEqual(
            codes(sim.hid.consumer),
            ["PLAY_PAUSE", "SCAN_NEXT_TRACK", "VOLUME_INCREMENT"],
        )

    def test_mode_cycle_all_six_modes(self):
        sim = create_sim()

        def scenario(s):
            for at in range(0, 3500, 700):
                chord(s, at)

        sim.run(4000, scenario)

        self.assertEqual(sim.app.mode.name, "NULL")
        self.assertEqual(
            frame_modes(sim.display.frames),
            ["NAV", "MEDIA", "CODE", "BLENDER", "FIGMA", "NULL"],
        )
        times = [stamp for stamp, _ in sim.display.frames]
        self.assertTrue(all(later - earlier >= 500 for earlier, later in zip(times, times[1:])))
        self.assertEqual(sim.hid.consumer, [])
        self.assertEqual(sim.hid.keyboard, [])

    def test_key_bounce_is_filtered(self):
        sim = create_sim()

        def scenario(s):
            s.at(0, lambda: s.press("K0"))
            s.at(2, lambda: s.release("K0"))
            s.at(4, lambda: s.press("K0"))
            s.at(50, lambda: s.release("K0"))

        sim.run(200, scenario)

        self.assertEqual(codes(sim.hid.keyboard, "press"), ["UP_ARROW"])
        self.assertEqual(codes(sim.hid.keyboard, "release"), ["UP_ARROW"])

    def test_overflow_resync_releases_and_recovers(self):
        sim = create_sim()

        def scenario(s):
            s.press("K0")
            s.at(100, lambda: setattr(s.app.matrix.events, "overflowed", True))
            s.at(300, lambda: s.release("K0"))
            s.tap("K1", 400)

        sim.run(800, scenario)

        self.assertIn("UP_ARROW", codes(sim.hid.keyboard, "release"))
        self.assertEqual(
            [code for code in codes(sim.hid.keyboard, "press") if code == "RIGHT_ARROW"],
            ["RIGHT_ARROW"],
        )
        self.assertFalse(sim.app.matrix.events.overflowed)

    def test_missing_display_still_types(self):
        sim = create_sim(display=False)

        sim.run(300, lambda s: s.tap("K0", 0))

        self.assertIsNone(sim.display)
        self.assertFalse(sim.app.ui.ok)
        self.assertEqual(codes(sim.hid.keyboard, "press"), ["UP_ARROW"])

    def test_coding_macros_reach_layout(self):
        sim = create_sim()

        def scenario(s):
            chord(s, 0)
            chord(s, 700)
            s.tap("K0", 1400)
            s.tap("K1", 1500)

        sim.run(1700, scenario)

        self.assertEqual(sim.app.mode.name, "CODE")
        self.assertEqual(len(sim.hid.layout), 2)
        self.assertTrue(sim.hid.layout[0][2].startswith("#include"))
        self.assertTrue(sim.hid.layout[1][2].startswith("for (int"))


if __name__ == "__main__":
    unittest.main()
