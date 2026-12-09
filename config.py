import pygame 
import math
import random

screen_width = 960 
screen_height = 540
width_act = 960*6
height_act = 540*6
FPS = 60
tiles = 30 # -- It is the sall block which divided the eniter screen in block of dimension 30x30 for now it is for grasses 
hud_h = 60


#here view_w,view_h are the dimesions of the game visble on the window currently
#-- world_w,world_h are the dimesins of the whole game where everthing is build 

#i might change the cost according to the real play
TOWERS = {
    "cannon" : {"w":2,"h":2,"cost": 100,"damage":10,"range":6,"rate": 1.0,"hp": 80},
    "arcane" : {"w":2,"h":2,"cost": 150,"damage":12,"range":8,"rate": 1.5,"hp": 40},
    "fire" : {"w":2,"h":2,"cost": 300,"damage":15,"range":8,"rate": 2,"hp": 20},
    "ice": {"w":2,"h":2,"cost": 300,"damage":15,"range":8,"rate": 2,"hp": 20}
}

waveland = 300
moneykill = 1000

ENEMIES = {
    "grunt": {"hp":30,"speed": 40,"size": 2,"damage":8,"attack_rate":1.0,"reward":10},
    "fast" : {"hp":20,"speed": 60,"size": 1,"damage":6,"attack_rate":2.0,"reward":20},
    "tank" : {"hp":70,"speed": 30,"size": 3,"damage":9,"attack_rate":1.0,"reward":15},
    "boss" : {"hp":30,"speed": 40,"size": 2,"damage":8,"attack_rate":1.0,"reward":10}
}

aggro_tile = 8
castle_hp = 500
portal_min = 8
portal_max = 12



















