class Portal:
    def __init__(self, x, y, kinds, open_time=2.0, interval=0.6):
        # stats = config.ENEMIES[kind]
        self.x, self.y = x, y
        self.kinds = list(kinds)

        self.open_time = open_time
        self.interval = interval

        self.age = 0.0
        self.timer = 0.0

    @property
    def opening(self):
        return self.age < self.open_time

    @property
    def done(self):
        return not self.kinds

    def update(self, dt):
        self.age += dt

        if self.opening or self.done:
            return None
        self.timer -= dt

        if self.timer <= 0:
            self.timer = self.interval
            return self.kinds.pop()
        return None
