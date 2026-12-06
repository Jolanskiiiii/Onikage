"""Chapter banners and world labels built from the sliced UI pack.

Both are cached: a region draws its banner every frame, so the panel, glyph and
text are composed once and only blitted afterwards. The returned surfaces are
copied before alpha is applied so a caller can never tint the cache.
"""

from functools import lru_cache

import pygame

from onikage.art.fonts.ui import load_pixel_font
from onikage.art.ui import theme

BANNER_COLOUR = (236, 216, 181)


@lru_cache(maxsize=24)
def _banner(text: str, colour: tuple[int, int, int],
            accent: tuple[int, int, int]) -> pygame.Surface:
    font = load_pixel_font(16, bold=True)
    label = font.render(text, True, colour)
    surface = pygame.Surface((label.get_width() + 52, label.get_height() + 14), pygame.SRCALPHA)
    theme.panel(surface, surface.get_rect(), "hud")
    pygame.draw.rect(surface, accent, surface.get_rect(), 1)
    glyph = theme.icon("torii", 18)
    if glyph is not None:
        glyph.set_alpha(225)
        surface.blit(glyph, (12, (surface.get_height() - 18) // 2))
    surface.blit(label, (38, 7))
    return surface


def draw_banner(surface: pygame.Surface, text: str,
                colour: tuple[int, int, int] = BANNER_COLOUR,
                accent: tuple[int, int, int] = theme.PALETTE["gold_dark"],
                margin: int = 18) -> pygame.Rect:
    """Place one region banner in the upper-right corner and return its rect."""
    banner = _banner(text, colour, accent).copy()
    banner.set_alpha(238)
    rect = banner.get_rect(topright=(surface.get_width() - margin, margin))
    surface.blit(banner, rect)
    return rect


@lru_cache(maxsize=24)
def _tag(text: str, colour: tuple[int, int, int]) -> pygame.Surface:
    font = load_pixel_font(16)
    label = font.render(text, True, colour)
    surface = pygame.Surface((label.get_width() + 14, label.get_height() + 6), pygame.SRCALPHA)
    theme.panel(surface, surface.get_rect(), "main")
    pygame.draw.rect(surface, (157, 111, 72), surface.get_rect(), 1)
    surface.blit(label, (7, 3))
    return surface


def draw_tag(surface: pygame.Surface, text: str, centre_x: int, top: int,
             colour: tuple[int, int, int] = (247, 205, 151)) -> pygame.Rect:
    """A small lacquered label centred on ``centre_x`` inside the world view."""
    tag = _tag(text, colour).copy()
    tag.set_alpha(232)
    rect = tag.get_rect(midtop=(centre_x, top))
    surface.blit(tag, rect)
    return rect
