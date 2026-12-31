import math
import random

import pygame

TILE = 48
MAP_W, MAP_H = 60, 45
SCREEN_W, SCREEN_H = 960, 640
SPEED = 240
T = TILE

# x, y, ширина, высота (в тайлах), стены, крыша, кладка, форма крыши, декор, вывеска
HOUSES = [
    (8, 9, 5, 4, (196, 150, 100), (150, 50, 45), "planks", "trap", "flowers", ""),
    (16, 8, 6, 5, (225, 210, 180), (90, 60, 40), "timber", "gable", "barrels", "ТАВЕРНА"),
    (34, 9, 5, 4, (170, 90, 70), (60, 70, 90), "brick", "gable", "fence", ""),
    (42, 10, 4, 3, (150, 165, 120), (190, 150, 60), "planks", "flat", "wood", ""),
    (49, 9, 5, 4, (190, 190, 195), (60, 100, 140), "brick", "trap", "flowers", "ЛАВКА"),
    (8, 24, 6, 4, (120, 110, 105), (70, 65, 70), "brick", "flat", "barrels", "КУЗНИЦА"),
    (17, 25, 4, 3, (230, 190, 190), (130, 70, 130), "timber", "gable", "flowers", ""),
    (35, 23, 7, 5, (235, 230, 215), (40, 110, 100), "timber", "trap", "fence", "РАТУША"),
    (46, 24, 5, 4, (140, 100, 65), (80, 120, 50), "planks", "gable", "wood", ""),
    (10, 33, 5, 4, (210, 175, 120), (175, 90, 40), "timber", "flat", "fence", ""),
    (19, 34, 4, 3, (130, 160, 185), (45, 55, 110), "planks", "trap", "barrels", ""),
]


def shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


def draw_house(surf, spec, font, rng):
    x, y, w, h, wall, roof, texture, shape, decor, sign = spec
    r = pygame.Rect(x * T, y * T, w * T, h * T)
    roof_h = int(r.h * 0.45)
    body = pygame.Rect(r.x, r.y + roof_h, r.w, r.h - roof_h)
    dark = shade(wall, 0.65)

    pygame.draw.ellipse(surf, (60, 120, 55), (r.x - 10, r.bottom - 18, r.w + 20, 30))
    pygame.draw.rect(surf, wall, body)

    if texture == "planks":
        for px in range(body.x + 14, body.right, 14):
            pygame.draw.line(surf, dark, (px, body.y), (px, body.bottom), 2)
    elif texture == "brick":
        for row, py in enumerate(range(body.y, body.bottom, 12)):
            pygame.draw.line(surf, dark, (body.x, py), (body.right, py))
            for px in range(body.x + (row % 2) * 12, body.right, 24):
                pygame.draw.line(surf, dark, (px, py), (px, min(py + 12, body.bottom)))
    else:  # фахверк
        beam = (95, 60, 40)
        pygame.draw.rect(surf, beam, body, 5)
        for px in range(body.x, body.right - T + 1, T):
            pygame.draw.line(surf, beam, (px, body.y), (px, body.bottom), 4)
            pygame.draw.line(surf, beam, (px, body.bottom), (px + T, body.y), 3)

    # труба рисуется до крыши, чтобы низ прятался под ней
    chimney = pygame.Rect(r.right - 54, r.y + 2, 22, roof_h - 8)
    pygame.draw.rect(surf, (120, 70, 60), chimney)
    pygame.draw.rect(surf, (60, 40, 35), (chimney.x - 3, chimney.y, 28, 7))

    low = body.y + 8
    if shape == "gable":
        points = [(r.x - 12, low), (r.centerx, r.y - 10), (r.right + 12, low)]
    elif shape == "trap":
        points = [(r.x - 10, low), (r.x + 30, r.y), (r.right - 30, r.y), (r.right + 10, low)]
    else:
        points = [(r.x - 6, low), (r.x - 6, r.y + 14), (r.right + 6, r.y + 14), (r.right + 6, low)]
    pygame.draw.polygon(surf, roof, points)
    for py in range(r.y + 22, low, 12):
        pygame.draw.line(surf, shade(roof, 0.75), (r.x + 34, py), (r.right - 34, py), 2)
    pygame.draw.polygon(surf, shade(roof, 0.55), points, 4)

    door = pygame.Rect(r.centerx - 17, r.bottom - 52, 34, 52)
    pygame.draw.rect(surf, (90, 55, 30), door, border_top_left_radius=16,
                     border_top_right_radius=16)
    pygame.draw.circle(surf, (240, 200, 80), (door.right - 8, door.centery + 6), 3)

    for wx in (r.x + 16, r.right - 46):
        window = pygame.Rect(wx, body.y + 24, 30, 28)
        pygame.draw.rect(surf, (255, 225, 130), window)
        pygame.draw.rect(surf, (80, 50, 30), window, 3)
        pygame.draw.line(surf, (80, 50, 30), window.midtop, window.midbottom, 2)
        pygame.draw.line(surf, (80, 50, 30), window.midleft, window.midright, 2)
        if decor == "flowers":
            pygame.draw.rect(surf, (110, 70, 40), (wx - 2, window.bottom, 34, 7))
            for fx in range(wx + 3, wx + 30, 8):
                color = rng.choice([(230, 70, 90), (250, 220, 70), (200, 100, 220)])
                pygame.draw.circle(surf, color, (fx, window.bottom), 4)

    if decor == "barrels":
        for bx in (r.x + 6, r.x + 30):
            pygame.draw.ellipse(surf, (140, 90, 45), (bx, r.bottom - 28, 22, 30))
            pygame.draw.line(surf, (60, 60, 60), (bx, r.bottom - 13), (bx + 21, r.bottom - 13), 3)
    elif decor == "wood":
        for row in range(3):
            for i in range(4 - row):
                pos = (r.right - 52 + i * 13 + row * 6, r.bottom - 6 - row * 11)
                pygame.draw.circle(surf, (160, 110, 60), pos, 7)
                pygame.draw.circle(surf, (100, 65, 35), pos, 7, 2)
    elif decor == "fence":
        for left, right in ((r.x, door.x - 10), (door.right + 10, r.right)):
            pygame.draw.line(surf, (200, 170, 120), (left, r.bottom - 8), (right, r.bottom - 8), 4)
            for px in range(left, right, 14):
                pygame.draw.rect(surf, (220, 190, 140), (px, r.bottom - 20, 6, 22))

    if sign:
        text = font.render(sign, True, (60, 35, 20))
        board = text.get_rect(center=(r.centerx, body.y + 13)).inflate(14, 6)
        pygame.draw.rect(surf, (225, 190, 120), board, border_radius=4)
        pygame.draw.rect(surf, (90, 55, 30), board, 2, border_radius=4)
        surf.blit(text, text.get_rect(center=board.center))


def make_world():
    rng = random.Random(7)
    surf = pygame.Surface((MAP_W * T, MAP_H * T)).convert()
    surf.fill((86, 160, 72))
    for _ in range(9000):  # травинки
        px, py = rng.randrange(MAP_W * T), rng.randrange(MAP_H * T)
        color = rng.choice([(70, 140, 60), (105, 180, 85)])
        pygame.draw.line(surf, color, (px, py), (px + 2, py - 6), 2)

    paths = {(x, y) for x in range(5, 56) for y in (14, 15, 29, 30)}
    paths |= {(x, y) for x in (28, 29) for y in range(5, 41)}
    for x, y in paths:
        pygame.draw.rect(surf, (194, 165, 110), (x * T, y * T, T, T))
        for _ in range(6):
            pos = (x * T + rng.randrange(5, T - 5), y * T + rng.randrange(5, T - 5))
            pygame.draw.circle(surf, (168, 140, 92), pos, rng.randint(2, 4))

    water = {(x, y) for x in range(37, 52) for y in range(33, 42)
             if ((x - 44) / 7) ** 2 + ((y - 37) / 4) ** 2 <= 1}
    for x, y in water:
        pygame.draw.rect(surf, (215, 195, 135), (x * T - 9, y * T - 9, T + 18, T + 18),
                         border_radius=18)
    for x, y in water:
        pygame.draw.rect(surf, (60, 130, 200), (x * T, y * T, T, T))
        if rng.random() < 0.4:
            pygame.draw.arc(surf, (150, 200, 240), (x * T + 8, y * T + 14, 26, 14), 0.3, 2.8, 2)

    houses = [pygame.Rect(h[0] * T, h[1] * T, h[2] * T, h[3] * T) for h in HOUSES]
    font = pygame.font.SysFont("arial", 16, bold=True)
    for spec in HOUSES:
        draw_house(surf, spec, font, rng)

    # колодец на площади
    well = pygame.Rect(25 * T, 20 * T, 2 * T, 2 * T)
    pygame.draw.ellipse(surf, (150, 150, 155), well.inflate(-12, -24))
    pygame.draw.ellipse(surf, (40, 70, 110), well.inflate(-36, -48))
    for px in (well.x + 10, well.right - 16):
        pygame.draw.rect(surf, (100, 65, 35), (px, well.y, 6, 52))
    pygame.draw.polygon(surf, (150, 60, 45), [(well.x, well.y + 12), (well.centerx, well.y - 18),
                                              (well.right, well.y + 12)])

    solid = [(x * T, y * T, T, T) for x, y in water]
    village = pygame.Rect(5, 4, 51, 38)
    for y in range(MAP_H):
        for x in range(MAP_W):
            border = x in (0, MAP_W - 1) or y in (0, MAP_H - 1)
            free = (x, y) not in paths | water
            chance = 0.015 if village.collidepoint(x, y) else 0.22
            cell = pygame.Rect(x * T, y * T, T, T)
            blocked = cell.colliderect(well) or cell.collidelist(
                [h.inflate(T * 2, T * 2) for h in houses]) != -1
            if border or (free and not blocked and rng.random() < chance):
                green = rng.choice([(34, 100, 45), (45, 120, 50), (60, 115, 40)])
                cx, cy = cell.center
                pygame.draw.rect(surf, (100, 65, 35), (cx - 5, cy + 6, 10, 18))
                for dx, dy, rad in ((-10, 4, 15), (10, 4, 15), (0, -8, 19)):
                    pygame.draw.circle(surf, green, (cx + dx, cy + dy), rad)
                pygame.draw.circle(surf, shade(green, 1.35), (cx - 5, cy - 14), 6)
                solid.append(cell)
            elif free and not blocked and rng.random() < 0.08:
                pos = (cell.x + rng.randrange(8, 40), cell.y + rng.randrange(8, 40))
                color = rng.choice([(245, 245, 245), (250, 215, 60), (220, 90, 110)])
                pygame.draw.circle(surf, color, pos, 5)
                pygame.draw.circle(surf, (240, 160, 30), pos, 2)

    walls = houses + [well.inflate(-16, -24)] + [pygame.Rect(s) for s in solid]
    return surf, walls, houses


def move(player, dx, dy, walls):
    for mx, my in ((dx, 0), (0, dy)):
        player.x += mx
        player.y += my
        for wall in walls:
            if not player.colliderect(wall):
                continue
            if mx > 0:
                player.right = wall.left
            if mx < 0:
                player.left = wall.right
            if my > 0:
                player.bottom = wall.top
            if my < 0:
                player.top = wall.bottom


def draw_hero(screen, body, step, facing):
    x, y = body.centerx, body.y
    swing = int(math.sin(step) * 5)
    pygame.draw.ellipse(screen, (50, 100, 45), (x - 16, body.bottom - 6, 32, 12))
    pygame.draw.rect(screen, (70, 45, 30), (x - 11, body.bottom - 10 + min(swing, 0), 9, 12))
    pygame.draw.rect(screen, (70, 45, 30), (x + 2, body.bottom - 10 + min(-swing, 0), 9, 12))
    pygame.draw.rect(screen, (170, 40, 50), (x - 16, y + 6, 32, 22), border_radius=8)  # плащ
    pygame.draw.rect(screen, (50, 80, 180), (x - 11, y + 7, 22, 20), border_radius=5)
    pygame.draw.circle(screen, (240, 200, 160), (x, y - 2), 13)
    pygame.draw.circle(screen, (110, 70, 35), (x, y - 8), 12,
                       draw_top_left=True, draw_top_right=True)
    fx, fy = facing
    if fy >= 0:  # лицо не видно, когда идём вверх
        for eye in (-5, 5):
            pygame.draw.circle(screen, (30, 30, 30), (x + eye + fx * 4, y), 2)


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Деревня")
    clock = pygame.time.Clock()

    world, walls, houses = make_world()
    player = pygame.Rect(28 * T + 30, 20 * T, 26, 32)
    held = set()
    step, facing, time = 0.0, (0, 1), 0.0

    running = True
    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        time += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                held.add(event.scancode)
            elif event.type == pygame.KEYUP:
                held.discard(event.scancode)

        dx = (pygame.KSCAN_D in held) - (pygame.KSCAN_A in held)
        dy = (pygame.KSCAN_S in held) - (pygame.KSCAN_W in held)
        if dx or dy:
            direction = pygame.Vector2(dx, dy)
            direction.scale_to_length(SPEED * dt)
            move(player, round(direction.x), round(direction.y), walls)
            step += dt * 14
            facing = (dx, dy)
        else:
            step = 0.0

        cam_x = max(0, min(player.centerx - SCREEN_W // 2, MAP_W * T - SCREEN_W))
        cam_y = max(0, min(player.centery - SCREEN_H // 2, MAP_H * T - SCREEN_H))
        screen.blit(world, (0, 0), (cam_x, cam_y, SCREEN_W, SCREEN_H))
        draw_hero(screen, player.move(-cam_x, -cam_y), step, facing)

        for i, house in enumerate(houses):  # дым из труб
            for puff in range(3):
                phase = (time * 0.5 + puff / 3 + i * 0.17) % 1
                pos = (house.right - 43 - cam_x + math.sin(phase * 6) * 6,
                       house.y - phase * 45 - cam_y)
                gray = int(235 - phase * 60)
                pygame.draw.circle(screen, (gray, gray, gray), pos, 4 + phase * 6)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
