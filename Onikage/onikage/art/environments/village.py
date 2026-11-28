"""Layered house and cedar-tree pixel art for the starting village."""

import pygame
from functools import lru_cache
from onikage.art.objects.region_props import sprite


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


def draw_village_building(
    surface: pygame.Surface,
    rect: pygame.Rect,
    camera: pygame.Vector2,
) -> None:
    x, y = rect.x - round(camera.x), rect.y - round(camera.y)
    # Smaller footprint and three genuinely different building silhouettes.
    variant = ((rect.x // 160) + (rect.y // 120)) % 3
    names = ("kagehama_house.png", "kagehama_house_b.png", "kagehama_house_c.png")
    # Keep the original ground-contact point so collision and depth sorting remain stable.
    target_w = int((rect.width + 34) * 0.78)
    target_h = int((rect.height + 42) * 0.78)
    rendered = _scaled_house(names[variant], (target_w, target_h))
    surface.blit(rendered, (x + (rect.width-target_w)//2, y + rect.height-target_h+3))


@lru_cache(maxsize=16)
def _scaled_tree(name: str, size: tuple[int, int]) -> pygame.Surface:
    return pygame.transform.scale(sprite(name), size)


def cedar_tree_size(height: int) -> tuple[int, int]:
    factor = max(0.78, min(1.18, height / 48))
    return int(88 * factor), int(112 * factor)


def draw_cedar_tree(
    surface: pygame.Surface,
    x: int,
    y: int,
    height: int,
    camera: pygame.Vector2,
) -> None:
    sx, sy = x - round(camera.x), y - round(camera.y)
    # Alternate tiered cedar and broad maple silhouettes. Scaling is cached so
    # the richer trees do not reintroduce the frame-time spikes from Pass 25.
    variant = (x * 3 + y * 7) % 5
    names = (
        "kagehama_tree.png", "kagehama_tree_b.png", "kagehama_maple.png",
        "kagehama_tree.png", "kagehama_maple.png",
    )
    name = names[variant]
    w, h = cedar_tree_size(height)
    tree = _scaled_tree(name, (w, h))
    surface.blit(tree, (sx - w // 2, sy - h + 8))
