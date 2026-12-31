"""Пауза на Esc: продолжить, настройки (как в главном меню), выход в меню."""
import sys

import pygame

import effects
import fight
import game
import horse
import inventory
import menu


class ToMenu(Exception):
    """Игрок выбрал выход в главное меню."""


old_events = pygame.event.get


def new_game():
    """Сбрасывает то, что модули помнят с прошлой игры."""
    fight.reset_hero()
    for items in (fight.actors, fight.walls, fight.blocked, fight.pressed,
                  effects.guards, effects.drops, effects.corpses):
        items.clear()
    fight.state.update(alarm=False, updated=False, cooldown=0.0, swing=0.0,
                       message="", time=0.0, paths={}, path_time=0.0, game=None)
    effects.hero_hp = None
    inventory.worn.update(helmet=False, armor=False)
    horse.horse.update(riding=False, player=None, view="right", torch=0)
    horse.horse["pos"].update(26.5 * game.T, 17.5 * game.T)
    game.SPEED = horse.WALK_SPEED


def in_game():
    """Локальные переменные game.main, если события просит игра."""
    frame = sys._getframe(1)
    while frame:
        if frame.f_code.co_name == "main" and frame.f_globals is game.__dict__:
            return frame.f_locals
        frame = frame.f_back
    return None


def pause_menu():
    """Возвращает 'resume', 'menu' или 'quit'."""
    screen = pygame.display.get_surface()
    background = screen.copy()
    shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    shade.fill((10, 10, 20, 190))
    background.blit(shade, (0, 0))
    title = pygame.font.SysFont("arial", 48, bold=True)
    font = pygame.font.SysFont("arial", 24, bold=True)
    clock = pygame.time.Clock()
    page, waiting, dragging = "pause", None, False

    main_buttons = [pygame.Rect(300, 220 + i * 90, 360, 64) for i in range(3)]
    key_buttons = [pygame.Rect(170 + (i % 2) * 320, 175 + (i // 2) * 48, 300, 40)
                   for i in range(len(menu.ACTIONS))]
    full = pygame.Rect(170, 465, 300, 40)
    reset = pygame.Rect(490, 465, 300, 40)
    slider = pygame.Rect(170, 515, 620, 40)
    track = pygame.Rect(490, 531, 270, 8)
    back = pygame.Rect(330, 567, 300, 40)

    while True:
        for event in old_events():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                code = event.scancode
                if code == pygame.KSCAN_ESCAPE:
                    if waiting:
                        waiting = None
                    elif page == "settings":
                        page = "pause"
                    else:
                        return "resume"
                elif waiting and code not in menu.RESERVED:
                    menu.rebind(waiting, code, pygame.key.name(event.key).upper())
                    waiting = None
            if event.type == pygame.MOUSEMOTION and dragging:
                menu.set_volume((event.pos[0] - track.x) / track.w)
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and dragging:
                dragging = False
                menu.save_settings()
            if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
                continue
            if page == "pause":
                if main_buttons[0].collidepoint(event.pos):
                    return "resume"
                if main_buttons[1].collidepoint(event.pos):
                    page = "settings"
                elif main_buttons[2].collidepoint(event.pos):
                    return "menu"
                continue
            waiting = None
            for (action, *_), rect in zip(menu.ACTIONS, key_buttons):
                if rect.collidepoint(event.pos):
                    waiting = action
            if slider.collidepoint(event.pos) and event.pos[0] >= track.x - 12:
                dragging = True
                menu.set_volume((event.pos[0] - track.x) / track.w)
            elif full.collidepoint(event.pos):
                menu.settings["fullscreen"] = not menu.settings["fullscreen"]
                menu.save_settings()
                pygame.display.toggle_fullscreen()
            elif reset.collidepoint(event.pos):
                menu.settings["keys"] = menu.default_keys()
                menu.save_settings()
            elif back.collidepoint(event.pos):
                page = "pause"

        screen.blit(background, (0, 0))
        text = title.render("Пауза" if page == "pause" else "Настройки", True,
                            (255, 225, 150))
        screen.blit(text, text.get_rect(center=(screen.get_width() // 2, 130)))
        if page == "pause":
            captions = ("Продолжить игру", "Настройки", "Выйти в главное меню")
            for rect, caption in zip(main_buttons, captions):
                menu.draw_button(screen, font, rect, caption)
        else:
            for (action, label, *_), rect in zip(menu.ACTIONS, key_buttons):
                key = "нажми..." if waiting == action else menu.settings["keys"][action][1]
                menu.draw_button(screen, font, rect, f"{label}: {key}", waiting == action)
            mode = "вкл" if menu.settings["fullscreen"] else "выкл"
            menu.draw_button(screen, font, full, f"Полный экран: {mode}")
            menu.draw_button(screen, font, reset, "Сбросить клавиши")
            menu.draw_slider(screen, font, slider, track)
            menu.draw_button(screen, font, back, "Назад")
        pygame.display.flip()
        clock.tick(60)


def events(*args, **kwargs):
    result = old_events(*args, **kwargs)
    state = in_game()
    # в диалоге и на карте Esc не открывает паузу
    if state is None or state.get("talking") or state.get("map_open"):
        return result
    if not any(e.type == pygame.KEYDOWN and e.scancode == pygame.KSCAN_ESCAPE for e in result):
        return result
    choice = pause_menu()
    if choice == "menu":
        raise ToMenu
    if choice == "quit":
        return [pygame.event.Event(pygame.QUIT)]
    # отпускаем клавиши; mapped=True, чтобы menu их не переназначил
    keys = (pygame.KSCAN_W, pygame.KSCAN_A, pygame.KSCAN_S, pygame.KSCAN_D, pygame.KSCAN_T)
    return [pygame.event.Event(pygame.KEYUP, scancode=k, key=0, mod=0, mapped=True)
            for k in keys]


pygame.event.get = events
