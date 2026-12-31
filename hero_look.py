"""Новый вид героя. Импортировать ПОСЛЕ play, fight и effects."""
import math

import pygame

import game
import play  # noqa: F401  сначала play ставит свой draw_hero, потом мы заменяем

SCALE = 1.18          # герой крупнее остальных
S = 4                 # суперсэмплинг для гладких краёв
W, H, OX, OY = 80, 90, 40, 55

SKIN = (214, 165, 125)
HAIR = (18, 16, 20)
COAT = (30, 30, 36)
COAT_EDGE = (78, 78, 90)
SHIRT = (128, 130, 136)
PANTS = (105, 72, 45)
BOOTS = (38, 28, 22)
STUBBLE = (105, 82, 70)


def pt(x, y):
    return (round((OX + x) * S), round((OY + y) * S))


def poly(c, color, points, edge=None):
    pts = [pt(*p) for p in points]
    pygame.draw.polygon(c, color, pts)
    if edge:
        pygame.draw.polygon(c, edge, pts, S)


def line(c, color, a, b, width):
    pygame.draw.line(c, color, pt(*a), pt(*b), round(width * S))


def circle(c, color, x, y, r, **kwargs):
    pygame.draw.circle(c, color, pt(x, y), round(r * S), **kwargs)


def shadow(c):
    pygame.draw.ellipse(c, (0, 0, 0, 70), (pt(-17, 12), (34 * S, 10 * S)))


def legs_front(c, step):
    for side in (-1, 1):
        lift = max(0, side * math.sin(step)) * 4
        line(c, PANTS, (side * 5, 4), (side * 6, 15 - lift), 7)
        line(c, BOOTS, (side * 6, 13 - lift), (side * 6, 17 - lift), 8)


def draw_front(c, step):
    sway = math.sin(step) * 2
    shadow(c)
    legs_front(c, step)
    # полы плаща по бокам
    for s in (-1, 1):
        poly(c, COAT, [(s * 7, -7), (s * 14, -5), (s * (17 + sway), 13), (s * 6, 11)], COAT_EDGE)
    poly(c, SHIRT, [(-8, -7), (8, -7), (6, 7), (-6, 7)])
    line(c, BOOTS, (-6, 6), (6, 6), 3)
    for s in (-1, 1):
        # борта и воротник
        poly(c, COAT, [(s * 4, -7), (s * 12, -7), (s * 10, 8), (s * 5, 8)])
        poly(c, COAT_EDGE, [(s * 3, -8), (s * 9, -10), (s * 6, -1)])
        arm = s * sway
        line(c, COAT, (s * 12, -4), (s * 15, 5 + arm), 7)
        circle(c, SKIN, s * 15, 8 + arm, 3.5)
    # волосы сзади до плеч
    poly(c, HAIR, [(-10, -26), (10, -26), (14, -9), (8, -7), (-8, -7), (-14, -9)])
    poly(c, SKIN, [(-9, -24), (9, -24), (9, -14), (5, -7), (-5, -7), (-9, -14)])
    poly(c, STUBBLE, [(-8, -13), (-4, -12), (4, -12), (8, -13), (5, -7), (-5, -7)])
    line(c, (120, 60, 55), (-3, -10.5), (3, -10.5), 1)
    for s in (-1, 1):
        line(c, HAIR, (s * 7, -20), (s * 2, -18.5), 2)  # хмурые брови
        circle(c, (25, 25, 30), s * 4, -16.5, 1.4)
    line(c, (130, 70, 60), (3, -22), (7, -13), 0.8)  # шрам
    poly(c, HAIR, [(-12, -19), (-11, -28), (-3, -32), (8, -30), (12, -19),
                   (8, -23), (2, -22), (-1, -26), (-8, -22)])


def draw_back(c, step):
    sway = math.sin(step) * 2
    shadow(c)
    legs_front(c, step)
    for s in (-1, 1):
        line(c, COAT, (s * 12, -4), (s * 15, 5 + s * sway), 7)
        circle(c, SKIN, s * 15, 8 + s * sway, 3.5)
    poly(c, COAT, [(-12, -8), (12, -8), (17 + sway, 14), (-17 + sway, 14)], COAT_EDGE)
    line(c, COAT_EDGE, (0, 2), (sway, 14), 1)
    circle(c, HAIR, 0, -19, 12)
    poly(c, HAIR, [(-12, -19), (12, -19), (13, -7), (7, -4), (0, -7), (-7, -4), (-13, -7)])


def draw_side(c, step):
    """Смотрит вправо."""
    swing = math.sin(step) * 6
    shadow(c)
    line(c, (22, 22, 27), (0, -3), (-swing, 7), 6)  # дальняя рука
    # плащ развевается сзади
    poly(c, COAT, [(-6, -7), (3, -6), (-5, 13), (-19 - abs(swing) / 2, 12)], COAT_EDGE)
    for x in (-swing, swing):
        line(c, PANTS, (0, 5), (x, 15), 7)
        line(c, BOOTS, (x - 1, 15), (x + 5, 16), 5)
    poly(c, COAT, [(-9, -7), (7, -7), (8, 9), (-9, 9)])
    poly(c, SHIRT, [(3, -6), (8, -6), (8, 6), (4, 6)])
    line(c, COAT_EDGE, (3, -8), (5, 9), 1.5)
    line(c, COAT, (0, -3), (swing, 7), 7)
    circle(c, SKIN, swing, 9, 3.5)
    poly(c, SKIN, [(-5, -26), (9, -25), (10, -18), (14, -15), (10, -13),
                   (10, -8), (3, -7), (-5, -12)])
    poly(c, STUBBLE, [(2, -12), (10, -12), (10, -8), (3, -7)])
    line(c, HAIR, (5, -20), (11, -18), 2)
    circle(c, (25, 25, 30), 8, -16.5, 1.4)
    poly(c, HAIR, [(11, -23), (6, -31), (-5, -32), (-12, -25), (-15, -9),
                   (-6, -6), (-3, -16), (0, -24)])


def draw_hero(screen, body, step, facing):
    canvas = pygame.Surface((W * S, H * S), pygame.SRCALPHA)
    if facing[0]:
        draw_side(canvas, step)
        if facing[0] < 0:
            canvas = pygame.transform.flip(canvas, True, False)
    elif facing[1] < 0:
        draw_back(canvas, step)
    else:
        draw_front(canvas, step)
    small = pygame.transform.smoothscale(canvas, (round(W * SCALE), round(H * SCALE)))
    feet_fix = 16 * (SCALE - 1)  # ноги остаются на том же уровне
    screen.blit(small, (body.centerx - OX * SCALE, body.y + 14 - feet_fix - OY * SCALE))


game.draw_hero = draw_hero
