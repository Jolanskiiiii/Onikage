"""Realm Between Worlds chapter and Nameless One final guardian arena."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from onikage.art.ui.chapter_banner import draw_banner

from onikage.village import VillageWorld
from onikage.art.tiles.region_tiles import draw_region_tiles
from onikage.art.objects.region_props import prop_surface


class RealmBetweenWorlds(VillageWorld):
    REGION_ID = "realm_between_worlds"
    ENTRY_POINT = (150, 580)
    RETURN_GATE = pygame.Rect(58, 548, 54, 80)
    RETURN_GATE_PROP = "realm_between_worlds_torii_v2.png"
    # The rift road ends before the far edge; the arch sits at that leave.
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
        self.wraith.name = "Nameless One"
        self.wraith.vitality.maximum = 420
        self.wraith.health = 420
        self.wraith.attack_power = 34
        self.wraith.experience_reward = 400
        self.wraith.sprite_position = (1160, 565)
        self.wraith.rect.topleft = (1164, 588)
        self.wraith.interaction_area = pygame.Rect(1128, 555, 100, 82)
        self.obstacles = [o for o in self.obstacles if o is not self.wraith.rect]
        self.obstacles.append(self.wraith.rect)
        # Floating black-stone fragments frame the central path without sealing it.
        self.fragments = [
            pygame.Rect(250, 270, 230, 66), pygame.Rect(610, 220, 92, 170),
            pygame.Rect(940, 265, 240, 70), pygame.Rect(1390, 250, 205, 88),
            pygame.Rect(300, 830, 240, 75), pygame.Rect(620, 870, 210, 70),
            pygame.Rect(1280, 820, 260, 90),
        ]
        self.decorations = [(430, 490, "shrine"), (720, 720, "shrine"),
                            (950, 414, "barrel"), (1370, 700, "shrine"),
                            (1510, 490, "barrel")]
        self.trees = []
        self._refresh_scenery_obstacles()
        self.obstacles.extend(r.copy() for r in self.fragments)
        self._rift_phase = 0.0
        self._load_quest_sites()

    def update(self, dt: float) -> None:
        super().update(dt)
        self._rift_phase += max(0.0, dt)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2,
             player_y: int | None = None) -> None:
        surface.fill((8, 7, 18))
        super().draw(surface, camera, player_y)
        self._draw_fragments(surface, camera, player_y, foreground=False)
        rift = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for i in range(7):
            x = int(surface.get_width() * .5 + math.sin(self._rift_phase * .4 + i) * (80 + i * 13))
            y = int((i * 109 + self._rift_phase * (8 + i)) % surface.get_height())
            pygame.draw.ellipse(rift, (111, 66, 160, 15), (x - 90, y - 18, 180, 36))
        for i in range(24):
            x = int((i * 67 + math.sin(self._rift_phase * .3 + i) * 25) % surface.get_width())
            y = int((i * 43 + self._rift_phase * (6 + i % 4)) % surface.get_height())
            pygame.draw.circle(rift, (171, 126, 205, 48), (x, y), 1 + i % 2)
        surface.blit(rift, (0, 0))
        draw_banner(surface, "FINAL CHAPTER  ·  THE REALM BETWEEN WORLDS", (190, 153, 216), (135, 99, 174))

    def draw_foreground(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int,
    ) -> None:
        super().draw_foreground(surface, camera, player_y)
        self._draw_fragments(surface, camera, player_y, foreground=True)

    def _draw_fragments(
        self,
        surface: pygame.Surface,
        camera: pygame.Vector2,
        player_y: int | None,
        foreground: bool,
    ) -> None:
        for index, area in enumerate(self.fragments):
            is_foreground = player_y is not None and area.bottom > player_y
            if is_foreground != foreground:
                continue
            rect = area.move(-round(camera.x), -round(camera.y))
            if not surface.get_rect().colliderect(rect):
                continue
            if area.width <= area.height:
                _blit_cluster(surface, (index + 1) % 3, (index + 1) % 2 == 1,
                              rect.centerx, rect.bottom + 6)
                _blit_cluster(surface, index % 3, index % 2 == 1,
                              rect.centerx - 14, rect.bottom + 6 - 74)
                continue
            count = -(-area.width // 130)
            step = (rect.width - 130) // (count - 1)
            for k in range(count):
                _blit_cluster(surface, (index + k) % 3, (index + k) % 2 == 1,
                              rect.x + k * step + 69, rect.bottom + 6)

    def _draw_tiles(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        draw_region_tiles(
            surface, camera, self.TILE_SIZE, self.COLUMNS, self.ROWS,
            self._is_road, self.REGION_ID,
        )

    @staticmethod
    def _is_road(column: int, row: int) -> bool:
        # Broken spiral-like stone route across isolated void platforms.
        west = 0 <= column <= 15 and 17 <= row <= 20
        diagonal_a = 13 <= column <= 27 and 12 <= row <= 21 and abs(row - (20 - (column - 13)//2)) <= 2
        cross = 25 <= column <= 42 and 14 <= row <= 18
        diagonal_b = 39 <= column <= 51 and 14 <= row <= 24 and abs(row - (15 + (column - 39)//2)) <= 2
        east = 49 <= column <= 55 and 20 <= row <= 23
        altar_ring = 26 <= column <= 36 and 25 <= row <= 30
        return west or diagonal_a or cross or diagonal_b or east or altar_ring

    def is_at_return_gate(self, point: tuple[int, int]) -> bool:
        return self.RETURN_GATE.collidepoint(point)


_ISLAND_NAMES = ("realm_between_worlds_island_v2.png",
                 "realm_between_worlds_island_v2b.png",
                 "realm_between_worlds_island_v2c.png")


@lru_cache(maxsize=8)
def _island_cluster(index: int, flip: bool) -> pygame.Surface:
    img = prop_surface(_ISLAND_NAMES[index])
    return pygame.transform.flip(img, True, False) if flip else img


def _blit_cluster(surface: pygame.Surface, index: int, flip: bool,
                  center_x: int, bottom_y: int) -> None:
    """Paint a floating-rock cluster centred on x with its underside at bottom_y."""
    img = _island_cluster(index, flip)
    surface.blit(img, (center_x - img.get_width() // 2, bottom_y - img.get_height()))
