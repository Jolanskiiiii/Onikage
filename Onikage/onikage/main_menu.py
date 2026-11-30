"""Title screen: a layered night scene, an animated title, and the menu buttons.

Everything static (sky, mountains, torii gate, mist, ground, vignette) is drawn
once into cached surfaces; only light-weight blits and a few small shapes are
drawn each frame.
"""

import math
import random

import pygame

from onikage.art.fonts.ui import load_pixel_font
from onikage.art.ui.panels import draw_frame

_GOLD = (208, 171, 105)
_CREAM = (232, 220, 197)


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def _ease(value: float) -> float:
    value = _clamp01(value)
    return value * value * (3.0 - 2.0 * value)


class MenuButton:
    """A menu button that can be highlighted, selected, or disabled."""

    def __init__(
        self,
        label: str,
        action: str,
        rect: pygame.Rect,
        enabled: bool = True,
        kanji: str = "",
    ) -> None:
        self.label = label
        self.action = action
        self.rect = rect
        self.enabled = enabled
        self.kanji = kanji
        self.hovered = False


class MainMenu:
    """Draws the title screen and reports the chosen menu action.

    Actions returned by ``handle_event``: ``resume``, ``new_game``, ``continue``,
    ``settings``, ``extras`` and ``exit``.
    """

    WIDTH = 1280
    HEIGHT = 720
    GOLD = _GOLD
    VERSION = "v1.0.0  |  ONIKAGE PROJECT"
    INTRO_SECONDS = 2.0

    _LAYER_PAD = 60
    _FAR_TOP = 215
    _NEAR_TOP = 290
    _GROUND_TOP = 560
    _TORII = (1038, 500)
    _TITLE_X = 108
    _TITLE_Y = 84
    _BUTTON_X = 118
    _BUTTON_SIZE = (320, 50)
    _BUTTON_PITCH = 58
    _BUTTON_BOTTOM = 612
    _SETTINGS_PANEL = pygame.Rect(240, 120, 800, 480)
    _EXTRAS_PANEL = pygame.Rect(240, 100, 800, 520)

    _ENTRIES = {
        "resume": ("RESUME", "再開"),
        "new_game": ("NEW GAME", "新たな旅"),
        "continue": ("CONTINUE", "続きから"),
        "settings": ("SETTINGS", "設定"),
        "extras": ("EXTRAS", "特典"),
        "exit": ("EXIT", "終了"),
    }
    ENDING_NOTES = (
        ("HUMANITY", "Seal the masks and return the stolen names.", (210, 176, 108)),
        ("CURSE", "Claim the masks and become their keeper.", (190, 82, 79)),
        ("EXILE", "Carry the curse beyond the known world.", (137, 122, 181)),
    )
    CREDITS = (
        "ONIKAGE - THE CURSE OF THE FIVE MASKS",
        "A prototype journey through six haunted provinces.",
        "",
        "Art direction, pixel scenes, and encounters",
        "by the Onikage project.",
        "",
        "Fonts: DotGothic16 (SIL Open Font License)",
        "Audio: Kenney RPG Audio (CC0)",
    )
    _CONTROLS = (
        (
            ("WASD / ARROWS", "Move"),
            ("SHIFT", "Sprint"),
            ("E", "Interact / talk"),
            ("C", "Fight a nearby foe"),
            ("ESC", "Pause to menu"),
        ),
        (
            ("LMB / RMB", "Light / heavy attacks"),
            ("1 - 4 / WHEEL", "Select a weapon"),
            ("V / Q", "Switch mask / ability"),
            ("U", "Upgrade equipped mask"),
            ("I / J", "Inventory / quest journal"),
            ("F11", "Fullscreen"),
        ),
    )

    def __init__(self) -> None:
        self.elapsed = 0.0
        self.selected_index = 0
        self.has_session = False
        self.save_available = False
        self.save_summary: str | None = None
        self.back_button = pygame.Rect(540, 530, 200, 52)
        self.buttons: list[MenuButton] = []
        self._rebuild_buttons()
        self._bar_y = float(self.buttons[0].rect.y)

        scenery = random.Random(11)
        self.stars = [
            (
                scenery.randrange(0, self.WIDTH),
                scenery.randrange(8, 330),
                scenery.uniform(0, math.tau),
                scenery.choice((1, 2, 2, 3)),
            )
            for _ in range(46)
        ]
        self.particles = [
            {
                "x": random.uniform(0, self.WIDTH),
                "y": random.uniform(0, self.HEIGHT),
                "speed": random.uniform(9, 25),
                "drift": random.uniform(-8, 8),
                "size": random.choice((2, 3, 4)),
                "phase": random.uniform(0, math.tau),
            }
            for _ in range(46)
        ]
        self._crow_timer = 5.0
        self._crow_progress = -1.0
        self._petals = [
            {
                "x": random.uniform(0, 220),
                "y": random.uniform(-40, 180),
                "speed": random.uniform(14, 26),
                "drift": random.uniform(14, 34),
                "phase": random.uniform(0, math.tau),
                "size": random.choice((2, 3)),
            }
            for _ in range(14)
        ]

        self.title_font = load_pixel_font(96)
        self.kanji_font = load_pixel_font(72)
        self.heading_font = load_pixel_font(32)
        self.button_font = load_pixel_font(24)
        self.subtitle_font = load_pixel_font(20)
        self.hint_font = load_pixel_font(16)
        self.note_font = load_pixel_font(16)
        self._text_cache: dict[tuple, pygame.Surface] = {}
        self._ember_cache: dict[tuple[int, int], pygame.Surface] = {}

        self._sky = self._build_sky()
        self._moon = self._build_moon()
        self._glow = self._build_glow(70, (255, 170, 90))
        self._glow_pink = self._build_glow(40, (255, 160, 190))
        self._far_layer = self._build_layer(
            ridge=[
                (-60, 480), (70, 410), (200, 445), (340, 372), (480, 440),
                (540, 410), (730, 228), (845, 349), (961, 253), (1170, 425),
                (1280, 390), (1340, 410),
            ],
            base_y=570,
            top=self._FAR_TOP,
            bottom=580,
            color=(24, 25, 34),
            rim=(58, 46, 60),
        )
        self._near_layer = self._build_layer(
            ridge=[
                (-60, 545), (140, 490), (320, 525), (500, 470), (650, 540),
                (710, 435), (920, 300), (1083, 438), (1195, 347), (1280, 420),
                (1340, 430),
            ],
            base_y=600,
            top=self._NEAR_TOP,
            bottom=625,
            color=(19, 21, 29),
            rim=(40, 36, 48),
            solid_from=480,
            pines=(
                (120, 525, 0.95), (250, 545, 0.7), (395, 520, 1.05),
                (570, 504, 1.0), (742, 478, 0.8), (1140, 485, 0.92),
            ),
        )
        self._mist_far = self._build_mist(seed=3, blobs=9, strength=30)
        self._mist_near = self._build_mist(seed=8, blobs=8, strength=22)
        self._torii = self._build_torii()
        self._ground = self._build_ground()
        self._castle = self._build_castle()
        self._waterfall = self._build_waterfall()
        self._branches = self._build_cherry_branches()
        self._lantern = self._build_stone_lantern()
        self._lantern_glow = self._build_glow(46, (255, 166, 86))
        self._flagpoles = self._build_flagpoles()
        self._samurai = self._build_samurai()
        self._cape = self._build_cape()
        self._rock = self._build_rock()
        self._icons = self._build_button_icons()
        self._vignette_strips = self._build_vignette_strips()
        self._scrim = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        self._scrim.fill((8, 8, 13, 205))
        self._fade = pygame.Surface((self.WIDTH, self.HEIGHT))
        self._fade.fill((0, 0, 0))
        self._flash = pygame.Surface((self.WIDTH, self.HEIGHT))
        self._flash.fill((255, 244, 230))

        self._title = self.title_font.render("ONIKAGE", False, _CREAM)
        self._title_shadow = self.title_font.render("ONIKAGE", False, (81, 37, 42))
        self._kanji_glyphs = [
            self.kanji_font.render(character, False, (168, 46, 54))
            for character in ("鬼", "影")
        ]
        self._red_mark = self._build_red_mark(self.title_font.size("ONIKAGE"))
        self._line_y = self._TITLE_Y + self._title.get_height() + 4
        panel = self._SETTINGS_PANEL
        self._toggle_rect = pygame.Rect(panel.right - 44 - 72, panel.y + 102, 72, 32)

    # ------------------------------------------------------------------ state

    def set_resume_available(self, available: bool) -> None:
        """Show a RESUME button while a game is in progress."""
        if available != self.has_session:
            self.has_session = available
            self._rebuild_buttons()
            self._bar_y = float(self.buttons[0].rect.y)
        self.selected_index = 0

    def set_continue_available(self, available: bool, summary: str | None = None) -> None:
        """Enable CONTINUE once a save exists; ``summary`` is shown as its hint."""
        self.save_available = available
        self.save_summary = summary
        for button in self.buttons:
            if button.action == "continue":
                button.enabled = available

    def _rebuild_buttons(self) -> None:
        actions = ["new_game", "continue", "settings", "extras", "exit"]
        if self.has_session:
            actions.insert(0, "resume")
        width, height = self._BUTTON_SIZE
        gap = self._BUTTON_PITCH - height
        top = self._BUTTON_BOTTOM - (len(actions) * self._BUTTON_PITCH - gap)
        self.buttons = []
        for index, action in enumerate(actions):
            label, kanji = self._ENTRIES[action]
            enabled = self.save_available if action == "continue" else True
            rect = pygame.Rect(
                self._BUTTON_X, top + index * self._BUTTON_PITCH, width, height
            )
            self.buttons.append(MenuButton(label, action, rect, enabled, kanji))
        self.selected_index = 0

    # ----------------------------------------------------------------- update

    def update(self, dt: float) -> None:
        self.elapsed += dt
        for particle in self.particles:
            particle["y"] -= particle["speed"] * dt
            particle["x"] += (
                particle["drift"] + math.sin(self.elapsed + particle["phase"]) * 5
            ) * dt
            if particle["y"] < -8:
                particle["y"] = self.HEIGHT + 8
                particle["x"] = random.uniform(0, self.WIDTH)

        if self._crow_progress >= 0.0:
            self._crow_progress += dt / 16.0
            if self._crow_progress >= 1.0:
                self._crow_progress = -1.0
                self._crow_timer = random.uniform(14.0, 26.0)
        else:
            self._crow_timer -= dt
            if self._crow_timer <= 0.0:
                self._crow_progress = 0.0

        for petal in self._petals:
            petal["y"] += petal["speed"] * dt
            petal["x"] += (
                petal["drift"] + math.sin(self.elapsed * 0.9 + petal["phase"]) * 22
            ) * dt
            if petal["y"] > 240 or petal["x"] > 260:
                petal["y"] = random.uniform(-40, -8)
                petal["x"] = random.uniform(0, 220)

        target = float(self.buttons[self.selected_index].rect.y)
        self._bar_y += (target - self._bar_y) * (1.0 - math.exp(-dt * 16.0))

    # ----------------------------------------------------------------- events

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if self.elapsed < self.INTRO_SECONDS and event.type in (
            pygame.KEYDOWN,
            pygame.MOUSEBUTTONDOWN,
        ):
            self.elapsed = self.INTRO_SECONDS
            return None

        if event.type == pygame.MOUSEMOTION:
            for index, button in enumerate(self.buttons):
                button.hovered = button.rect.collidepoint(event.pos) and button.enabled
                if button.hovered:
                    self.selected_index = index

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self._move_selection(-1)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._move_selection(1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.buttons[self.selected_index].action
            elif event.key == pygame.K_ESCAPE:
                return "resume" if self.has_session else "exit"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                if button.enabled and button.rect.collidepoint(event.pos):
                    return button.action
        return None

    def handle_settings_click(self, pos: tuple[int, int]) -> str | None:
        """Return ``back`` or ``fullscreen`` for a click on the settings panel."""
        if self.back_button.collidepoint(pos):
            return "back"
        if self._toggle_rect.collidepoint(pos):
            return "fullscreen"
        return None

    def _move_selection(self, direction: int) -> None:
        index = self.selected_index
        for _ in self.buttons:
            index = (index + direction) % len(self.buttons)
            if self.buttons[index].enabled:
                self.selected_index = index
                return

    # ------------------------------------------------------------------- draw

    def draw(self, surface: pygame.Surface) -> None:
        t = self.elapsed
        surface.blit(self._sky, (0, 0))
        self._draw_stars(surface)
        self._draw_moon(surface)
        self._draw_crow(surface)
        surface.blit(
            self._far_layer,
            (-self._LAYER_PAD + int(math.sin(t * 0.12) * 8), self._FAR_TOP),
        )
        self._draw_castle(surface)
        self._draw_mist(surface, self._mist_far, 9.0, 345)
        surface.blit(
            self._near_layer,
            (-self._LAYER_PAD + int(math.sin(t * 0.12 + 1.0) * 16), self._NEAR_TOP),
        )
        self._draw_waterfall(surface)
        self._draw_mist(surface, self._mist_near, 18.0, 465)
        surface.blit(self._ground, (0, self._GROUND_TOP))
        self._draw_torii(surface)
        self._draw_samurai(surface)
        self._draw_lanterns(surface)
        self._draw_flagpoles(surface)
        self._draw_cherry_branches(surface)
        self._draw_kanji(surface)
        self._draw_embers(surface)
        self._draw_petals(surface)
        for strip, position in self._vignette_strips:
            surface.blit(strip, position)
        self._draw_title(surface)
        self._draw_buttons(surface)
        self._draw_footer(surface)
        self._draw_intro_overlays(surface)

    def draw_back_button(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        hovered = self.back_button.collidepoint(pygame.mouse.get_pos())
        fill = (50, 37, 32) if hovered else (28, 27, 31)
        pygame.draw.rect(surface, fill, self.back_button)
        pygame.draw.rect(surface, _GOLD, self.back_button, 2)
        label = self._text(font, "BACK  [ESC]", (235, 220, 189))
        surface.blit(label, label.get_rect(center=self.back_button.center))

    def draw_settings_panel(self, surface: pygame.Surface, fullscreen: bool) -> None:
        surface.blit(self._scrim, (0, 0))
        panel = self._SETTINGS_PANEL
        draw_frame(surface, panel, (15, 17, 21), (177, 139, 86))
        left = panel.x + 44

        title = self._text(self.heading_font, "SETTINGS", _CREAM)
        surface.blit(title, (left, panel.y + 30))
        kanji = self._text(self.subtitle_font, "設定", _GOLD)
        surface.blit(kanji, (left + title.get_width() + 16, panel.y + 40))
        pygame.draw.rect(surface, (98, 79, 58), (left, panel.y + 82, panel.width - 88, 1))

        row_y = panel.y + 104
        label = self._text(self.button_font, "FULLSCREEN", _CREAM)
        surface.blit(label, (left, row_y))
        tip = self._text(self.hint_font, "CLICK THE SWITCH OR PRESS F11", (150, 140, 124))
        surface.blit(tip, (left + label.get_width() + 18, row_y + 8))
        self._draw_toggle(surface, fullscreen)

        heading = self._text(self.hint_font, "CONTROLS", _GOLD)
        surface.blit(heading, (left, panel.y + 168))
        pygame.draw.rect(
            surface, (98, 79, 58), (left + heading.get_width() + 14, panel.y + 177, 300, 1)
        )
        for column, rows in enumerate(self._CONTROLS):
            x = left + column * 360
            for row, (key, action) in enumerate(rows):
                y = panel.y + 204 + row * 34
                surface.blit(self._text(self.hint_font, key, _GOLD), (x, y))
                surface.blit(self._text(self.hint_font, action, _CREAM), (x + 160, y))

        self.draw_back_button(surface, self.hint_font)

    def draw_extras_panel(self, surface: pygame.Surface) -> None:
        surface.blit(self._scrim, (0, 0))
        panel = self._EXTRAS_PANEL
        draw_frame(surface, panel, (15, 17, 21), (177, 139, 86))
        left = panel.x + 44

        title = self._text(self.heading_font, "EXTRAS", _CREAM)
        surface.blit(title, (left, panel.y + 30))
        kanji = self._text(self.subtitle_font, "特典", _GOLD)
        surface.blit(kanji, (left + title.get_width() + 16, panel.y + 42))
        pygame.draw.rect(surface, (98, 79, 58), (left, panel.y + 82, panel.width - 88, 1))

        heading = self._text(self.hint_font, "CREDITS", _GOLD)
        surface.blit(heading, (left, panel.y + 100))
        pygame.draw.rect(
            surface, (98, 79, 58), (left + heading.get_width() + 14, panel.y + 109, 260, 1)
        )
        for row, line in enumerate(self.CREDITS):
            color = _CREAM if line and not line.startswith("Fonts") else (168, 158, 142)
            if line:
                surface.blit(
                    self._text(self.hint_font, line, color),
                    (left, panel.y + 132 + row * 24),
                )

        heading_right = panel.x + 460
        heading = self._text(self.hint_font, "ENDINGS", _GOLD)
        surface.blit(heading, (heading_right, panel.y + 100))
        pygame.draw.rect(
            surface, (98, 79, 58), (heading_right + heading.get_width() + 14, panel.y + 109, 200, 1)
        )
        for row, (name, summary, accent) in enumerate(self.ENDING_NOTES):
            y = panel.y + 132 + row * 62
            self._draw_ending_emblem(surface, (heading_right, y), accent)
            surface.blit(
                self._text(self.button_font, f"{name} ENDING", accent),
                (heading_right + 46, y - 2),
            )
            surface.blit(
                self._text(self.hint_font, summary, (168, 158, 142)),
                (heading_right + 46, y + 24),
            )

        self.draw_back_button(surface, self.hint_font)

    def _draw_ending_emblem(
        self, surface: pygame.Surface, position: tuple[int, int], accent
    ) -> None:
        x, y = position
        pygame.draw.circle(surface, (24, 22, 28), (x + 16, y + 16), 16)
        pygame.draw.circle(surface, accent, (x + 16, y + 16), 16, 2)
        pygame.draw.polygon(
            surface, accent,
            [(x + 10, y + 20), (x + 16, y + 8), (x + 22, y + 20)],
        )

    def handle_extras_click(self, pos: tuple[int, int]) -> str | None:
        if self.back_button.collidepoint(pos):
            return "back"
        return None

    def _draw_toggle(self, surface: pygame.Surface, enabled: bool) -> None:
        rect = self._toggle_rect
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surface, (9, 12, 15), rect)
        pygame.draw.rect(surface, (255, 220, 150) if hovered else _GOLD, rect, 2)
        knob_x = rect.right - 32 if enabled else rect.x + 6
        knob_color = _GOLD if enabled else (110, 104, 96)
        pygame.draw.rect(surface, knob_color, (knob_x, rect.y + 5, 26, rect.height - 10))
        state = self._text(self.hint_font, "ON" if enabled else "OFF", _CREAM)
        surface.blit(state, (rect.x - state.get_width() - 14, rect.y + 8))

    # --------------------------------------------------------- scene drawing

    def _draw_stars(self, surface: pygame.Surface) -> None:
        for x, y, phase, size in self.stars:
            level = 0.55 + 0.45 * math.sin(self.elapsed * 1.3 + phase)
            color = (int(174 * level), int(160 * level), int(151 * level))
            pygame.draw.rect(surface, color, (x, y, size, size))

    def _draw_moon(self, surface: pygame.Surface) -> None:
        moon_y = 156 + int(math.sin(self.elapsed * 0.35) * 3)
        surface.blit(self._moon, (1000 - 180, moon_y - 180))

    def _draw_crow(self, surface: pygame.Surface) -> None:
        if self._crow_progress < 0.0:
            return
        p = self._crow_progress
        x = int(-40 + p * (self.WIDTH + 80))
        y = int(170 + math.sin(p * 9.0) * 16 - p * 30)
        wing = int(math.sin(self.elapsed * 11.0) * 7)
        color = (9, 10, 14)
        pygame.draw.ellipse(surface, color, (x - 7, y - 3, 14, 7))
        pygame.draw.polygon(
            surface, color,
            [(x - 3, y - 2), (x - 15, y - 6 - wing), (x - 20, y - wing), (x - 6, y + 1)],
        )
        pygame.draw.polygon(
            surface, color,
            [(x + 3, y - 2), (x + 15, y - 6 - wing), (x + 20, y - wing), (x + 6, y + 1)],
        )
        pygame.draw.polygon(surface, color, [(x + 6, y - 1), (x + 12, y - 3), (x + 8, y + 1)])

    def _draw_mist(
        self, surface: pygame.Surface, tile: pygame.Surface, speed: float, y: int
    ) -> None:
        offset = int((self.elapsed * speed) % self.WIDTH)
        surface.blit(tile, (-offset, y))
        surface.blit(tile, (self.WIDTH - offset, y))

    def _draw_castle(self, surface: pygame.Surface) -> None:
        surface.blit(self._castle, (586, 128))

    def _draw_waterfall(self, surface: pygame.Surface) -> None:
        frame = int(self.elapsed * 6.0) % 2
        x = 903 + int(math.sin(self.elapsed * 0.5) * 2)
        surface.blit(self._waterfall, (x, 300), area=self._waterfall.get_rect().move(0, 0))
        for streak in self._waterfall_streaks:
            sx = x + streak[0]
            sy = 300 + streak[1] + int(streak[2] * ((self.elapsed * 90) % 1.0))
            pygame.draw.rect(surface, (206, 224, 226), (sx, sy, 2, 6))
        if frame:
            x += 1
        pygame.draw.line(surface, (120, 150, 158), (x + 4, 300), (x + 4, 596), 1)

    def _draw_samurai(self, surface: pygame.Surface) -> None:
        bob = int(math.sin(self.elapsed * 1.1) * 1.5)
        sway = int(math.sin(self.elapsed * 0.6) * 3)
        x, y = 896, 452
        surface.blit(self._rock, (x + 4, y + 106))
        surface.blit(self._cape, (x + 14 + sway, y + 74 + bob))
        surface.blit(self._samurai, (x, y + bob))
        self._glow_pink.set_alpha(28 + int(10 * math.sin(self.elapsed * 1.7)))
        surface.blit(self._glow_pink, (x + 40, y + 66))

    def _draw_lanterns(self, surface: pygame.Surface) -> None:
        for x, y, phase in ((500, 606, 0.0), (1128, 528, 1.9)):
            flicker = 0.78 + 0.18 * math.sin(self.elapsed * 6.0 + phase) + 0.06 * math.sin(self.elapsed * 15.0 + phase)
            level = _clamp01(flicker)
            self._lantern_glow.set_alpha(int(120 * level))
            surface.blit(self._lantern, (x, y))
            surface.blit(self._lantern_glow, (x + 15 - 46, y + 12 - 46))
            lit = _clamp01(level + 0.2)
            pygame.draw.rect(
                surface,
                (int(240 * lit), int(168 * lit), int(96 * lit)),
                (x + 11, y + 8, 10, 9),
            )

    def _draw_flagpoles(self, surface: pygame.Surface) -> None:
        surface.blit(self._flagpoles, (0, 78))

    def _draw_cherry_branches(self, surface: pygame.Surface) -> None:
        surface.blit(self._branches, (0, 0))

    def _draw_petals(self, surface: pygame.Surface) -> None:
        for petal in self._petals:
            flicker = 0.6 + 0.4 * math.sin(self.elapsed * 1.6 + petal["phase"])
            alpha = 120 + int(90 * flicker)
            speck = self._ember_cached(petal["size"], alpha, (244, 158, 182))
            surface.blit(speck, (int(petal["x"]), int(petal["y"])))

    def _draw_torii(self, surface: pygame.Surface) -> None:
        x, y = self._TORII
        for index, (width, step_y) in enumerate(((92, 592), (76, 580), (60, 568))):
            step_x = x + 34 - width // 2 - index * 6
            pygame.draw.rect(surface, (32, 34, 42), (step_x - 3, step_y + 6, width + 6, 10))
            pygame.draw.rect(surface, (50, 52, 60), (step_x, step_y, width, 12))
            pygame.draw.rect(surface, (76, 78, 88), (step_x, step_y, width, 3))
            pygame.draw.rect(surface, (38, 40, 48), (step_x, step_y + 12, width, 6))
        surface.blit(self._torii, (x - 130, y - 185))
        for offset, phase in ((-30, 0.0), (30, 1.7)):
            flicker = (
                0.72
                + 0.2 * math.sin(self.elapsed * 7.0 + phase)
                + 0.08 * math.sin(self.elapsed * 17.0 + phase * 2.0)
            )
            level = _clamp01(flicker)
            cx, cy = x + offset, y - 100
            self._glow.set_alpha(int(255 * level))
            surface.blit(self._glow, (cx - 70, cy - 70))
            dark = (35, 20, 22)
            pygame.draw.line(surface, dark, (cx, y - 128), (cx, cy - 14), 1)
            pygame.draw.rect(surface, dark, (cx - 8, cy - 14, 16, 3))
            pygame.draw.rect(surface, (176, 62, 48), (cx - 7, cy - 11, 14, 20))
            lit = _clamp01(level + 0.15)
            pygame.draw.rect(
                surface,
                (int(230 * lit), int(150 * lit), int(80 * lit)),
                (cx - 4, cy - 8, 8, 14),
            )
            pygame.draw.rect(surface, dark, (cx - 8, cy + 9, 16, 3))

    def _draw_kanji(self, surface: pygame.Surface) -> None:
        reveal = _ease((self.elapsed - 0.5) / 1.1)
        if reveal <= 0.0:
            return
        x = self._TITLE_X + self._title.get_width() + 46
        y = self._TITLE_Y + 2
        for index, glyph in enumerate(self._kanji_glyphs):
            glyph.set_alpha(int(235 * reveal))
            sway = int(math.sin(self.elapsed * 0.9 + index) * 2)
            surface.blit(glyph, (x + sway, y + index * (glyph.get_height() + 8)))

    def _draw_embers(self, surface: pygame.Surface) -> None:
        for particle in self.particles:
            flicker = 0.5 + 0.5 * math.sin(self.elapsed * 1.4 + particle["phase"])
            alpha = (90 + int(80 * flicker)) // 24 * 24
            speck = self._ember(particle["size"], alpha)
            surface.blit(speck, (int(particle["x"]), int(particle["y"])))

    def _ember(self, size: int, alpha: int, color: tuple[int, int, int] = (232, 140, 84)) -> pygame.Surface:
        return self._ember_cached(size, alpha, color)

    def _ember_cached(
        self, size: int, alpha: int, color: tuple[int, int, int]
    ) -> pygame.Surface:
        key = (size, alpha, color)
        speck = self._ember_cache.get(key)
        if speck is None:
            speck = pygame.Surface((size, size), pygame.SRCALPHA)
            speck.fill((*color, alpha))
            self._ember_cache[key] = speck
        return speck

    # ----------------------------------------------------------- title and UI

    def _draw_title(self, surface: pygame.Surface) -> None:
        t = self.elapsed
        x = self._TITLE_X
        y = self._TITLE_Y + int(math.sin(t * 0.7) * 2)
        width, height = self._title.get_size()

        if 0.0 < t - 0.45 < 1.0:
            progress = _ease((t - 0.45) / 0.45)
            fade = 1.0 - _ease((t - 0.9) / 0.5)
            start = (x - 28, y + 10)
            end = (x + width + 28, y + height - 6)
            tip = (
                start[0] + (end[0] - start[0]) * progress,
                start[1] + (end[1] - start[1]) * progress,
            )
            red = tuple(int(v * fade) for v in (150, 40, 46))
            bright = tuple(int(v * fade) for v in (245, 236, 220))
            pygame.draw.line(surface, red, (start[0] + 4, start[1] + 4), (tip[0] + 4, tip[1] + 4), 3)
            pygame.draw.line(surface, bright, start, tip, 5)

        alpha = int(255 * _ease((t - 0.75) / 0.7))
        if alpha > 0:
            mark_alpha = int(96 * _ease((t - 0.8) / 0.5))
            if mark_alpha > 0:
                self._red_mark.set_alpha(mark_alpha)
                surface.blit(self._red_mark, (x - 30, y - 20))
            self._title_shadow.set_alpha(alpha)
            self._title.set_alpha(alpha)
            surface.blit(self._title_shadow, (x + 4, y + 5))
            surface.blit(self._title, (x, y))

        line_w = int(width * _ease((t - 1.1) / 0.6))
        if line_w > 0:
            left = x + 8
            pygame.draw.rect(surface, _GOLD, (left, self._line_y, line_w, 2))
            glint = int((t * 150) % (width + 220)) - 110
            glint_start = max(left, left + glint)
            glint_end = min(left + line_w, left + glint + 30)
            if glint_end > glint_start:
                pygame.draw.rect(
                    surface, (255, 238, 196), (glint_start, self._line_y - 1, glint_end - glint_start, 4)
                )

        sub_alpha = int(255 * _ease((t - 1.2) / 0.6))
        if sub_alpha > 0:
            parts = (
                ("THE CURSE OF", (186, 158, 130)),
                (" - ", _GOLD),
                ("THE FIVE MASKS", (222, 205, 178)),
                (" - ", _GOLD),
            )
            offset = x + 10
            for text, color in parts:
                part = self._text(self.subtitle_font, text, color)
                part.set_alpha(sub_alpha)
                surface.blit(part, (offset, self._line_y + 14))
                offset += part.get_width()

    def _draw_buttons(self, surface: pygame.Surface) -> None:
        t = self.elapsed
        appear = [_ease((t - 1.2 - index * 0.09) / 0.45) for index in range(len(self.buttons))]

        for button, amount in zip(self.buttons, appear):
            if amount <= 0.0:
                continue
            rect = button.rect.move(int((1.0 - amount) * -26), 0)
            if button.enabled:
                plate = tuple(int(v * amount) for v in (19, 21, 28))
                edge = tuple(int(v * amount) for v in (173, 139, 84))
                if button.hovered:
                    edge = tuple(int(v * amount) for v in (228, 194, 126))
            else:
                plate = tuple(int(v * amount) for v in (15, 16, 20))
                edge = tuple(int(v * amount) for v in (52, 51, 54))
            pygame.draw.rect(surface, plate, rect)
            pygame.draw.rect(surface, edge, rect, 1)

        selected = self.buttons[self.selected_index]
        amount = appear[self.selected_index]
        if selected.enabled and amount > 0.0:
            bar = pygame.Rect(
                selected.rect.x + int((1.0 - amount) * -26),
                int(round(self._bar_y)),
                selected.rect.width,
                selected.rect.height,
            )
            pulse = 0.5 + 0.5 * math.sin(t * 3.0)
            pygame.draw.rect(
                surface, (int(96 * pulse) + 66, 30, 34), bar.inflate(8, 8), 1
            )
            pygame.draw.rect(surface, (52, 24, 28), bar)
            pygame.draw.rect(surface, (int(28 * pulse) + 202, 96, 66), bar, 2)
            pygame.draw.rect(surface, _GOLD, (bar.left, bar.top, 3, bar.height))
            pygame.draw.polygon(
                surface,
                (206, 82, 60),
                [(bar.left - 22, bar.centery - 8), (bar.left - 22, bar.centery + 8), (bar.left - 12, bar.centery)],
            )

        icon_actions = {
            "resume": "torii", "new_game": "torii", "continue": "scroll",
            "settings": "gear", "extras": "book", "exit": "power",
        }
        for button, amount in zip(self.buttons, appear):
            if amount <= 0.0:
                continue
            rect = button.rect.move(int((1.0 - amount) * -26), 0)
            active = button.enabled and abs(button.rect.y - self._bar_y) < 25
            if not button.enabled:
                label_color = (96, 94, 96)
            elif active:
                label_color = (243, 232, 208)
            else:
                label_color = (162, 150, 132)
            icon = self._icons.get(icon_actions.get(button.action, "torii"))
            icon.set_alpha(int(255 * amount))
            surface.blit(icon, (rect.x + 16, rect.centery - 12))
            label = self._text(self.button_font, button.label, label_color)
            label.set_alpha(int(255 * amount))
            surface.blit(label, (rect.x + 50, rect.centery - label.get_height() // 2))

    def _draw_footer(self, surface: pygame.Surface) -> None:
        alpha = int(255 * _ease((self.elapsed - 1.8) / 0.4))
        if alpha <= 0:
            return
        x, y = 118, 686
        controls = ((None, "\u2191\u2193", "SELECT"), ("ENTER", None, "CONFIRM"), ("ESC", None, "BACK"))
        for key_label, arrows, action in controls:
            key_rect = pygame.Rect(x, y - 3, 40, 24)
            pygame.draw.rect(surface, (26, 26, 30), key_rect)
            pygame.draw.rect(surface, (99, 92, 84), key_rect, 1)
            if arrows:
                pygame.draw.polygon(
                    surface, (232, 224, 204),
                    [(key_rect.centerx - 6, key_rect.y + 5), (key_rect.centerx + 6, key_rect.y + 5), (key_rect.centerx, key_rect.y + 11)],
                )
                pygame.draw.polygon(
                    surface, (232, 224, 204),
                    [(key_rect.centerx - 6, key_rect.y + 19), (key_rect.centerx + 6, key_rect.y + 19), (key_rect.centerx, key_rect.y + 13)],
                )
            else:
                key = self._text(self.note_font, key_label or "", (232, 224, 204))
                key.set_alpha(alpha)
                surface.blit(key, (key_rect.x + 7, key_rect.y + 5))
            label = self._text(self.note_font, action, (133, 129, 128))
            label.set_alpha(alpha)
            surface.blit(label, (key_rect.right + 10, y + 2))
            x = key_rect.right + 10 + label.get_width() + 30
        version = self._text(self.note_font, self.VERSION, (108, 104, 104))
        version.set_alpha(alpha)
        surface.blit(version, (self.WIDTH - 118 - version.get_width(), y + 2))

    def _draw_intro_overlays(self, surface: pygame.Surface) -> None:
        t = self.elapsed
        flash = (t - 0.72) / 0.35
        if 0.0 < flash < 1.0:
            self._flash.set_alpha(int(80 * (1.0 - flash)))
            surface.blit(self._flash, (0, 0))
        fade = 1.0 - _clamp01(t / 0.9)
        if fade > 0.0:
            self._fade.set_alpha(int(255 * fade))
            surface.blit(self._fade, (0, 0))

    def _text(
        self, font: pygame.font.Font, text: str, color: tuple[int, int, int]
    ) -> pygame.Surface:
        key = (id(font), text, color)
        rendered = self._text_cache.get(key)
        if rendered is None:
            rendered = font.render(text, True, color)
            self._text_cache[key] = rendered
        return rendered

    # ------------------------------------------------- cached scene surfaces

    def _build_sky(self) -> pygame.Surface:
        sky = pygame.Surface((self.WIDTH, self.HEIGHT))
        for y in range(self.HEIGHT):
            blend = y / self.HEIGHT
            horizon = max(0.0, 1.0 - abs(y - 520) / 190)
            color = (
                int(16 + 12 * blend + 24 * horizon),
                int(17 + 7 * blend + 4 * horizon),
                int(30 + 7 * blend + 7 * horizon),
            )
            pygame.draw.line(sky, color, (0, y), (self.WIDTH, y))
        return sky.convert()

    @staticmethod
    def _build_moon() -> pygame.Surface:
        size = 360
        c = size // 2
        moon = pygame.Surface((size, size), pygame.SRCALPHA)
        for radius in range(186, 118, -3):
            alpha = int(5 + (186 - radius) * 0.5)
            pygame.draw.circle(moon, (150, 44, 52, alpha), (c, c), radius)
        pygame.draw.circle(moon, (94, 30, 40), (c, c), 118)
        pygame.draw.circle(moon, (140, 40, 48), (c, c), 102)
        pygame.draw.circle(moon, (163, 54, 58), (c, c), 90)
        pygame.draw.circle(moon, (138, 44, 50), (c, c - 4), 78)
        for dx, dy, radius in ((-39, -27, 13), (31, -43, 9), (12, 32, 16), (-38, 27, 8), (0, -4, 6), (46, 12, 7)):
            pygame.draw.circle(moon, (126, 40, 48), (c + dx, c + dy), radius)
        for dx, dy, radius in ((-39, -27, 9), (31, -43, 5), (12, 32, 11), (-38, 27, 4)):
            pygame.draw.circle(moon, (108, 34, 42), (c + dx + 3, c + dy + 3), radius)
        moon.set_alpha(230)
        return moon

    @staticmethod
    def _build_glow(radius: int, color: tuple[int, int, int]) -> pygame.Surface:
        glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for ring in range(radius, 0, -3):
            alpha = int(((radius - ring) / radius) ** 2 * 90)
            pygame.draw.circle(glow, (*color, alpha), (radius, radius), ring)
        return glow

    def _build_layer(
        self,
        ridge: list[tuple[int, int]],
        base_y: int,
        top: int,
        bottom: int,
        color: tuple[int, int, int],
        rim: tuple[int, int, int],
        solid_from: int | None = None,
        pines: tuple[tuple[int, int, float], ...] = (),
    ) -> pygame.Surface:
        pad = self._LAYER_PAD
        width = self.WIDTH + pad * 2
        layer = pygame.Surface((width, bottom - top), pygame.SRCALPHA)
        points = [(x + pad, y - top) for x, y in ridge]
        polygon = points + [(points[-1][0], base_y - top), (points[0][0], base_y - top)]
        pygame.draw.polygon(layer, color, polygon)
        pygame.draw.lines(layer, rim, False, points, 2)
        if solid_from is not None:
            pygame.draw.rect(
                layer, (20, 23, 30), (0, solid_from - top, width, bottom - solid_from)
            )
        for x, y, scale in pines:
            self._draw_pine(layer, x + pad, y - top, scale)
        return layer

    @staticmethod
    def _draw_pine(target: pygame.Surface, x: int, y: int, scale: float) -> None:
        trunk = max(4, int(9 * scale))
        pygame.draw.rect(
            target,
            (13, 18, 22),
            pygame.Rect(x - trunk // 2, int(y - 100 * scale), trunk, int(112 * scale)),
        )
        for tier in range(4):
            top = y - (145 - tier * 30) * scale
            width = (49 - tier * 6) * scale
            pygame.draw.polygon(
                target,
                (13, 23 + tier, 26),
                [
                    (x, top),
                    (x - width, top + 55 * scale),
                    (x - width * 0.55, top + 48 * scale),
                    (x + width * 0.55, top + 48 * scale),
                    (x + width, top + 55 * scale),
                ],
            )

    def _build_mist(self, seed: int, blobs: int, strength: int) -> pygame.Surface:
        tile = pygame.Surface((self.WIDTH, 200), pygame.SRCALPHA)
        rng = random.Random(seed)
        for _ in range(blobs):
            width = rng.randrange(260, 520)
            height = rng.randrange(36, 80)
            cx = rng.randrange(0, self.WIDTH)
            cy = rng.randrange(60, 150)
            blob = pygame.Surface((width, height), pygame.SRCALPHA)
            for step in range(8):
                scale = 1.0 - step / 8
                inner = pygame.Rect(0, 0, int(width * scale), int(height * scale))
                inner.center = (width // 2, height // 2)
                pygame.draw.ellipse(blob, (150, 160, 178, int(strength * (step + 1) / 8)), inner)
            for wrap in (-self.WIDTH, 0, self.WIDTH):
                tile.blit(blob, (cx - width // 2 + wrap, cy - height // 2))
        return tile

    @staticmethod
    def _build_torii() -> pygame.Surface:
        ox, oy = 130, 185
        surface = pygame.Surface((260, 205), pygame.SRCALPHA)
        red, shadow, highlight, cap = (91, 31, 39), (47, 24, 30), (135, 47, 50), (28, 14, 19)

        def block(x: int, y: int, w: int, h: int, color: tuple[int, int, int]) -> None:
            pygame.draw.rect(surface, color, (ox + x, oy + y, w, h))

        block(-99, -153, 198, 13, shadow)
        block(-112, -162, 224, 13, red)
        block(-114, -168, 228, 6, cap)
        pygame.draw.polygon(surface, cap, [(ox - 114, oy - 168), (ox - 128, oy - 178), (ox - 104, oy - 168)])
        pygame.draw.polygon(surface, cap, [(ox + 114, oy - 168), (ox + 128, oy - 178), (ox + 104, oy - 168)])
        block(-79, -137, 158, 9, shadow)
        block(-8, -148, 16, 22, (33, 22, 24))
        block(-6, -146, 12, 18, (86, 68, 46))
        block(-69, -133, 16, 153, red)
        block(53, -133, 16, 153, red)
        block(-65, -128, 5, 143, highlight)
        block(57, -128, 5, 143, highlight)
        block(-71, 0, 20, 18, cap)
        block(51, 0, 20, 18, cap)
        return surface

    def _build_ground(self) -> pygame.Surface:
        top = self._GROUND_TOP
        ground = pygame.Surface((self.WIDTH, self.HEIGHT - top), pygame.SRCALPHA)
        outline = [
            (0, 591), (198, 567), (359, 605), (529, 576), (710, 612),
            (902, 579), (1085, 609), (1280, 568), (1280, 720), (0, 720),
        ]
        pygame.draw.polygon(ground, (11, 16, 20), [(x, y - top) for x, y in outline])
        rng = random.Random(5)
        blades = [(451, 664), (509, 682), (828, 650), (1136, 682), (78, 650)]
        blades += [(rng.randrange(20, 1260), rng.randrange(640, 712)) for _ in range(18)]
        for x, y in blades:
            pygame.draw.line(ground, (42, 47, 42), (x, y - top), (x - 9, y - 22 - top), 2)
            pygame.draw.line(ground, (42, 47, 42), (x, y - 12 - top), (x + 7, y - 26 - top), 2)
        return ground

    def _build_vignette_strips(self) -> list[tuple[pygame.Surface, tuple[int, int]]]:
        edge = 48
        vignette = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        for i in range(edge):
            alpha = int(150 * (1.0 - i / edge) ** 2)
            pygame.draw.rect(
                vignette, (0, 0, 0, alpha),
                (i, i, self.WIDTH - 2 * i, self.HEIGHT - 2 * i), 1,
            )
        areas = (
            pygame.Rect(0, 0, edge, self.HEIGHT),
            pygame.Rect(self.WIDTH - edge, 0, edge, self.HEIGHT),
            pygame.Rect(edge, 0, self.WIDTH - 2 * edge, edge),
            pygame.Rect(edge, self.HEIGHT - edge, self.WIDTH - 2 * edge, edge),
        )
        return [(vignette.subsurface(area), area.topleft) for area in areas]

    # -------------------------------------------------------- pack-style scene

    @staticmethod
    def _build_red_mark(title_size: tuple[int, int]) -> pygame.Surface:
        """Rough vermilion brush-stroke silhouette that sits behind the logo."""
        width, height = title_size
        surface = pygame.Surface((width + 60, height + 40), pygame.SRCALPHA)
        rng = random.Random(29)
        for x, y, radius in (
            (-2, 20, 44), (64, -4, 50), (150, 14, 46), (236, 2, 48),
            (330, 16, 44), (420, 8, 38), (430, height - 8, 30),
            (width - 10, 26, 30), (40, height + 4, 28), (200, height, 26),
            (300, height + 2, 24),
        ):
            pygame.draw.circle(surface, (170, 44, 52, 190), (x, y), radius)
            for _ in range(5):
                angle = rng.uniform(0, math.tau)
                dist = rng.uniform(radius * 0.7, radius * 1.12)
                pygame.draw.circle(
                    surface, (188, 52, 58, 150),
                    (int(x + math.cos(angle) * dist), int(y + math.sin(angle) * dist)),
                    rng.randrange(4, 9),
                )
        return surface

    @staticmethod
    def _build_castle() -> pygame.Surface:
        surface = pygame.Surface((300, 210), pygame.SRCALPHA)
        dark = (13, 14, 21)
        wall = (17, 18, 26)
        roof = (11, 12, 18)
        roof_rim = (30, 28, 40)
        warm = (222, 150, 74)
        base = 196
        pygame.draw.rect(surface, wall, (42, 128, 218, base - 128))
        for x, y, w in ((52, 118, 60), (120, 94, 74), (196, 126, 58)):
            # tiered roofs with swept eaves
            roof_w = w + 44
            pygame.draw.polygon(
                surface, roof,
                [(x - 22, y + 10), (x + roof_w // 2, y - 18), (x + roof_w + 22, y + 10),
                 (x + roof_w - 10, y + 12), (x + 10, y + 12)],
            )
            pygame.draw.polygon(
                surface, roof_rim,
                [(x - 22, y + 10), (x + roof_w // 2, y - 18), (x + 2, y + 10)], 1,
            )
            pygame.draw.rect(surface, wall, (x + 4, y + 12, w - 8, (base - 40) - y))
        pygame.draw.polygon(surface, roof, [(216, 84), (266, 96), (262, 112), (224, 100)])
        pygame.draw.rect(surface, (10, 11, 16), (8, 96, 34, 44))
        pygame.draw.rect(surface, (10, 11, 16), (258, 100, 30, 40))
        for x, y in ((62, 156), (98, 156), (140, 138), (178, 138), (216, 152), (252, 158)):
            pygame.draw.rect(surface, warm, (x, y, 7, 10))
            pygame.draw.rect(surface, (255, 204, 135), (x + 1, y + 1, 5, 4))
        pygame.draw.rect(surface, (8, 9, 14), (0, base - 16, 300, 26))
        rng = random.Random(9)
        for _ in range(26):
            x = rng.randrange(46, 256)
            y = rng.randrange(base - 8, base - 3)
            pygame.draw.rect(surface, (20, 21, 30), (x, y, 5, 5))
        return surface

    def _build_waterfall(self) -> pygame.Surface:
        surface = pygame.Surface((48, 300), pygame.SRCALPHA)
        rng = random.Random(21)
        for x in range(48):
            shade = rng.choice((24, 26, 30, 34))
            color = (64, 98, 116) if shade < 28 else (78, 116, 132)
            width = rng.choice((2, 3, 3, 4))
            pygame.draw.rect(surface, color + (150,), (x, 0, width, 300))
        for _ in range(60):
            x = rng.randrange(2, 46)
            y = rng.randrange(0, 292)
            pygame.draw.rect(surface, (210, 228, 232, 190), (x, y, 2, rng.randrange(4, 10)))
        for x in (0, 47):
            for y in range(0, 300, 6):
                pygame.draw.rect(surface, (30, 40, 46, 120), (x, y, 3, 3))
        self._waterfall_streaks = [
            (rng.randrange(6, 40), rng.randrange(0, 240), rng.uniform(0, 1))
            for _ in range(5)
        ]
        return surface

    @staticmethod
    def _build_cherry_branches() -> pygame.Surface:
        surface = pygame.Surface((280, 210), pygame.SRCALPHA)
        rng = random.Random(17)
        bark = (52, 34, 36)
        blossom = (233, 158, 173)
        blossom_light = (246, 202, 212)
        for width, points in (
            (6, [(0, 0), (60, 34), (150, 40), (252, 96)]),
            (4, [(0, 0), (34, 58), (96, 116), (150, 168)]),
            (3, [(0, 0), (150, 40), (238, 84)]),
            (4, [(60, 34), (126, 70)]),
            (3, [(96, 116), (188, 150)]),
            (3, [(150, 40), (210, 10)]),
        ):
            pygame.draw.lines(surface, bark, False, points, width)
        clusters = [(252, 96, 5), (238, 84, 4), (210, 10, 5), (188, 150, 4), (150, 168, 3), (126, 70, 3), (96, 116, 2)]
        for cx, cy, size in clusters:
            for _ in range(size * size + 2):
                angle = rng.uniform(0, math.tau)
                radius = rng.uniform(0, size * 5)
                x = int(cx + math.cos(angle) * radius)
                y = int(cy + math.sin(angle) * radius)
                color = blossom_light if rng.random() < 0.3 else blossom
                pygame.draw.rect(surface, color, (x, y, 2, 2))
        return surface

    @staticmethod
    def _build_stone_lantern() -> pygame.Surface:
        surface = pygame.Surface((46, 62), pygame.SRCALPHA)
        stone, stone_dark, stone_light = (86, 88, 94), (54, 56, 62), (118, 120, 128)
        pygame.draw.rect(surface, stone_dark, (4, 52, 38, 8))
        pygame.draw.rect(surface, stone, (7, 49, 32, 6))
        pygame.draw.rect(surface, stone_dark, (16, 36, 14, 14))
        pygame.draw.rect(surface, stone, (13, 33, 20, 7))
        pygame.draw.rect(surface, stone_dark, (12, 28, 3, 8))
        pygame.draw.rect(surface, stone_dark, (31, 28, 3, 8))
        pygame.draw.rect(surface, (20, 21, 24), (12, 16, 22, 13))
        pygame.draw.rect(surface, stone_light, (11, 15, 24, 3))
        pygame.draw.rect(surface, stone_dark, (6, 8, 34, 8))
        pygame.draw.rect(surface, stone, (2, 3, 42, 6))
        pygame.draw.rect(surface, stone_light, (2, 2, 42, 2))
        return surface

    @staticmethod
    def _build_flagpoles() -> pygame.Surface:
        surface = pygame.Surface((1280, 340), pygame.SRCALPHA)
        for pole_x in (26, 1238):
            pygame.draw.rect(surface, (48, 40, 44), (pole_x, 60, 6, 280))
            pygame.draw.rect(surface, (72, 58, 62), (pole_x + 1, 60, 2, 280))
            pygame.draw.rect(surface, (150, 54, 56), (pole_x + 5, 66, 58, 132))
            pygame.draw.rect(surface, (104, 38, 44), (pole_x + 5, 66, 58, 10))
            pygame.draw.rect(surface, (104, 38, 44), (pole_x + 5, 188, 58, 10))
            pygame.draw.circle(surface, (26, 24, 28), (pole_x + 34, 126), 22)
            pygame.draw.circle(surface, (198, 182, 148), (pole_x + 34, 126), 18, 2)
            pygame.draw.circle(surface, (52, 47, 52), (pole_x + 34, 126), 7)
            pygame.draw.circle(surface, (178, 66, 70), (pole_x + 34, 126), 4)
        return surface

    @staticmethod
    def _build_samurai() -> pygame.Surface:
        surface = pygame.Surface((110, 170), pygame.SRCALPHA)
        dark = (24, 23, 30)
        dark_rim = (46, 42, 54)
        steel = (172, 180, 184)
        steel_dark = (110, 120, 126)
        gold = (176, 138, 84)
        hair = (28, 24, 30)
        # legs
        pygame.draw.rect(surface, dark, (34, 120, 13, 38))
        pygame.draw.rect(surface, dark, (55, 120, 13, 38))
        pygame.draw.rect(surface, dark_rim, (30, 152, 20, 8))
        pygame.draw.rect(surface, dark_rim, (51, 152, 20, 8))
        # back plate of the torso armor
        pygame.draw.polygon(
            surface, dark_rim,
            [(26, 86), (76, 86), (80, 126), (68, 132), (38, 132), (24, 126)],
        )
        pygame.draw.polygon(
            surface, dark,
            [(32, 91), (70, 91), (74, 124), (66, 128), (40, 128), (30, 124)],
        )
        pygame.draw.rect(surface, gold, (44, 112, 16, 3))
        # shoulder plates seen from behind
        pygame.draw.polygon(surface, dark_rim, [(18, 88), (34, 84), (40, 104), (22, 106)])
        pygame.draw.polygon(surface, dark_rim, [(66, 84), (84, 88), (82, 106), (64, 104)])
        pygame.draw.polygon(surface, dark, [(21, 90), (33, 87), (37, 102), (24, 103)])
        pygame.draw.polygon(surface, dark, [(69, 87), (81, 90), (78, 103), (66, 102)])
        # head from behind with topknot
        pygame.draw.rect(surface, hair, (41, 44, 22, 30))
        pygame.draw.rect(surface, hair, (46, 52, 12, 20))
        pygame.draw.rect(surface, dark_rim, (48, 26, 8, 24))
        pygame.draw.rect(surface, hair, (45, 18, 14, 12))
        # katana over the right shoulder
        pygame.draw.polygon(
            surface, steel,
            [(92, 62), (106, 100), (102, 101), (88, 63)],
        )
        pygame.draw.line(surface, steel_dark, (96, 72), (100, 86), 2)
        pygame.draw.rect(surface, gold, (76, 46, 4, 16))
        pygame.draw.rect(surface, dark_rim, (72, 42, 12, 7))
        return surface

    @staticmethod
    def _build_cape() -> pygame.Surface:
        """Cape seen from behind: drapes from the shoulders and fans rightward."""
        surface = pygame.Surface((110, 88), pygame.SRCALPHA)
        dark_red = (108, 30, 38)
        red = (152, 40, 46)
        bright = (190, 62, 66)
        pygame.draw.polygon(
            surface, dark_red,
            [(30, 0), (68, 0), (98, 14), (106, 36), (98, 58), (84, 74), (68, 70), (58, 52), (44, 28), (22, 8)],
        )
        pygame.draw.polygon(
            surface, red,
            [(32, 2), (64, 2), (93, 16), (100, 37), (93, 56), (82, 70), (68, 67), (59, 52), (46, 30), (26, 10)],
        )
        for dx, dy in ((0, 4), (-10, 24), (-20, 44)):
            pygame.draw.polygon(
                surface, bright,
                [(90 + dx, 18 + dy), (102 + dx, 12 + dy), (100 + dx, 26 + dy), (86 + dx, 30 + dy)],
            )
        for start, end in (((50, 12), (45, 50)), ((70, 16), (66, 60))):
            pygame.draw.line(surface, dark_red, start, end, 2)
        return surface

    @staticmethod
    def _build_rock() -> pygame.Surface:
        surface = pygame.Surface((104, 44), pygame.SRCALPHA)
        stone = (40, 42, 50)
        stone_dark = (27, 29, 36)
        stone_light = (60, 62, 72)
        pygame.draw.polygon(
            surface, stone_dark,
            [(0, 34), (26, 18), (54, 28), (80, 12), (104, 30), (104, 44), (0, 44)],
        )
        pygame.draw.polygon(
            surface, stone,
            [(2, 34), (26, 21), (54, 31), (80, 17), (102, 32), (0, 32)],
        )
        pygame.draw.lines(surface, stone_light, False, [(26, 21), (54, 31), (80, 17), (102, 32)], 2)
        for x, y in ((34, 28), (62, 35), (88, 26)):
            pygame.draw.line(surface, stone_dark, (x, y), (x + 11, y - 3), 2)
            pygame.draw.line(surface, stone_dark, (x + 11, y - 3), (x + 20, y + 1), 2)
        return surface

    def _build_button_icons(self) -> dict[str, pygame.Surface]:
        icons: dict[str, pygame.Surface] = {}
        gold = _GOLD
        cream = _CREAM
        red = (146, 46, 52)
        dark = (30, 28, 33)

        torii = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.rect(torii, red, (2, 6, 20, 4))
        pygame.draw.rect(torii, red, (4, 14, 16, 4))
        pygame.draw.rect(torii, red, (5, 4, 2, 16))
        pygame.draw.rect(torii, red, (17, 4, 2, 16))
        pygame.draw.rect(torii, gold, (2, 20, 20, 3))
        icons["torii"] = torii

        scroll = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.rect(scroll, cream, (5, 4, 13, 16))
        pygame.draw.rect(scroll, dark, (3, 4, 18, 16), 1)
        pygame.draw.rect(scroll, gold, (5, 2, 2, 20))
        pygame.draw.rect(scroll, gold, (16, 2, 2, 20))
        pygame.draw.rect(scroll, red, (4, 9, 16, 2))
        icons["scroll"] = scroll

        gear = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(gear, gold, (12, 12), 7)
        pygame.draw.circle(gear, dark, (12, 12), 3)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            x1 = int(12 + math.cos(rad) * 7)
            y1 = int(12 + math.sin(rad) * 7)
            x2 = int(12 + math.cos(rad) * 10)
            y2 = int(12 + math.sin(rad) * 10)
            pygame.draw.line(gear, gold, (x1, y1), (x2, y2), 2)
        icons["gear"] = gear

        book = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.polygon(book, red, [(3, 8), (12, 3), (12, 20), (3, 24)])
        pygame.draw.polygon(book, red, [(21, 8), (12, 3), (12, 20), (21, 24)])
        pygame.draw.polygon(book, cream, [(5, 6), (12, 3), (12, 18), (5, 21)])
        pygame.draw.polygon(book, cream, [(19, 6), (12, 3), (12, 18), (19, 21)])
        pygame.draw.line(book, gold, (12, 5), (12, 17), 1)
        icons["book"] = book

        power = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(power, gold, (12, 12), 9, 3)
        pygame.draw.line(power, gold, (12, 3), (12, 14), 3)
        icons["power"] = power
        return icons
