"""Kagehama Village ground tiles.

`kagehama_ground_atlas_v2.png` is cut from the 32px starter pack's
`kagehama_reference_atlas.png` (bands 0 and 1, each cell inset 10px to drop its
painted frame, then scaled to 32px). It is 16 columns x 2 rows of 32px cells:
row 0 holds 15 grass cells (0-14), row 1 holds 6 packed-earth cells (0-5) and
9 paving cells (6-14). Every ground tile is fully opaque.
"""

import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pygame

ATLAS_NAME = "kagehama_ground_atlas_v2.png"
PLAIN_GRASS = (0, 0, 0, 3, 8, 10)
ACCENT_GRASS = (1, 2, 4, 5, 6, 7, 9, 11, 12, 13, 14)
EARTH = tuple(range(0, 6))
PAVING = (7, 8, 9, 10, 12, 13)
MAIN_STREET_ROWS = range(17, 24)


@dataclass(frozen=True)
class VillageTerrain:
    grass: tuple[pygame.Surface, ...]
    accents: tuple[pygame.Surface, ...]
    earth: tuple[pygame.Surface, ...]
    paving: tuple[pygame.Surface, ...]

    def road_tiles(self, paved: bool) -> tuple[pygame.Surface, ...]:
        return self.paving if paved else self.earth


def _scaled(atlas: pygame.Surface, column: int, row: int, tile_size: int) -> pygame.Surface:
    tile = atlas.subsurface((column * 32, row * 32, 32, 32)).convert_alpha()
    if tile_size != 32:
        tile = pygame.transform.scale(tile, (tile_size, tile_size))
    return tile


@lru_cache(maxsize=4)
def make_village_terrain(tile_size: int) -> VillageTerrain:
    atlas_path = Path(__file__).with_name(ATLAS_NAME)
    if atlas_path.exists():
        atlas = pygame.image.load(str(atlas_path)).convert_alpha()
        cells: dict[tuple[int, int], pygame.Surface] = {}
        for row, columns in ((0, PLAIN_GRASS + ACCENT_GRASS), (1, EARTH + PAVING)):
            for column in columns:
                cells.setdefault((row, column), _scaled(atlas, column, row, tile_size))
        return VillageTerrain(
            grass=tuple(cells[(0, c)] for c in PLAIN_GRASS),
            accents=tuple(cells[(0, c)] for c in ACCENT_GRASS),
            earth=tuple(cells[(1, c)] for c in EARTH),
            paving=tuple(cells[(1, c)] for c in PAVING),
        )

    grass_tiles: list[pygame.Surface] = []
    earth_tiles: list[pygame.Surface] = []
    paving_tiles: list[pygame.Surface] = []
    for variant in range(6):
        rng = random.Random(4100 + variant * 97)
        grass = pygame.Surface((tile_size, tile_size))
        grass.fill((25 + variant % 3, 35 + variant % 4, 27 + variant % 3))
        for _ in range(18):
            x, y = rng.randrange(tile_size), rng.randrange(tile_size)
            pygame.draw.circle(grass, rng.choice(((29, 46, 31), (47, 61, 36), (72, 76, 43))), (x, y), rng.randrange(1, 3))
        road = pygame.Surface((tile_size, tile_size))
        road.fill((48, 42, 39))
        for _ in range(6):
            x, y = rng.randrange(tile_size), rng.randrange(tile_size)
            pygame.draw.rect(road, rng.choice(((83, 73, 64), (91, 77, 65), (72, 66, 60))), (x, y, max(2, tile_size // 3), max(2, tile_size // 5)))
        grass_tiles.append(grass)
        earth_tiles.append(road)
        paving_tiles.append(road)
    return VillageTerrain(tuple(grass_tiles), (), tuple(earth_tiles), tuple(paving_tiles))
