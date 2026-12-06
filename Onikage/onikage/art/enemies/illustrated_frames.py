"""Delivered illustration sets that replace the generated placeholder poses.

Each strip holds three frames side by side at their native atlas resolution.
The loader slices the strip and fits one frame into the footprint the kind
already occupied, so on-screen sizes and every caller's positioning math stay
where they were while the real artwork takes over the silhouette.
"""

from __future__ import annotations

from typing import Sequence

import pygame

FRAME_COUNT = 3


def strip_frames(sheet: pygame.Surface, count: int = FRAME_COUNT) -> tuple[pygame.Surface, ...]:
    """Slice a horizontal strip into ``count`` equal cells, pixels untouched."""
    width, height = sheet.get_size()
    cell = width // count
    if cell < 4 or height < 4 or cell * count != width:
        return ()
    return tuple(
        sheet.subsurface((index * cell, 0, cell, height)).copy() for index in range(count)
    )


def fitted(
    frames: Sequence[pygame.Surface],
    frame: int,
    footprint: tuple[int, int],
) -> pygame.Surface | None:
    """Return one phase frame scaled into ``footprint`` and standing on its bottom edge."""
    if not frames:
        return None
    sprite = frames[frame % len(frames)]
    box = sprite.get_bounding_rect()
    if box.width < 4 or box.height < 4:
        return None
    sprite = sprite.subsurface(box)
    width, height = footprint
    scale = min(width / sprite.get_width(), height / sprite.get_height())
    size = (max(1, round(sprite.get_width() * scale)), max(1, round(sprite.get_height() * scale)))
    canvas = pygame.Surface(footprint, pygame.SRCALPHA)
    canvas.blit(
        pygame.transform.smoothscale(sprite, size),
        ((width - size[0]) // 2, height - size[1]),
    )
    return canvas
