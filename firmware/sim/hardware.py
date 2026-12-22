"""Logic-level models of the switches, matrix, and quadrature rotaries.

Nothing here imports firmware code. fakes.py connects these models to the
firmware's board, keypad, and time modules.
"""

from heapq import heappop, heappush


class SimulationDone(BaseException):
    """Ends App.run() when the virtual clock reaches the scenario deadline."""


class Clock:
    def __init__(self, world, step_ms=0.1):
        self.world = world
        self.now_ms = 0.0
        self.end_ms = None
        self.step_ms = step_ms

    def sleep(self, seconds):
        self.advance_to(self.now_ms + seconds * 1000.0)

    def advance_to(self, target_ms):
        while self.now_ms < target_ms:
            self.now_ms = min(target_ms, self.now_ms + self.step_ms)
            self.world.tick(self.now_ms)
            if self.end_ms is not None and self.now_ms >= self.end_ms:
                raise SimulationDone

    def ticks_ms(self):
        return int(self.now_ms)


class Switch:
    def __init__(self, name, row, col):
        self.name = name
        self.row = row
        self.col = col
        self.closed = False


class World:
    def __init__(self):
        self.clock = None
        self.switches = {}
        self.positions = {}
        self.matrices = []
        self.pending = []
        self._sequence = 0

    def add_switch(self, name, row, col):
        if name in self.switches:
            raise ValueError(f"duplicate switch {name}")
        switch = Switch(name, row, col)
        self.switches[name] = switch
        self.positions.setdefault((row, col), []).append(switch)
        return switch

    def connected(self, row, col):
        return any(switch.closed for switch in self.positions.get((row, col), ()))

    def set(self, name, closed):
        self.switches[name].closed = closed

    def schedule(self, at_ms, action):
        heappush(self.pending, (at_ms, self._sequence, action))
        self._sequence += 1

    def tick(self, now_ms):
        while self.pending and self.pending[0][0] <= now_ms:
            _, _, action = heappop(self.pending)
            action()
        for matrix in self.matrices:
            matrix.scan(now_ms)


class Rotary:
    """An ideal quadrature pair whose A and B contacts sit in the matrix.

    The forward sequence 00 -> 01 -> 11 -> 10 matches QuadratureDecoder.
    """

    NEXT = {0b00: 0b01, 0b01: 0b11, 0b11: 0b10, 0b10: 0b00}
    PREV = {state: previous for previous, state in NEXT.items()}

    def __init__(self, world, a_name, b_name, step_ms=5):
        self.world = world
        self.a = world.switches[a_name]
        self.b = world.switches[b_name]
        self.state = 0b00
        self.step_ms = step_ms
        self._apply()

    def _apply(self):
        self.a.closed = bool(self.state & 0b10)
        self.b.closed = bool(self.state & 0b01)

    def reset(self):
        self.state = 0b00
        self._apply()

    def _step(self, forward):
        table = self.NEXT if forward else self.PREV
        self.state = table[self.state]
        self._apply()

    def turn(self, detents):
        if not detents:
            return
        start = self.world.clock.now_ms
        forward = detents > 0
        for index in range(abs(detents) * 2):
            at = start + (index + 1) * self.step_ms
            self.world.schedule(at, lambda forward=forward: self._step(forward))
