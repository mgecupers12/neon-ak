"""Падающие объекты: астероиды (враги) и бонусы."""

import math
import random

import pygame

from src.settings import (
    ASTEROID_BASE_MAX_SPEED,
    ASTEROID_BASE_MIN_SPEED,
    ASTEROID_COLOR,
    ASTEROID_CRATER_COLOR,
    ASTEROID_CRATER_DIVISOR,
    ASTEROID_CRATER_MIN_RADIUS,
    ASTEROID_CRATER_OFFSET,
    ASTEROID_MAX_RADIUS,
    ASTEROID_MIN_RADIUS,
    ASTEROID_OUTLINE_COLOR,
    ASTEROID_OUTLINE_WIDTH,
    ASTEROID_REMOVE_Y,
    ASTEROID_SPAWN_Y,
    BONUS_BOLT_OFFSET,
    BONUS_CROSS_WIDTH,
    BONUS_OUTLINE_COLOR,
    BONUS_OUTLINE_WIDTH,
    BONUS_PULSE_AMPLITUDE,
    BONUS_PULSE_SPEED,
    BONUS_SIZE,
    BONUS_SPEED,
    BONUS_TYPE_LIFE,
    ENERGY_BONUS_COLOR,
    LIFE_BONUS_COLOR,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SPEED_SCALE_PER_LEVEL,
)


class FallingObject(pygame.sprite.Sprite):
    """Базовый класс для всего, что падает сверху вниз."""

    def __init__(self, image: pygame.Surface, speed: float):
        super().__init__()
        self.image = image
        half_width = self.image.get_width() // 2
        spawn_x = random.randint(half_width, SCREEN_WIDTH - half_width)
        self.rect = self.image.get_rect(center=(spawn_x, ASTEROID_SPAWN_Y))
        self.pos_y = float(self.rect.y)
        self.speed = speed
        self.radius = half_width

    def update(self) -> None:
        self.pos_y += self.speed
        self.rect.y = int(round(self.pos_y))
        if self.rect.top > SCREEN_HEIGHT + ASTEROID_REMOVE_Y:
            self.kill()


class Asteroid(FallingObject):
    """Падающий астероид — враг, от которого нужно уворачиваться."""

    def __init__(self, level: int = 1, sprite_image: pygame.Surface | None = None):
        radius = random.randint(ASTEROID_MIN_RADIUS, ASTEROID_MAX_RADIUS)
        diameter = radius * 2
        if sprite_image is not None:
            image = pygame.transform.smoothscale(sprite_image, (diameter, diameter))
        else:
            image = self._build_default_image(radius)

        speed_bonus = max(0, level - 1) * SPEED_SCALE_PER_LEVEL
        speed = random.uniform(
            ASTEROID_BASE_MIN_SPEED + speed_bonus,
            ASTEROID_BASE_MAX_SPEED + speed_bonus,
        )
        super().__init__(image, speed)

    @staticmethod
    def _build_default_image(radius: int) -> pygame.Surface:
        diameter = radius * 2
        surface = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        center = (radius, radius)
        crater_dx, crater_dy = ASTEROID_CRATER_OFFSET
        crater_radius = max(ASTEROID_CRATER_MIN_RADIUS, radius // ASTEROID_CRATER_DIVISOR)
        pygame.draw.circle(surface, ASTEROID_COLOR, center, radius)
        pygame.draw.circle(surface, ASTEROID_OUTLINE_COLOR, center, radius, ASTEROID_OUTLINE_WIDTH)
        pygame.draw.circle(
            surface,
            ASTEROID_CRATER_COLOR,
            (radius - crater_dx, radius - crater_dy),
            crater_radius,
        )
        return surface


class Bonus(FallingObject):
    """Подбираемый бонус: дополнительная жизнь или заряд ульты."""

    def __init__(self, bonus_type: str, sprite_image: pygame.Surface | None = None):
        self.bonus_type = bonus_type
        if sprite_image is not None:
            image = pygame.transform.smoothscale(sprite_image, (BONUS_SIZE, BONUS_SIZE))
        else:
            image = self._build_default_image(bonus_type)
        super().__init__(image, BONUS_SPEED)
        self.base_image = image

    @staticmethod
    def _build_default_image(bonus_type: str) -> pygame.Surface:
        surface = pygame.Surface((BONUS_SIZE, BONUS_SIZE), pygame.SRCALPHA)
        half = BONUS_SIZE // 2
        quarter = BONUS_SIZE // 4
        edge = BONUS_SIZE - quarter
        step = BONUS_BOLT_OFFSET
        outline = BONUS_OUTLINE_COLOR
        if bonus_type == BONUS_TYPE_LIFE:
            points = [(half, 0), (BONUS_SIZE, half), (half, BONUS_SIZE), (0, half)]
            pygame.draw.polygon(surface, LIFE_BONUS_COLOR, points)
            pygame.draw.polygon(surface, outline, points, BONUS_OUTLINE_WIDTH)
            pygame.draw.line(surface, outline, (half, quarter), (half, edge), BONUS_CROSS_WIDTH)
            pygame.draw.line(surface, outline, (quarter, half), (edge, half), BONUS_CROSS_WIDTH)
        else:
            pygame.draw.circle(surface, ENERGY_BONUS_COLOR, (half, half), half)
            pygame.draw.circle(surface, outline, (half, half), half, BONUS_OUTLINE_WIDTH)
            bolt = [
                (half + step, quarter - step),
                (quarter + step, half + step),
                (half, half + step),
                (half - step, edge + step),
                (edge - step, half - step),
                (half, half - step),
            ]
            pygame.draw.polygon(surface, BONUS_OUTLINE_COLOR, bolt)
        return surface

    def update(self) -> None:
        super().update()
        phase = pygame.time.get_ticks() * BONUS_PULSE_SPEED
        offset = int(math.sin(phase) * BONUS_PULSE_AMPLITUDE)
        center = self.rect.center
        size = BONUS_SIZE + offset
        self.image = pygame.transform.smoothscale(self.base_image, (size, size))
        self.rect = self.image.get_rect(center=center)
        self.pos_y = float(self.rect.y)
