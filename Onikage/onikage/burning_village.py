"""Playable Burning Village chapter environment.

This first chapter map reuses the proven top-down village collision/entity
pipeline while supplying a distinct scorched ground palette and animated fire,
smoke and ember dressing. It intentionally keeps world-space anchors stable.
"""
from __future__ import annotations

import math
import random
import pygame

from onikage.village import VillageWorld
from onikage.art.tiles.region_tiles import draw_region_tiles


class BurningVillageWorld(VillageWorld):
    """A scorched counterpart to Kagehama with stable top-down collision."""

    REGION_ID = "burning_village"
    ENTRY_POINT = (150, 580)
    RETURN_GATE = pygame.Rect(58, 548, 54, 80)
    # The chapter's west arch is the pack's burning torii, so arriving and leaving
    # read as the same scorched settlement rather than as menu furniture.
    RETURN_GATE_PROP = "burning_village_torii_v2.png"
    # The merchant-quarter road is this chapter's eastern leave, short of the map edge.
    TRAVEL_GATE = pygame.Rect(1600, 505, 192, 240)
    PASS_GATE_ANCHOR = (1696, 700)
    # The chapter's eight settlement lots are the Kagehama plan, but a ruined
    # village cannot be roofed with intact homes: each lot takes a scorched
    # reference shell, cycling so no two neighbours share a silhouette.
    HOUSE_SPRITES = (
        "burning_village_house_v2c.png",
        "burning_village_house_v2.png",
        "burning_village_house_v2d.png",
        "burning_village_house_v2b.png",
    )

    def __init__(self) -> None:
        super().__init__()
        self.show_scorched_pass_gate = False
        self.show_village_sign = False
        self.show_villager = False
        self.show_village_quests = False
        self.quest_sites = {}
        self.wraith.name = "Ashen Oni"
        self.wraith.vitality.maximum = 190
        self.wraith.health = 190
        self.wraith.attack_power = 19
        self.wraith.experience_reward = 120
        self.wraith.sprite_position = (1160, 565)
        self.wraith.rect.topleft = (1164, 588)
        self.wraith.interaction_area = pygame.Rect(1128, 555, 100, 82)
        self.obstacles = [o for o in self.obstacles if o is not self.wraith.rect]
        self.obstacles.append(self.wraith.rect)
        # Burning debris blocks several side paths while leaving the central
        # road navigable for the player and the guardian encounter.
        self.fire_pits = [
            pygame.Rect(420, 535, 70, 48),
            pygame.Rect(880, 690, 82, 48),
            pygame.Rect(1450, 535, 90, 48),
        ]
        # A ruined settlement should not reuse the intact village lantern line.
        # Keep only the shrine landmark and replace ordinary roadside lanterns
        # with debris props; the fire pits provide the chapter's warm light.
        self.decorations = [
            (790, 710, "shrine"),
            (522, 508, "barrel"),
            (1090, 760, "barrel"),
            (1346, 735, "barrel"),
            (720, 490, "barrel"),
            (1210, 476, "barrel"),
        ]
        # Charred trees are supplied by the regional prop set; healthy village
        # trees would clash with the scorched chapter palette.
        self.trees = []
        self._refresh_scenery_obstacles()
        self.obstacles.extend(r.copy() for r in self.fire_pits)
        self._load_quest_sites()
        self._embers = [
            (random.Random(8100 + i).randrange(80, 1710),
             random.Random(9100 + i).randrange(100, 1160),
             random.Random(10100 + i).random() * math.tau)
            for i in range(42)
        ]

    def update(self, dt: float) -> None:
        super().update(dt)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2,
             player_y: int | None = None) -> None:
        # Scorched underlay establishes a distinct chapter palette; inherited
        # tiles and props retain the original game's pixel scale and anchors.
        surface.fill((25, 23, 22))
        super().draw(surface, camera, player_y)
        self._draw_fire_atmosphere(surface, camera)
        title_font = pygame.font.Font(None, 25)
        label = title_font.render("CHAPTER II  ·  THE BURNING VILLAGE", True, (242, 174, 112))
        surface.blit(label, (surface.get_width() - label.get_width() - 24, 18))

    def _draw_tiles(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        draw_region_tiles(
            surface, camera, self.TILE_SIZE, self.COLUMNS, self.ROWS,
            self._is_road, self.REGION_ID,
        )

    def _draw_fire_atmosphere(self, surface: pygame.Surface,
                              camera: pygame.Vector2) -> None:
        t = self.elapsed
        for i, pit in enumerate(self.fire_pits):
            cx = pit.centerx - round(camera.x)
            cy = pit.centery - round(camera.y)
            if not (-40 <= cx <= surface.get_width() + 40 and -40 <= cy <= surface.get_height() + 40):
                continue
            pulse = 5 + int(3 * math.sin(t * 5.0 + i))
            pygame.draw.ellipse(surface, (75, 34, 24), (cx - 31, cy - 11, 62, 22))
            for flame in range(4):
                fx = cx - 20 + flame * 13
                height = pulse + ((flame * 3 + int(t * 7)) % 5)
                pygame.draw.polygon(surface, (188, 72, 35), [(fx - 5, cy + 5), (fx, cy - height), (fx + 5, cy + 5)])
                pygame.draw.polygon(surface, (244, 157, 65), [(fx - 2, cy + 4), (fx, cy - height // 2), (fx + 2, cy + 4)])
        for x, y, phase in self._embers:
            sy = (y - t * (15 + (phase % 13) * 2)) % self.WORLD_SIZE[1]
            sx = x + math.sin(t * 1.4 + phase) * 7
            px, py = round(sx - camera.x), round(sy - camera.y)
            if 0 <= px < surface.get_width() and 0 <= py < surface.get_height():
                surface.set_at((px, py), (238, 123 + int(35 * abs(math.sin(t + phase))), 55))

    @staticmethod
    def _is_road(column: int, row: int) -> bool:
        # A broken, offset evacuation route through the burned settlement.
        west = 0 <= column <= 18 and 17 <= row <= 21
        bend = 16 <= column <= 31 and 14 <= row <= 21 and abs(row - (21 - (column - 16)//3)) <= 2
        east = 29 <= column <= 55 and 16 <= row <= 21
        north_escape = 11 <= column <= 15 and 7 <= row <= 19
        south_ally = 43 <= column <= 48 and 19 <= row <= 31
        # The eastern gate did not stop at the wall: the bazaar street carries the
        # same evacuation route on through the merchant quarter.
        bazaar = 56 <= column <= 79 and 17 <= row <= 21
        # Two ash ladders drop from the street to the canal road, one beside the
        # shrine steps and one past the eastern gate.
        ladder_west = 28 <= column <= 32 and 19 <= row <= 52
        ladder_east = 51 <= column <= 55 and 21 <= row <= 52
        # The firebreak avenue and the canal road are how the south quarter kept
        # its ovens fed while the settlement above it burned.
        avenue = 66 <= column <= 70 and 21 <= row <= 52
        canal = 12 <= column <= 79 and 52 <= row <= 55
        # A dead-end kiln lane reaches the salvage camp below the western lots.
        kiln_lane = 12 <= column <= 16 and 43 <= row <= 55
        return (west or bend or east or north_escape or south_ally
                or bazaar or ladder_west or ladder_east or avenue or canal or kiln_lane)

    def is_at_return_gate(self, point: tuple[int, int]) -> bool:
        return self.RETURN_GATE.collidepoint(point)
