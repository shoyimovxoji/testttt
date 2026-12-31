"""Единая большая деревня и отдалённая камера. Запуск: python run.py"""
import os
import random
import runpy
import sys

import pygame

import game

FOLDER = os.path.dirname(os.path.abspath(__file__))
K = 2.4       # во сколько раз растёт каждая сторона карты
ZOOM = 1.25   # отдаление камеры
RIGHT = 80    # правый забор (тайлы)
GRASS = (86, 160, 72)

# x, y, ширина, высота, стены, крыша, кладка, форма крыши, декор, вывеска
NEW_HOUSES = [
    (59, 9, 5, 4, (205, 185, 140), (60, 120, 130), "timber", "gable", "wood", "ПЕКАРНЯ"),
    (66, 10, 4, 3, (175, 130, 95), (110, 140, 60), "planks", "trap", "flowers", ""),
    (72, 8, 6, 5, (180, 180, 170), (140, 60, 90), "brick", "flat", "fence", ""),
    (59, 24, 6, 4, (220, 195, 165), (170, 75, 45), "planks", "flat", "barrels", "АМБАР"),
    (67, 25, 4, 3, (160, 175, 195), (100, 65, 45), "brick", "trap", "flowers", ""),
    (73, 23, 5, 5, (230, 215, 160), (75, 80, 140), "timber", "trap", "fence", "ТРАВЫ"),
    (60, 36, 4, 3, (185, 110, 85), (80, 85, 90), "brick", "gable", "wood", ""),
    (66, 35, 5, 4, (190, 210, 180), (155, 100, 50), "timber", "flat", "flowers", ""),
    (73, 36, 4, 4, (145, 120, 140), (190, 140, 70), "planks", "gable", "barrels", ""),
]
# имя: (дом, работа, дорога по y)
NEW_SCHEDULE = {
    "Пекарь Анна": ((61, 13), (75, 13), 14),
    "Дед Матвей": ((69, 28), (62, 33), 29),
    "Травница Вера": ((75, 28), (68, 13), 29),
}
# имя: (одежда, волосы, предмет)
LOOKS = {
    "Пекарь Анна": ((230, 170, 90), (150, 80, 40), "apron"),
    "Дед Матвей": ((110, 120, 90), (200, 200, 200), "beard"),
    "Травница Вера": ((80, 150, 90), (60, 40, 30), "ribbon"),
}
# имя: (приветствие, вопрос, ответ)
TALKS = {
    "Пекарь Анна": ("Пирожки ещё горячие!", "С чем пирожки?", "С капустой и с яблоками."),
    "Дед Матвей": ("Эх, молодёжь...", "Как жизнь, дед?", "Раньше деревня была меньше!"),
    "Травница Вера": ("Тише, я считаю травы.", "Что собираешь?", "Мяту и зверобой."),
}
# стражники новой части: (пост, конец патруля, дорога, факелы)
NEW_GUARDS = {
    "Стражник Иван": ((62, 15), (74, 15), 15,
                      [(72, 16), (64, 16), (56, 16), (48, 16), (40, 16), (32, 16), (30, 22)]),
    "Стражник Пётр": ((62, 30), (74, 30), 30,
                      [(72, 31), (64, 31), (56, 31), (48, 31), (40, 31), (32, 31)]),
}

original_main = game.main
state, crops = {}, {}


def zoom_camera(modules):
    window_size = (game.SCREEN_W, game.SCREEN_H)
    w, h = int(window_size[0] * ZOOM), int(window_size[1] * ZOOM)
    for mod in modules:
        for name, value in (("SCREEN_W", w), ("SCREEN_H", h), ("W", w), ("H", h)):
            if hasattr(mod, name):
                setattr(mod, name, value)

    set_mode, flip = pygame.display.set_mode, pygame.display.flip

    def new_set_mode(*args, **kwargs):
        state["window"] = set_mode(window_size)
        state["canvas"] = pygame.Surface((w, h)).convert()
        return state["canvas"]

    def new_flip():
        pygame.transform.smoothscale(state["canvas"], window_size, state["window"])
        flip()

    pygame.display.set_mode = new_set_mode
    pygame.display.flip = new_flip
    pygame.display.get_surface = lambda: state["canvas"]


def scatter_grass(world, rng):
    """Одинаковая плотность травы, цветов и камней по всей карте."""
    w, h = world.get_size()
    for _ in range(w * h // 420):
        x, y = rng.randrange(w), rng.randrange(h)
        kind = rng.random()
        if kind < 0.93:
            color = rng.choice([(70, 140, 60), (105, 180, 85), (55, 125, 50)])
            for dx in (-3, 0, 3):
                pygame.draw.line(world, color, (x, y + 3), (x + dx, y - 4), 2)
        elif kind < 0.985:
            color = rng.choice([(250, 240, 240), (250, 210, 70), (220, 110, 180)])
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                pygame.draw.circle(world, color, (x + dx, y + dy), 3)
            pygame.draw.circle(world, (230, 150, 30), (x, y), 2)
        else:
            pygame.draw.ellipse(world, (105, 110, 105), (x - 6, y - 3, 12, 8))
            pygame.draw.ellipse(world, (165, 170, 160), (x - 4, y - 3, 7, 4))


def draw_tree(world, x, y, rng):
    """(x, y) это низ ствола."""
    shadow = pygame.Surface((100, 40), pygame.SRCALPHA)
    for grow, alpha in ((0, 35), (14, 35), (28, 40)):
        pygame.draw.ellipse(shadow, (0, 0, 0, alpha), shadow.get_rect().inflate(-grow, -grow // 2))
    world.blit(shadow, (x - 34, y - 22))
    pygame.draw.polygon(world, (105, 68, 38),
                        [(x - 11, y + 2), (x - 6, y - 36), (x + 6, y - 36), (x + 11, y + 2)])
    pygame.draw.line(world, (140, 95, 55), (x - 3, y - 4), (x - 2, y - 32), 3)
    base = rng.choice([(45, 120, 55), (60, 135, 50), (35, 105, 60)])
    blobs = ((-24, -46, 22), (24, -46, 22), (0, -40, 24), (-14, -68, 23),
             (15, -66, 22), (0, -84, 19))
    for k, shrink, shift in ((0.65, -3, 0), (1.0, 0, 0), (1.25, 9, 5), (1.5, 16, 8)):
        color = tuple(min(255, int(c * k)) for c in base)
        for dx, dy, r in blobs:
            pygame.draw.circle(world, color, (x + dx - shift, y + dy - shift), r - shrink)
    if rng.random() < 0.3:  # яблоки
        for _ in range(7):
            pos = (x + rng.randint(-30, 30), y + rng.randint(-78, -36))
            pygame.draw.circle(world, (205, 50, 45), pos, 4)


def apply_patches():
    if state.get("patched"):
        return
    state["patched"] = True

    import main
    import rpg
    import village

    if os.path.exists(os.path.join(FOLDER, "hero_look.py")):
        import hero_look  # noqa: F401

    T = game.T
    old_init = game.Game.__init__
    old_dialog = game.Game.dialog
    old_npcs = game.make_npcs
    old_minimap = village.base_minimap
    old_garden = village.garden
    gardens = []

    def new_garden(world, walls, area):
        gardens.append(area)
        old_garden(world, walls, area)

    def new_init(self):
        old_init(self)
        state["game"] = self

    def new_dialog(self):
        if self.name not in TALKS:
            return old_dialog(self)
        greeting, question, answer = TALKS[self.name]
        bye = ("До встречи", lambda: None)
        if self.node == "answer":
            return answer, [("Назад", lambda: "start"), bye]
        return greeting, [(question, lambda: "answer"), bye]

    def new_npcs():
        extra = [rpg.NPC(name, "", home, work, *LOOKS[name])
                 for name, (home, work, _) in NEW_SCHEDULE.items()]
        return list(old_npcs()) + extra

    def big_fence(world, walls):
        left, right, top, bottom = 4 * T, RIGHT * T, 3 * T, 43 * T
        for y in (top, bottom):
            village.fence(world, walls, left, y, 28 * T - 8, y)
            village.fence(world, walls, 30 * T + 8, y, right, y)
        for x in (left, right):
            for a, b in ((top, 14 * T), (16 * T + 16, 29 * T), (31 * T + 16, bottom)):
                village.fence(world, walls, x, a, x, b)

    def big_world():
        w, h = int(main.MAP_W * K), int(main.MAP_H * K)
        for mod in (game, main, rpg):
            mod.MAP_W, mod.MAP_H = w, h
        rng = random.Random(7)
        world = pygame.Surface((w * T, h * T)).convert()
        world.fill(GRASS)
        scatter_grass(world, rng)

        # дороги
        paths = {(x, y) for x in range(5, RIGHT + 3) for y in (14, 15, 29, 30)}
        paths |= {(x, y) for x in (28, 29) for y in range(5, 41)}
        for x, y in sorted(paths):
            pygame.draw.rect(world, (194, 165, 110), (x * T, y * T, T, T))
            for _ in range(6):
                pos = (x * T + rng.randrange(5, T - 5), y * T + rng.randrange(5, T - 5))
                pygame.draw.circle(world, (168, 140, 92), pos, rng.randint(2, 4))

        # пруд
        pond = [(x, y) for x in range(37, 52) for y in range(33, 42)
                if ((x - 44) / 7) ** 2 + ((y - 37) / 4) ** 2 <= 1]
        for x, y in pond:
            pygame.draw.rect(world, (215, 195, 135),
                             (x * T - 9, y * T - 9, T + 18, T + 18), border_radius=18)
        for x, y in pond:
            pygame.draw.rect(world, (60, 130, 200), (x * T, y * T, T, T))
        walls = [pygame.Rect(x * T, y * T, T, T) for x, y in pond]
        village.water[:] = [(x * T + rng.randrange(T), y * T + rng.randrange(T))
                            for x, y in pond]

        # дома с тенями
        specs = list(main.HOUSES) + NEW_HOUSES
        houses = [pygame.Rect(*(v * T for v in s[:4])) for s in specs]
        shade = pygame.Surface(world.get_size(), pygame.SRCALPHA)
        for house in houses:
            pygame.draw.rect(shade, (0, 0, 0, 60), house.move(14, 14), border_radius=14)
        world.blit(shade, (0, 0))
        font = pygame.font.SysFont("arial", 16, bold=True)
        for spec, house in zip(specs, houses):
            main.draw_house(world, spec, font, rng)
            village.chimneys.append((house.right - 43, house.y))
        walls += houses

        # колодец
        well = pygame.Rect(25 * T, 20 * T, 2 * T, 2 * T)
        pygame.draw.ellipse(world, (150, 150, 155), well.inflate(-12, -24))
        pygame.draw.ellipse(world, (40, 70, 110), well.inflate(-36, -48))
        for px in (well.x + 10, well.right - 16):
            pygame.draw.rect(world, (100, 65, 35), (px, well.y, 6, 52))
        pygame.draw.polygon(world, (150, 60, 45), [
            (well.x, well.y + 12), (well.centerx, well.y - 18), (well.right, well.y + 12)])
        walls.append(well.inflate(-16, -24))

        roads = [pygame.Rect(x * T, y * T, T, T) for x, y in paths]
        village.ROADS[:] = roads
        sign = village.find_sign_spot(walls)
        village.draw_sign(world, sign)
        walls.append(pygame.Rect(sign.x + 30, sign.bottom - 20, sign.width - 60, 18))
        village.add_gardens(world, walls, houses, sign)
        big_fence(world, walls)

        # деревья: не на дорогах, домах, огородах и путях жителей
        blocked = roads + gardens + [sign, well.inflate(T, T)]
        blocked += [r.inflate(T, T) for r in houses]
        blocked += [pygame.Rect(x * T, y * T, T, T).inflate(T, T) for x, y in pond]
        for x, y in [game.CAT] + list(game.TORCHES):
            blocked.append(pygame.Rect(x * T, y * T, T, T).inflate(T, T))
        for home, work, road in game.SCHEDULE.values():
            for x, y in (home, work):
                top, bottom = sorted((int(y * T), int(road * T)))
                blocked.append(pygame.Rect(int(x * T), top, T, bottom - top + T))

        inner = pygame.Rect(5 * T, 5 * T, (RIGHT - 6) * T, 37 * T)
        fenced = pygame.Rect(3 * T, 2 * T, (RIGHT - 1) * T, 43 * T)
        trees = []

        def plant(area, count, outside):
            for _ in range(count * 40):
                if count <= 0:
                    return
                x = rng.randrange(area.left + 50, area.right - 50)
                y = rng.randrange(area.top + 100, area.bottom - 10)
                crown = pygame.Rect(x - 44, y - 100, 88, 112)
                if outside and crown.colliderect(fenced):
                    continue
                if not outside and crown.collidelist(blocked) != -1:
                    continue
                if any(abs(x - a) < 70 and abs(y - b) < 55 for a, b in trees):
                    continue
                trees.append((x, y))
                count -= 1

        plant(inner, 90, False)
        plant(world.get_rect(), 550, True)
        for x, y in sorted(trees, key=lambda p: p[1]):
            draw_tree(world, x, y, rng)
            walls.append(pygame.Rect(x - 11, y - 14, 22, 16))

        state["village_size"] = ((RIGHT + 2) * T, main.HOUSES and 45 * T)
        return world, walls, houses

    def free_move(player, dx, dy, walls):
        limit = pygame.Rect(0, 0, game.MAP_W * T, game.MAP_H * T)
        for step in ((dx, 0), (0, dy)):
            target = player.move(step).clamp(limit)
            if target.collidelist(walls) == -1:
                player.topleft = target.topleft

    def old_style_minimap(screen, world, player, npcs):
        w, h = state["village_size"]
        if id(world) not in crops:
            crops[id(world)] = world.subsurface((0, 0, w, h)).copy()
        saved = rpg.MAP_W, rpg.MAP_H
        rpg.MAP_W, rpg.MAP_H = w // T, h // T
        inside = player.clamp(pygame.Rect(0, 0, w, h))
        old_minimap(screen, crops[id(world)], inside, npcs)
        rpg.MAP_W, rpg.MAP_H = saved

    def big_map(screen, big, player, npcs, font):
        screen.fill((20, 25, 20))
        area = big.get_rect(center=screen.get_rect().center)
        screen.blit(big, area)
        scale = big.get_width() / (game.MAP_W * T)
        current, names = state.get("game"), set()
        if current and current.quest in ("none", "found"):
            names.add("Староста")
        if current and getattr(current, "fish_quest", "done") != "done":
            names.add("Рыбак Семён")
        for npc in npcs:
            pos = pygame.Vector2(area.topleft) + npc.pos * scale
            pygame.draw.circle(screen, (255, 220, 60), pos, 4)
            if npc.name in names:
                rpg.label(screen, font, f"! {npc.name}", pos - (0, 16))
        me = pygame.Vector2(area.topleft) + pygame.Vector2(player.center) * scale
        pygame.draw.circle(screen, (230, 50, 50), me, 6)

    zoom_camera((game, main, rpg, village))
    game.SCHEDULE.update(NEW_SCHEDULE)
    game.GUARDS.update(NEW_GUARDS)
    game.TORCHES[:] = [t for guard in game.GUARDS.values() for t in guard[3]]
    village.garden = new_garden
    village.base_minimap = old_style_minimap
    game.make_npcs = new_npcs
    game.Game.__init__ = new_init
    game.Game.dialog = new_dialog
    game.pretty_world = big_world
    game.draw_big_map = big_map
    game.move = free_move


def patched_main(*args, **kwargs):
    apply_patches()
    return original_main(*args, **kwargs)


if __name__ == "__main__":
    os.chdir(FOLDER)
    sys.path.insert(0, FOLDER)
    game.main = patched_main
    runpy.run_path(os.path.join(FOLDER, "start.py"), run_name="__main__")
