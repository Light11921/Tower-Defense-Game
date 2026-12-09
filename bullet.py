import math

 
 
class Bullet:
    """A shot that chases one enemy. x, y are world pixels."""
 
    def __init__(self, kind, x, y, target, damage, speed=500):
        self.kind = kind            # tower kind, used to pick the image and later for stats
        self.x, self.y = x, y
        self.target = target        # the Enemy it chases
        self.damage = damage
        self.speed = speed          # pixels per second
        self.hit = False
 
    def update(self, dt):
        dx, dy = self.target.x - self.x, self.target.y - self.y
        dist = math.hypot(dx, dy)
        step = self.speed * dt
        if dist <= step:
            self.hit = True         # arrived this frame
        else:
            self.x += dx / dist * step
            self.y += dy / dist * step





