"""Удар рукой, бегство женских NPC, кровь, тела с закрытыми глазами.

Подключать ПОСЛЕ fight (fight.py и start.py это делают).
"""
import random

import pygame

import fight
import game
import play
import rpg

FEMALE = {"Марта", "Лиза"}
HIT_KEYS = {pygame.KSCAN_F}
RUN_SPEED = 190
PUNCH_MS = 220
BLOOD = (170, 10, 15)

guards, drops, corpses = [], [], {}
punch_start = -1000
hero_hp = None


def splash(x, y, count=24):
    """Брызги в координатах мира."""
    now = pygame.time.get_ticks()
    for _ in range(count):
        drops.append((x, y, random.uniform(-90, 90), random.uniform(-160, 10),
                      now, random.randint(2, 5)))


def draw_drops(screen, cam):
    now = pygame.time.get_ticks()
    drops[:] = [d for d in drops if now - d[4] < 700]
    for x, y, vx, vy, born, r in drops:
        t = (now - born) / 1000
        pos = (x + vx * t - cam[0], y + vy * t + 250 * t * t - cam[1])
        pygame.draw.circle(screen, BLOOD, pos, r)


# ---------- бегство ----------

old_guard_init = game.Guard.__init__
old_villager_update = game.Villager.update


def guard_init(self, name):
    old_guard_init(self, name)
    guards.append(self)


def flee_route(actor):
    """Маршрут по дорогам: домой или к страже, смотря что ближе."""
    npc = actor.npc
    home, _, road = game.SCHEDULE[npc.name]
    road_y = game.px((0, road)).y
    home_pos = game.px(home)
    alive = [g for g in guards if not g.npc.dead]
    guard = min(alive, key=lambda g: npc.pos.distance_to(g.npc.pos), default=None)
    route = [pygame.Vector2(npc.pos.x, road_y)]
    if guard is None or npc.pos.distance_to(home_pos) <= npc.pos.distance_to(guard.npc.pos):
        return route + [pygame.Vector2(home_pos.x, road_y), home_pos], True
    target = guard.npc.pos.copy()
    guard_y = game.px((0, guard.road)).y
    if guard.road != road:  # переходим по вертикальной дороге
        cross = game.px((29, 0)).x
        route += [pygame.Vector2(cross, road_y), pygame.Vector2(cross, guard_y)]
    else:
        guard_y = road_y
    return route + [pygame.Vector2(target.x, guard_y), target], False


def villager_update(self, dt, t, player, lit):
    npc = self.npc
    hurt = npc.hp < getattr(npc, "flee_hp", fight.NPC_HP)
    npc.flee_hp = npc.hp
    if npc.name in FEMALE and hurt and not npc.dead:
        self.route, self.to_home = flee_route(self)
        self.fleeing, self.safe_time, self.hidden = True, 20.0, False

    if npc.dead or not getattr(self, "fleeing", False):
        old_villager_update(self, dt, t, player, lit)
        return

    fight.state["updated"] = True
    npc.near = self.at_work = False
    npc.step = 0
    if self.route:
        npc.pos.move_towards_ip(self.route[0], RUN_SPEED * dt)
        npc.step = pygame.time.get_ticks() / 70
        if npc.pos == self.route[0]:
            self.route.pop(0)
        return
    self.hidden = self.to_home  # дома прячется
    self.safe_time -= dt
    if self.safe_time <= 0:  # успокоилась, возвращается к делам
        self.fleeing, self.goal, self.hidden = False, None, False


# ---------- кровь и тела ----------

old_npc_draw = rpg.NPC.draw


def make_body(npc):
    """Тело на боку лицом вверх, глаз закрыт."""
    body = pygame.Surface((120, 120), pygame.SRCALPHA)
    play.render(body, 60, 64, 1, npc.name, npc.cloth, npc.hair, npc.item, 0, (1, 0))
    pygame.draw.circle(body, game.SKIN, (68, 48), 3)  # стираем открытый глаз
    pygame.draw.line(body, (60, 35, 30), (65, 48), (71, 48), 2)  # веко
    return pygame.transform.rotate(body, 90)


def npc_draw(npc, screen, cam):
    if npc.hp < getattr(npc, "seen_hp", fight.NPC_HP):
        splash(npc.pos.x, npc.pos.y - 10)
    npc.seen_hp = npc.hp

    if not npc.dead:
        old_npc_draw(npc, screen, cam)
        if npc.hp < fight.NPC_HP:  # полоска здоровья
            x, y = npc.pos - cam
            pygame.draw.rect(screen, (60, 20, 20), (x - 20, y - 46, 40, 6))
            pygame.draw.rect(screen, (90, 210, 80),
                             (x - 20, y - 46, 40 * npc.hp / fight.NPC_HP, 6))
        draw_drops(screen, cam)
        return

    if npc.name not in corpses:
        corpses[npc.name] = make_body(npc), pygame.time.get_ticks()

    image, died = corpses[npc.name]
    pos = npc.pos - cam
    size = min(1, 0.3 + (pygame.time.get_ticks() - died) / 3000)  # лужа растекается
    for dx, dy, w, h in ((0, 6, 80, 40), (-24, 18, 38, 22), (24, -2, 34, 20)):
        area = pygame.Rect(0, 0, w * size, h * size)
        area.center = (pos.x + dx, pos.y + dy)
        pygame.draw.ellipse(screen, (125, 8, 12), area)
    screen.blit(image, image.get_rect(center=(pos.x, pos.y)))
    draw_drops(screen, cam)


# ---------- удар рукой и кровь героя ----------

old_events = pygame.event.get
old_player_draw = game.draw_player


def events(*args, **kwargs):
    global punch_start
    result = old_events(*args, **kwargs)
    now = pygame.time.get_ticks()
    for event in result:
        if (event.type == pygame.KEYDOWN and event.scancode in HIT_KEYS
                and now - punch_start > PUNCH_MS):
            punch_start = now
    return result


def player_draw(screen, rect, step, facing, has_cat):
    global hero_hp
    old_player_draw(screen, rect, step, facing, has_cat)
    now = pygame.time.get_ticks()

    # rect в экранных координатах, поэтому камера для брызг нулевая не нужна
    hp = fight.hero.get("hp", 0)
    if hero_hp is not None and hp < hero_hp:
        for _ in range(20):
            pos = (rect.centerx + random.randint(-28, 28),
                   rect.centery + random.randint(-25, 25))
            pygame.draw.circle(screen, BLOOD, pos, random.randint(2, 5))
    hero_hp = hp

    k = (now - punch_start) / PUNCH_MS
    if k >= 1 or fight.hero.get("weapon") != "Кулаки":
        return
    reach = 30 * (1 - abs(2 * k - 1))  # вперёд и назад
    direction = pygame.Vector2(facing)
    direction = direction.normalize() if direction.length() else pygame.Vector2(0, 1)
    start = pygame.Vector2(rect.centerx, rect.centery + 4)
    fist = start + direction * (10 + reach)
    pygame.draw.line(screen, (30, 30, 36), start, fist, 9)
    pygame.draw.circle(screen, game.SKIN, fist, 7)
    pygame.draw.circle(screen, (90, 55, 40), fist, 7, 2)


game.Guard.__init__ = guard_init
game.Villager.update = villager_update
rpg.NPC.draw = npc_draw
pygame.event.get = events
game.draw_player = player_draw
