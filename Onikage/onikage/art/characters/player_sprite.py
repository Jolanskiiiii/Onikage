"""Cached top-down Akihiro sprites loaded from the bundled sprite sheet.

The sheet is a 4 x 5 atlas: columns are screen facings, rows are animation
states. ``akihiro_sheet.png`` (4 facings x 4 walk frames, facings as rows) is
superseded by it but kept on disk so the earlier pass stays recoverable.
"""

from functools import lru_cache
from pathlib import Path

import pygame


_SHEET_PATH = Path(__file__).with_name("akihiro_sheet_v2.png")
_FRAME_WIDTH = 48
_FRAME_HEIGHT = 64
DIRECTIONS = ("down", "left", "up", "right")
ANIMATIONS = ("idle", "walk", "attack", "hurt", "death")


@lru_cache(maxsize=1)
def _load_sheet() -> pygame.Surface:
    """Load the transparent 4-direction, 5-animation Akihiro sprite sheet."""
    if not _SHEET_PATH.is_file():
        raise FileNotFoundError(
            f"Akihiro sprite sheet is missing: {_SHEET_PATH}. "
            "Copy akihiro_sheet_v2.png beside player_sprite.py."
        )
    return pygame.image.load(str(_SHEET_PATH))


@lru_cache(maxsize=32)
def _master_pose(animation: str, direction: str) -> pygame.Surface:
    row = ANIMATIONS.index(animation if animation in ANIMATIONS else "idle")
    column = DIRECTIONS.index(direction if direction in DIRECTIONS else "down")
    rectangle = pygame.Rect(
        column * _FRAME_WIDTH,
        row * _FRAME_HEIGHT,
        _FRAME_WIDTH,
        _FRAME_HEIGHT,
    )
    return _load_sheet().subsurface(rectangle).convert_alpha()


def player_animation_frame(animation: str, direction: str) -> pygame.Surface:
    """One 48x64 pose.

    The atlas cell is cached but handed back as a copy: callers veil and tint the
    player, and a shared cache entry would tint every later frame of that pose.
    """
    return _master_pose(
        animation if animation in ANIMATIONS else "idle",
        direction if direction in DIRECTIONS else "down",
    ).copy()


def player_frame(direction: str, frame: int) -> pygame.Surface:
    """Idle on even frames and the stride pose on odd ones, as the old sheet did."""
    return player_animation_frame("walk" if int(frame) % 2 else "idle", direction)


@lru_cache(maxsize=16)
def battle_player_frame(direction: str, frame: int) -> pygame.Surface:
    """Return a larger nearest-neighbor sprite for battle and dialogue scenes."""
    return pygame.transform.scale(player_frame(direction, frame), (128, 192))
