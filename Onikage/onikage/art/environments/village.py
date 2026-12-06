"""Layered house and cedar-tree pixel art for the starting village."""

import pygame
from functools import lru_cache
from onikage.art.objects.region_props import V2_DIR, prop_surface, sprite

# Reference-pack homes and trees, cut from the 32px pack sheets (v2/manifest.json).
VILLAGE_HOUSE = "kagehama_house_v3.png"
VILLAGE_TREES = (
    "kagehama_tree_v2.png",
    "kagehama_tree_v2b.png",
    "kagehama_sakura_v2.png",
    "kagehama_tree_v2.png",
    "kagehama_maple_v2.png",
)


def village_tree_name(x: int, y: int) -> str:
    return VILLAGE_TREES[(x * 3 + y * 7) % len(VILLAGE_TREES)]


LEGACY_HOUSES = ("kagehama_house.png", "kagehama_house_b.png", "kagehama_house_c.png")
LEGACY_TREES = ("kagehama_tree.png", "kagehama_tree_b.png", "kagehama_maple.png",
                "kagehama_tree.png", "kagehama_maple.png")


@lru_cache(maxsize=3)
def _connected_house_sprite(name: str) -> pygame.Surface:
    image = sprite(name).copy()
    visible_rows = [
        row for row in range(image.get_height())
        if any(image.get_at((column, row)).a for column in range(image.get_width()))
    ]
    for previous, current in zip(visible_rows, visible_rows[1:]):
        if current > previous + 1:
            # Extend the foundation so terrain cannot show through before the shadow.
            for row in range(previous + 1, current):
                for column in range(image.get_width()):
                    color = image.get_at((column, previous))
                    if color.a:
                        image.set_at((column, row), color)
    return image


@lru_cache(maxsize=24)
def _scaled_house(name: str, size: tuple[int, int]) -> pygame.Surface:
    return pygame.transform.scale(_connected_house_sprite(name), size)


@lru_cache(maxsize=32)
def _v2_house(name: str, flip: bool) -> pygame.Surface:
    image = prop_surface(name)
    return pygame.transform.flip(image, True, False) if flip else image


def house_bounds(rect: pygame.Rect, dx: int = 0,
                 name: str = VILLAGE_HOUSE) -> pygame.Rect:
    """World-space rect the reference home painted on ``rect`` actually covers."""
    image = _v2_house(name, False)
    return pygame.Rect(
        rect.x + rect.width // 2 - image.get_width() // 2 + dx,
        rect.bottom + 3 - image.get_bounding_rect().bottom,
        image.get_width(), image.get_height(),
    )


def house_band(rect: pygame.Rect, dx: int = 0,
               name: str = VILLAGE_HOUSE) -> pygame.Rect:
    """The eight-pixel ground strip a reference home paints over its lot."""
    bounds = house_bounds(rect, dx, name)
    return pygame.Rect(bounds.x, bounds.bottom - 8, bounds.width, 8)


def house_blocker(rect: pygame.Rect, dx: int = 0, dy: int = 0,
                  name: str = VILLAGE_HOUSE) -> pygame.Rect:
    """The area a painted home really covers, which is what must stop the player.

    Reference homes are front-facing elevations, so every pixel below the ridge is
    roof or wall. A collider that stops short of the sprite leaves a walkable hole
    in the building: Akihiro steps into the upper storey and vanishes behind the
    artwork that is sorted in front of him.
    """
    lot = rect.move(dx, dy)
    if (V2_DIR / name).exists():
        return house_bounds(lot, 0, name)
    target_w = int((lot.width + 34) * 0.78)
    target_h = int((lot.height + 42) * 0.78)
    return pygame.Rect(lot.x + (lot.width - target_w) // 2,
                       lot.y + lot.height - target_h + 3, target_w, target_h)


def draw_village_building(
    surface: pygame.Surface,
    rect: pygame.Rect,
    camera: pygame.Vector2,
    dx: int = 0,
    name: str = VILLAGE_HOUSE,
) -> None:
    x, y = rect.x - round(camera.x), rect.y - round(camera.y)
    if (V2_DIR / name).exists():
        # Reference homes are drawn at native pixels, bottom-centre on the footprint,
        # mirrored on alternate lots so two neighbours never read as one building.
        image = _v2_house(name, ((rect.x // 160) + (rect.y // 120)) % 2 == 1)
        surface.blit(image, (x + rect.width // 2 - image.get_width() // 2 + dx,
                             y + rect.height + 3 - image.get_bounding_rect().bottom))
        return
    variant = ((rect.x // 160) + (rect.y // 120)) % 3
    target_w = int((rect.width + 34) * 0.78)
    target_h = int((rect.height + 42) * 0.78)
    rendered = _scaled_house(LEGACY_HOUSES[variant], (target_w, target_h))
    surface.blit(rendered, (x + (rect.width-target_w)//2, y + rect.height-target_h+3))


@lru_cache(maxsize=24)
def _scaled_tree(name: str, size: tuple[int, int]) -> pygame.Surface:
    return pygame.transform.scale(sprite(name), size)


def cedar_tree_size(height: int) -> tuple[int, int]:
    factor = max(0.78, min(1.18, height / 48))
    return int(88 * factor), int(112 * factor)


@lru_cache(maxsize=256)
def _tree_image(x: int, y: int, height: int) -> pygame.Surface:
    name = village_tree_name(x, y)
    if (V2_DIR / name).exists():
        return prop_surface(name)
    return _scaled_tree(LEGACY_TREES[(x * 3 + y * 7) % 5], cedar_tree_size(height))


def tree_bounds(x: int, y: int, height: int) -> pygame.Rect:
    """World-space rect covering the tree that stands at x, y."""
    image = _tree_image(x, y, height)
    return pygame.Rect(x - image.get_width() // 2,
                       y + 8 - image.get_bounding_rect().bottom,
                       image.get_width(), image.get_height())


def tree_base(x: int, y: int) -> pygame.Rect:
    """The eight-pixel ground band a tree's shadow actually covers.

    Reference trees are drawn at native pixels, so the band no longer follows
    ``height``; the legacy sheet is measured at its largest scale instead.
    """
    bounds = tree_bounds(x, y, 48)
    return pygame.Rect(bounds.x, bounds.bottom - 8, bounds.width, 8)


def draw_cedar_tree(
    surface: pygame.Surface,
    x: int,
    y: int,
    height: int,
    camera: pygame.Vector2,
) -> None:
    image = _tree_image(x, y, height)
    surface.blit(image, (x - round(camera.x) - image.get_width() // 2,
                         y - round(camera.y) + 8 - image.get_bounding_rect().bottom))
