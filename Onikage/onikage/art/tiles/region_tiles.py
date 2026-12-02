"""Region-specific pixel-art terrain atlas renderer for ONIKAGE chapters."""
from functools import lru_cache
from pathlib import Path
import pygame

from onikage.art.tiles.edges import (EDGE_VARIANTS, neighbour_mask, road_edge_overlay,
                                     tile_variant)

_ATLAS_DIR = Path(__file__).resolve().parent / "regions"
TILE_SIZE = 32


def atlas_path(region_id: str) -> Path:
    """Prefer the reference-pack cut; fall back to the older procedural sheet."""
    v2 = _ATLAS_DIR / f"{region_id}_tiles_v2.png"
    return v2 if v2.exists() else _ATLAS_DIR / f"{region_id}_tiles.png"


@lru_cache(maxsize=8)
def _tiles(region_id: str):
    atlas = pygame.image.load(str(atlas_path(region_id))).convert_alpha()
    return tuple(atlas.subsurface((i * TILE_SIZE, 0, TILE_SIZE, TILE_SIZE)).copy()
                 for i in range(8))


@lru_cache(maxsize=None)
def _road_edge_surface(region_id: str, mask: int, path_index: int,
                      variant: int) -> pygame.Surface:
    road = _tiles(region_id)[4 + path_index]
    return road_edge_overlay(road, mask, variant, TILE_SIZE,
                             seed=mask * 31 + variant * 7 + path_index * 13)


def draw_region_tiles(surface, camera, tile_size, columns, rows, road_test, region_id):
    """Blit a dedicated 4-ground/4-path atlas with stable variation and jagged road edges."""
    tiles = _tiles(region_id)
    left = max(0, int(camera.x // tile_size))
    top = max(0, int(camera.y // tile_size))
    right = min(columns, int((camera.x + surface.get_width()) // tile_size) + 2)
    bottom = min(rows, int((camera.y + surface.get_height()) // tile_size) + 2)
    for row in range(top, bottom):
        for col in range(left, right):
            # Spatial hash avoids visible checkerboard/repeating stripes.
            variant = tile_variant(col, row)
            index = variant % 4
            position = (col * tile_size - round(camera.x), row * tile_size - round(camera.y))
            if road_test(col, row):
                surface.blit(tiles[4 + index], position)
                continue
            surface.blit(tiles[index], position)
            mask = neighbour_mask(road_test, col, row)
            if mask:
                surface.blit(_road_edge_surface(region_id, mask, index,
                                                variant % EDGE_VARIANTS), position)
