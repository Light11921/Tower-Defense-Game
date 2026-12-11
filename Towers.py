import config


class Tower:
    def __init__(self, kind, col, row):
        stats = config.TOWERS[kind]
        self.kind = kind
        self.col, self.row = col, row
        self.w, self.h = stats["w"], stats["h"]
        self.damage = stats["damage"]
        self.range = stats["range"]
        self.hp = stats["hp"]
        self.max_hp = self.hp
        self.rate = stats["rate"]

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
