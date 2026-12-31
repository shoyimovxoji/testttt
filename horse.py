"""Конь: H, чтобы сесть или слезть. Подключается через horse.install()."""
import math

import pygame

import game

T = game.T
WALK_SPEED = game.SPEED
RIDE_SPEED = game.SPEED * 1.8
BROWN, DARK, MANE = (145, 90, 50), (80, 48, 28), (45, 28, 18)

horse = {"pos": pygame.Vector2(26.5 * T, 17.5 * T), "riding": False,
         "player": None, "view": "right", "torch": 0, "installed": False}


def draw_side(canvas, step):
    """Вид сбоку, мордой вправо."""
    swing = math.sin(step) * 8
    for hip, move in ((30, swing), (40, -swing), (66, -swing), (76, swing)):
        pygame.draw.line(canvas, DARK, (hip, 58), (hip + move, 80), 7)
        pygame.draw.circle(canvas, MANE, (hip + move, 81), 4)
    pygame.draw.line(canvas, MANE, (24, 46), (8, 68 + swing / 2), 9)  # хвост
    pygame.draw.ellipse(canvas, BROWN, (20, 36, 66, 32))
    pygame.draw.polygon(canvas, BROWN, [(68, 46), (82, 14), (95, 22), (86, 56)])
    pygame.draw.ellipse(canvas, BROWN, (78, 10, 30, 19))
    pygame.draw.polygon(canvas, BROWN, [(82, 14), (84, 1), (91, 12)])  # ухо
    pygame.draw.line(canvas, MANE, (80, 14), (68, 46), 8)
    pygame.draw.circle(canvas, (20, 15, 10), (93, 17), 2)
    pygame.draw.rect(canvas, (170, 40, 50), (39, 35, 28, 17), border_radius=6)  # седло


def draw_legs(canvas, step):
    """Ноги для вида спереди и сзади: поднимаются по очереди."""
    lift = math.sin(step) * 5
    for x, up in ((43, max(lift, 0)), (67, max(-lift, 0))):
        pygame.draw.line(canvas, DARK, (x, 56), (x, 81 - up), 8)
        pygame.draw.circle(canvas, MANE, (x, 81 - up), 5)


def draw_head_front(canvas):
    pygame.draw.polygon(canvas, BROWN, [(45, 56), (49, 32), (61, 32), (65, 56)])  # шея
    for side in (-1, 1):  # уши
        pygame.draw.polygon(canvas, BROWN, [(55 + side * 5, 30), (55 + side * 13, 17),
                                            (55 + side * 12, 34)])
    pygame.draw.ellipse(canvas, BROWN, (44, 27, 22, 36))
    pygame.draw.ellipse(canvas, DARK, (46, 50, 18, 14))  # нос
    pygame.draw.line(canvas, MANE, (55, 26), (55, 39), 7)  # чёлка
    for side in (-1, 1):
        pygame.draw.circle(canvas, (20, 15, 10), (55 + side * 7, 41), 2)
        pygame.draw.circle(canvas, MANE, (55 + side * 4, 57), 2)


def draw_head_back(canvas):
    pygame.draw.polygon(canvas, BROWN, [(45, 50), (49, 16), (61, 16), (65, 50)])
    for side in (-1, 1):
        pygame.draw.polygon(canvas, BROWN, [(55 + side * 3, 14), (55 + side * 11, 0),
                                            (55 + side * 11, 18)])
    pygame.draw.ellipse(canvas, BROWN, (45, 8, 20, 24))
    pygame.draw.line(canvas, MANE, (55, 10), (55, 50), 7)  # грива


def draw_rump(canvas, step):
    pygame.draw.ellipse(canvas, BROWN, (33, 43, 44, 30))
    sway = math.sin(step) * 4
    pygame.draw.line(canvas, MANE, (55, 49), (55 + sway, 76), 10)  # хвост


def make_layers(view, step):
    """(слой позади всадника, слой перед всадником)."""
    back = pygame.Surface((110, 90), pygame.SRCALPHA)
    front = pygame.Surface((110, 90), pygame.SRCALPHA)
    pygame.draw.ellipse(back, (0, 0, 0, 70),
                        (14, 76, 82, 12) if view in ("left", "right") else (32, 76, 46, 12))
    if view in ("left", "right"):
        draw_side(back, step)
        if view == "left":
            back = pygame.transform.flip(back, True, False)
    elif view == "down":  # лицом к нам: голова перед всадником
        draw_legs(back, step)
        pygame.draw.ellipse(back, BROWN, (33, 36, 44, 36))
        draw_head_front(front)
    else:  # спиной к нам: круп перед всадником
        draw_legs(back, step)
        draw_head_back(back)
        pygame.draw.ellipse(back, BROWN, (35, 40, 40, 30))
        draw_rump(front, step)
    return back, front


def near_horse():
    player = horse["player"]
    return player is not None and horse["pos"].distance_to(player.center) < 80


def toggle():
    player = horse["player"]
    if horse["riding"]:
        horse["pos"].update(player.center)
        horse["riding"] = False
    elif near_horse():
        horse["riding"] = True
    game.SPEED = RIDE_SPEED if horse["riding"] else WALK_SPEED


def install():
    if horse["installed"]:
        return
    horse["installed"] = True
    old_events = pygame.event.get
    old_player = game.draw_player
    old_torch = game.draw_torch
    old_minimap = game.draw_minimap

    def events(*args, **kwargs):
        result = old_events(*args, **kwargs)
        for event in result:
            if event.type == pygame.KEYDOWN and event.scancode == pygame.KSCAN_H:
                toggle()
        return result

    def player_draw(screen, rect, step, facing, has_cat):
        if not horse["riding"]:
            old_player(screen, rect, step, facing, has_cat)
            return
        if facing[0]:  # по диагонали показываем вид сбоку
            horse["view"] = "right" if facing[0] > 0 else "left"
        elif facing[1]:
            horse["view"] = "down" if facing[1] > 0 else "up"
        back, front = make_layers(horse["view"], step)
        place = (rect.centerx - 55, rect.bottom - 74)
        screen.blit(back, place)
        old_player(screen, rect.move(0, -30), step, facing, has_cat)
        screen.blit(front, place)
        side = {"right": 1, "left": -1}.get(horse["view"])
        if side:  # нога всадника на боку коня
            x, y = rect.centerx, rect.bottom - 30
            pygame.draw.line(screen, (70, 55, 45), (x, y), (x + side * 5, y + 18), 8)

    def torch_draw(screen, pos, burning, glow):
        old_torch(screen, pos, burning, glow)
        index = horse["torch"] % len(game.TORCHES)
        horse["torch"] += 1
        # после последнего факела рисуем коня, ночь затемнит и его
        if index == len(game.TORCHES) - 1 and not horse["riding"]:
            camera = game.px(game.TORCHES[index]) - pos
            x, y = horse["pos"] - camera
            for layer in make_layers(horse["view"], 0):
                screen.blit(layer, (x - 55, y - 58))

    def minimap(screen, world, player, npcs):
        horse["player"] = player
        old_minimap(screen, world, player, npcs)
        font = pygame.font.SysFont("arial", 18, bold=True)
        if horse["riding"] or near_horse():
            text = "H: слезть" if horse["riding"] else "H: сесть на коня"
            game.label(screen, font, text, (game.SCREEN_W // 2, game.SCREEN_H - 24))

    pygame.event.get = events
    game.draw_player = player_draw
    game.draw_torch = torch_draw
    game.draw_minimap = minimap
