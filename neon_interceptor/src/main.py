"""Точка входа: python src/main.py или python -m src.main из корня проекта."""

import sys
from pathlib import Path

# Позволяет запускать файл напрямую (python src/main.py): добавляем корень проекта в путь.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pygame  # noqa: E402

from src.game import GameManager  # noqa: E402
from src.settings import GAME_TITLE, SCREEN_HEIGHT, SCREEN_WIDTH  # noqa: E402


def main() -> None:
    pygame.init()
    try:
        pygame.mixer.init()
    except pygame.error:
        pass

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(GAME_TITLE)
    clock = pygame.time.Clock()

    game = GameManager(screen=screen, clock=clock)
    game.run()


if __name__ == "__main__":
    main()
