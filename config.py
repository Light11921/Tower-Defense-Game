# -- the screen size where the game would show
screen_width = 960
screen_height = 540

# -- the actual dimeniosn of the game
width_act = 960 * 6
height_act = 540 * 6

FPS = 100

# -- the dimesion of the hud
tiles = 30  # -- It is the sall block which divided the eniter screen in block of dimension 30x30 for now it is for grasses
hud_h = 100

DEBUG = False

# here view_w,view_h are the dimesions of the game visble on the window currently
# -- world_w,world_h are the dimesins of the whole game where everthing is build

# i might change the cost according to the real play
TOWERS = {
    "cannon": {
        "w": 2,
        "h": 2,
        "cost": 100,
        "damage": 10,
        "range": 6,
        "rate": 1.0,
        "hp": 80,
    },
    "arcane": {
        "w": 2,
        "h": 2,
        "cost": 150,
        "damage": 12,
        "range": 8,
        "rate": 1.5,
        "hp": 40,
    },
    "fire": {
        "w": 2,
        "h": 2,
        "cost": 300,
        "damage": 15,
        "range": 8,
        "rate": 2,
        "hp": 20,
    },
    "ice": {"w": 2, "h": 2, "cost": 300, "damage": 15, "range": 8, "rate": 2, "hp": 20},
}

start_money = 1000
start_land = 1000
start_radius = (16, 9)
castle_hp = 500  # -- hp of the castle
castle_heal = 150  # -- heals on the bs hp

waveland = 300  # the amount of tiles you get to extend the boudnary
expand_amount = 5
moneykill = (
    1000  # -- amount of moeny you get after each round i have to make it per kills
)
portal_min = 8  # -- min distnace that a portal can be from the boudany
portal_max = 12  # -- max distance that a portal can be from the boundary
aggro_tile = 8  # --  enmeny charges to the towers

sell_refund = 0.6
upgrade_cost_factor = 0.75
max_level = 3

# -- dictionary for the info of the enemies
ENEMIES = {
    "grunt": {
        "hp": 30,
        "speed": 40,
        "size": 2,
        "damage": 8,
        "attack_rate": 1.0,
        "reward": 10,
    },
    "fast": {
        "hp": 20,
        "speed": 60,
        "size": 2,
        "damage": 6,
        "attack_rate": 2.0,
        "reward": 20,
    },
    "tank": {
        "hp": 70,
        "speed": 30,
        "size": 3,
        "damage": 9,
        "attack_rate": 1.0,
        "reward": 15,
    },
    "boss": {
        "hp": 30,
        "speed": 40,
        "size": 5,
        "damage": 8,
        "attack_rate": 1.0,
        "reward": 10,
    },
}

tap_threshold = (
    12  # -- it is threshold for the distinction between what is a tap or a scroll
)
