try:
    from supervisor import ticks_diff, ticks_ms
except ImportError:
    import time

    _HALF = 0x10000000
    _MASK = 2 * _HALF - 1

    def ticks_ms():
        return int(time.monotonic() * 1000) & _MASK

    def ticks_diff(a, b):
        return ((a - b + _HALF) & _MASK) - _HALF
