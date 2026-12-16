"""Корабль игрока."""

import math

import pygame

from src.settings import (
    PLAYER_BLINK_PERIOD,
    PLAYER_COLOR,
    PLAYER_HEIGHT,
    PLAYER_INVULN_FRAMES,
    PLAYER_MAX_LIVES,
    PLAYER_OUTLINE_COLOR,
    PLAYER_OUTLINE_WIDTH,
    PLAYER_SPEED,
    PLAYER_START_LIVES,
    PLAYER_TAIL_NOTCH,
    PLAYER_WIDTH,
    PLAYER_Y_OFFSET,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    ULTRA_AURA_RADIUS,
    ULTRA_AURA_WIDTH,
    ULTRA_CHARGE_PER_DODGE,
    ULTRA_COLOR,
    ULTRA_MAX_CHARGE,
    ULTRA_PULSE_AMPLITUDE,
    ULTRA_PULSE_SPEED,
)


class Player(pygame.sprite.Sprite):
    """Управляемый корабль игрока."""

    def __init__(self, sprite_image: pygame.Surface | None = None):
        super().__init__()
        self.image = sprite_image if sprite_image is not None else self._build_default_image()
        self.rect = self.image.get_rect(
            centerx=SCREEN_WIDTH // 2,
            y=SCREEN_HEIGHT - PLAYER_Y_OFFSET,
        )
        self.pos_x = float(self.rect.x)
        self.speed = PLAYER_SPEED
        self.lives = PLAYER_START_LIVES
        self.ultra_charge = 0
        self.invuln_timer = 0

    @staticmethod
    def _build_default_image() -> pygame.Surface:
        surface = pygame.Surface((PLAYER_WIDTH, PLAYER_HEIGHT), pygame.SRCALPHA)
        points = [
            (PLAYER_WIDTH // 2, 0),
            (0, PLAYER_HEIGHT),
            (PLAYER_WIDTH // 2, PLAYER_HEIGHT - PLAYER_TAIL_NOTCH),
            (PLAYER_WIDTH, PLAYER_HEIGHT),
        ]
        pygame.draw.polygon(surface, PLAYER_COLOR, points)
        pygame.draw.polygon(surface, PLAYER_OUTLINE_COLOR, points, PLAYER_OUTLINE_WIDTH)
        return surface

    def update(self, keys: pygame.key.ScancodeWrapper) -> None:
        move_dir = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_dir -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_dir += 1

        if move_dir != 0:
            self.pos_x += move_dir * self.speed
            max_x = float(SCREEN_WIDTH - self.rect.width)
            self.pos_x = max(0.0, min(max_x, self.pos_x))
            self.rect.x = int(round(self.pos_x))

        if self.invuln_timer > 0:
            self.invuln_timer -= 1

    def add_ultra_charge(self, amount: int) -> None:
        self.ultra_charge = min(ULTRA_MAX_CHARGE, self.ultra_charge + amount)

    def add_dodge_reward(self) -> None:
        self.add_ultra_charge(ULTRA_CHARGE_PER_DODGE)

    def add_life(self) -> None:
        self.lives = min(PLAYER_MAX_LIVES, self.lives + 1)

    def can_use_ultra(self) -> bool:
        return self.ultra_charge >= ULTRA_MAX_CHARGE

    def consume_ultra(self) -> None:
        self.ultra_charge = 0

    def take_damage(self) -> bool:
        if self.invuln_timer > 0:
            return False
        self.lives = max(0, self.lives - 1)
        self.invuln_timer = PLAYER_INVULN_FRAMES
        return True

    def draw_with_effects(self, surface: pygame.Surface) -> None:
        if self.invuln_timer > 0 and (self.invuln_timer // PLAYER_BLINK_PERIOD) % 2 == 0:
            return

        surface.blit(self.image, self.rect)
        if self.can_use_ultra():
            phase = pygame.time.get_ticks() * ULTRA_PULSE_SPEED
            pulse = int(math.sin(phase) * ULTRA_PULSE_AMPLITUDE)
            pygame.draw.circle(
                surface,
                ULTRA_COLOR,
                self.rect.center,
                ULTRA_AURA_RADIUS + pulse,
                ULTRA_AURA_WIDTH,
            )
