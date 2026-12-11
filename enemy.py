import math

import config


class Enemy:
    def __init__(self, kind, x, y):
        stats = config.ENEMIES[kind]
        self.kind = kind  # there are several kind of enemy
        self.x, self.y = x, y
        # stats section
        self.hp = stats["hp"]
        self.speed = stats["speed"]
        self.damage = stats["damage"]
        self.cooldown = 0.0
        self.attack_rate = stats["attack_rate"]
        self.max_hp = self.hp

    def update(self, dt, target):

        dx, dy = target[0] - self.x, target[1] - self.y

        dist = math.hypot(dx, dy)

        if dist > 0:
            step = min(self.speed * dt, dist)
            self.x += dx / dist * step
            self.y += dy / dist * step

    def distance_to(self, target):
        return math.hypot(target[0] - self.x, target[1] - self.y)
