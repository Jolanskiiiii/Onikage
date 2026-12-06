"""Cached supplied-asset frames for the pack-style common enemies.

Each PNG holds one front-facing pose extracted from the pack contact
sheet with a transparent background. The loader derives a small
per-kind animation from that pose: every kind has its own motion
profile (floating, stomping, swaying) applied across the four frame
phases, so each enemy presents a unique animated silhouette instead
of a single shared mirrored pose. Where the delivered atlas has a
real three-pose set, that artwork replaces the pose and the motion
profile only shifts it. The ``right`` variant mirrors the supplied
pose for ``left``. Cached surfaces are read-only for callers.
"""

from functools import lru_cache
from pathlib import Path

import pygame

from onikage.art.enemies.illustrated_frames import fitted, strip_frames


PACK_ENEMY_IDS = (
    "wraith_pack",
    "cursed_villager",
    "ronin_spirit",
    "oni_minion",
    "bandit_pack",
    "shadow_assassin",
)
DIRECTIONS = ("down", "left", "up", "right")
FRAME_COUNT = 4

_SPRITE_PATHS = {
    kind: Path(__file__).with_name(f"{kind}.png") for kind in PACK_ENEMY_IDS
}

# The shadow enemies are the delivered Shadow Wraith set; the atlas strip
# replaces the single pack pose for every archetype that shares the key.
ILLUSTRATED_IDS = ("shadow_assassin",)
_ILLUSTRATED_PATHS = {
    "shadow_assassin": Path(__file__).with_name("shadow_wraith_v2.png"),
}

# Per-kind (vertical bob, horizontal sway) offsets for the four frame
# phases. Idle frames rest at the center phase.
_MOTION = {
    "wraith_pack": ((0, 1, 0, -1), (0, 0, 0, 0)),
    "cursed_villager": ((0, -1, 0, -1), (1, 0, -1, 0)),
    "ronin_spirit": ((0, -1, 1, -1), (0, 0, 0, 0)),
    "oni_minion": ((0, -1, 0, -1), (1, 1, -1, -1)),
    "bandit_pack": ((0, -1, 0, -1), (-1, 0, 1, 0)),
    "shadow_assassin": ((0, 1, 0, -1), (-1, 0, 1, 0)),
}

_PALETTES = {
    "wraith_pack": ((41, 70, 99), (86, 130, 170), (155, 203, 230), (218, 238, 250)),
    "cursed_villager": ((81, 52, 51), (143, 60, 56), (86, 92, 94), (204, 162, 147)),
    "ronin_spirit": ((40, 32, 37), (90, 35, 31), (56, 51, 68), (219, 127, 64)),
    "oni_minion": ((64, 23, 25), (143, 37, 29), (205, 135, 43), (236, 193, 94)),
    "bandit_pack": ((85, 63, 39), (137, 101, 59), (68, 50, 34), (213, 165, 101)),
    "shadow_assassin": ((34, 25, 45), (76, 52, 93), (136, 93, 156), (216, 192, 228)),
}


def _direction(value: object) -> str:
    return value if isinstance(value, str) and value in DIRECTIONS else "down"


def _kind(value: object) -> str:
    normalized = value.strip().lower() if isinstance(value, str) else ""
    if normalized not in PACK_ENEMY_IDS:
        raise ValueError(f"Unknown pack enemy id {value!r}; expected one of {PACK_ENEMY_IDS!r}")
    return normalized


def _frame(value: object) -> int:
    try:
        return int(value) % FRAME_COUNT
    except (TypeError, ValueError):
        return 0


@lru_cache(maxsize=6)
def _load_sprite(kind: str) -> pygame.Surface:
    path = _SPRITE_PATHS[kind]
    try:
        sprite = pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, OSError):
        sprite = _procedural_enemy_frame(kind)
    width, height = sprite.get_size()
    if width < 8 or height < 8:
        return _procedural_enemy_frame(kind)
    return sprite


@lru_cache(maxsize=6)
def _procedural_enemy_frame(kind: str) -> pygame.Surface:
    """Small deterministic fallback matching the pack silhouette scale."""
    sprite = pygame.Surface((36, 56), pygame.SRCALPHA)
    outline, body, accent, highlight = _PALETTES[kind]
    hooded = kind in ("wraith_pack", "shadow_assassin")
    if hooded:
        pygame.draw.polygon(sprite, outline, ((6, 16), (12, 4), (24, 4), (30, 16)))
        pygame.draw.rect(sprite, body, (9, 16, 18, 30))
        pygame.draw.polygon(sprite, body, ((9, 16), (14, 6), (22, 6), (27, 16)))
    else:
        pygame.draw.rect(sprite, outline, (10, 6, 16, 10))
        pygame.draw.rect(sprite, body, (11, 16, 14, 20))
        if kind == "oni_minion":
            pygame.draw.polygon(sprite, accent, ((10, 4), (13, 14), (7, 20)))
            pygame.draw.polygon(sprite, accent, ((26, 4), (23, 14), (29, 20)))
    pygame.draw.polygon(sprite, body, ((9, 34), (27, 34), (33, 52), (3, 52)))
    pygame.draw.rect(sprite, accent, (8, 36, 20, 4))
    pygame.draw.rect(sprite, outline, (5, 30, 4, 20))
    pygame.draw.rect(sprite, outline, (27, 30, 4, 20))
    pygame.draw.rect(sprite, highlight, (13, 14, 4, 3))
    pygame.draw.rect(sprite, highlight, (20, 14, 4, 3))
    return sprite


@lru_cache(maxsize=6)
def _illustrated_frames(kind: str) -> tuple[pygame.Surface, ...]:
    """The delivered three-pose strip for ``kind``, or empty when it has none."""
    path = _ILLUSTRATED_PATHS.get(kind)
    if path is None:
        return ()
    try:
        sheet = pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, OSError):
        return ()
    return strip_frames(sheet)


@lru_cache(maxsize=96)
def pack_enemy_frame(kind: str, animation: str, direction: str, frame: int) -> pygame.Surface:
    """Return a cached animated frame for one pack-style enemy."""
    kind = _kind(kind)
    direction = _direction(direction)
    frame = _frame(frame)
    base = _load_sprite(kind)
    base = fitted(_illustrated_frames(kind), frame, base.get_size()) or base
    bob_offsets, sway_offsets = _MOTION[kind]
    idle = animation not in ("walk", "attack", "hurt")
    bob = 0 if idle else bob_offsets[frame]
    sway = 0 if idle else sway_offsets[frame]
    width = base.get_width() + 6
    height = base.get_height() + 6
    canvas = pygame.Surface((width, height), pygame.SRCALPHA)
    canvas.blit(base, (3 + sway, 3 + bob))
    if direction == "left":
        canvas = pygame.transform.flip(canvas, True, False)
    return canvas