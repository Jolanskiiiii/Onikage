"""Whispering Cedar Forest chapter and Hollow Stalker guardian arena."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from onikage.art.ui.chapter_banner import draw_banner

from onikage.village import VillageWorld
from onikage.art.tiles.region_tiles import draw_region_tiles
from onikage.art.objects.region_props import prop_surface


class CedarForestWorld(VillageWorld):
    REGION_ID = "cedar_forest"
    ENTRY_POINT = (150, 580)
    RETURN_GATE = pygame.Rect(58, 548, 54, 80)
    RETURN_GATE_PROP = "cedar_forest_torii_v2.png"
    # The cedar trail leaves from the map's middle band, not its far edge.
    TRAVEL_GATE = pygame.Rect(1600, 505, 192, 240)
    PASS_GATE_ANCHOR = (1696, 700)

    def __init__(self) -> None:
        super().__init__()
        self.show_scorched_pass_gate = False
        self.show_village_sign = False
        self.show_villager = False
        self.show_village_quests = False
        self.quest_sites = {}
        self.buildings = []  # These regions use bespoke landmarks, not Kagehama houses.
        self.wraith.name = "Hollow Stalker"
        self.wraith.vitality.maximum = 270
        self.wraith.health = 270
        self.wraith.attack_power = 25
        self.wraith.experience_reward = 190
        self.wraith.sprite_position = (1160, 565)
        self.wraith.rect.topleft = (1164, 588)
        self.wraith.interaction_area = pygame.Rect(1128, 555, 100, 82)
        self.obstacles = [o for o in self.obstacles if o is not self.wraith.rect]
        self.obstacles.append(self.wraith.rect)
        # Dense thickets frame the central trail while leaving a continuous
        # walkable route from the western entrance to the guardian clearing.
        self.thickets = [
            pygame.Rect(250, 260, 260, 190), pygame.Rect(600, 210, 260, 130),
            pygame.Rect(980, 245, 330, 180), pygame.Rect(1390, 270, 250, 170),
            pygame.Rect(250, 760, 300, 180), pygame.Rect(650, 820, 86, 130),
            pygame.Rect(1040, 760, 300, 190), pygame.Rect(1450, 800, 220, 150),
        ]
        self.decorations = [
            (360, 450, "shrine"), (720, 710, "barrel"), (930, 420, "shrine"),
            (1370, 700, "barrel"), (1510, 490, "shrine"), (560, 890, "barrel"),
        ]
        self.trees = []
        self._refresh_scenery_obstacles()
        self.obstacles.extend(r.copy() for r in self.thickets)
        self._forest_phase = 0.0
        self._load_quest_sites()

    def update(self, dt: float) -> None:
        super().update(dt)
        self._forest_phase += max(0.0, dt)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2,
             player_y: int | None = None) -> None:
        surface.fill((10, 17, 18))
        super().draw(surface, camera, player_y)
        self._draw_thickets(surface, camera, player_y, foreground=False)
        # Low-contrast drifting fog and moonlit motes; gameplay silhouettes stay clear.
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for i in range(6):
            y = int((i * 137 + self._forest_phase * (5 + i * 0.7)) % (surface.get_height() + 100)) - 50
            pygame.draw.ellipse(overlay, (119, 151, 151, 12), (-100, y, surface.get_width() + 200, 42))
        for i in range(18):
            x = int((i * 83 + math.sin(self._forest_phase * 0.35 + i) * 18) % surface.get_width())
            y = int((i * 47 + self._forest_phase * (9 + i % 3)) % surface.get_height())
            pygame.draw.circle(overlay, (151, 187, 175, 45), (x, y), 1)
        surface.blit(overlay, (0, 0))
        draw_banner(surface, "CHAPTER IV  ·  THE WHISPERING CEDAR FOREST", (159, 184, 174), (88, 145, 105))

    def draw_foreground(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int,
    ) -> None:
        super().draw_foreground(surface, camera, player_y)
        self._draw_thickets(surface, camera, player_y, foreground=True)

    def _draw_thickets(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int | None,
        foreground: bool,
    ) -> None:
        big = _big_bush()
        bush = prop_surface("cedar_forest_bush_v2.png")
        for index, area in enumerate(self.thickets):
            is_foreground = player_y is not None and area.bottom > player_y
            if is_foreground != foreground:
                continue
            rect = area.move(-round(camera.x), -round(camera.y))
            if not surface.get_rect().colliderect(rect):
                continue
            if area.width < big.get_width():
                surface.blit(bush, (rect.centerx - bush.get_width() // 2,
                                    rect.bottom - bush.get_height()))
                continue
            count = -(-area.width // big.get_width())
            step = (rect.width - big.get_width()) // (count - 1)
            for k in range(count):
                img = pygame.transform.flip(big, True, False) if (index + k) % 2 else big
                surface.blit(img, (rect.x + k * step, rect.bottom - big.get_height()))

    def _draw_tiles(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        draw_region_tiles(
            surface, camera, self.TILE_SIZE, self.COLUMNS, self.ROWS,
            self._is_road, self.REGION_ID,
        )

    @staticmethod
    def _is_road(column: int, row: int) -> bool:
        # A winding forest trail with alternating bends and a southern loop.
        west = 0 <= column <= 12 and 17 <= row <= 20
        bend_a = 10 <= column <= 23 and 14 <= row <= 21 and abs(row - (19 - (column - 10)//4)) <= 2
        middle = 21 <= column <= 36 and 15 <= row <= 19
        bend_b = 34 <= column <= 47 and 15 <= row <= 23 and abs(row - (16 + (column - 34)//3)) <= 2
        east = 45 <= column <= 55 and 19 <= row <= 22
        shrine_loop = 23 <= column <= 31 and 24 <= row <= 30
        return west or bend_a or middle or bend_b or east or shrine_loop

    def is_at_return_gate(self, point: tuple[int, int]) -> bool:
        return self.RETURN_GATE.collidepoint(point)


@lru_cache(maxsize=1)
def _big_bush() -> pygame.Surface:
    """Thicket foliage doubled once so the packed bush sprite fills the rects."""
    return pygame.transform.scale2x(prop_surface("cedar_forest_bush_v2.png"))
