"""Shared terrain helpers: scattered tile variants and jagged ground-to-road edges."""

import pygame

EDGE_VARIANTS = 6

NEIGHBOURS = ((0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1))


def tile_variant(column: int, row: int) -> int:
    """Evenly scattered variant index so no tile pattern repeats in rows or diagonals."""
    h = (column * 374761393 + row * 668265263) & 0x7FFFFFFF
    return ((h ^ (h >> 13)) * 1274126177) & 0x7FFFFFFF


def neighbour_mask(is_road, column: int, row: int) -> int:
    """Bitmask of road neighbours: N, E, S, W then NE, SE, SW, NW."""
    mask = 0
    for bit, (dx, dy) in enumerate(NEIGHBOURS):
        if is_road(column + dx, row + dy):
            mask |= 1 << bit
    return mask


def road_edge_overlay(road: pygame.Surface, mask: int, variant: int, size: int,
                      seed: int | None = None) -> pygame.Surface:
    """Road texture clipped to the sides that touch a road tile, with a jagged edge."""
    unit = size / 32
    edge = pygame.Surface((size, size), pygame.SRCALPHA)
    seed = mask * 31 + variant * 7 if seed is None else seed

    def depth(along: int) -> int:
        n = (along * 73856093) ^ (seed * 19349663)
        return int((3 + ((n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFF) % 3) * unit)

    # One 1px strip per position along a flagged side keeps the edge cheap to build.
    for bit, (dx, dy) in ((1 << 0, (0, -1)), (1 << 1, (1, 0)), (1 << 2, (0, 1)),
                          (1 << 3, (-1, 0))):
        if not mask & bit:
            continue
        for along in range(size):
            span = depth(along)
            if dx == 0:
                row = 0 if dy < 0 else size - span
                edge.blit(road, (along, row), (along, row, 1, span))
            else:
                column = 0 if dx < 0 else size - span
                edge.blit(road, (column, along), (column, along, span, 1))
    radius = int(7 * unit)  # wedge for diagonal-only contact (NE, SE, SW, NW)
    for index, bit in enumerate((1 << 4, (1 << 5), (1 << 6), (1 << 7))):
        if not mask & bit or mask & ((1 << index) | (1 << (index + 1) % 4)):
            continue
        for step in range(radius):
            span = radius - step
            x = size - span if index in (0, 1) else 0
            y = step if index in (0, 3) else size - 1 - step
            edge.blit(road, (x, y), (x, y, span, 1))
    return edge
