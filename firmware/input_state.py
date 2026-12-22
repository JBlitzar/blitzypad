from ticks import ticks_diff


class DebouncedContact:
    def __init__(self, name, debounce_ms):
        self.name = name
        self.debounce_ms = debounce_ms
        self.raw = False
        self.stable = False
        self.since = 0

    def seed(self, pressed, now):
        self.raw = pressed
        self.stable = pressed
        self.since = now

    def advance(self, now):
        if self.raw != self.stable and ticks_diff(now, self.since) >= self.debounce_ms:
            self.stable = self.raw
            return self.stable
        return None

    def update(self, now, pressed):
        # Accept a pending change that occurred before this new edge, so a
        # press/release pair queued during a blocking call is not collapsed.
        changed = self.advance(now)
        if pressed != self.raw:
            self.raw = pressed
            self.since = now
        return changed
