"""Анимированный звёздный фон с параллаксом."""

import random

import pygame

from src.settings import (
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    STAR_COLORS,
    STAR_COUNT,
    STAR_LAYERS,
    STAR_MAX_SPEED,
    STAR_MIN_SPEED,
)


class Starfield:
    """Звёзды в нескольких слоях: дальние — тусклые и медленные, ближние — яркие."""

    def __init__(self):
        self.stars: list[list[float]] = []
        for _ in range(STAR_COUNT):
            layer = random.randrange(STAR_LAYERS)
            self.stars.append(
                [
                    random.uniform(0, SCREEN_WIDTH),
                    random.uniform(0, SCREEN_HEIGHT),
                    float(layer),
                ]
            )

    def update(self) -> None:
        speed_step = (STAR_MAX_SPEED - STAR_MIN_SPEED) / max(1, STAR_LAYERS - 1)
        for star in self.stars:
            star[1] += STAR_MIN_SPEED + star[2] * speed_step
            if star[1] > SCREEN_HEIGHT:
                star[0] = random.uniform(0, SCREEN_WIDTH)
                star[1] = 0.0

    def draw(self, surface: pygame.Surface) -> None:
        for x, y, layer in self.stars:
            layer_index = int(layer)
            pygame.draw.circle(surface, STAR_COLORS[layer_index], (int(x), int(y)), layer_index + 1)
