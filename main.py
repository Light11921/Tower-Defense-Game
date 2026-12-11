import asyncio
import random

import pygame

import assets
import bullet
import camera
import config
import enemy
import portal
import territory
import towers
import ui
import waves


class Game:
    def __init__(self):
        # all the value should be used from here only as it will be easy and checking scenerio
        self.width = config.screen_width  # width of the screen
        self.height = config.screen_height  # height of the screen
        self.ac_width = config.width_act  # actul world wdith
        self.ac_height = config.height_act  # actual world height
        self.fps = config.FPS  # fps for the game
        self.tiles = (
            config.tiles
        )  # per unit block for the game so to divided it properly
        self.hud_h = (
            config.hud_h
        )  # height for the extra screen or the menu option other than the game
        self.selected_tile = None

        pygame.init()
        self.running = True  # all the events work when it is trure and when its is false then the game stops
        self.screen = pygame.display.set_mode((self.width, self.height + self.hud_h))
        self.view = self.screen.subsurface((0, 0, self.width, self.height))
        self.font = pygame.font.Font(None, 30)
        self.clock = pygame.time.Clock()  # maintain the frame rate trough out the game and also use to decide the enemeis movement it return the time in milisec so divided it by 1000

        self.image = (
            assets.load_images()
        )  # list of all the imgaes just use it like slef.images['name of the file']
        self.sounds = assets.load_sounds()  # -- list of sounds for the game
        self.sound_on = True

        self.bullets = []  # type of bullet

        cols = (
            self.ac_width // self.tiles
        )  # it is dividing the whole in column so 960/60 which is wider
        rows = (
            self.ac_height // self.tiles
        )  # it is dividing the whole in row hr-- horizontal rows
        castle_tile = (
            cols // 2,
            rows // 2,
        )  # the location at which the main base will be located but in terms of the gird
        cx, cy = castle_tile  # location of castle
        self.blocked = [
            (cx - 1, cy - 1),
            (cx, cy - 1),
            (cx, cy),
            (cx - 1, cy),
        ]  # -- this tiles are blocked and only for the castle
        self.land = territory.Territory(castle_tile, (16, 9), cols, rows)

        self.towers = []  # -- all the towers are saved here
        self.occupied = {}  # -- all the tiles which are occupied
        self.selected_kind = "cannon"
        # -- the k is the name of the key-towers and the value is the transform sacle of the image ready as the value
        self.tower_img = {
            k: pygame.transform.scale(
                self.image[k], (s["w"] * self.tiles, s["h"] * self.tiles)
            )
            for k, s in config.TOWERS.items()
        }

        # -- it is for the images in the hud section and make it reactive so that the user can select from it
        self.small_font = pygame.font.Font(None, 22)
        self.menu_imgs = {
            k: pygame.transform.smoothscale(self.image[k], (40, 40))
            for k in config.TOWERS
        }
        self.menu_rect = {}
        x = 15
        for kind in config.TOWERS:
            self.menu_rect[kind] = pygame.Rect(x, self.height + 42, 54, 54)
            x += 62

        self.enemies = []  # -- all the enimeis listu
        self.castle_pos = (
            castle_tile[0] * self.tiles,
            castle_tile[1] * self.tiles,
        )  # -- we are storing it as a pixel value ig not as the tiles value that why we multiply it by tiles agian
        # -- the dic store the value as k-- the name of the enem type and the value are the transform iamges of the enemies
        self.enemy_imgs = {
            k: pygame.transform.scale(
                self.image[k], (s["size"] * self.tiles, s["size"] * self.tiles)
            )
            for k, s in config.ENEMIES.items()
        }

        # money and wave update
        self.money = 1000
        self.wave_won = False  # -- update for the current wave condition
        self.expansion_mode = False  # to start the expansion mode press e
        self.ex_number = 1000

        self.cam = camera.Camera(
            self.width, self.height, self.ac_width, self.ac_height, zoom_min=0.15
        )  # camera function to control zoming and movng the screen

        self.world_bg = ui.build_world(
            self.image, self.ac_width, self.ac_height, self.tiles
        )  # world backgound the green pathes of land

        self.overlay = ui.make_overlay(
            self.image["build_bad"],
            self.land,
            self.ac_width,
            self.ac_height,
            self.tiles,
        )

        self.portal = None
        self.wave = 0
        self.wave_active = False
        self.castle_hp = config.castle_hp

        self.gameover = False
        self.big_font = pygame.font.Font(None, 90)

        self.msg_font = pygame.font.Font(None, 48)
        self.message = ""
        self.message_color = (220, 20, 60)
        self.message_time = 0.0
        self.msg_max = 1.0

    def can_build(self, col, row):
        return (
            self.land.contains(col, row)
            and (col, row) not in self.blocked
            and (col, row) not in self.occupied
        )

    def can_place(self, col, row, w, h):
        return all(
            self.can_build(c, r)
            for c in range(col, col + w)
            for r in range(row, row + h)
        )

    def place(self, kind, col, row):
        s = config.TOWERS[kind]
        if self.money >= s["cost"] and self.can_place(col, row, s["w"], s["h"]):
            t = towers.Tower(kind, col, row)
            self.towers.append(t)
            for tile in t.tiles():
                self.occupied[tile] = t
            self.money -= s["cost"]

    def spawn_point(self):
        L = self.land
        rooms = {
            "top": L.top,
            "bottom": L.rows - 1 - L.bottom,
            "left": L.left,
            "right": L.cols - 1 - L.right,
        }

        sides = [s for s, r in rooms.items() if r >= config.portal_min]

        if not sides:
            sides = [s for s, r in rooms.items() if r >= 1]
        if not sides:
            return None  # the land fills the whole world

        side = random.choice(sides)
        room = rooms[side]
        d = random.randint(min(config.portal_min, room), min(config.portal_max, room))

        if side == "top":
            col, row = random.randint(L.left, L.right), L.top - d
        elif side == "bottom":
            col, row = random.randint(L.left, L.right), L.bottom + d
        elif side == "left":
            col, row = L.left - d, random.randint(L.top, L.bottom)
        else:
            col, row = L.right + d, random.randint(L.top, L.bottom)

        return (col + 0.5) * self.tiles, (row + 0.5) * self.tiles

    def show_message(self, text, color=(235, 235, 235), secounds=3.0):
        self.message = text
        self.message_color = color
        self.message_time = secounds
        self.msg_max = secounds

    def handle_events(self):

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False

            elif self.gameover:
                if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                    self.__init__()

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_e:
                    self.expansion_mode = not self.expansion_mode  # -- the value of self.expansion was false so after not it becomes true
                    # display an entry in the expansion mode

                elif (
                    e.key == pygame.K_n and not self.wave_active
                ):  # -- if presses and n and self active is false defalut so after not it becomes true
                    p = self.spawn_point()
                    if p:
                        self.portal = portal.Portal(
                            p[0], p[1], waves.wave_kind(self.wave)
                        )
                        self.wave_active = True
                        self.show_message(
                            f"Wave  {self.wave + 1} incoming", (250, 205, 60, 2.0)
                        )

                elif e.key == pygame.K_k:
                    self.enemies.clear()

                elif self.expansion_mode:
                    sides = {
                        pygame.K_1: "top",
                        pygame.K_2: "bottom",
                        pygame.K_3: "right",
                        pygame.K_4: "left",
                    }
                    chosen_side = sides.get(e.key)

                    # will have to add a constarint of the expansion wiht money
                    if chosen_side:
                        amount = 5
                        tiles_gained = self.land.gain(chosen_side, amount)

                        if tiles_gained > 0 and self.ex_number >= tiles_gained:
                            self.land.expand(chosen_side, amount)
                            self.ex_number -= tiles_gained

                            self.overlay = ui.make_overlay(
                                self.image["build_bad"],
                                self.land,
                                self.ac_width,
                                self.ac_height,
                                self.tiles,
                            )

                            self.expansion_mode = False

            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if e.pos[1] < self.height:
                    wx, wy = self.cam.screen_world(*e.pos)
                    col, row = int(wx // self.tiles), int(wy // self.tiles)
                    if 0 <= col < self.land.cols and 0 <= row < self.land.rows:
                        self.selected_tile = (col, row)
                        if not self.expansion_mode:
                            self.place(self.selected_kind, col, row)
                else:
                    for kind, r in self.menu_rect.items():
                        if r.collidepoint(e.pos):
                            self.selected_kind = kind

            self.cam.handle_event(e)

    def pick_target(self, en):

        best, best_d = None, config.aggro_tile * self.tiles
        for t in self.towers:
            d = en.distance_to(t.center(self.tiles))
            if d < best_d:
                best, best_d = t, d
        return best

    def destroy_tower(self, t):
        self.towers.remove(t)
        for tile in t.tiles():
            self.occupied.pop(tile, None)

    def update(self, dt):
        self.cam.update(dt)

        self.message_time = max(self.message_time - dt, 0)

        if self.gameover:
            return

        if self.portal:  # -- if self.portal true
            kind = self.portal.update(dt)
            if kind:
                self.enemies.append(enemy.Enemy(kind, self.portal.x, self.portal.y))
            if self.portal.done:
                self.portal = None

        for t in self.towers:
            t.cooldown = max(t.cooldown - dt, 0)
            if t.cooldown > 0:
                continue
            c = t.center(self.tiles)
            target, best = None, t.range * self.tiles

            for en in self.enemies:
                d = en.distance_to(c)
                if d <= best:
                    target, best = en, d
            if target:
                t.cooldown = t.rate
                self.bullets.append(bullet.Bullet(t.kind, c[0], c[1], target, t.damage))
            # enemies move and attack
        for b in self.bullets:
            b.update(dt)
            if b.hit:
                b.target.hp -= b.damage
        self.bullets = [b for b in self.bullets if not b.hit and b.target.hp > 0]

        for en in self.enemies:
            if en.hp <= 0:
                self.money += config.ENEMIES[en.kind]["reward"]
        self.enemies = [en for en in self.enemies if en.hp > 0]

        for en in self.enemies:
            t = self.pick_target(en)
            if t:
                pos = t.center(self.tiles)
                reach = (max(t.w, t.h) / 2 + 1) * self.tiles
            else:
                pos = self.castle_pos
                reach = 1.5 * self.tiles
            if en.distance_to(pos) > reach:
                en.update(dt, pos)
            else:
                en.cooldown -= dt
                if en.cooldown <= 0:
                    en.cooldown = en.attack_rate
                    if t:
                        t.hp -= en.damage
                        if t.hp <= 0:
                            self.destroy_tower(t)
                    else:
                        self.castle_hp -= en.damage

        if self.castle_hp <= 0:
            self.castle_hp = 0
            self.gameover = True

        # -- wave finished: the portal is gone and no enemies are left
        if self.wave_active and not self.portal and not self.enemies:
            self.wave_active = False
            self.wave += 1
            self.show_message(
                f"Wave {self.wave} cleared!    +{config.waveland} land    +{config.moneykill} money",
                (120, 230, 140),
            )

            self.ex_number += config.waveland
            self.money += config.moneykill
            self.castle_hp = config.castle_hp

    def draw(self):
        self.screen.fill((0, 0, 0))
        ui.draw_background(self.cam, self.screen, self.world_bg)
        ui.draw_background(self.cam, self.screen, self.overlay)

        ui.draw_hud(
            self.screen,
            self.font,
            self.height,
            self.width,
            self.hud_h,
            self.money,
            self.ex_number,
            self.wave,
            self.expansion_mode,
            self.castle_hp,
            config.castle_hp,
        )

        ui.draw_bar_tower(
            self.screen,
            self.small_font,
            self.menu_rect,
            self.menu_imgs,
            config.TOWERS,
            self.selected_kind,
            self.money,
        )

        if self.selected_tile:
            col, row = self.selected_tile
            ui.draw_tile_highlight(
                self.cam, self.view, col, row, self.tiles, (225, 225, 0)
            )

        for t in self.towers:
            ui.draw_sprite(
                self.cam, self.view, self.tower_img[t.kind], t.center(self.tiles)
            )

        for b in self.bullets:
            ui.draw_sprite(
                self.cam, self.view, self.image["bullet_" + b.kind], (b.x, b.y)
            )

        for en in self.enemies:
            ui.draw_sprite(self.cam, self.view, self.enemy_imgs[en.kind], (en.x, en.y))

        for en in self.enemies:
            ui.drawing_bar(
                self.cam,
                self.view,
                en.x,
                en.y - self.tiles * 0.8,
                self.tiles,
                en.hp / en.max_hp,
            )

        for t in self.towers:
            cx, cy = t.center(self.tiles)
            ui.drawing_bar(
                self.cam,
                self.view,
                cx,
                cy - t.h * self.tiles / 2 - 8,
                t.w * self.tiles,
                t.hp / t.max_hp,
            )

        if self.selected_tile:
            col, row = self.selected_tile
            s = config.TOWERS[self.selected_kind]
            ok = self.can_place(col, row, s["w"], s["h"])
            color = (60, 220, 90) if ok else (230, 60, 60)
            ui.draw_tile_highlight(
                self.cam, self.view, col, row, self.tiles, color, s["w"], s["h"]
            )

        if self.portal:
            ui.draw_portal(
                self.cam, self.view, self.portal, self.tiles, self.image["spawn"]
            )

        if self.message_time > 0:
            fade = min(1.0, self.message_time / 1.0)
            text = self.msg_font.render(self.message, True, self.message_color)
            text.set_alpha(int(255 * fade))
            panel = pygame.Surface(
                (text.get_width() + 40, text.get_height() + 20), pygame.SRCALPHA
            )
            panel.fill((0, 0, 0, int(150 * fade)))
            x = self.width // 2 - panel.get_width() // 2
            self.view.blit(panel, (x, 30))
            self.view.blit(text, (x + 20, 40))

        # -- for the gameover when the base hp bcomes 0 in that senario its game over
        if self.gameover:
            shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 160))
            self.view.blit(shade, (0, 0))

            title = self.big_font.render("GAME OVER", True, (235, 70, 70))
            self.view.blit(
                title, title.get_rect(center=(self.width // 2, self.height // 2 - 30))
            )

            info = self.font.render(
                f"You Survived {self.wave} waves - press R to Restart",
                True,
                (235, 235, 235),
            )

            self.view.blit(
                info, info.get_rect(center=(self.width // 2, self.height // 2 + 40))
            )

        pygame.display.flip()

    def run(self):
        while self.running:
            dt = self.clock.tick(self.fps) / 1000
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
