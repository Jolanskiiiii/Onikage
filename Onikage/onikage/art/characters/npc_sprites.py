"""Cached supplied-asset NPC frames with a safe procedural fallback.

The Jin, Masanori, Yurei, and Hana sheets use 35x54 cells in direction rows
``down, left, right, up``. If Hana's grid sheet is absent she falls back to
the single-pose ``hana_sprite.png`` (nearest-neighbor downscaled by three)
before the procedural frame. Cached surfaces should be treated as read-only
by callers.
"""

from functools import lru_cache
from pathlib import Path

import pygame


NPC_IDS = ("hana", "jin", "masanori", "yurei")
PORTRAIT_IDS = ("akihiro", "hana", "jin", "masanori", "yurei")
DIRECTIONS = ("down", "left", "right", "up")
FRAME_COUNT = 3
FRAME_SIZE = (35, 54)

_SHEET_PATHS = {
    name: Path(__file__).with_name(f"{name}_sheet.png")
    for name in ("hana", "jin", "masanori", "yurei")
}
_HANA_PATH = Path(__file__).with_name("hana_sprite.png")
_PORTRAIT_DIRECTORY = Path(__file__).with_name("portraits")

_PALETTES = {
    "hana": ((126, 54, 74), (236, 181, 191), (42, 27, 39), (242, 205, 177)),
    "jin": ((117, 82, 48), (196, 155, 91), (45, 31, 25), (225, 181, 137)),
    "masanori": ((104, 39, 43), (191, 151, 87), (35, 27, 29), (221, 172, 126)),
    "yurei": ((91, 62, 119), (198, 171, 218), (39, 27, 49), (239, 207, 190)),
}


def _direction(value: object) -> str:
    return value if isinstance(value, str) and value in DIRECTIONS else "down"


def _frame(value: object) -> int:
    try:
        return int(value) % FRAME_COUNT
    except (TypeError, ValueError):
        return 0


def _name(value: object, allowed: tuple[str, ...]) -> str:
    normalized = value.strip().lower() if isinstance(value, str) else ""
    if normalized not in allowed:
        raise ValueError(f"Unknown NPC id {value!r}; expected one of {allowed!r}")
    return normalized


def _nearest_integer_downscale(surface: pygame.Surface, divisor: int) -> pygame.Surface:
    """Downscale by a whole-number factor without interpolating pixels."""
    if divisor <= 1:
        return surface.copy()
    width, height = surface.get_size()
    result = pygame.Surface((width // divisor, height // divisor), pygame.SRCALPHA)
    offset = divisor // 2
    for y in range(result.get_height()):
        for x in range(result.get_width()):
            result.set_at((x, y), surface.get_at((x * divisor + offset, y * divisor + offset)))
    return result


@lru_cache(maxsize=4)
def _load_sheet(name: str) -> pygame.Surface | None:
    path = _SHEET_PATHS[name]
    try:
        sheet = pygame.image.load(str(path))
    except (pygame.error, OSError):
        return None
    expected = (FRAME_SIZE[0] * FRAME_COUNT, FRAME_SIZE[1] * len(DIRECTIONS))
    return sheet if sheet.get_size() == expected else None


@lru_cache(maxsize=1)
def _load_hana() -> pygame.Surface | None:
    try:
        source = pygame.image.load(str(_HANA_PATH))
    except (pygame.error, OSError):
        return None
    if source.get_size() != (121, 162):
        return None
    return _nearest_integer_downscale(source, 3)


@lru_cache(maxsize=12)
def _procedural_npc_frame(name: str, direction: str, frame: int) -> pygame.Surface:
    """Create a small, deterministic fallback when a supplied asset is absent."""
    sprite = pygame.Surface(FRAME_SIZE, pygame.SRCALPHA)
    robe, trim, hair, skin = _PALETTES[name]
    step = (-1, 0, 1)[frame]
    bob = (0, 1, 0)[frame]

    pygame.draw.rect(sprite, hair, (11, 5 + bob, 13, 11))
    pygame.draw.rect(sprite, skin, (12, 13 + bob, 11, 10))
    pygame.draw.rect(sprite, robe, (9, 21 + bob, 17, 19))
    pygame.draw.rect(sprite, trim, (10, 25 + bob, 15, 3))
    pygame.draw.rect(sprite, hair, (11, 38, 5, 10 + step))
    pygame.draw.rect(sprite, hair, (20, 38, 5, 10 - step))
    pygame.draw.rect(sprite, robe, (7, 23 + bob, 4, 12))
    pygame.draw.rect(sprite, robe, (25, 23 + bob, 4, 12))

    if direction == "up":
        pygame.draw.rect(sprite, hair, (11, 12 + bob, 13, 10))
    else:
        eye_x = 14 if direction in ("left", "right") else 13
        pygame.draw.rect(sprite, hair, (eye_x, 16 + bob, 2, 2))
        pygame.draw.rect(sprite, hair, (eye_x + 5, 16 + bob, 2, 2))
    if name == "jin":
        pygame.draw.rect(sprite, trim, (7, 4 + bob, 21, 4))
        pygame.draw.rect(sprite, trim, (10, 1 + bob, 15, 4))
    return sprite


@lru_cache(maxsize=64)
def npc_frame(name: str, direction: str, frame: int) -> pygame.Surface:
    """Return a cached NPC walk frame, using a procedural fallback if needed."""
    name = _name(name, NPC_IDS)
    direction = _direction(direction)
    frame = _frame(frame)

    sheet = _load_sheet(name)
    if sheet is None and name == "hana":
        source = _load_hana()
        if source is not None:
            return pygame.transform.flip(source, True, False) if direction == "left" else source
    if sheet is None:
        return _procedural_npc_frame(name, direction, frame)
    rectangle = pygame.Rect(
        frame * FRAME_SIZE[0],
        DIRECTIONS.index(direction) * FRAME_SIZE[1],
        FRAME_SIZE[0],
        FRAME_SIZE[1],
    )
    return sheet.subsurface(rectangle).copy()


@lru_cache(maxsize=5)
def _load_portrait(name: str) -> pygame.Surface:
    path = _PORTRAIT_DIRECTORY / f"{name}.png"
    if not path.is_file():
        raise FileNotFoundError(f"Portrait is missing: {path}")
    try:
        portrait = pygame.image.load(str(path))
    except (pygame.error, OSError) as error:
        raise OSError(f"Could not load portrait: {path}") from error
    if portrait.get_size() != (64, 64):
        raise ValueError(f"Portrait must be 64x64: {path}")
    return portrait


@lru_cache(maxsize=5)
def portrait_frame(name: str) -> pygame.Surface:
    """Return a cached 64x64 supplied portrait; never fabricate a missing one."""
    return _load_portrait(_name(name, PORTRAIT_IDS))
