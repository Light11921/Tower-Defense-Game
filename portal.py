import config

class Portal:
    def __init__(self,x,y,kind,count,open_time = 2.0,interval = 0.6):
        stats = config.ENEMIES[kind]
        self.x,self.y = x,y
        self.kind = kind
        
        
        
        self.remaining = count
        self.open_time = open_time
        self.interval = interval

        self.age = 0.0
        self.timer = 0.0 

        self.partal = None
        self.wave = 0
        self.wave_active = False
        self.castle_hp = config.castle_hp

    @property
    def opening(self):
        return self.age < self.open_time

    @property
    def done(self):
        return self.remaining <= 0

    def update(self,dt):
        self.age += dt

        if self.opening or self.done:
            return False
        self.timer -= dt

        if self.timer <= 0 :
            self.timer = self.interval
            self.remaining -= 1
            return True
        return False














