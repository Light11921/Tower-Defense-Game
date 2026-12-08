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

TOWERS = {
    "cannon" : {"w":2,"h":2,"cost": 100,"damage":10,"range":6,"rate": 1.0,"hp": 80}
}

waveland = 300
moneykill = 1000

ENEMIES = {
    "grunt": {"hp":30,"speed": 40,"size": 1,"damage":8,"attack_rate":1.0,"reward":10}

}

aggro_tile = 8
castle_hp = 500
portal_min = 8
portal_max = 12



















