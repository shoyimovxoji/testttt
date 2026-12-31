"""Запуск: python fight.py (рядом play.py, village.py, effects.py и остальные файлы)."""
import random
import sys
from collections import deque

import pygame

import play
import game
import rpg

T = game.T
CELL = T // 2
NPC_HP, HERO_HP = 30, 50
DAMAGE = {"Кулаки": 5, "Копьё": 10, "Молот": 10, "Меч": 15}
HIT_KEY, LOOT_KEY = pygame.KSCAN_F, pygame.KSCAN_R

actors, walls, blocked, pressed = [], [], set(), set()
hero = {}


def reset_hero():
    hero.update(hp=HERO_HP, weapon="Кулаки", weapons=["Кулаки", "Меч"],
                armor="Кожаная броня", helmet="Кожаный шлем", loot=[])


reset_hero()
state = {"alarm": False, "updated": False, "cooldown": 0.0, "swing": 0.0,
         "message": "", "time": 0.0, "paths": {}, "path_time": 0.0, "game": None}


def say(text):
    state["message"], state["time"] = text, 3.0


# ---------- перехват мира, игры, клавиш и персонажей ----------

old_world = game.pretty_world


def world_with_walls():
    world, new_walls, houses = old_world()
    walls.extend(new_walls)
    for x in range(game.MAP_W * 2):
        for y in range(game.MAP_H * 2):
            body = pygame.Rect(0, 0, 18, 18)
            body.center = (x * CELL + CELL // 2, y * CELL + CELL // 2)
            if body.collidelist(walls) != -1:
                blocked.add((x, y))
    return world, new_walls, houses


old_game_init = game.Game.__init__


def game_init(self):
    old_game_init(self)
    state["game"] = self


old_events = pygame.event.get


def events(*args, **kwargs):
    result = old_events(*args, **kwargs)
    pressed.update(e.scancode for e in result if e.type == pygame.KEYDOWN)
    return result


def register(actor):
    actor.npc.hp = NPC_HP
    actor.npc.dead = actor.npc.looted = False
    actor.cooldown = 1.0
    actors.append(actor)


old_villager_init = game.Villager.__init__
old_guard_init = game.Guard.__init__
old_villager_update = game.Villager.update
old_guard_update = game.Guard.update


def villager_init(self, npc):
    old_villager_init(self, npc)
    register(self)


def guard_init(self, name):
    old_guard_init(self, name)
    register(self)


def villager_update(self, dt, t, player, lit):
    state["updated"] = True
    if self.npc.dead:
        self.npc.near = self.at_work = False
        return
    old_villager_update(self, dt, t, player, lit)


# ---------- стражники: поиск пути и атака ----------


def cell(pos):
    return int(pos[0]) // CELL, int(pos[1]) // CELL


def find_paths(target):
    """BFS от игрока: для каждой клетки следующий шаг в его сторону."""
    paths, queue = {target: target}, deque([target])
    while queue:
        x, y = current = queue.popleft()
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nxt not in paths and nxt not in blocked
                    and 0 <= nxt[0] < game.MAP_W * 2 and 0 <= nxt[1] < game.MAP_H * 2):
                paths[nxt] = current
                queue.append(nxt)
    return paths


def guard_update(self, dt, t, player, lit):
    state["updated"] = True
    npc = self.npc
    if npc.dead:
        npc.near = False
        return
    if not state["alarm"]:
        old_guard_update(self, dt, t, player, lit)
        return
    npc.near = False
    npc.step = 0
    self.cooldown -= dt
    if npc.pos.distance_to(player.center) < 46:
        if self.cooldown <= 0:
            self.cooldown = 1.2
            hero["hp"] -= DAMAGE["Копьё"]
        return
    here = cell(npc.pos)
    nxt = state["paths"].get(here)
    if nxt:
        goal = (nxt[0] * CELL + CELL // 2, nxt[1] * CELL + CELL // 2)
        npc.pos.move_towards_ip(goal, 115 * dt)
        npc.step = pygame.time.get_ticks() / 110


# ---------- удар, лут, смерть ----------


def attack(player):
    targets = [a for a in actors if not a.npc.dead and not a.hidden
               and a.npc.pos.distance_to(player.center) < 65]
    state["cooldown"], state["swing"] = 0.4, 0.2
    if not targets:
        return
    npc = min(targets, key=lambda a: a.npc.pos.distance_to(player.center)).npc
    npc.hp -= DAMAGE[hero["weapon"]]
    state["alarm"] = True
    if npc.hp <= 0:
        npc.hp, npc.dead = 0, True
        say(f"{npc.name} повержен. R: обыскать")
    else:
        say(f"{npc.name}: {npc.hp}/{NPC_HP} HP. Стража!")


def loot(player):
    for actor in actors:
        npc = actor.npc
        if not npc.dead or npc.looted or npc.pos.distance_to(player.center) > 70:
            continue
        npc.looted = True
        gold = random.randint(5, 30)
        state["game"].gold += gold
        weapon = None
        if isinstance(actor, game.Guard):
            weapon = "Копьё"
            hero["armor"], hero["helmet"] = "Стальная броня", "Стальной шлем"
            hero["loot"] += ["нагрудник стража", "шлем стража"]
        elif npc.item == "beard":
            weapon = "Молот"
        if weapon and weapon not in hero["weapons"]:
            hero["weapons"].append(weapon)
        say(f"Добыча: {gold} золота" + (f", {weapon}" if weapon else "")
            + (", броня, шлем" if isinstance(actor, game.Guard) else ""))
        return


old_minimap = game.draw_minimap
frame_clock = pygame.time.Clock()


def hud(screen, world, player, npcs):
    old_minimap(screen, world, player, npcs)
    font = pygame.font.SysFont("arial", 18, bold=True)
    # реальное время кадра; ограничение спасает от скачка после паузы
    elapsed = min(frame_clock.tick() / 1000, 0.05)
    if state["updated"]:  # во время диалога не деремся
        state["cooldown"] -= elapsed
        state["swing"] -= elapsed
        state["time"] -= elapsed
        state["path_time"] -= elapsed
        if state["alarm"] and state["path_time"] <= 0:
            state["paths"], state["path_time"] = find_paths(cell(player.center)), 0.4
        if HIT_KEY in pressed and state["cooldown"] <= 0:
            attack(player)
        if LOOT_KEY in pressed:
            loot(player)
        if pygame.KSCAN_Q in pressed:
            owned = hero["weapons"]
            hero["weapon"] = owned[(owned.index(hero["weapon"]) + 1) % len(owned)]
        if hero["hp"] <= 0:
            player.topleft = (28 * T + 30, 19 * T)
            hero["hp"], state["alarm"] = HERO_HP, False
            say("Тебя одолели! Ты очнулся у дороги")
    state["updated"] = False
    pressed.clear()

    pygame.draw.rect(screen, (60, 20, 20), (20, 80, 200, 18))
    pygame.draw.rect(screen, (210, 50, 50), (20, 80, max(0, hero["hp"]) * 4, 18))
    rpg.label(screen, font, f"HP {max(0, hero['hp'])}/{HERO_HP}", (120, 89))
    rpg.label(screen, font, f"Q: {hero['weapon']}  F: удар  R: обыск", (150, 120))
    if state["time"] > 0:
        rpg.label(screen, font, state["message"], (game.SCREEN_W // 2, 130))


# ---------- отрисовка героя и инвентаря ----------

old_player_draw = game.draw_player


def player_draw(screen, rect, step, facing, has_cat):
    old_player_draw(screen, rect, step, facing, has_cat)
    side = -1 if facing[0] < 0 else 1
    hand = pygame.Vector2(rect.centerx + side * 17, rect.centery + 6)
    reach = 16 if state["swing"] > 0 else 0
    weapon = hero["weapon"]
    if weapon == "Кулаки":
        return  # кулак рисует effects.py
    tip = hand + ((side * 30, -4) if reach else (side * 8, -30))
    pygame.draw.line(screen, (110, 70, 35) if weapon != "Меч" else (220, 225, 235),
                     hand, tip, 5)
    if weapon == "Молот":
        pygame.draw.rect(screen, (140, 145, 155), (tip.x - 8, tip.y - 6, 16, 12))
    else:
        pygame.draw.circle(screen, (220, 225, 235), tip, 4)


def inventory(screen, font, current):
    box = pygame.Rect(0, 0, 520, 280)
    box.center = screen.get_rect().center
    pygame.draw.rect(screen, (80, 55, 35), box, border_radius=14)
    pygame.draw.rect(screen, (210, 170, 90), box, 4, border_radius=14)
    lines = ["Экипировка (I: закрыть)",
             f"Оружие: {hero['weapon']} (урон {DAMAGE[hero['weapon']]})",
             f"Шлем: {hero['helmet']}",
             f"Броня: {hero['armor']}",
             "Арсенал (Q): " + ", ".join(hero["weapons"]),
             f"Золото: {current.gold}",
             "Вещи: хлеб, карта" + (", Барсик" if current.quest == "found" else ""),
             f"Трофеи стражи: {len(hero['loot'])}"]
    for i, text in enumerate(lines):
        rpg.label(screen, font, text, (box.centerx, box.y + 25 + i * 32))


game.pretty_world = world_with_walls
game.Game.__init__ = game_init
pygame.event.get = events
game.Villager.__init__ = villager_init
game.Guard.__init__ = guard_init
game.Villager.update = villager_update
game.Guard.update = guard_update
game.draw_minimap = hud
game.draw_player = player_draw
game.draw_inventory = inventory

if __name__ == "__main__":
    sys.modules["fight"] = sys.modules[__name__]  # чтобы модуль не загрузился дважды
    import effects  # noqa: F401  кровь, тела, кулак
    import inventory
    game.main()
