"""Fallen Kurogane Castle chapter and Fallen Shogun guardian arena."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from onikage.art.ui.chapter_banner import draw_banner

from onikage.village import VillageWorld
from onikage.art.tiles.region_tiles import draw_region_tiles
from onikage.art.objects.region_props import prop_surface


class KuroganeCastleWorld(VillageWorld):
    REGION_ID = "kurogane_castle"
    ENTRY_POINT = (150, 580)
    RETURN_GATE = pygame.Rect(58, 548, 54, 80)
    RETURN_GATE_PROP = "kurogane_castle_bell_torii_v2.png"
    # The castle approach road ends mid-map; its arch marks that leave.
    TRAVEL_GATE = pygame.Rect(1600, 505, 192, 240)
    PASS_GATE_ANCHOR = (1696, 640)

    def __init__(self) -> None:
        super().__init__()
        self.show_scorched_pass_gate = False
        self.show_village_sign = False
        self.show_villager = False
        self.show_village_quests = False
        self.quest_sites = {}
        self.buildings = []  # These regions use bespoke landmarks, not Kagehama houses.
        self.wraith.name = "Fallen Shogun"
        self.wraith.vitality.maximum = 340
        self.wraith.health = 340
        self.wraith.attack_power = 29
        self.wraith.experience_reward = 260
        self.wraith.sprite_position = (1160, 565)
        self.wraith.rect.topleft = (1164, 588)
        self.wraith.interaction_area = pygame.Rect(1128, 555, 100, 82)
        self.obstacles = [o for o in self.obstacles if o is not self.wraith.rect]
        self.obstacles.append(self.wraith.rect)
        # Broken walls and rubble shape a broad, navigable approach to the keep.
        self.rubble = [
            pygame.Rect(250, 275, 250, 74), pygame.Rect(590, 220, 95, 190),
            pygame.Rect(1060, 260, 110, 72), pygame.Rect(1390, 245, 220, 100),
            pygame.Rect(310, 850, 210, 92), pygame.Rect(720, 900, 270, 66),
            pygame.Rect(1290, 835, 250, 100),
        ]
        self.decorations = [
            (410, 500, "barrel"), (760, 680, "shrine"), (802, 446, "barrel"),
            (1430, 700, "shrine"), (1510, 490, "barrel"), (560, 890, "shrine"),
        ]
        self.trees = []
        self._refresh_scenery_obstacles()
        self.obstacles.extend(r.copy() for r in self.rubble)
        self.obstacles.extend([
            pygame.Rect(784, 100, 168, 190),
            pygame.Rect(952, 100, 64, 100),
            pygame.Rect(1016, 100, 150, 190),
        ])
        self._ash_phase = 0.0
        self._load_quest_sites()

    def update(self, dt: float) -> None:
        super().update(dt)
        self._ash_phase += max(0.0, dt)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2,
             player_y: int | None = None) -> None:
        surface.fill((15, 15, 20))
        super().draw(surface, camera, player_y)
        self._draw_ruins(surface, camera, player_y, foreground=False)
        ash = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for i in range(24):
            x = int((i * 71 + math.sin(self._ash_phase * .25 + i) * 20) % surface.get_width())
            y = int((i * 43 + self._ash_phase * (8 + i % 4)) % surface.get_height())
            pygame.draw.circle(ash, (166, 153, 145, 38), (x, y), 1 + i % 2)
        surface.blit(ash, (0, 0))
        draw_banner(surface, "CHAPTER V  ·  THE FALLEN KUROGANE CASTLE", (190, 165, 153), (119, 104, 94))

    def draw_foreground(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int,
    ) -> None:
        super().draw_foreground(surface, camera, player_y)
        self._draw_ruins(surface, camera, player_y, foreground=True)

    def _draw_ruins(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int | None,
        foreground: bool,
    ) -> None:
        for index, area in enumerate(self.rubble):
            is_foreground = player_y is not None and area.bottom > player_y
            if is_foreground != foreground:
                continue
            rect = area.move(-round(camera.x), -round(camera.y))
            if not surface.get_rect().colliderect(rect):
                continue
            columns = 2 if area.width >= 190 else 1
            scale = min(1.0, (area.width + 24) / (columns * 206))
            imgs = [_scaled_wall((index + col) % 4, round(scale, 2),
                                 (index + col) % 2 == 1) for col in range(columns)]
            total = sum(img.get_width() for img in imgs)
            x = rect.centerx - total // 2
            for img in imgs:
                surface.blit(img, (x, rect.bottom - img.get_height()))
                x += img.get_width()
            if area.height > 130:
                x = rect.centerx - imgs[0].get_width() // 2
                img = pygame.transform.flip(imgs[0], True, False)
                surface.blit(img, (x, rect.bottom - 2 * img.get_height() + 14))

    def _draw_tiles(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        draw_region_tiles(
            surface, camera, self.TILE_SIZE, self.COLUMNS, self.ROWS,
            self._is_road, self.REGION_ID,
        )

    @staticmethod
    def _is_road(column: int, row: int) -> bool:
        # Castle approach, outer bailey, and a narrow central keep avenue.
        approach = 0 <= column <= 19 and 17 <= row <= 20
        bailey_west = 17 <= column <= 22 and 12 <= row <= 26
        bailey_south = 20 <= column <= 39 and 23 <= row <= 27
        bailey_east = 37 <= column <= 42 and 12 <= row <= 26
        keep_avenue = 39 <= column <= 55 and 17 <= row <= 20
        inner_court = 23 <= column <= 37 and 15 <= row <= 20
        # The gate road ends at the keep's south face; its old northern rows
        # only ever painted path under the blocked keep footprint.
        north_gate = 26 <= column <= 32 and 10 <= row <= 16
        return approach or bailey_west or bailey_south or bailey_east or keep_avenue or inner_court or north_gate

    def is_at_return_gate(self, point: tuple[int, int]) -> bool:
        return self.RETURN_GATE.collidepoint(point)


_WALL_NAMES = ("kurogane_castle_wall_v2.png", "kurogane_castle_wall_v2b.png",
               "kurogane_castle_wall_v2c.png", "kurogane_castle_wall_v2d.png")


@lru_cache(maxsize=32)
def _scaled_wall(index: int, scale: float, flip: bool) -> pygame.Surface:
    """Rubble wall segment scaled to its ruin footprint, cached per variant."""
    img = prop_surface(_WALL_NAMES[index])
    size = (int(img.get_width() * scale), int(img.get_height() * scale))
    out = pygame.transform.smoothscale(img, size)
    return pygame.transform.flip(out, True, False) if flip else out
