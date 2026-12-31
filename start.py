"""Запуск всей игры: python start.py"""
import os
import sys
import traceback

FOLDER = os.path.dirname(os.path.abspath(__file__))
os.chdir(FOLDER)
sys.path.insert(0, FOLDER)

try:
    # порядок важен: каждый модуль надстраивается над предыдущими
    import combat      # noqa: F401  деревня и драка
    import inventory  # noqa: F401  инвентарь
    import fishing    # noqa: F401  квест с рыбалкой
    import horse
    horse.install()
    import game
    import menu
    import pause      # пауза подключается последней
    import hero_look

    while menu.run_menu():
        try:
            game.main()
            break
        except pause.ToMenu:
            pass  # обратно в главное меню

except Exception:
    error = traceback.format_exc()
    print(error)
    with open("error.txt", "w", encoding="utf-8") as file:
        file.write(error)
    input("Игра упала. Ошибка в error.txt. Нажми Enter...")
