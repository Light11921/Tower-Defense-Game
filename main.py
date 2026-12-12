import asyncio
import math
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

RED = (235, 70, 70)
GREEN = (120, 230, 140)
YELLOW = (250, 205, 60)
WHITE = (235, 235, 235)
COMPASS = {"top": "north", "bottom": "south", "left": "west", "right": "east"}


class Game:
    """States: "menu" -> "play" -> "over" (castle destroyed) or "win" (whole land owned)."""

    # ------------------------------------------------------------------ setup (once)
    def __init__(self):
        pygame.init()
        self.width = config.screen_width
        self.height = config.screen_height
        self.hud_h = config.hud_h
        self.tiles = config.tiles
        self.ac_width = config.width_act
        self.ac_height = config.height_act
        self.fps = config.FPS
        self.cols = self.ac_width // self.tiles
        self.rows = self.ac_height // self.tiles
        self.kinds = list(config.TOWERS)

        self.screen = pygame.display.set_mode((self.width, self.height + self.hud_h))
        pygame.display.set_caption("Tower Defense")
        self.view = self.screen.subsurface(
            (0, 0, self.width, self.height)
        )  # the game area
        self.clock = pygame.time.Clock()

        self.font = pygame.font.Font(None, 30)
        self.btn_font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 22)
        self.msg_font = pygame.font.Font(None, 48)
        self.big_font = pygame.font.Font(None, 90)

        self.image = assets.load_images()
        self.sounds = self.load_sounds()
        self.sound_on = True

        # images scaled once, not every frame
        t = self.tiles
        self.tower_img = {
            k: pygame.transform.scale(self.image[k], (s["w"] * t, s["h"] * t))
            for k, s in config.TOWERS.items()
        }
        self.menu_imgs = {
            k: pygame.transform.smoothscale(self.image[k], (40, 40)) for k in self.kinds
        }
        self.enemy_imgs = {
            k: pygame.transform.scale(self.image[k], (s["size"] * t, s["size"] * t))
            for k, s in config.ENEMIES.items()
        }

        self.world_bg = ui.build_world(
            self.image, self.ac_width, self.ac_height, self.tiles
        )
        self.build_layout()

        self.running = True
        self.state = "menu"
        self.reset()

    def load_sounds(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            return assets.load_sounds()
        except Exception as err:  # no sound card, or no sound files # noqa BLE001
            print("Sound disabled:", err)
            return {}

    def build_layout(self):
        """Rectangles of every button, so drawing and clicking use the same numbers."""
        w, h = self.width, self.height
        y1, y2 = h + 8, h + 42
        R = pygame.Rect

        self.menu_rect = {}  # tower buttons in the HUD
        x = 15
        for kind in self.kinds:
            self.menu_rect[kind] = R(x, y2, 54, 54)
            x += 62

        self.btn = {
            "wave": R(280, y2, 130, 54),
            "expand": R(420, y2, 105, 54),
            "pause": R(535, y2, 105, 54),
            "speed": R(650, y2, 105, 54),
            "sound": R(w - 125, y1, 110, 30),
        }
        self.arrows = {  # shown in expansion mode
            "top": R(w // 2 - 55, 10, 110, 44),
            "bottom": R(w // 2 - 55, h - 54, 110, 44),
            "left": R(10, h // 2 - 22, 110, 44),
            "right": R(w - 120, h // 2 - 22, 110, 44),
        }
        self.panel_rect = R(10, 10, 260, 132)  # info about the selected tower
        self.btn_upgrade = R(20, 100, 115, 34)
        self.btn_sell = R(145, 100, 115, 34)
        self.btn_play = R(w // 2 - 110, h // 2 + 50, 220, 60)
        self.btn_restart = R(w // 2 - 110, h // 2 + 60, 220, 56)

    # ------------------------------------------------------------------ a new game
    def reset(self):
        cx, cy = self.cols // 2, self.rows // 2
        self.castle_pos = (cx * self.tiles, cy * self.tiles)  # centre, in pixels
        self.blocked = {
            (cx - 1, cy - 1),
            (cx, cy - 1),
            (cx, cy),
            (cx - 1, cy),
        }  # the castle
        self.land = territory.Territory(
            (cx, cy), config.start_radius, self.cols, self.rows
        )
        self.rebuild_overlay()

        self.cam = camera.Camera(
            self.width, self.height, self.ac_width, self.ac_height, zoom_min=0.15
        )

        self.towers = []
        self.occupied = {}  # (col, row) -> Tower, one entry for every tile
        self.enemies = []
        self.bullets = []
        self.portal = None
        self.portal_side = None

        self.money = config.start_money
        self.ex_number = config.start_land
        self.castle_hp = config.castle_hp
        self.wave = 0
        self.wave_active = False

        self.selected_kind = self.kinds[0]  # the tower you are about to build
        self.selected_tower = None  # a tower you clicked on
        self.hover_tile = None
        self.expansion_mode = False
        self.paused = False
        self.speed = 1
        self.press = None  # the finger / mouse button that is down
        self.hurt_cooldown = 0.0

        self.message = ""
        self.message_color = WHITE
        self.message_time = 0.0
        self.message_max = 1.0

    def rebuild_overlay(self):
        self.overlay = ui.make_overlay(
            self.image["build_bad"],
            self.land,
            self.ac_width,
            self.ac_height,
            self.tiles,
        )

    # ------------------------------------------------------------------ small helpers
    def show_message(self, text, color=WHITE, seconds=3.0):
        self.message, self.message_color = text, color
        self.message_time = self.message_max = seconds

    def sfx(self, name, volume=0.6):
        snd = self.sounds.get(name)
        if snd and self.sound_on:
            snd.set_volume(volume)
            snd.play()

    def start_music(self):
        try:
            assets.play_music(0.25)
        except Exception as err:
            print("Music disabled:", err)

    def toggle_sound(self):
        self.sound_on = not self.sound_on
        try:
            pygame.mixer.music.set_volume(0.25 if self.sound_on else 0.0)
        except Exception:  # noqua : BLE001, S110
            pass

    def tile_at(self, pos):
        """The (col, row) under a window position, or None when outside the map or world."""
        if pos[1] >= self.height:
            return None
        wx, wy = self.cam.screen_world(*pos)
        col, row = int(wx // self.tiles), int(wy // self.tiles)
        if 0 <= col < self.cols and 0 <= row < self.rows:
            return col, row
        return None

    def over_overlay(self, pos):
        """Is this position on a button that floats over the map?"""
        if self.expansion_mode and any(
            r.collidepoint(pos) for r in self.arrows.values()
        ):
            return True
        return bool(self.selected_tower and self.panel_rect.collidepoint(pos))

    # ------------------------------------------------------------------ building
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
        if not self.can_place(col, row, s["w"], s["h"]):
            self.show_message("You can only build on free land", RED, 1.5)
            return
        if self.money < s["cost"]:
            self.show_message("Not enough money", RED, 1.5)
            return
        t = towers.Tower(kind, col, row)
        self.towers.append(t)
        for tile in t.tiles():
            self.occupied[tile] = t
        self.money -= s["cost"]
        self.sfx("place_tower")

    def destroy_tower(self, t):
        self.towers.remove(t)
        for tile in t.tiles():
            self.occupied.pop(tile, None)
        if self.selected_tower is t:
            self.selected_tower = None

    def upgrade_selected(self):
        t = self.selected_tower
        if not t:
            return
        if not t.can_upgrade():
            self.show_message("Already at the maximum level", YELLOW, 1.5)
        elif self.money < t.upgrade_cost():
            self.show_message("Not enough money", RED, 1.5)
        else:
            self.money -= t.upgrade_cost()
            t.upgrade()
            self.sfx("place_tower")

    def sell_selected(self):
        t = self.selected_tower
        if t:
            self.money += t.sell_value()
            self.destroy_tower(t)
            self.sfx("sell")

    # ------------------------------------------------------------------ land
    def try_expand(self, side):
        gain = self.land.gain(side, config.expand_amount)
        if gain <= 0:
            self.show_message("The world ends that way", YELLOW, 1.5)
        elif self.ex_number < gain:
            self.show_message(f"Not enough land points (need {gain})", RED, 1.5)
        else:
            self.land.expand(side, config.expand_amount)
            self.ex_number -= gain
            self.rebuild_overlay()
            self.sfx("click")
            if self.land.is_full():  # the whole world is yours
                self.state = "win"
                self.sfx("victory")

    def toggle_expansion(self):
        self.expansion_mode = not self.expansion_mode
        if self.expansion_mode:
            self.selected_tower = None
            self.show_message("Pick a side to push your border", YELLOW, 2.5)

    # ------------------------------------------------------------------ waves
    def spawn_point(self):
        """A point 8-12 tiles outside the CURRENT border, on a side that has room."""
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
        self.portal_side = side
        return (col + 0.5) * self.tiles, (row + 0.5) * self.tiles

    def start_wave(self):
        if self.state != "play" or self.wave_active:
            return
        p = self.spawn_point()
        if not p:
            self.show_message("No room left for a portal", RED)
            return
        self.portal = portal.Portal(p[0], p[1], waves.wave_kind(self.wave))
        self.wave_active = True
        self.expansion_mode = False
        side = COMPASS.get(self.portal_side or "", "")
        self.show_message(
            f"Wave {self.wave + 1} incoming from the {side}!",
            YELLOW,
            2.5,
        )
        self.sfx("wave_start")

    def start_game(self):
        self.reset()
        self.state = "play"
        self.start_music()

    # ------------------------------------------------------------------ input
    def handle_events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
                continue
            self.cam.handle_event(e)  # wheel zoom, right-drag, pinch
            if e.type == pygame.KEYDOWN:
                self.on_key(e.key)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self.on_press(e.pos)
            elif e.type == pygame.MOUSEMOTION:
                self.on_motion(e)
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.on_release(e.pos)

    def on_key(self, key):
        if self.state == "menu":
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_game()
            return
        if self.state in ("over", "win"):
            if key == pygame.K_r:
                self.start_game()
            return
        if key == pygame.K_e:
            self.toggle_expansion()
        elif key == pygame.K_n:
            self.start_wave()
        elif key == pygame.K_p:
            self.paused = not self.paused
        elif key == pygame.K_f:
            self.speed = 2 if self.speed == 1 else 1
        elif key == pygame.K_m:
            self.toggle_sound()
        elif key == pygame.K_u:
            self.upgrade_selected()
        elif key in (pygame.K_x, pygame.K_DELETE):
            self.sell_selected()
        elif key == pygame.K_ESCAPE:
            self.selected_tower = None
            self.expansion_mode = False
        elif key == pygame.K_k and config.DEBUG:
            self.enemies.clear()
        elif pygame.K_1 <= key <= pygame.K_9:
            i = key - pygame.K_1
            if i < len(self.kinds):
                self.selected_kind = self.kinds[i]
                self.selected_tower = None

    def on_press(self, pos):
        if self.cam.is_pinching():
            self.press = None
            return
        on_map = (
            self.state == "play" and pos[1] < self.height and not self.over_overlay(pos)
        )
        self.press = {"start": pos, "drag": False, "map": on_map}

    def on_motion(self, e):
        touch = getattr(e, "touch", False)
        self.hover_tile = None
        if self.state == "play" and not touch:
            self.hover_tile = self.tile_at(e.pos)

        p = self.press
        if p and getattr(e, "buttons", (0, 0, 0))[0] and not self.cam.is_pinching():
            moved = math.hypot(e.pos[0] - p["start"][0], e.pos[1] - p["start"][1])
            if moved > config.tap_threshold:
                p["drag"] = True
            if p["drag"] and p["map"]:
                self.cam.pan(*e.rel)  # one finger or the left button drags the map

    def on_release(self, pos):
        p, self.press = self.press, None
        if p and not p["drag"] and not self.cam.is_pinching():
            self.tap(pos)

    def tap(self, pos):
        """A click or a tap. The same code runs for mouse and touch."""
        if self.state == "menu":
            if self.btn_play.collidepoint(pos):
                self.start_game()
            return
        if self.state in ("over", "win"):
            if self.btn_restart.collidepoint(pos):
                self.start_game()
            return

        if pos[1] >= self.height:  # the HUD strip
            self.tap_hud(pos)
            return
        if self.expansion_mode:
            for side, r in self.arrows.items():
                if r.collidepoint(pos):
                    self.try_expand(side)
                    return
        if self.selected_tower and self.panel_rect.collidepoint(pos):
            if self.btn_upgrade.collidepoint(pos):
                self.upgrade_selected()
            elif self.btn_sell.collidepoint(pos):
                self.sell_selected()
            return
        self.tap_map(pos)

    def tap_hud(self, pos):
        for kind, r in self.menu_rect.items():
            if r.collidepoint(pos):
                self.selected_kind = (
                    None if self.selected_kind == kind else kind
                )  # tap again to cancel
                self.selected_tower = None
                self.sfx("click")
                return
        b = self.btn
        if b["wave"].collidepoint(pos):
            self.start_wave()
        elif b["expand"].collidepoint(pos):
            self.toggle_expansion()
        elif b["pause"].collidepoint(pos):
            self.paused = not self.paused
        elif b["speed"].collidepoint(pos):
            self.speed = 2 if self.speed == 1 else 1
        elif b["sound"].collidepoint(pos):
            self.toggle_sound()

    def tap_map(self, pos):
        tile = self.tile_at(pos)
        if tile is None:
            self.selected_tower = None
            return
        t = self.occupied.get(tile)
        if t:  # tap a tower: inspect it
            self.selected_tower = t
            self.expansion_mode = False
            return
        self.selected_tower = None
        if self.selected_kind:
            self.place(self.selected_kind, tile[0], tile[1])

    # ------------------------------------------------------------------ the simulation
    def pick_target(self, en):
        """The nearest tower inside the aggro range, or None (then go for the castle)."""
        best, best_d = None, config.aggro_tile * self.tiles
        for t in self.towers:
            d = en.distance_to(t.center(self.tiles))
            if d < best_d:
                best, best_d = t, d
        return best

    def update(self, dt):
        self.cam.update(dt)
        self.message_time = max(self.message_time - dt, 0)
        if self.state != "play" or self.paused:
            return
        dt *= self.speed
        self.hurt_cooldown = max(self.hurt_cooldown - dt, 0)

        # the portal summons enemies
        if self.portal:
            kind = self.portal.update(dt)
            if kind:
                self.enemies.append(enemy.Enemy(kind, self.portal.x, self.portal.y))
            if self.portal.done:
                self.portal = None

        # towers shoot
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
                self.sfx("shoot_" + t.kind, 0.25)

        # bullets fly and hit
        for b in self.bullets:
            b.update(dt)
            if b.hit:
                b.target.hp -= (
                    b.damage
                )  # (later: record the damage for adaptation here)
        self.bullets = [b for b in self.bullets if not b.hit and b.target.hp > 0]

        # dead enemies pay money
        for en in self.enemies:
            if en.hp <= 0:
                self.money += config.ENEMIES[en.kind]["reward"]
                self.sfx("enemy_die", 0.4)
        self.enemies = [en for en in self.enemies if en.hp > 0]

        # enemies walk and attack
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
                continue
            en.cooldown -= dt
            if en.cooldown > 0:
                continue
            en.cooldown = en.attack_rate
            if t:
                t.hp -= en.damage
                if t.hp <= 0:
                    self.destroy_tower(t)  # (later: record the lost tower here)
                    self.sfx("hit")
            else:
                self.castle_hp -= en.damage
                if self.hurt_cooldown == 0:
                    self.sfx("life_lost", 0.5)
                    self.hurt_cooldown = 0.6

        if self.castle_hp <= 0:
            self.castle_hp = 0
            self.state = "over"
            self.sfx("game_over")
            return

        # the wave is over: the portal is gone and no enemies are left
        if self.wave_active and not self.portal and not self.enemies:
            self.wave_active = False
            self.wave += 1
            self.ex_number += config.waveland
            self.money += config.moneykill
            self.castle_hp = min(config.castle_hp, self.castle_hp + config.castle_heal)
            if self.land.is_full():
                self.state = "win"
                self.sfx("victory")
            else:
                self.show_message(
                    f"Wave {self.wave} cleared!   +{config.waveland} land   "
                    f"+{config.moneykill} money   +{config.castle_heal} base HP",
                    GREEN,
                )
                self.sfx("sell")

    # ------------------------------------------------------------------ drawing
    def draw(self):
        self.screen.fill((0, 0, 0))
        ui.draw_background(self.cam, self.view, self.world_bg)
        if self.state == "menu":
            self.draw_menu()
        else:
            ui.draw_background(self.cam, self.view, self.overlay)
            self.draw_objects()
            self.draw_floating()
            self.draw_hud()
        pygame.display.flip()

    def draw_objects(self):
        cam, view, t = self.cam, self.view, self.tiles

        if self.selected_tower:  # outline and range of the chosen tower
            s = self.selected_tower
            ui.draw_tile_highlight(cam, view, s.col, s.row, t, YELLOW, s.w, s.h)
            ui.draw_range(cam, view, s.center(t), s.range * t, YELLOW)

        for s in self.towers:
            ui.draw_sprite(cam, view, self.tower_img[s.kind], s.center(t))
        if self.portal:
            ui.draw_portal(cam, view, self.portal, t, self.image["spawn"])
        for b in self.bullets:
            ui.draw_sprite(cam, view, self.image["bullet_" + b.kind], (b.x, b.y))
        for en in self.enemies:
            ui.draw_sprite(cam, view, self.enemy_imgs[en.kind], (en.x, en.y))
            half = config.ENEMIES[en.kind]["size"] * t / 2
            ui.draw_bar(cam, view, en.x, en.y - half - 6, t, en.hp / en.max_hp)
        for s in self.towers:
            cx, cy = s.center(t)
            ui.draw_bar(cam, view, cx, cy - s.h * t / 2 - 8, s.w * t, s.hp / s.max_hp)

        # preview of the tower you are about to build (mouse only)
        if (
            self.selected_kind
            and self.hover_tile
            and not self.expansion_mode
            and not self.paused
            and not self.over_overlay(pygame.mouse.get_pos())
        ):
            col, row = self.hover_tile
            s = config.TOWERS[self.selected_kind]
            ok = self.can_place(col, row, s["w"], s["h"]) and self.money >= s["cost"]
            ui.draw_tile_highlight(
                cam,
                view,
                col,
                row,
                t,
                (60, 220, 90) if ok else (230, 60, 60),
                s["w"],
                s["h"],
            )
            centre = ((col + s["w"] / 2) * t, (row + s["h"] / 2) * t)
            ui.draw_range(cam, view, centre, s["range"] * t, (255, 255, 255))

    def draw_floating(self):
        """Things drawn over the map: message, side buttons, tower panel, banners."""
        view, w, h = self.view, self.width, self.height

        if self.message_time > 0:
            fade = min(1.0, self.message_time / 1.0)
            ui.draw_message(
                view, self.msg_font, self.message, self.message_color, w, fade
            )

        if self.expansion_mode:
            for side, r in self.arrows.items():
                gain = self.land.gain(side, config.expand_amount)
                ok = gain > 0 and self.ex_number >= gain
                label = (
                    f"{side.upper()}  {gain}" if gain > 0 else f"{side.upper()}  FULL"
                )
                ui.draw_button(view, self.btn_font, r, label, enabled=ok)

        if self.selected_tower:
            self.draw_panel()

        if self.paused and self.state == "play":
            ui.draw_text(view, self.big_font, "PAUSED", WHITE, center=(w // 2, h // 2))

        if self.state in ("over", "win"):
            ui.draw_shade(view, w, h, 160)
            if self.state == "over":
                ui.draw_text(
                    view, self.big_font, "GAME OVER", RED, center=(w // 2, h // 2 - 50)
                )
                info = f"You survived {self.wave} waves"
            else:
                ui.draw_text(
                    view, self.big_font, "VICTORY", GREEN, center=(w // 2, h // 2 - 50)
                )
                info = f"You conquered the whole land in {self.wave} waves"
            ui.draw_text(view, self.font, info, WHITE, center=(w // 2, h // 2 + 10))
            ui.draw_button(view, self.font, self.btn_restart, "Play again (R)")

    def draw_panel(self):
        t, view = self.selected_tower, self.view
        if t is None:
            return
        pygame.draw.rect(view, (30, 34, 44), self.panel_rect, border_radius=8)
        pygame.draw.rect(view, (80, 85, 95), self.panel_rect, 2, border_radius=8)
        ui.draw_text(
            view,
            self.btn_font,
            f"{t.kind.title()}   Level {t.level}",
            YELLOW,
            topleft=(20, 18),
        )
        ui.draw_text(
            view,
            self.small_font,
            f"HP {max(int(t.hp), 0)} / {t.max_hp}",
            WHITE,
            topleft=(20, 46),
        )
        ui.draw_text(
            view,
            self.small_font,
            f"Damage {t.damage}    Range {t.range:.1f}",
            WHITE,
            topleft=(20, 68),
        )
        if t.can_upgrade():
            ui.draw_button(
                view,
                self.small_font,
                self.btn_upgrade,
                f"Upgrade {t.upgrade_cost()}",
                enabled=self.money >= t.upgrade_cost(),
            )
        else:
            ui.draw_button(
                view, self.small_font, self.btn_upgrade, "Max level", enabled=False
            )
        ui.draw_button(view, self.small_font, self.btn_sell, f"Sell +{t.sell_value()}")

    def draw_hud(self):
        ui.draw_hud(
            self.screen,
            self.font,
            self.height,
            self.width,
            self.hud_h,
            self.money,
            self.ex_number,
            self.wave,
            self.castle_hp,
            config.castle_hp,
        )
        ui.draw_tower_menu(
            self.screen,
            self.small_font,
            self.menu_rect,
            self.menu_imgs,
            config.TOWERS,
            self.selected_kind,
            self.money,
        )
        b, f = self.btn, self.btn_font
        playing = self.state == "play"
        ui.draw_button(
            self.screen,
            f,
            b["wave"],
            f"Wave {self.wave + 1}" if not self.wave_active else "Fighting...",
            enabled=playing and not self.wave_active,
        )
        ui.draw_button(
            self.screen, f, b["expand"], "Expand", active=self.expansion_mode
        )
        ui.draw_button(
            self.screen,
            f,
            b["pause"],
            "Resume" if self.paused else "Pause",
            active=self.paused,
        )
        ui.draw_button(
            self.screen, f, b["speed"], f"Speed x{self.speed}", active=self.speed == 2
        )
        ui.draw_button(
            self.screen,
            self.small_font,
            b["sound"],
            "Sound ON" if self.sound_on else "Sound OFF",
        )

    def draw_menu(self):
        view, w, h = self.view, self.width, self.height
        ui.draw_shade(view, w, h, 170)
        ui.draw_text(
            view, self.big_font, "TOWER DEFENSE", WHITE, center=(w // 2, h // 2 - 120)
        )
        ui.draw_text(
            view,
            self.font,
            "Defend the castle. Expand your land.",
            YELLOW,
            center=(w // 2, h // 2 - 60),
        )
        lines = [
            "Pick a tower below, then tap your land to build it.",
            "Press Start Wave. Every wave you win gives land points, then tap Expand.",
            "Drag or WASD moves the camera. Wheel or pinch zooms.",
        ]
        for i, line in enumerate(lines):
            ui.draw_text(
                view,
                self.small_font,
                line,
                WHITE,
                center=(w // 2, h // 2 - 15 + i * 22),
            )
        ui.draw_button(view, self.font, self.btn_play, "PLAY")

    # ------------------------------------------------------------------ the loop
    async def run(self):
        while self.running:
            dt = min(
                self.clock.tick(self.fps) / 1000, 0.1
            )  # never a huge step after a lag
            self.handle_events()
            self.update(dt)
            self.draw()
            await asyncio.sleep(0)  # lets the browser breathe (pygbag)
        pygame.quit()


async def main():
    await Game().run()


if __name__ == "__main__":
    asyncio.run(main())
