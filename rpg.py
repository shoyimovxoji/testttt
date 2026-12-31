import math

import pygame

from main import MAP_H, MAP_W, SCREEN_H, SCREEN_W, SPEED, T, draw_hero, make_world, move


class NPC:
    def __init__(self, name, phrase, start, end, cloth, hair, item):
        self.name, self.phrase = name, phrase
        self.points = [pygame.Vector2(p) * T + (T / 2, T / 2) for p in (start, end)]
        self.pos = self.points[0].copy()
        self.target = 1
        self.cloth, self.hair, self.item = cloth, hair, item
        self.near = False
        self.step = 0.0

    def update(self, dt, player):
        self.near = self.pos.distance_to(player.center) < 70
        goal = self.points[self.target]
        if self.near or self.points[0] == self.points[1]:
            self.step = 0.0  # остановился поболтать или стоит на месте
            return
        self.pos.move_towards_ip(goal, 60 * dt)
        self.step += dt * 8
        if self.pos == goal:
            self.target = 1 - self.target

    def draw(self, screen, cam):
        x, y = round(self.pos.x - cam[0]), round(self.pos.y - cam[1])
        swing = int(math.sin(self.step) * 4)
        size = 0.75 if self.item == "ribbon" else 1  # ребёнок поменьше
        head = y - int(14 * size)

        pygame.draw.ellipse(screen, (50, 100, 45), (x - 15, y + 12, 30, 10))
        pygame.draw.rect(screen, (60, 45, 35), (x - 10, y + 8 + min(swing, 0), 8, 11))
        pygame.draw.rect(screen, (60, 45, 35), (x + 2, y + 8 + min(-swing, 0), 8, 11))
        pygame.draw.rect(screen, self.cloth, (x - 13 * size, head + 9, 26 * size, 24 * size),
                         border_radius=7)
        pygame.draw.circle(screen, (240, 200, 160), (x, head), 12 * size)
        pygame.draw.circle(screen, self.hair, (x, head - 5), 11 * size,
                           draw_top_left=True, draw_top_right=True)
        for eye in (-4, 4):
            pygame.draw.circle(screen, (30, 30, 30), (x + eye, head + 1), 2)

        if self.item == "apron":
            pygame.draw.rect(screen, (245, 245, 235), (x - 8, head + 16, 16, 17))
        elif self.item == "beard":
            pygame.draw.polygon(screen, self.hair,
                                [(x - 10, head + 4), (x + 10, head + 4), (x, head + 22)])
        elif self.item == "hat":
            pygame.draw.rect(screen, (40, 35, 50), (x - 16, head - 11, 32, 5))
            pygame.draw.rect(screen, (40, 35, 50), (x - 9, head - 25, 18, 16))
        elif self.item == "ribbon":
            pygame.draw.circle(screen, (240, 60, 110), (x - 8, head - 9), 5)
        elif self.item == "rod":
            pygame.draw.ellipse(screen, (215, 185, 90), (x - 18, head - 13, 36, 10))
            pygame.draw.line(screen, (110, 70, 35), (x + 8, head + 18), (x + 46, head - 12), 3)
            pygame.draw.line(screen, (230, 230, 230), (x + 46, head - 12), (x + 46, head + 24))
        elif self.item == "spear":
            pygame.draw.circle(screen, (160, 165, 175), (x, head - 3), 13,
                               draw_top_left=True, draw_top_right=True)
            pygame.draw.line(screen, (110, 70, 35), (x + 18, head - 14), (x + 18, y + 18), 4)
            pygame.draw.polygon(screen, (200, 205, 215),
                                [(x + 12, head - 14), (x + 24, head - 14), (x + 18, head - 28)])


def make_npcs():
    return [
        NPC("Марта", "Свежий хлеб в лавке!", (8, 14), (18, 14),
            (200, 90, 120), (170, 90, 40), "apron"),
        NPC("Кузнец Борис", "Меч затупился? Заходи.", (9, 29), (15, 29),
            (100, 80, 70), (50, 35, 30), "beard"),
        NPC("Староста", "Добро пожаловать в деревню!", (35, 29), (42, 29),
            (60, 60, 120), (210, 210, 210), "hat"),
        NPC("Лиза", "А ты настоящий герой?", (28, 17), (28, 26),
            (250, 200, 70), (230, 180, 80), "ribbon"),
        NPC("Рыбак Семён", "Тише, всю рыбу распугаешь...", (36, 37), (36, 37),
            (70, 130, 110), (120, 120, 120), "rod"),
        NPC("Стражник", "За околицей неспокойно.", (43, 15), (53, 15),
            (130, 135, 150), (60, 40, 30), "spear"),
    ]


def label(screen, font, text, center):
    image = font.render(text, True, (30, 25, 20))
    box = image.get_rect(center=center).inflate(12, 6)
    box.clamp_ip(screen.get_rect())
    pygame.draw.rect(screen, (245, 235, 210), box, border_radius=6)
    screen.blit(image, image.get_rect(center=box.center))


def draw_minimap(screen, world, player, npcs):
    size, view = 180, 720  # на экране 180 px показывают 720 px мира
    area = pygame.Rect(0, 0, view, view)
    area.center = player.center
    area.clamp_ip(world.get_rect())
    mini = pygame.transform.smoothscale(world.subsurface(area), (size, size))
    k = size / view
    for npc in npcs:
        if area.collidepoint(npc.pos):
            pygame.draw.circle(mini, (255, 220, 0), (npc.pos - area.topleft) * k, 4)
    hero = (pygame.Vector2(player.center) - area.topleft) * k
    pygame.draw.circle(mini, (255, 255, 255), hero, 6)
    pygame.draw.circle(mini, (220, 30, 30), hero, 4)
    frame = pygame.Rect(12, SCREEN_H - size - 12, size, size)
    screen.blit(mini, frame)
    pygame.draw.rect(screen, (70, 45, 25), frame.inflate(6, 6), 4, border_radius=4)


def draw_big_map(screen, big, player, npcs, font):
    screen.fill((30, 25, 20))
    rect = big.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2))
    screen.blit(big, rect)
    k = rect.w / (MAP_W * T)
    for npc in npcs:
        point = npc.pos * k + rect.topleft
        pygame.draw.circle(screen, (255, 220, 0), point, 5)
        label(screen, font, npc.name, (point.x, point.y - 16))
    hero = pygame.Vector2(player.center) * k + rect.topleft
    pygame.draw.circle(screen, (255, 255, 255), hero, 8)
    pygame.draw.circle(screen, (220, 30, 30), hero, 6)
    label(screen, font, "M — закрыть", (80, 24))


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Деревня")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 16, bold=True)

    world, walls, _ = make_world()
    scale = min(SCREEN_W / (MAP_W * T), SCREEN_H / (MAP_H * T))
    big = pygame.transform.smoothscale_by(world, scale)
    player = pygame.Rect(28 * T + 30, 19 * T, 26, 32)
    npcs = make_npcs()
    held = set()
    step, facing, map_open = 0.0, (0, 1), False

    running = True
    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                held.add(event.scancode)
                if event.scancode == pygame.KSCAN_M:
                    map_open = not map_open
            elif event.type == pygame.KEYUP:
                held.discard(event.scancode)

        if map_open:  # пока карта открыта, игра на паузе
            draw_big_map(screen, big, player, npcs, font)
            pygame.display.flip()
            continue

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

        for npc in npcs:
            npc.update(dt, player)

        cam = (max(0, min(player.centerx - SCREEN_W // 2, MAP_W * T - SCREEN_W)),
               max(0, min(player.centery - SCREEN_H // 2, MAP_H * T - SCREEN_H)))
        screen.blit(world, (0, 0), (*cam, SCREEN_W, SCREEN_H))

        # кто ниже на экране, тот рисуется поверх
        for npc in sorted(npcs, key=lambda n: n.pos.y):
            if npc.pos.y <= player.centery:
                npc.draw(screen, cam)
        draw_hero(screen, player.move(-cam[0], -cam[1]), step, facing)
        for npc in npcs:
            if npc.pos.y > player.centery:
                npc.draw(screen, cam)
        for npc in npcs:
            if npc.near:
                text = f"{npc.name}: {npc.phrase}"
                label(screen, font, text, (npc.pos.x - cam[0], npc.pos.y - cam[1] - 52))

        draw_minimap(screen, world, player, npcs)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
