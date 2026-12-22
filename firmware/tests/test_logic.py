import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from encoders import QuadratureDecoder
from input_state import DebouncedContact


def test_encoder_forward_detents():
    decoder = QuadratureDecoder(2)
    decoder.reset(0, 0)
    sequence = [(0, 1), (1, 1), (1, 0), (0, 0)]
    assert [decoder.update(a, b) for a, b in sequence] == [0, 1, 0, 1]


def test_encoder_reverse_detents():
    decoder = QuadratureDecoder(2)
    decoder.reset(0, 0)
    sequence = [(1, 0), (1, 1), (0, 1), (0, 0)]
    assert [decoder.update(a, b) for a, b in sequence] == [0, -1, 0, -1]


def test_encoder_bounce_cancels():
    decoder = QuadratureDecoder(2)
    decoder.reset(0, 0)
    sequence = [(0, 1), (0, 0), (0, 1), (1, 1), (1, 0), (0, 0)]
    assert [decoder.update(a, b) for a, b in sequence] == [0, 0, 0, 1, 0, 1]


def test_debounce_slow_press():
    contact = DebouncedContact("K0", 8)
    assert contact.update(0, True) is None
    assert contact.advance(7) is None
    assert contact.advance(8) is True
    assert contact.advance(20) is None
    assert contact.update(30, False) is None
    assert contact.advance(37) is None
    assert contact.advance(38) is False


def test_debounce_queued_tap_survives():
    contact = DebouncedContact("K0", 8)
    assert contact.update(0, True) is None
    assert contact.update(10, False) is True
    assert contact.advance(17) is None
    assert contact.advance(18) is False


def test_debounce_fast_tap_filtered():
    contact = DebouncedContact("K0", 8)
    assert contact.update(0, True) is None
    assert contact.update(5, False) is None
    assert contact.advance(20) is None


if __name__ == "__main__":
    for name, value in sorted(globals().items()):
        if name.startswith("test_"):
            value()
            print("ok", name)
