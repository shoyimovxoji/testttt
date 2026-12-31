import math
import random

import pygame

from main import MAP_H, MAP_W, SCREEN_H, SCREEN_W, SPEED, T, draw_hero, make_world, move
from rpg import NPC, draw_big_map, draw_minimap, label, make_npcs

DAY, NIGHT = 300, 180  # секунды: 5 минут день, 3 минуты ночь
MORNING, EVENING = 60, 240
LIGHT_TIME = 270       # когда стражники идут зажигать факелы
SKIN = (240, 200, 160)

# имя: (дом, работа, дорога по y) в тайлах
SCHEDULE = {
    "Марта": ((10, 13), (51, 14), 14),
    "Кузнец Борис": ((18.5, 28), (10.5, 29), 29),
    "Староста": ((48, 28), (38, 29), 29),
    "Лиза": ((36, 13), (28, 20), 14),
    "Рыбак Семён": ((20.5, 38), (36, 37), 38),
}
# имя: (пост, конец патруля, дорога, факелы по порядку)
GUARDS = {
    "Стражник Олег": ((22, 15), (27, 15), 15, [(24, 16), (16, 16), (8, 16), (30, 7)]),
    "Стражник Иван": ((44, 15), (53, 15), 15, [(48, 16), (40, 16), (32, 16), (30, 22)]),
    "Стражник Глеб": ((12, 30), (20, 30), 30, [(8, 31), (16, 31), (24, 31), (30, 38)]),
    "Стражник Пётр": ((44, 30), (52, 30), 30, [(48, 31), (40, 31), (32, 31)]),
}
TORCHES = [torch for guard in GUARDS.values() for torch in guard[3]]
CAT = (24, 21)                  # кот прячется у колодца
SEARCH_AREA = (26 * T, 21 * T)  # центр жёлтого круга


def px(point):
    return pygame.Vector2(point) * T + (T / 2, T / 2)


def phase(t):
    if t >= DAY:
        return "Ночь"
    if t >= EVENING:
        return "Вечер"
    return "Утро" if t < MORNING else "День"


def darkness(t):
    if t < EVENING:
        return 0
    if t < DAY:
        return int(150 * (t - EVENING) / (DAY - EVENING))
    dawn = min(1, (DAY + NIGHT - t) / 40)
    return int(min(215, 150 + (t - DAY) * 2) * dawn)


class Villager:
    def __init__(self, npc):
        self.npc = npc
        self.goal = None
        self.route = []
        self.hidden = False
        self.at_work = False
        npc.pos = px(SCHEDULE[npc.name][0])

    def update(self, dt, t, player, lit):
        npc = self.npc
        home, work, road = SCHEDULE[npc.name]
        goal = work if phase(t) in ("Утро", "День") else home
        if goal != self.goal:
            self.goal = goal
            end, road_y = px(goal), px((0, road)).y
            self.route = [pygame.Vector2(npc.pos.x, road_y),
                          pygame.Vector2(end.x, road_y), end]
            self.hidden = False
        npc.near = not self.hidden and npc.pos.distance_to(player.center) < 75
        npc.step = 0
        if self.route and not npc.near:
            npc.pos.move_towards_ip(self.route[0], 110 * dt)
            npc.step = pygame.time.get_ticks() / 110
            if npc.pos == self.route[0]:
                self.route.pop(0)
        self.at_work = not self.route and goal == work
        self.hidden = not self.route and goal == home


class Guard:
    """Днём патрулирует, вечером обходит свои факелы и зажигает их."""

    hidden = False
    at_work = True

    def __init__(self, name):
        post, end, self.road, self.torches = GUARDS[name]
        self.npc = NPC(name, "", post, end, (130, 135, 150), (60, 40, 30), "spear")
        self.route, self.current, self.wait = [], None, 0.0

    def walk(self, dt):
        if not self.route:
            return
        self.npc.pos.move_towards_ip(self.route[0], 130 * dt)
        self.npc.step = pygame.time.get_ticks() / 110
        if self.npc.pos == self.route[0]:
            self.route.pop(0)

    def update(self, dt, t, player, lit):
        npc = self.npc
        npc.near = npc.pos.distance_to(player.center) < 75
        npc.step = 0
        road_y = px((0, self.road)).y
        todo = [x for x in self.torches if x not in lit]

        if t >= LIGHT_TIME and todo:
            if self.current != todo[0]:
                self.current, self.wait = todo[0], 0.0
                x, y = todo[0]
                if x == 30:  # факел у вертикальной дороги
                    self.route = [px((29, self.road)), px((29, y))]
                else:
                    self.route = [px((x, self.road))]
            if self.route:
                self.walk(dt)
            else:
                self.wait += dt
                if self.wait >= 1:  # секунда на поджиг
                    lit.add(self.current)
        elif self.current:  # все горят или утро: назад на пост
            self.current = None
            self.route = [npc.points[0].copy()]
            if abs(npc.pos.y - road_y) > T:
                self.route.insert(0, px((29, self.road)))
        elif self.route:
            self.walk(dt)
        else:
            npc.update(dt, player)


class Game:
    """Квест и ветки диалогов. quest: none -> active -> found -> done."""

    def __init__(self):
        self.gold, self.xp = 0, 0
        self.quest = "none"
        self.name, self.node = "", "start"
        self.message_time = 0.0

    def start_dialog(self, name):
        self.name, self.node = name, "start"

    def accept(self):
        self.quest = "active"
        return "accepted"

    def finish(self):
        self.quest = "done"
        self.gold += 50          # это даёт Староста
        self.xp += 60            # опыт начисляется сам за квест
        self.message_time = 5.0
        return "reward"

    def dialog(self):
        """Текущая фраза и ответы: (текст ответа, действие -> следующий узел)."""
        bye = ("До встречи", lambda: None)
        back = ("Назад", lambda: "start")

        if self.name == "Староста":
            if self.node == "village":
                return "Тихое место. Живём дружно.", [back, bye]
            if self.node == "ask":
                return "Беда! У меня пропал кот Барсик. Поможешь найти?", [
                    ("Да, помогу", self.accept),
                    ("Нет, извините", lambda: "declined")]
            if self.node == "accepted":
                return "Спасибо! Последний раз я видел его возле колодца.", [
                    ("Уже иду", lambda: None)]
            if self.node == "declined":
                return "Жаль... Если передумаешь, приходи.", [bye]
            if self.node == "reward":
                return "Барсик, родной! Держи 50 золотых.", [bye]

            options = [("Что за деревня?", lambda: "village")]
            if self.quest == "none":
                text = "Добро пожаловать, путник."
                options.append(("Нужна помощь?", lambda: "ask"))
            elif self.quest == "active":
                text = "Нашёл Барсика? Поищи у колодца."
            elif self.quest == "found":
                text = "Неужели это мой кот у тебя?"
                options.append(("Вот ваш Барсик", self.finish))
            else:
                text = "Ещё раз спасибо за кота!"
            return text, options + [bye]

        talks = {
            "Марта": ("Свежий хлеб!", "Как торговля?", "Хорошо, с утра очередь."),
            "Кузнец Борис": ("Чего надо?", "Расскажи о мече",
                             "Сталь гномья, ковал три ночи."),
            "Лиза": ("А ты настоящий герой?", "Конечно!", "Ух ты! Вот это да!"),
            "Рыбак Семён": ("Тише, рыбу распугаешь...", "Как клюёт?", "Сегодня неважно."),
        }
        guard = ("За околицей неспокойно.", "Что случилось?",
                 "По ночам воют волки. Держись факелов.")
        greeting, question, answer = talks.get(self.name, guard)
        if self.node == "answer":
            return answer, [back, bye]
        return greeting, [(question, lambda: "answer"), bye]


def pretty_world():
    """Добавляет на траву травинки, цветы и камешки."""
    world, walls, houses = make_world()
    rng = random.Random(7)

    def is_grass(x, y):
        r, g, b, _ = world.get_at((x, y))
        return g > r + 20 and g > b + 20

    for _ in range(9000):
        x = rng.randrange(8, world.get_width() - 8)
        y = rng.randrange(8, world.get_height() - 8)
        area = pygame.Rect(x - 7, y - 7, 14, 14)
        points = (area.topleft, area.topright, area.bottomleft, area.bottomright, (x, y))
        if area.collidelist(walls) != -1 or not all(is_grass(*p) for p in points):
            continue
        kind = rng.random()
        if kind < 0.82:
            color = rng.choice([(55, 125, 50), (95, 170, 70), (125, 185, 80)])
            for dx in (-4, 0, 4):
                pygame.draw.line(world, color, (x, y + 4), (x + dx, y - 4), 2)
        elif kind < 0.95:
            color = rng.choice([(250, 240, 240), (250, 210, 70), (220, 110, 180)])
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                pygame.draw.circle(world, color, (x + dx, y + dy), 3)
            pygame.draw.circle(world, (230, 150, 30), (x, y), 2)
        else:
            pygame.draw.ellipse(world, (105, 110, 105), (x - 6, y - 3, 12, 8))
            pygame.draw.ellipse(world, (165, 170, 160), (x - 4, y - 3, 7, 4))
    return world, walls, houses


def make_light(radius):
    light = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for r in range(radius, 0, -4):
        alpha = int(230 * (1 - r / radius))
        pygame.draw.circle(light, (0, 0, 0, alpha), (radius, radius), r)
    return light


def make_glow(radius=70):
    glow = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -5):
        k = 1 - r / radius
        pygame.draw.circle(glow, (int(80 * k), int(45 * k), int(10 * k)),
                           (radius, radius), r)
    return glow


def draw_torch(screen, pos, burning, glow):
    x, y = pos
    if burning:
        screen.blit(glow, (x - 70, y - 105), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.line(screen, (100, 65, 35), (x, y + 16), (x, y - 20), 6)
    pygame.draw.rect(screen, (60, 55, 55), (x - 7, y - 27, 14, 9))
    if burning:
        flick = math.sin(pygame.time.get_ticks() / 80 + x) * 3
        for color, w, h in (((230, 90, 30), 9, 22), ((255, 190, 50), 6, 15),
                            ((255, 245, 180), 3, 8)):
            pygame.draw.polygon(screen, color, [(x - w, y - 29), (x + flick, y - 29 - h),
                                                (x + w, y - 29), (x, y - 24)])


def draw_cat(screen, pos):
    x, y = pos
    orange = (235, 140, 40)
    pygame.draw.ellipse(screen, orange, (x - 14, y - 4, 26, 18))
    pygame.draw.circle(screen, orange, (x + 10, y - 6), 9)
    for side in (-1, 1):
        pygame.draw.polygon(screen, orange, [(x + 10 + side * 8, y - 8),
                                             (x + 10 + side * 7, y - 20), (x + 10, y - 13)])
        pygame.draw.circle(screen, (30, 60, 30), (x + 10 + side * 3, y - 7), 2)
    pygame.draw.line(screen, orange, (x - 12, y + 4), (x - 22, y - 10), 5)


def draw_player(screen, rect, step, facing, has_cat):
    """Герой с тенью и, если кот найден, с котом на руке."""
    shadow = pygame.Surface((44, 16), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 70), shadow.get_rect())
    screen.blit(shadow, shadow.get_rect(center=(rect.centerx, rect.bottom)))
    if not has_cat:
        draw_hero(screen, rect, step, facing)
        return

    side = -1 if facing[0] < 0 else 1
    bob = int(math.sin(step) * 2)
    cat = pygame.Surface((56, 50), pygame.SRCALPHA)
    draw_cat(cat, (28, 30))
    if side < 0:
        cat = pygame.transform.flip(cat, True, False)
    place = cat.get_rect(center=(rect.centerx + side * 14, rect.centery + bob))

    if facing[1] < 0:  # идём вверх: кот перед героем, то есть за спиной для нас
        screen.blit(cat, place)
        draw_hero(screen, rect, step, facing)
    else:
        draw_hero(screen, rect, step, facing)
        screen.blit(cat, place)
        hand = (rect.centerx + side * 20, rect.centery + 9 + bob)
        pygame.draw.line(screen, SKIN, (rect.centerx + side * 6, rect.centery + 4), hand, 6)
        pygame.draw.circle(screen, SKIN, hand, 4)


def draw_inventory(screen, font, game):
    box = pygame.Rect(0, 0, 440, 170)
    box.center = screen.get_rect().center
    pygame.draw.rect(screen, (80, 55, 35), box, border_radius=14)
    pygame.draw.rect(screen, (210, 170, 90), box, 4, border_radius=14)
    label(screen, font, "Инвентарь (I: закрыть)", (box.centerx, box.y + 22))

    items = [("gold", f"Золото: {game.gold}"), ("bread", "Хлеб"), ("map", "Карта (M)")]
    if game.quest == "found":
        items.append(("cat", "Барсик"))
    for i in range(4):
        slot = pygame.Rect(box.x + 20 + i * 104, box.y + 48, 88, 88)
        pygame.draw.rect(screen, (235, 215, 170), slot, border_radius=8)
        if i >= len(items):
            continue
        kind, name = items[i]
        x, y = slot.center
        if kind == "gold":
            pygame.draw.circle(screen, (240, 190, 40), (x, y), 24)
            pygame.draw.circle(screen, (170, 120, 20), (x, y), 17, 3)
        elif kind == "bread":
            pygame.draw.ellipse(screen, (190, 125, 55), (x - 30, y - 17, 60, 34))
            for dx in (-12, 2, 16):
                pygame.draw.line(screen, (240, 200, 130),
                                 (x + dx, y - 10), (x + dx - 7, y + 4), 4)
        elif kind == "map":
            pygame.draw.rect(screen, (245, 235, 200), (x - 25, y - 20, 50, 40))
            pygame.draw.lines(screen, (180, 60, 40), False,
                              [(x - 18, y + 10), (x - 4, y - 6),
                               (x + 6, y + 4), (x + 18, y - 12)], 3)
        else:
            draw_cat(screen, (x, y + 4))
        label(screen, font, name, (x, slot.bottom + 16))


def draw_fireflies(screen):
    now = pygame.time.get_ticks() / 1000
    for i in range(25):
        x = (i * 173 + math.sin(now + i) * 30) % SCREEN_W
        y = (i * 97 + math.cos(now * 0.7 + i) * 25) % SCREEN_H
        pygame.draw.circle(screen, (210, 255, 120), (x, y), 2)


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Деревня")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 18, bold=True)

    world, walls, houses = pretty_world()
    scale = min(SCREEN_W / (MAP_W * T), SCREEN_H / (MAP_H * T))
    big = pygame.transform.smoothscale_by(world, scale)
    circle = pygame.Surface((300, 300), pygame.SRCALPHA)
    pygame.draw.circle(circle, (255, 230, 0, 110), (150, 150), 150)
    pygame.draw.circle(circle, (255, 230, 0, 220), (150, 150), 150, 8)
    marked = world.copy()
    marked.blit(circle, circle.get_rect(center=SEARCH_AREA))
    big_marked = pygame.transform.smoothscale_by(marked, scale)

    player = pygame.Rect(28 * T + 30, 19 * T, 26, 32)
    villagers = [Villager(n) for n in make_npcs() if n.name in SCHEDULE]
    villagers += [Guard(name) for name in GUARDS]
    game = Game()
    lit = set()
    night = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    torch_light, hero_light, glow = make_light(160), make_light(100), make_glow()
    answer_keys = [pygame.KSCAN_1, pygame.KSCAN_2, pygame.KSCAN_3]
    held = set()
    t, step, facing = 0.0, 0.0, (0, 1)
    map_open, talking, inventory_open = False, False, False

    running = True
    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        visible = [v.npc for v in villagers if not v.hidden]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYUP:
                held.discard(event.scancode)
            elif event.type == pygame.KEYDOWN:
                key = event.scancode
                held.add(key)
                if talking:
                    options = game.dialog()[1]
                    if key in (pygame.KSCAN_E, pygame.KSCAN_ESCAPE):
                        talking = False
                    elif key in answer_keys[:len(options)]:
                        node = options[answer_keys.index(key)][1]()
                        if node is None:
                            talking = False
                        else:
                            game.node = node
                elif key == pygame.KSCAN_I:
                    inventory_open = not inventory_open
                elif key == pygame.KSCAN_M:
                    map_open = not map_open
                elif key == pygame.KSCAN_E and not map_open:
                    near = [n for n in visible if n.near]
                    if near:
                        npc = min(near, key=lambda n: n.pos.distance_to(player.center))
                        game.start_dialog(npc.name)
                        talking, inventory_open = True, False
                    elif (game.quest == "active"
                          and px(CAT).distance_to(player.center) < 75):
                        game.quest = "found"

        searching = game.quest == "active"
        if map_open:
            draw_big_map(screen, big_marked if searching else big, player, visible, font)
            pygame.display.flip()
            continue

        if not talking:
            speedup = 20 if pygame.KSCAN_T in held else 1  # T: перемотка для теста
            t = (t + dt * speedup) % (DAY + NIGHT)
            if t < EVENING:
                lit.clear()  # днём факелы погашены
            game.message_time -= dt
            dx = (pygame.KSCAN_D in held) - (pygame.KSCAN_A in held)
            dy = (pygame.KSCAN_S in held) - (pygame.KSCAN_W in held)
            if dx or dy:
                direction = pygame.Vector2(dx, dy)
                direction.scale_to_length(SPEED * dt)
                move(player, round(direction.x), round(direction.y), walls)
                step += dt * 14
                facing = (dx, dy)
            else:
                step = 0
            for v in villagers:
                v.update(dt * speedup, t, player, lit)

        cam = pygame.Vector2(
            max(0, min(player.centerx - SCREEN_W // 2, MAP_W * T - SCREEN_W)),
            max(0, min(player.centery - SCREEN_H // 2, MAP_H * T - SCREEN_H)))
        screen.blit(world, -cam)

        shops = {"Марта": houses[4], "Кузнец Борис": houses[5], "Староста": houses[7]}
        for v in villagers:
            if v.npc.name in shops:
                house = shops[v.npc.name]
                if screen.get_rect().colliderect(house.move(-cam.x, -cam.y)):
                    label(screen, font, "ОТКРЫТО" if v.at_work else "ЗАКРЫТО",
                          (house.centerx - cam.x, house.y - cam.y + 30))

        if game.quest == "active":
            draw_cat(screen, px(CAT) - cam)
        for torch in TORCHES:
            draw_torch(screen, px(torch) - cam, torch in lit, glow)

        drawables = [(n.pos.y, n) for n in visible] + [(player.centery, None)]
        for _, npc in sorted(drawables, key=lambda item: item[0]):
            if npc:
                npc.draw(screen, cam)
            else:
                draw_player(screen, player.move(-cam.x, -cam.y), step, facing,
                            game.quest == "found")

        alpha = darkness(t)
        if alpha:
            night.fill((8, 12, 40, alpha))
            for torch in lit:
                night.blit(torch_light, px(torch) - cam - (160, 195),
                           special_flags=pygame.BLEND_RGBA_SUB)
            night.blit(hero_light, pygame.Vector2(player.center) - cam - (100, 100),
                       special_flags=pygame.BLEND_RGBA_SUB)
            screen.blit(night, (0, 0))
            if alpha > 100:
                draw_fireflies(screen)

        if not talking:
            for npc in visible:
                if npc.near:
                    label(screen, font, f"E: {npc.name}", npc.pos - cam - (0, 52))
            if game.quest == "active" and px(CAT).distance_to(player.center) < 75:
                label(screen, font, "E: взять кота", px(CAT) - cam - (0, 40))

        label(screen, font, f"Золото: {game.gold}   Опыт: {game.xp}", (SCREEN_W - 180, 20))
        if game.message_time > 0:
            label(screen, font, "Квест выполнен! +60 опыта", (SCREEN_W // 2, 90))

        if game.quest in ("active", "found"):
            goal = ("Найти кота у колодца" if game.quest == "active"
                    else "Отнести кота Старосте")
            label(screen, font, "Квест: Пропавший кот", (125, 20))
            label(screen, font, goal, (125, 50))

        draw_minimap(screen, marked if searching else world, player, visible)
        if inventory_open:
            draw_inventory(screen, font, game)

        if talking:
            text, options = game.dialog()
            box = pygame.Rect(210, SCREEN_H - 200, 735, 188)
            pygame.draw.rect(screen, (245, 235, 210), box, border_radius=12)
            pygame.draw.rect(screen, (90, 55, 30), box, 4, border_radius=12)
            lines = [game.name, text, ""]
            lines += [f"{i}. {answer}" for i, (answer, _) in enumerate(options, 1)]
            lines.append("E / Esc: уйти")
            for i, line in enumerate(lines):
                screen.blit(font.render(line, True, (40, 25, 15)),
                            (box.x + 20, box.y + 10 + i * 24))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
