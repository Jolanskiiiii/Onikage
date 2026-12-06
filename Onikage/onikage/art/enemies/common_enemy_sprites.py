"""Cached supplied-asset frames for the five common ONIKAGE enemies.

Each supplied PNG contains one front-facing, native 72x80 pose. The loader keeps
that single pose for down/up/right and mirrors it for left. The ``frame`` value
selects one of the three delivered Water Spirit poses where that set exists and
intentionally does not invent animation anywhere else. Cached surfaces should be
treated as read-only by callers.
"""

from functools import lru_cache
from pathlib import Path

import pygame

from onikage.art.enemies.illustrated_frames import fitted, strip_frames


ENEMY_IDS = (
    "cursed_samurai",
    "bandit",
    "oni_brute",
    "forest_spirit",
    "temple_shade",
)
DIRECTIONS = ("down", "up", "left", "right")
FRAME_SIZE = (72, 80)
_SPRITE_PATHS = {
    kind: Path(__file__).with_name(f"{kind}.png") for kind in ENEMY_IDS
}

# The Drowned Temple ghosts are the delivered Water Spirit set; the atlas strip
# replaces the single supplied pose for every archetype that shares the key.
ILLUSTRATED_IDS = ("temple_shade",)
_ILLUSTRATED_PATHS = {
    "temple_shade": Path(__file__).with_name("water_spirit_v2.png"),
}

_PALETTES = {
    "cursed_samurai": ((52, 47, 43), (108, 92, 68), (145, 24, 28), (213, 200, 155)),
    "bandit": ((73, 48, 36), (133, 91, 55), (122, 35, 34), (220, 191, 137)),
    "oni_brute": ((118, 31, 31), (168, 51, 35), (221, 148, 48), (244, 216, 145)),
    "forest_spirit": ((42, 77, 58), (86, 128, 79), (158, 187, 105), (224, 224, 160)),
    "temple_shade": ((53, 43, 69), (95, 72, 111), (163, 121, 172), (226, 211, 235)),
}


def _direction(value: object) -> str:
    return value if isinstance(value, str) and value in DIRECTIONS else "down"


def _kind(value: object) -> str:
    normalized = value.strip().lower() if isinstance(value, str) else ""
    if normalized not in ENEMY_IDS:
        raise ValueError(f"Unknown common enemy id {value!r}; expected one of {ENEMY_IDS!r}")
    return normalized


@lru_cache(maxsize=5)
def _load_sprite(kind: str) -> pygame.Surface | None:
    path = _SPRITE_PATHS[kind]
    try:
        sprite = pygame.image.load(str(path))
    except (pygame.error, OSError):
        return None
    return sprite if sprite.get_size() == FRAME_SIZE else None


@lru_cache(maxsize=5)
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


@lru_cache(maxsize=5)
def _procedural_enemy_frame(kind: str) -> pygame.Surface:
    """Create a deterministic fallback without requiring Pillow or NumPy."""
    sprite = pygame.Surface(FRAME_SIZE, pygame.SRCALPHA)
    outline, body, accent, highlight = _PALETTES[kind]

    if kind == "oni_brute":
        pygame.draw.polygon(
            sprite,
            outline,
            ((12, 29), (24, 18), (33, 4), (40, 20), (48, 4), (56, 20), (64, 30), (59, 70), (14, 70)),
        )
        pygame.draw.rect(sprite, body, (18, 29, 38, 39))
        pygame.draw.rect(sprite, accent, (17, 46, 40, 9))
        pygame.draw.rect(sprite, outline, (9, 31, 8, 32))
        pygame.draw.rect(sprite, outline, (57, 31, 8, 32))
        pygame.draw.rect(sprite, highlight, (27, 15, 5, 4))
        pygame.draw.rect(sprite, highlight, (43, 15, 5, 4))
    elif kind == "forest_spirit":
        pygame.draw.polygon(
            sprite,
            outline,
            ((20, 8), (11, 31), (23, 26), (16, 68), (29, 58), (36, 77), (43, 58), (57, 71), (50, 27), (63, 34), (53, 9)),
        )
        pygame.draw.ellipse(sprite, body, (20, 12, 33, 40))
        pygame.draw.polygon(sprite, accent, ((24, 42), (36, 31), (49, 45), (43, 67), (31, 67)))
        pygame.draw.rect(sprite, highlight, (12, 5, 6, 20))
        pygame.draw.rect(sprite, highlight, (55, 4, 6, 21))
    elif kind == "temple_shade":
        pygame.draw.polygon(sprite, outline, ((21, 8), (51, 8), (60, 28), (54, 43), (62, 76), (36, 69), (10, 76), (18, 42), (12, 27)))
        pygame.draw.rect(sprite, body, (23, 19, 26, 40))
        pygame.draw.rect(sprite, accent, (24, 42, 24, 20))
        pygame.draw.rect(sprite, body, (13, 30, 9, 31))
        pygame.draw.rect(sprite, body, (50, 30, 9, 31))
        pygame.draw.rect(sprite, highlight, (25, 14, 22, 5))
    else:
        is_samurai = kind == "cursed_samurai"
        pygame.draw.rect(sprite, outline, (22, 13, 28, 11))
        pygame.draw.rect(sprite, body, (25, 22, 23, 17))
        pygame.draw.polygon(sprite, body, ((22, 36), (51, 36), (58, 69), (14, 69)))
        pygame.draw.rect(sprite, accent, (18, 47, 37, 8))
        pygame.draw.rect(sprite, outline, (9, 36, 10, 29))
        pygame.draw.rect(sprite, outline, (54, 36, 10, 29))
        if is_samurai:
            pygame.draw.polygon(sprite, outline, ((17, 13), (25, 2), (49, 2), (58, 13), (49, 11), (26, 11)))
            pygame.draw.line(sprite, highlight, (52, 17), (65, 43), 3)
            pygame.draw.line(sprite, highlight, (20, 17), (7, 43), 3)
        else:
            pygame.draw.rect(sprite, accent, (17, 10, 39, 7))
            pygame.draw.rect(sprite, body, (52, 27, 13, 6))

    eye_y = 25 if kind != "oni_brute" else 27
    pygame.draw.rect(sprite, highlight, (27, eye_y, 5, 3))
    pygame.draw.rect(sprite, highlight, (42, eye_y, 5, 3))
    pygame.draw.rect(sprite, outline, (17, 69, 13, 7))
    pygame.draw.rect(sprite, outline, (43, 69, 13, 7))
    return sprite


@lru_cache(maxsize=40)
def common_enemy_frame(kind: str, direction: str, frame: int) -> pygame.Surface:
    """Return a cached native-size common-enemy pose."""
    kind = _kind(kind)
    direction = _direction(direction)
    sprite = fitted(_illustrated_frames(kind), frame, FRAME_SIZE)
    if sprite is None:
        sprite = _load_sprite(kind)
    if sprite is None:
        sprite = _procedural_enemy_frame(kind)
    return pygame.transform.flip(sprite, True, False) if direction == "left" else sprite
