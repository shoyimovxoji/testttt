"""Запуск: python village.py (рядом game.py, main.py, rpg.py и fishing.py)."""
import math
import random

import pygame

import game
import fishing  # noqa: F401  квест «Помощь рыбаку»
import rpg

T, W, H = game.T, game.SCREEN_W, game.SCREEN_H
base_world = game.pretty_world
base_minimap = game.draw_minimap
chimneys, water, cache = [], [], {}

ROADS = [pygame.Rect(5 * T, 14 * T, 51 * T, 2 * T),
         pygame.Rect(5 * T, 29 * T, 51 * T, 2 * T),
         pygame.Rect(28 * T, 5 * T, 2 * T, 36 * T)]

# ---------- табличка ----------


def find_sign_spot(walls):
    """Свободное место рядом с дорогой, но не на ней."""
    wanted = pygame.Vector2(32 * T, 18 * T)
    spots = sorted(((x * T // 2, y * T // 2) for x in range(30, 90) for y in range(20, 60)),
                   key=wanted.distance_to)
    for spot in spots:
        area = pygame.Rect(0, 0, 230, 100)
        area.midbottom = spot
        padded = area.inflate(16, 16)
        if padded.collidelist(walls) == -1 and padded.collidelist(ROADS) == -1:
            return area
    return pygame.Rect(30 * T + 16, 17 * T, 230, 100)


def draw_sign(world, area):
    shadow = pygame.Surface((240, 30), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 70), shadow.get_rect())
    world.blit(shadow, (area.x, area.bottom - 18))
    for x in (area.x + 35, area.right - 45):
        pygame.draw.rect(world, (85, 55, 30), (x, area.y + 45, 12, 52))
    board = pygame.Rect(area.x, area.y, area.width, 62)
    pygame.draw.rect(world, (145, 95, 50), board, border_radius=10)
    for y in (board.y + 20, board.y + 41):
        pygame.draw.line(world, (125, 80, 42), (board.x + 6, y), (board.right - 6, y), 2)
    pygame.draw.rect(world, (75, 45, 22), board, 5, border_radius=10)
    for x in (board.x + 13, board.right - 13):
        for y in (board.y + 13, board.bottom - 13):
            pygame.draw.circle(world, (210, 180, 100), (x, y), 3)
    font = pygame.font.SysFont("georgia", 28, bold=True)
    for color, shift in (((50, 28, 12), 2), ((255, 232, 170), 0)):
        text = font.render("Hamma Village", True, color)
        world.blit(text, text.get_rect(center=(board.centerx + shift, board.centery + shift)))


# ---------- заборы и огороды ----------


def fence(world, walls, x1, y1, x2, y2):
    """Горизонтальный или вертикальный деревянный забор."""
    wood, edge = (170, 120, 65), (85, 55, 30)
    flat = y1 == y2
    if flat:
        for dy in (-12, -2):
            pygame.draw.rect(world, edge, (x1, y1 + dy, x2 - x1, 5))
    else:
        pygame.draw.rect(world, edge, (x1 - 3, y1, 6, y2 - y1))
    for p in range(x1 if flat else y1, (x2 if flat else y2) + 1, 16):
        x, y = (p, y1) if flat else (x1, p)
        points = [(x - 4, y + 5), (x - 4, y - 15), (x, y - 21),
                  (x + 4, y - 15), (x + 4, y + 5)]
        pygame.draw.polygon(world, wood, points)
        pygame.draw.polygon(world, edge, points, 1)
    walls.append(pygame.Rect(x1, y1 - 6, max(x2 - x1, 12), max(y2 - y1, 12)))


def village_fence(world, walls):
    left, right, top, bottom = 4 * T, 57 * T, 3 * T, 43 * T
    for y in (top, bottom):  # проёмы на дороге
        fence(world, walls, left, y, 28 * T - 8, y)
        fence(world, walls, 30 * T + 8, y, right, y)
    for x in (left, right):
        for a, b in ((top, 14 * T), (16 * T + 16, 29 * T), (31 * T + 16, bottom)):
            fence(world, walls, x, a, x, b)


def garden(world, walls, area):
    pygame.draw.rect(world, (120, 82, 50), area, border_radius=6)
    for row, y in enumerate(range(area.y + 18, area.bottom - 6, 22)):
        pygame.draw.line(world, (90, 60, 35), (area.x + 8, y + 7), (area.right - 8, y + 7), 4)
        for x in range(area.x + 18, area.right - 10, 24):
            for dx in (-5, 0, 5):
                pygame.draw.line(world, (70, 165, 60), (x, y + 4), (x + dx, y - 6), 3)
            if row % 3 != 2:  # морковь или помидоры
                color = (240, 130, 40) if row % 3 == 0 else (215, 50, 45)
                pygame.draw.circle(world, color, (x, y + 3), 4)

    fence(world, walls, area.left, area.top, area.right, area.top)
    fence(world, walls, area.left, area.top, area.left, area.bottom)
    fence(world, walls, area.right, area.top, area.right, area.bottom)
    # калитка снизу
    fence(world, walls, area.left, area.bottom, area.centerx - 24, area.bottom)
    fence(world, walls, area.centerx + 24, area.bottom, area.right, area.bottom)


def add_gardens(world, walls, houses, sign):
    made = 0
    for house in houses:
        w, h = 3 * T, 2 * T
        spots = [
            pygame.Rect(house.x, house.bottom + 24, w, h),
            pygame.Rect(house.right + 16, house.bottom - h, w, h),
            pygame.Rect(house.left - w - 16, house.bottom - h, w, h),
            pygame.Rect(house.x, house.top - h - 16, w, h),
        ]
        for area in spots:
            space = area.inflate(16, 24)
            if space.collidelist(walls + ROADS + [sign]) == -1:
                garden(world, walls, area)
                made += 1
                break
        if made == 6:
            break


# ---------- персонажи: рисуем в 3 раза крупнее и уменьшаем (сглаживание) ----------

S = 3
SKIN, DARK = (242, 202, 164), (45, 30, 25)
CANVAS, ORIGIN = (120, 110), (50, 64)  # ORIGIN: центр персонажа на холсте


def pt(x, y):
    return (ORIGIN[0] + x) * S, (ORIGIN[1] + y) * S


def rect(c, color, x, y, w, h, radius=0, outline=True):
    r = pygame.Rect(pt(x, y), (w * S, h * S))
    pygame.draw.rect(c, color, r, border_radius=radius * S)
    if outline:
        pygame.draw.rect(c, DARK, r, S, border_radius=radius * S)


def circle(c, color, x, y, radius, **corners):
    pygame.draw.circle(c, color, pt(x, y), radius * S, **corners)


def poly(c, color, points):
    scaled = [pt(*p) for p in points]
    pygame.draw.polygon(c, color, scaled)
    pygame.draw.polygon(c, DARK, scaled, S)


def line(c, color, a, b, width):
    pygame.draw.line(c, color, pt(*a), pt(*b), width * S)


def draw_person(c, name, cloth, hair, item, step, facing=(0, 1)):
    swing = math.sin(step) * 4
    back = facing[1] < 0
    look = facing[0] * 3
    head = -16
    shade = tuple(int(v * 0.7) for v in cloth)

    pygame.draw.ellipse(c, (0, 0, 0, 65), (pt(-17, 13), (34 * S, 11 * S)))
    if item in ("spear", "hero"):  # плащ
        poly(c, (160, 40, 50), [(-12, -6), (12, -6), (17, 13), (-17, 13)])
    for x, lift in ((-10, min(swing, 0)), (2, min(-swing, 0))):
        rect(c, (80, 65, 55), x, 7 + lift, 8, 9, 2)
        rect(c, (60, 38, 24), x - 1, 14 + lift, 10, 6, 3)  # сапоги

    # руки и туловище
    for side, move in ((-1, swing), (1, -swing)):
        line(c, shade, (side * 11, -3), (side * 17, 6 + move / 2), 6)
        circle(c, SKIN, side * 17, 7 + move / 2, 4)
    if item == "ribbon" or item == "apron":
        poly(c, cloth, [(-10, -7), (10, -7), (15, 13), (-15, 13)])  # платье
    else:
        rect(c, cloth, -13, -7, 26, 20, 7)
    poly(c, (245, 240, 225), [(-6, -7), (6, -7), (0, -1)])  # воротник
    rect(c, (80, 50, 30), -12, 5, 24, 4, outline=False)     # ремень
    rect(c, (230, 190, 70), -3, 4, 6, 6, 1)                 # пряжка

    if item == "apron":
        rect(c, (250, 248, 238), -8, -1, 16, 15, 3)
        rect(c, (225, 215, 200), -5, 5, 10, 6, 2)
        rect(c, (165, 115, 60), 13, 7, 17, 10, 3)  # корзина с хлебом
        for x in (16, 23):
            circle(c, (215, 150, 70), x + 2, 7, 4)
    elif item == "beard":
        rect(c, (110, 70, 40), -9, -2, 18, 16, 3)  # кожаный фартук
        line(c, (100, 65, 35), (18, 12), (22, -8), 3)
        rect(c, (150, 155, 165), 15, -14, 14, 8, 2)  # молот
    elif item == "rod":
        for x in (-12, 5):
            rect(c, (100, 85, 55), x, -6, 7, 14, 2)  # жилетка
        line(c, (120, 80, 40), (12, 8), (48, -30), 2)
        line(c, (235, 235, 235), (48, -30), (48, 6), 1)
        rect(c, (120, 140, 155), -33, 6, 15, 13, 3)  # ведро с рыбой
        poly(c, (255, 165, 70), [(-29, 6), (-32, -3), (-25, -3)])
    elif item == "spear":
        rect(c, (170, 178, 190), -10, -5, 20, 11, 4)  # нагрудник
        line(c, (110, 70, 35), (19, 17), (19, -34), 3)
        poly(c, (215, 220, 230), [(14, -33), (19, -46), (24, -33)])
        poly(c, (70, 90, 140), [(-27, -4), (-13, -4), (-13, 7), (-20, 15), (-27, 7)])
        circle(c, (230, 190, 70), -20, 3, 3)
    elif item == "hat":
        circle(c, (240, 195, 60), 0, 1, 4)  # медальон старосты
        line(c, (100, 65, 35), (18, 19), (18, -20), 3)
        circle(c, (80, 190, 220), 18, -22, 4)

    # голова
    circle(c, DARK, 0, head, 13)
    circle(c, SKIN, 0, head, 12)
    if item == "ribbon":  # хвостики
        for side in (-1, 1):
            circle(c, hair, side * 14, head + 3, 6)
            circle(c, (240, 60, 110), side * 11, head - 4, 3)
    if back:
        circle(c, hair, 0, head - 1, 12)
    else:
        circle(c, hair, 0, head - 3, 12, draw_top_left=True, draw_top_right=True)
        for side in (-1, 1):
            x = side * 5 + look
            rect(c, (255, 255, 255), x - 3, head - 1, 6, 5, 2, outline=False)
            if pygame.time.get_ticks() % 3500 < 120:  # моргание
                rect(c, SKIN, x - 3, head - 1, 6, 5, outline=False)
                line(c, DARK, (x - 3, head + 1), (x + 3, head + 1), 1)
            else:
                circle(c, (45, 70, 110), x, head + 2, 2)
            line(c, hair, (x - 3, head - 3), (x + 3, head - 3), 1)
            circle(c, (235, 150, 140), side * 8 + look, head + 6, 2)  # румянец
        line(c, (200, 140, 115), (look, head + 2), (look, head + 5), 2)
        line(c, (160, 75, 70), (look - 3, head + 8), (look + 3, head + 8), 1)
        if item == "beard" or name == "Староста":
            poly(c, hair, [(-10, head + 5), (10, head + 5), (6, head + 15), (0, head + 20),
                           (-6, head + 15)])
            line(c, DARK, (-4, head + 8), (4, head + 8), 1)

    # головные уборы
    if item == "apron":
        circle(c, hair, 0, head - 14, 6)
        poly(c, (230, 80, 90), [(-12, head - 5), (-6, head - 13), (7, head - 13),
                                (12, head - 5)])
    elif item == "hat":
        rect(c, (45, 40, 65), -10, head - 25, 20, 18, 3)
        rect(c, (230, 190, 70), -10, head - 13, 20, 4)
        rect(c, (45, 40, 65), -17, head - 10, 34, 5, 2)
    elif item == "rod":
        rect(c, (225, 190, 95), -10, head - 18, 20, 11, 5)
        rect(c, (170, 70, 50), -10, head - 12, 20, 4, outline=False)
        rect(c, (225, 190, 95), -19, head - 9, 38, 5, 2)
    elif item == "spear":
        circle(c, (165, 172, 185), 0, head - 3, 14, draw_top_left=True, draw_top_right=True)
        rect(c, (130, 135, 150), -15, head - 5, 30, 4, 1)
        circle(c, (200, 45, 55), 0, head - 19, 4)


def render(screen, x, y, size, *args):
    canvas = pygame.Surface((CANVAS[0] * S, CANVAS[1] * S), pygame.SRCALPHA)
    draw_person(canvas, *args)
    target = (round(CANVAS[0] * size), round(CANVAS[1] * size))
    small = pygame.transform.smoothscale(canvas, target)
    screen.blit(small, (x - ORIGIN[0] * size, y - ORIGIN[1] * size))


def draw_npc(npc, screen, cam):
    x, y = round(npc.pos.x - cam[0]), round(npc.pos.y - cam[1])
    if not (-80 < x < W + 80 and -80 < y < H + 80):
        return
    size = 0.8 if npc.item == "ribbon" else 1
    render(screen, x, y, size, npc.name, npc.cloth, npc.hair, npc.item, npc.step)


def draw_hero(screen, body, step, facing):
    render(screen, body.centerx, body.y + 14, 1, "hero", (50, 85, 185),
           (110, 70, 35), "hero", step, facing)


# ---------- мир и эффекты ----------


def better_world():
    world, walls, houses = base_world()

    # мягкие тени от домов
    for house in houses:
        area = house.clip(world.get_rect())
        original = world.subsurface(area).copy()
        shade = pygame.Surface(world.get_size(), pygame.SRCALPHA)
        for grow in (16, 10, 4):
            pygame.draw.rect(shade, (0, 0, 0, 28),
                             house.move(12, 12).inflate(grow, grow), border_radius=12)
        world.blit(shade, (0, 0))
        world.blit(original, area)
        chimneys.append((house.x + house.width * 0.75, house.y + 8))

    # точки на воде для бликов
    rng = random.Random(3)
    for _ in range(6000):
        x, y = rng.randrange(world.get_width()), rng.randrange(world.get_height())
        r, g, b, _ = world.get_at((x, y))
        if b > r + 40 and b > g + 10 and len(water) < 90:
            water.append((x, y))

    sign = find_sign_spot(walls)
    draw_sign(world, sign)
    walls.append(pygame.Rect(sign.x + 30, sign.bottom - 20, sign.width - 60, 18))
    add_gardens(world, walls, houses, sign)
    village_fence(world, walls)
    return world, walls, houses


def effects(screen, world, player, npcs):
    now = pygame.time.get_ticks() / 1000
    cam = pygame.Vector2(
        max(0, min(player.centerx - W // 2, game.MAP_W * T - W)),
        max(0, min(player.centery - H // 2, game.MAP_H * T - H)))

    for i, point in enumerate(water):
        wave = math.sin(now * 2 + i)
        if wave > 0.6:
            x, y = pygame.Vector2(point) - cam
            pygame.draw.line(screen, (200, 235, 255), (x - 6 * wave, y), (x + 6 * wave, y), 2)

    if "puff" not in cache:
        cache["puff"] = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(cache["puff"], (225, 225, 225, 255), (12, 12), 11)
    for n, chimney in enumerate(chimneys):
        x, y = pygame.Vector2(chimney) - cam
        if -50 < x < W + 50 and -50 < y < H + 90:
            for i in range(4):
                life = (now * 0.35 + i / 4 + n * 0.13) % 1
                size = int(8 + life * 16)
                puff = pygame.transform.smoothscale(cache["puff"], (size, size))
                puff.set_alpha(int(130 * (1 - life)))
                screen.blit(puff, (x + life * 22 - size / 2, y - life * 60 - size / 2))

    # лёгкое затемнение по краям экрана
    if "edge" not in cache:
        small = pygame.Surface((32, 24), pygame.SRCALPHA)
        for x in range(32):
            for y in range(24):
                d = math.hypot((x - 15.5) / 16, (y - 11.5) / 12)
                small.set_at((x, y), (0, 0, 0, int(max(0, min(1, d - 0.65)) * 130)))
        cache["edge"] = pygame.transform.smoothscale(small, (W, H))
    screen.blit(cache["edge"], (0, 0))
    base_minimap(screen, world, player, npcs)


game.pretty_world = better_world
game.draw_minimap = effects
game.draw_hero = draw_hero
rpg.NPC.draw = draw_npc

if __name__ == "__main__":
    game.main()
