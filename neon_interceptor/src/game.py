"""Менеджер игры: состояния, ресурсы, рекорд и игровой цикл."""

import array
import json
import math
import random
import sys

import pygame

from src.background import Starfield
from src.enemy import Asteroid, Bonus
from src.player import Player
from src.settings import (
    BASE_SPAWN_INTERVAL,
    BG_COLOR,
    BONUS_ENERGY_AMOUNT,
    BONUS_SCORE,
    BONUS_SPAWN_INTERVAL,
    BONUS_TYPE_LIFE,
    BONUS_TYPES,
    BORDER_COLOR,
    DANGER_COLOR,
    ENERGY_BONUS_COLOR,
    FALLBACK_FONT_NAME,
    FONT_MAIN_SIZE,
    FONT_SMALL_SIZE,
    FONT_TITLE_SIZE,
    FONTS_DIR,
    FPS,
    GAME_OVER_BEST_Y,
    GAME_OVER_MENU_Y,
    GAME_OVER_OVERLAY_RGBA,
    GAME_OVER_RECORD_Y,
    GAME_OVER_RESTART_Y,
    GAME_OVER_SCORE_Y,
    GAME_OVER_TITLE_Y,
    GAME_TITLE,
    HELP_FIRST_LINE_Y,
    HELP_LINE_STEP,
    HELP_PANEL_BORDER,
    HELP_PANEL_HEIGHT,
    HELP_PANEL_RADIUS,
    HELP_PANEL_X,
    HELP_PANEL_Y,
    HIGH_SCORE_FILE,
    HUD_LEVEL_Y,
    HUD_LIVES_Y,
    HUD_MARGIN,
    HUD_RECORD_Y,
    HUD_RIGHT_COLUMN_WIDTH,
    HUD_SCORE_Y,
    HUD_ULTRA_Y,
    IMAGES_DIR,
    LIFE_BONUS_COLOR,
    MAX_AMPLITUDE,
    MENU_EXIT_Y,
    MENU_HELP_Y,
    MENU_RECORD_Y,
    MENU_START_Y,
    MENU_TITLE_Y,
    MIN_SPAWN_INTERVAL,
    MUSIC_VOLUME,
    MUTED_TEXT_COLOR,
    PANEL_COLOR,
    PAUSE_MENU_Y,
    PAUSE_OVERLAY_RGBA,
    PAUSE_RESUME_Y,
    PAUSE_TITLE_Y,
    PLAYER_COLOR,
    PLAYER_HITBOX_FACTOR,
    SAMPLE_RATE,
    SCORE_PER_DODGE,
    SCORE_PER_LEVEL,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SOUND_EFFECTS,
    SOUNDS_DIR,
    SPAWN_INTERVAL_STEP,
    STATE_GAME_OVER,
    STATE_MENU,
    STATE_PAUSED,
    STATE_PLAYING,
    TEXT_COLOR,
    ULTRA_BONUS_PER_ENEMY,
    ULTRA_COLOR,
    ULTRA_FLASH_ALPHA,
    ULTRA_FLASH_FRAMES,
)

HELP_LINES = (
    ("УПРАВЛЕНИЕ", ULTRA_COLOR),
    ("A / D или Стрелки — Движение", TEXT_COLOR),
    ("SPACE (при 100%) — Ульта", TEXT_COLOR),
    ("P или ESC — Пауза", TEXT_COLOR),
    ("Ромб — +1 жизнь, шар — заряд ульты", TEXT_COLOR),
    ("Уворачивайся и повышай уровень!", MUTED_TEXT_COLOR),
)


class GameManager:
    """Управляет состояниями игры, ресурсами, рекордом и игровым циклом."""

    def __init__(self, screen: pygame.Surface, clock: pygame.time.Clock):
        self.screen = screen
        self.clock = clock
        self.state = STATE_MENU
        self.show_controls_help = False

        self.font_title = self._load_font(FONT_TITLE_SIZE)
        self.font_main = self._load_font(FONT_MAIN_SIZE)
        self.font_small = self._load_font(FONT_SMALL_SIZE)

        self.player_sprite = self._load_image("player.png")
        self.asteroid_sprite = self._load_image("asteroid.png")
        self.bonus_sprites = {
            bonus_type: self._load_image(f"bonus_{bonus_type}.png") for bonus_type in BONUS_TYPES
        }
        self.sounds = self._load_sounds()
        self._start_music()

        self._pause_overlay = self._build_overlay(PAUSE_OVERLAY_RGBA)
        self._game_over_overlay = self._build_overlay(GAME_OVER_OVERLAY_RGBA)
        self._flash_surface = self._build_flash_surface()
        self.starfield = Starfield()

        self.high_score = self._load_high_score()
        self.all_sprites = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.bonuses = pygame.sprite.Group()
        self.player = Player(self.player_sprite)
        self.all_sprites.add(self.player)

        self.score = 0
        self.level = 1
        self.spawn_timer = 0
        self.bonus_timer = 0
        self.flash_timer = 0
        self.is_new_record = False

    # ------------------------------------------------------------------ ресурсы

    @staticmethod
    def _build_overlay(rgba: tuple[int, int, int, int]) -> pygame.Surface:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill(rgba)
        return overlay

    @staticmethod
    def _build_flash_surface() -> pygame.Surface:
        flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        flash.set_alpha(ULTRA_FLASH_ALPHA)
        flash.fill(ULTRA_COLOR)
        return flash

    @staticmethod
    def _load_font(size: int) -> pygame.font.Font:
        try:
            if FONTS_DIR.exists():
                custom_fonts = sorted(list(FONTS_DIR.glob("*.ttf")) + list(FONTS_DIR.glob("*.otf")))
                for font_path in custom_fonts:
                    try:
                        return pygame.font.Font(str(font_path), size)
                    except (pygame.error, OSError):
                        continue
        except OSError:
            pass

        try:
            return pygame.font.SysFont(FALLBACK_FONT_NAME, size, bold=True)
        except (pygame.error, OSError):
            return pygame.font.Font(None, size)

    @staticmethod
    def _load_image(filename: str) -> pygame.Surface | None:
        path = IMAGES_DIR / filename
        if not path.exists():
            return None
        try:
            image = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                return image.convert_alpha()
            return image
        except (pygame.error, OSError):
            return None

    @staticmethod
    def _make_tone_sound(freq: float, duration: float, volume: float) -> pygame.mixer.Sound | None:
        """Запасной звук-«пищалка», если файл эффекта не найден."""
        if not pygame.mixer.get_init():
            return None
        try:
            _, _, channels = pygame.mixer.get_init()
            n_samples = max(1, int(SAMPLE_RATE * duration))
            samples = array.array("h")
            amplitude = int(MAX_AMPLITUDE * volume)
            for i in range(n_samples):
                env = 1.0 - (i / n_samples)
                value = int(amplitude * env * math.sin(2.0 * math.pi * freq * (i / SAMPLE_RATE)))
                samples.extend([value] * channels)
            return pygame.mixer.Sound(buffer=samples.tobytes())
        except (pygame.error, OSError, ValueError):
            return None

    def _load_sounds(self) -> dict[str, pygame.mixer.Sound | None]:
        loaded: dict[str, pygame.mixer.Sound | None] = {}
        mixer_ready = pygame.mixer.get_init() is not None

        for key, (filename, freq, duration, volume) in SOUND_EFFECTS.items():
            path = SOUNDS_DIR / filename
            sound: pygame.mixer.Sound | None = None
            if mixer_ready and path.exists():
                try:
                    sound = pygame.mixer.Sound(str(path))
                except (pygame.error, OSError):
                    sound = None
            if sound is None and mixer_ready:
                sound = self._make_tone_sound(freq, duration, volume)
            loaded[key] = sound
        return loaded

    @staticmethod
    def _start_music() -> None:
        if not pygame.mixer.get_init() or not SOUNDS_DIR.exists():
            return
        try:
            music_files = sorted(SOUNDS_DIR.glob("music.*"))
        except OSError:
            return
        for music_path in music_files:
            try:
                pygame.mixer.music.load(str(music_path))
                pygame.mixer.music.set_volume(MUSIC_VOLUME)
                pygame.mixer.music.play(-1)
                return
            except (pygame.error, OSError):
                continue

    def _play_sound(self, key: str) -> None:
        if not pygame.mixer.get_init():
            return
        snd = self.sounds.get(key)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass

    # ------------------------------------------------------------------ рекорд

    def _load_high_score(self) -> int:
        if not HIGH_SCORE_FILE.exists():
            self._save_high_score(0)
            return 0
        try:
            data = json.loads(HIGH_SCORE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return 0
            return max(0, int(data.get("high_score", 0)))
        except (ValueError, OSError, TypeError):
            return 0

    @staticmethod
    def _save_high_score(value: int) -> None:
        try:
            HIGH_SCORE_FILE.write_text(
                json.dumps({"high_score": max(0, int(value))}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _update_high_score_if_needed(self) -> None:
        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_record = True
            self._save_high_score(self.high_score)

    # ------------------------------------------------------------------ логика

    def start_new_game(self) -> None:
        self.all_sprites.empty()
        self.enemies.empty()
        self.bonuses.empty()
        self.player = Player(self.player_sprite)
        self.all_sprites.add(self.player)
        self.score = 0
        self.level = 1
        self.spawn_timer = 0
        self.bonus_timer = 0
        self.flash_timer = 0
        self.is_new_record = False
        self.show_controls_help = False
        self.state = STATE_PLAYING

    def _add_score(self, points: int) -> None:
        self.score += points
        self.level = 1 + (self.score // SCORE_PER_LEVEL)
        self._update_high_score_if_needed()

    def _trigger_ultra(self) -> None:
        if not self.player.can_use_ultra():
            return
        destroyed_count = len(self.enemies)
        for enemy in list(self.enemies):
            enemy.kill()
        self.player.consume_ultra()
        self.flash_timer = ULTRA_FLASH_FRAMES
        self._add_score(destroyed_count * ULTRA_BONUS_PER_ENEMY)
        self._play_sound("ultra")

    def _spawn_objects(self) -> None:
        spawn_interval = max(
            MIN_SPAWN_INTERVAL, BASE_SPAWN_INTERVAL - (self.level - 1) * SPAWN_INTERVAL_STEP
        )
        self.spawn_timer += 1
        if self.spawn_timer >= spawn_interval:
            asteroid = Asteroid(level=self.level, sprite_image=self.asteroid_sprite)
            self.enemies.add(asteroid)
            self.all_sprites.add(asteroid)
            self.spawn_timer = 0

        self.bonus_timer += 1
        if self.bonus_timer >= BONUS_SPAWN_INTERVAL:
            bonus_type = random.choice(BONUS_TYPES)
            bonus = Bonus(bonus_type, self.bonus_sprites.get(bonus_type))
            self.bonuses.add(bonus)
            self.all_sprites.add(bonus)
            self.bonus_timer = 0

    def _apply_bonus(self, bonus: Bonus) -> None:
        if bonus.bonus_type == BONUS_TYPE_LIFE:
            self.player.add_life()
        else:
            self.player.add_ultra_charge(BONUS_ENERGY_AMOUNT)
        self._add_score(BONUS_SCORE)
        self._play_sound("bonus")

    def _handle_enemies(self) -> None:
        player_hit_radius = (
            min(self.player.rect.width, self.player.rect.height) * PLAYER_HITBOX_FACTOR
        )
        px, py = self.player.rect.center

        for enemy in list(self.enemies):
            enemy.update()
            if not enemy.alive():
                self._add_score(SCORE_PER_DODGE)
                self.player.add_dodge_reward()
                self._play_sound("dodge")
                continue

            dx = px - enemy.rect.centerx
            dy = py - enemy.rect.centery
            if math.hypot(dx, dy) < enemy.radius + player_hit_radius:
                enemy.kill()
                if self.player.take_damage():
                    self._play_sound("hit")
                    if self.player.lives <= 0:
                        self._update_high_score_if_needed()
                        self._play_sound("game_over")
                        self.state = STATE_GAME_OVER
                        return

    def _handle_bonuses(self) -> None:
        self.bonuses.update()
        picked = pygame.sprite.spritecollide(self.player, self.bonuses, True)
        for bonus in picked:
            self._apply_bonus(bonus)

    def update(self) -> None:
        if self.state in (STATE_MENU, STATE_PLAYING):
            self.starfield.update()
        if self.state != STATE_PLAYING:
            return

        self.player.update(pygame.key.get_pressed())
        self._spawn_objects()
        self._handle_bonuses()
        self._handle_enemies()

        if self.flash_timer > 0:
            self.flash_timer -= 1

    # ------------------------------------------------------------------ события

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit_game()
            elif event.type == pygame.KEYDOWN:
                handler = {
                    STATE_MENU: self._handle_menu_key,
                    STATE_PLAYING: self._handle_playing_key,
                    STATE_PAUSED: self._handle_paused_key,
                    STATE_GAME_OVER: self._handle_game_over_key,
                }[self.state]
                handler(event.key)

    def _handle_menu_key(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            self.start_new_game()
        elif key in (pygame.K_h, pygame.K_F1):
            self.show_controls_help = not self.show_controls_help
        elif key == pygame.K_ESCAPE:
            self._quit_game()

    def _handle_playing_key(self, key: int) -> None:
        if key in (pygame.K_p, pygame.K_ESCAPE):
            self.state = STATE_PAUSED
        elif key == pygame.K_SPACE:
            self._trigger_ultra()

    def _handle_paused_key(self, key: int) -> None:
        if key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_SPACE):
            self.state = STATE_PLAYING
        elif key == pygame.K_m:
            self.state = STATE_MENU

    def _handle_game_over_key(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
            self.start_new_game()
        elif key == pygame.K_m:
            self.state = STATE_MENU

    # ------------------------------------------------------------------ отрисовка

    def draw(self) -> None:
        self.screen.fill(BG_COLOR)
        self.starfield.draw(self.screen)

        if self.state == STATE_MENU:
            self._draw_menu()
        elif self.state == STATE_PLAYING:
            self._draw_gameplay()
            self._draw_hud()
        elif self.state == STATE_PAUSED:
            self._draw_gameplay()
            self._draw_hud()
            self._draw_pause_overlay()
        elif self.state == STATE_GAME_OVER:
            self._draw_gameplay()
            self._draw_game_over_overlay()

        pygame.display.flip()

    def _draw_centered_text(
        self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int
    ) -> None:
        surf = font.render(text, True, color)
        rect = surf.get_rect(centerx=SCREEN_WIDTH // 2, y=y)
        self.screen.blit(surf, rect)

    def _draw_menu(self) -> None:
        self._draw_centered_text(GAME_TITLE.upper(), self.font_title, PLAYER_COLOR, MENU_TITLE_Y)
        self._draw_centered_text(
            f"Рекорд: {self.high_score}", self.font_main, ULTRA_COLOR, MENU_RECORD_Y
        )
        self._draw_centered_text(
            "ENTER / SPACE — Начать игру", self.font_main, TEXT_COLOR, MENU_START_Y
        )
        self._draw_centered_text(
            "H — Управление и правила", self.font_small, MUTED_TEXT_COLOR, MENU_HELP_Y
        )
        self._draw_centered_text("ESC — Выход", self.font_small, MUTED_TEXT_COLOR, MENU_EXIT_Y)

        if self.show_controls_help:
            panel = pygame.Rect(
                HELP_PANEL_X, HELP_PANEL_Y, SCREEN_WIDTH - 2 * HELP_PANEL_X, HELP_PANEL_HEIGHT
            )
            pygame.draw.rect(self.screen, PANEL_COLOR, panel, border_radius=HELP_PANEL_RADIUS)
            pygame.draw.rect(
                self.screen, BORDER_COLOR, panel, HELP_PANEL_BORDER, border_radius=HELP_PANEL_RADIUS
            )
            for index, (line, color) in enumerate(HELP_LINES):
                y = HELP_FIRST_LINE_Y + index * HELP_LINE_STEP
                self._draw_centered_text(line, self.font_small, color, y)

    def _draw_gameplay(self) -> None:
        self.enemies.draw(self.screen)
        self.bonuses.draw(self.screen)
        self.player.draw_with_effects(self.screen)

        if self.flash_timer > 0:
            self.screen.blit(self._flash_surface, (0, 0))

    def _draw_hud(self) -> None:
        right_x = SCREEN_WIDTH - HUD_RIGHT_COLUMN_WIDTH
        score_txt = self.font_main.render(f"Счёт: {self.score}", True, TEXT_COLOR)
        record_txt = self.font_small.render(f"Рекорд: {self.high_score}", True, ULTRA_COLOR)
        level_txt = self.font_small.render(f"Уровень: {self.level}", True, TEXT_COLOR)
        lives_txt = self.font_small.render(f"Жизни: {self.player.lives}", True, DANGER_COLOR)

        self.screen.blit(score_txt, (HUD_MARGIN, HUD_SCORE_Y))
        self.screen.blit(record_txt, (HUD_MARGIN, HUD_RECORD_Y))
        self.screen.blit(level_txt, (right_x, HUD_LEVEL_Y))
        self.screen.blit(lives_txt, (right_x, HUD_LIVES_Y))

        if self.player.can_use_ultra():
            ultra_txt = self.font_small.render("УЛЬТА ГОТОВА! [SPACE]", True, ULTRA_COLOR)
        else:
            ultra_txt = self.font_small.render(
                f"Ульта: {self.player.ultra_charge}%", True, ENERGY_BONUS_COLOR
            )
        self.screen.blit(ultra_txt, (HUD_MARGIN, HUD_ULTRA_Y))

    def _draw_pause_overlay(self) -> None:
        self.screen.blit(self._pause_overlay, (0, 0))
        self._draw_centered_text("ПАУЗА", self.font_title, ULTRA_COLOR, PAUSE_TITLE_Y)
        self._draw_centered_text(
            "P / ESC / SPACE — Продолжить", self.font_main, TEXT_COLOR, PAUSE_RESUME_Y
        )
        self._draw_centered_text(
            "M — В главное меню", self.font_small, MUTED_TEXT_COLOR, PAUSE_MENU_Y
        )

    def _draw_game_over_overlay(self) -> None:
        self.screen.blit(self._game_over_overlay, (0, 0))
        self._draw_centered_text("ИГРА ОКОНЧЕНА", self.font_title, DANGER_COLOR, GAME_OVER_TITLE_Y)
        self._draw_centered_text(
            f"Итоговый счёт: {self.score}", self.font_main, TEXT_COLOR, GAME_OVER_SCORE_Y
        )
        self._draw_centered_text(
            f"Лучший результат: {self.high_score}", self.font_main, ULTRA_COLOR, GAME_OVER_BEST_Y
        )
        if self.is_new_record:
            self._draw_centered_text(
                "НОВЫЙ РЕКОРД!", self.font_small, LIFE_BONUS_COLOR, GAME_OVER_RECORD_Y
            )
        self._draw_centered_text(
            "ENTER / R — Играть снова", self.font_main, TEXT_COLOR, GAME_OVER_RESTART_Y
        )
        self._draw_centered_text(
            "M — В главное меню", self.font_small, MUTED_TEXT_COLOR, GAME_OVER_MENU_Y
        )

    # ------------------------------------------------------------------ цикл

    def run(self) -> None:
        while True:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

    @staticmethod
    def _quit_game() -> None:
        pygame.quit()
        sys.exit()
