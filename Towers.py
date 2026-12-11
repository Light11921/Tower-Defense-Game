import config


class Tower:
    def __init__(self, kind, col, row):
        stats = config.TOWERS[kind]
        self.kind = kind
        self.col, self.row = col, row
        self.w, self.h = stats["w"], stats["h"]
        self.level = 1
        self.damage = stats["damage"]
        self.range = stats["range"]
        self.hp = stats["hp"]
        self.max_hp = self.hp
        self.rate = stats["rate"]
        self.invested = stats["cost"]
        self.cooldown = 0.0

    def tiles(self):
        return [
            (self.col + dx, self.row + dy)
            for dx in range(self.w)
            for dy in range(self.h)
        ]

    def center(self, tile_size):
        return (
            (self.col + self.w / 2) * tile_size,
            (self.row + self.h / 2) * tile_size,
        )

    # ---- upgrade and sell
    def can_upgrade(self):
        return self.level < config.max_level

    def upgrade_cost(self):
        base = config.TOWERS[self.kind]["cost"]
        return int(base * config.upgrade_cost_factor * self.level)

    def upgrade(self):
        self.invested += self.upgrade_cost()
        self.level += 1
        self.damage = round(self.damage * 1.35)
        self.range += 0.5
        self.rate = max(0.2, self.rate * 0.9)
        self.max_hp = round(self.max_hp * 1.25)
        self.hp = self.max_hp  # an upgrade also repairs the tower

    def sell_value(self):
        return int(self.invested * config.sell_refund)
