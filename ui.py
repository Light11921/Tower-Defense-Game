import math
import random

import pygame

# config,height,width are the diesion of the screen of the game window
# backimage is the grass image in in the samller scale usign transform and scale function we have changed
# back is the scale of the screen we have to use the image to decoreate
# blit changes the backgournd in the backgroudn the two for loops help in it the paramter of the blit function
# is the per unit background at what coordinate we have to repalce it


def draw_background(cam, screen, world_surface):
    world_rect = world_surface.get_rect()

    view = pygame.Rect(
        int(cam.x),
        int(cam.y),
        math.ceil(cam.view_w / cam.zoom) + 2,
        math.ceil(cam.view_h / cam.zoom) + 2,
    ).clip(world_rect)

    if view.w <= 0 or view.h <= 0:
        return

    piece = world_surface.subsurface(view)
    size = (math.ceil(view.w * cam.zoom), math.ceil(view.h * cam.zoom))
    scaled = pygame.transform.scale(piece, size)
    screen.blit(scaled, ((view.x - cam.x) * cam.zoom, (view.y - cam.y) * cam.zoom))


def draw_sprite(cam, screen, image, world_pos):

    w = max(1, round(image.get_width() * cam.zoom))
    h = max(1, round(image.get_height() * cam.zoom))

    scaled = pygame.transform.scale(image, (w, h))
    sx, sy = cam.world_screen(*world_pos)
    screen.blit(scaled, (sx - w / 2, sy - h / 2))


def build_world(images, world_w, world_h, titles, waypoints=1):
    grass = pygame.transform.scale(images["grass1"], (titles, titles))
    world = pygame.Surface((world_w, world_h))
    for x in range(0, world_w, titles):
        for y in range(0, world_h, titles):
            world.blit(grass, (x, y))

    grass2 = pygame.transform.scale(images["grass2"], (titles, titles))
    for _ in range((world_w // titles) * (world_h // titles) // 2):
        world.blit(
            grass2,
            (
                random.randrange(0, world_w, titles),
                random.randrange(0, world_h, titles),
            ),
        )

    base = pygame.transform.scale(images["base"], (titles * 2, titles * 2))
    world.blit(base, base.get_rect(center=(world_w // 2, world_h // 2)))

    return world


def make_overlay(images, land, world_w, world_h, titles):
    overlay = pygame.Surface((world_w, world_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    x, y, w, h = land.pixel_rect(titles)
    rect = pygame.Rect(land.pixel_rect(titles))
    overlay.fill((0, 0, 0, 0), rect)

    piece = pygame.transform.scale(images, (titles, titles))
    side = pygame.transform.rotate(piece, 90)

    for px in range(x, x + w, titles):
        overlay.blit(piece, (px, y))
        overlay.blit(piece, (px, y + h - titles))
    for py in range(y + titles, y + h - titles, titles):
        overlay.blit(side, (x, py))
        overlay.blit(side, (x + w - titles, py))

    return overlay


def draw_hud(screen, font, y, w, h, money, land_points, wave, base_hp, base_max):
    pygame.draw.rect(screen, (25, 28, 35), (0, y, w, h))
    pygame.draw.line(screen, (80, 85, 95), (0, y), (w, y), 2)

    white = (235, 235, 235)
    parts = [
        (f"Money : {money}", white),
        (f"Land : {land_points}", white),
        (f"Wave : {wave}", white),
        (f"Base_HP : {max(base_hp, 0)}", hp_color(base_hp / base_max)),
    ]
    x = 15
    for text, color in parts:
        surf = font.render(text, True, color)
        screen.blit(surf, (x, y + 18))
        x += (
            surf.get_width() + 24
        )  # -- gap btw every each information showwn in the hud


def draw_tile_highlight(cam, screen, col, row, tiles, color, w=1, h=1):
    sx, sy = cam.world_screen(col * tiles, row * tiles)
    pw = math.ceil(tiles * w * cam.zoom)
    ph = math.ceil(tiles * h * cam.zoom)
    fill = pygame.Surface((pw, ph), pygame.SRCALPHA)
    fill.fill((*color, 90))
    screen.blit(fill, (sx, sy))
    pygame.draw.rect(screen, color, (sx, sy, pw, ph), 2)


# -- a circle showing how far a tower can shoot
def draw_range(cam, screen, world_pos, radius_px, color=(255, 255, 255)):
    sx, sy = cam.world_screen(*world_pos)
    r = int(radius_px * cam.zoom)
    if r > 1:
        pygame.draw.circle(screen, color, (int(sx), int(sy)), r, 2)


def draw_portal(cam, screen, p, tiles, imgs):
    grow = min(1.0, p.age / p.open_time)  # 0 -> 1 while opening
    r = max(2, int(tiles * 3 * grow * cam.zoom))
    sx, sy = cam.world_screen(p.x, p.y)
    img = pygame.transform.rotate(
        imgs, p.age * 90
    )  # -- it rotates and make a wobble feature so the portsl loos real
    portal_scale = pygame.transform.smoothscale(
        img, (r, r)
    )  # -- this adds the growwing feautre of the portal smoothscale paramter -- size
    rect = portal_scale.get_rect(center=(sx, sy))  # -- keeping the portal at the center
    screen.blit(
        portal_scale, rect
    )  # -- it adds the portal to the surface main function in this


def drawing_bar(cam, screen, wx, wy, w_px, frac):
    sx, sy = cam.world_screen(wx, wy)
    w = max(4, int(w_px * cam.zoom))
    h = max(2, int(4 * cam.zoom))
    pygame.draw.rect(screen, (70, 10, 10), (sx - w / 2, sy, w, h))
    pygame.draw.rect(screen, (70, 220, 90), (sx - w / 2, sy, w * max(frac, 0), h))


def draw_bar_tower(screen, font, rects, imgs, towers, selected, money):
    for kind, r in rects.items():
        afford = (
            money >= towers[kind]["cost"]
        )  # -- checking the user has money or broke af
        pygame.draw.rect(screen, (45, 50, 62), r, border_radius=6)
        icon = imgs[kind]
        icon.set_alpha(225 if afford else 90)
        screen.blit(icon, (r.x + 7, r.y + 3))
        color = (250, 205, 60) if afford else (150, 90, 90)
        label = font.render(str(towers[kind]["cost"]), True, color)
        screen.blit(label, (r.centerx - label.get_width() // 2, r.bottom - 17))
        if kind == selected:
            pygame.draw.rect(screen, (250, 225, 60), r, 3, border_radius=6)


def draw_bar(cam, screen, wx, wy, w_px, frac):
    sx, sy = cam.world_screen(wx, wy)

    w = max(4, int(w_px * cam.zoom))
    h = max(2, int(4 * cam.zoom))

    pygame.draw.rect(screen, (70, 10, 10), (sx - w / 2, sy, w, h))
    pygame.draw.rect(screen, (70, 220, 90), (sx - w / 2, sy, w * max(frac, 0), h))


def hp_color(frac):
    if frac > 0.6:
        return (70, 220, 90)
    if frac > 0.3:
        return (250, 205, 60)
    return (235, 70, 70)


def draw_text(surface, font, text, color, center=None, topleft=None):
    img = font.render(text, True, color)
    rect = img.get_rect(center=center) if center else img.get_rect(topleft=topleft)
    surface.blit(img, rect)


def draw_shade(surface, w, h, alpha):
    shade = pygame.Surface((w, h), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    surface.blit(shade, (0, 0))


def draw_button(surface, font, rect, text, enabled=True, active=False):
    bg = (62, 68, 86) if enabled else (38, 42, 52)
    if active:
        bg = (92, 98, 124)
    pygame.draw.rect(surface, bg, rect, border_radius=8)
    if active:
        pygame.draw.rect(surface, (255, 220, 60), rect, 3, border_radius=8)
    color = (235, 235, 235) if enabled else (115, 120, 132)
    draw_text(surface, font, text, color, center=rect.center)


def draw_tower_menu(screen, font, rects, imgs, towers, selected, money):
    for kind, r in rects.items():
        afford = money >= towers[kind]["cost"]
        pygame.draw.rect(screen, (45, 50, 62), r, border_radius=6)
        icon = imgs[kind]
        icon.set_alpha(255 if afford else 90)
        screen.blit(icon, (r.x + 7, r.y + 3))
        color = (250, 205, 60) if afford else (150, 90, 90)
        label = font.render(str(towers[kind]["cost"]), True, color)
        screen.blit(label, (r.centerx - label.get_width() // 2, r.bottom - 17))
        if kind == selected:
            pygame.draw.rect(screen, (255, 220, 60), r, 3, border_radius=6)


def draw_message(surface, font, text, color, w, fade):
    img = font.render(text, True, color)
    img.set_alpha(int(255 * fade))

    panel = pygame.Surface(
        (img.get_width() + 40, img.get_height() + 20), pygame.SRCALPHA
    )
    panel.fill((0, 0, 0, int(150 * fade)))

    x = w // 2 - panel.get_width() // 2

    surface.blit(panel, (x, 30))
    surface.blit(img, (x + 20, 40))
