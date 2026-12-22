_TRANSITIONS = {
    (0b00, 0b01): 1,
    (0b01, 0b11): 1,
    (0b11, 0b10): 1,
    (0b10, 0b00): 1,
    (0b00, 0b10): -1,
    (0b10, 0b11): -1,
    (0b11, 0b01): -1,
    (0b01, 0b00): -1,
}


class QuadratureDecoder:
    def __init__(self, steps_per_detent=2, swap=False):
        self.steps_per_detent = steps_per_detent
        self.swap = swap
        self.state = 0
        self.accum = 0

    def reset(self, a, b):
        if self.swap:
            a, b = b, a
        self.state = (a << 1) | b
        self.accum = 0

    def update(self, a, b):
        if self.swap:
            a, b = b, a
        state = (a << 1) | b
        if state == self.state:
            return 0
        step = _TRANSITIONS.get((self.state, state), 0)
        self.state = state
        self.accum += step
        if self.accum >= self.steps_per_detent:
            self.accum = 0
            return 1
        if self.accum <= -self.steps_per_detent:
            self.accum = 0
            return -1
        return 0
