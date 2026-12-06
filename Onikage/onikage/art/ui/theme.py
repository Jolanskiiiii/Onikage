"""Sliced dark-fantasy UI components shared by every screen.

Panels and buttons are 9-slice PNGs so a single asset can serve a 286x121 HUD card
and a 1100x584 inventory without stretching its gold corners. Every loader returns
``None`` when its file is absent and the caller falls back to procedural drawing,
so a missing asset costs polish, never a crash.
"""

from functools import lru_cache
from pathlib import Path

import pygame

UI_DIR = Path(__file__).resolve().parent
PANEL_DIR = UI_DIR / "panels"
BUTTON_DIR = UI_DIR / "buttons"
ICON_DIR = UI_DIR / "icons"
MASK_DIR = UI_DIR / "masks"
ABILITY_DIR = UI_DIR / "abilities"
DECOR_DIR = UI_DIR / "decorations"
TEXTURE_DIR = UI_DIR / "textures"

PANEL_SLICE = 32
BUTTON_SLICE = 16
# The strip variant is derived from panel_hud on a 16px corner so bars shorter
# than 64px keep an intact frame instead of slicing the ornament in half. A
# caller only gets whole corners when the rect is at least 2x its margin tall.
PANEL_SLICES = {"strip": 16}

PALETTE = {
    "background": (16, 16, 20),
    "panel": (25, 23, 26),
    "panel_alt": (36, 32, 37),
    "gold": (197, 161, 90),
    "gold_dark": (122, 96, 54),
    "gold_light": (232, 205, 143),
    "crimson": (125, 37, 43),
    "parchment": (230, 216, 189),
    "grey": (145, 138, 130),
    "health": (155, 52, 56),
    "stamina": (185, 154, 84),
    "experience": (101, 127, 154),
    "energy": (147, 104, 177),
    "text": (231, 225, 211),
    "text_dim": (177, 157, 126),
    "text_bright": (247, 205, 151),
}


@lru_cache(maxsize=96)
def artwork(folder: Path, name: str) -> pygame.Surface | None:
    path = folder / name
    if not path.exists():
        return None
    raw = pygame.image.load(path)
    return raw.convert_alpha() if raw.get_masks()[3] else raw.convert()


@lru_cache(maxsize=256)
def sliced(folder: Path, name: str, width: int, height: int,
           margin: int) -> pygame.Surface | None:
    """Nine-slice one artwork file to ``width`` x ``height``.

    Corners are pasted 1:1 and every other band repeats its authored patch, so
    a 286x121 HUD card and a 1100x584 inventory share one file without smearing
    the lacquer grain or thickening the border line.
    """
    source = artwork(folder, name)
    if source is None or width <= 0 or height <= 0:
        return None
    sw = min(margin, width // 2, source.get_width())
    sh = min(margin, height // 2, source.get_height())
    src_w, src_h = source.get_size()
    out = pygame.Surface((width, height), pygame.SRCALPHA)
    middle_w = max(0, width - 2 * sw)
    middle_h = max(0, height - 2 * sh)
    if middle_w and middle_h:
        centre = source.subsurface((sw, sh, src_w - 2 * sw, src_h - 2 * sh))
        _tile(out, centre, (sw, sh, middle_w, middle_h))
    if middle_w and sh:
        for y, sy in ((0, 0), (height - sh, src_h - sh)):
            _tile(out, source.subsurface((sw, sy, src_w - 2 * sw, sh)), (sw, y, middle_w, sh))
    if middle_h and sw:
        for x, sx in ((0, 0), (width - sw, src_w - sw)):
            _tile(out, source.subsurface((sx, sh, sw, src_h - 2 * sh)), (x, sh, sw, middle_h))
    for (dx, dy, sx, sy) in ((0, 0, 0, 0), (width - sw, 0, src_w - sw, 0),
                             (0, height - sh, 0, src_h - sh),
                             (width - sw, height - sh, src_w - sw, src_h - sh)):
        out.blit(source.subsurface((sx, sy, sw, sh)), (dx, dy))
    return out


def _tile(surface: pygame.Surface, tile: pygame.Surface,
          area: tuple[int, int, int, int]) -> None:
    """Repeat ``tile`` inside ``area``, clipping the last row and column."""
    x, y, width, height = area
    tile_w, tile_h = tile.get_size()
    for ty in range(0, height, tile_h):
        for tx in range(0, width, tile_w):
            surface.blit(
                tile, (x + tx, y + ty),
                pygame.Rect(0, 0, min(tile_w, width - tx), min(tile_h, height - ty)),
            )


def _fallback_panel(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Procedural lacquer panel used while the sliced art is unavailable."""
    pygame.draw.rect(surface, (5, 6, 9), rect.move(0, 3))
    pygame.draw.rect(surface, PALETTE["panel"], rect)
    pygame.draw.rect(surface, (48, 39, 33), rect, 3)
    pygame.draw.rect(surface, PALETTE["gold"], rect, 1)
    inner = rect.inflate(-8, -8)
    if inner.width > 0 and inner.height > 0:
        pygame.draw.rect(surface, (78, 62, 46), inner, 1)


def panel(surface: pygame.Surface, rect: pygame.Rect, variant: str = "main",
          motif: str | None = None, alpha: int = 255) -> None:
    """Draw a lacquered panel of any size, with an optional corner ornament."""
    image = sliced(PANEL_DIR, "panel_%s.png" % variant, rect.width, rect.height,
                   PANEL_SLICES.get(variant, PANEL_SLICE))
    if image is None:
        _fallback_panel(surface, rect)
        return
    if alpha < 255:
        image = image.copy()
        image.set_alpha(alpha)
    surface.blit(image, rect.topleft)
    if motif:
        blit_motif(surface, rect, motif)


@lru_cache(maxsize=8)
def _tiled(name: str, size: tuple[int, int]) -> pygame.Surface | None:
    source = artwork(TEXTURE_DIR, "%s.png" % name)
    if source is None:
        return None
    tile = source.subsurface((0, 0, min(64, source.get_width()), min(64, source.get_height())))
    out = pygame.Surface(size)
    for x in range(0, size[0], tile.get_width()):
        for y in range(0, size[1], tile.get_height()):
            out.blit(tile, (x, y), pygame.Rect(0, 0,
                                              min(tile.get_width(), size[0] - x),
                                              min(tile.get_height(), size[1] - y)))
    return out


def texture_fill(surface: pygame.Surface, rect: pygame.Rect, name: str,
                 alpha: int = 255) -> bool:
    """Tile one of the material textures across ``rect``; False when unavailable."""
    image = _tiled(name, rect.size)
    if image is None:
        return False
    if alpha < 255:
        image = image.copy()
        image.set_alpha(alpha)
    surface.blit(image, rect.topleft)
    return True


def blit_motif(surface: pygame.Surface, rect: pygame.Rect, name: str,
               corner: str = "bottomleft") -> None:
    image = artwork(DECOR_DIR, "motif_%s.png" % name)
    if image is None or rect.width < 72 or rect.height < 56:
        return
    position = getattr(rect, corner)
    x, y = position
    if corner.endswith("left"):
        x += 6
    else:
        x -= image.get_width() + 6
    y = rect.top + 6 if corner.startswith("top") else rect.bottom - image.get_height() - 6
    surface.blit(image, (x, y))


def decoration(surface: pygame.Surface, name: str, position: tuple[int, int]) -> None:
    image = artwork(DECOR_DIR, "%s.png" % name)
    if image is not None:
        surface.blit(image, position)


@lru_cache(maxsize=8)
def _corner_variants(name: str) -> tuple[pygame.Surface, ...]:
    image = artwork(DECOR_DIR, "%s.png" % name)
    if image is None:
        return ()
    return (
        image,
        pygame.transform.flip(image, True, False),
        pygame.transform.flip(image, False, True),
        pygame.transform.flip(image, True, True),
    )


def corners(surface: pygame.Surface, rect: pygame.Rect, name: str = "corner_gold",
            inset: int = 5) -> None:
    """Mirror one corner ornament into all four corners of ``rect``."""
    variants = _corner_variants(name)
    if not variants:
        return
    width, height = variants[0].get_size()
    spots = (
        (rect.left + inset, rect.top + inset),
        (rect.right - inset - width, rect.top + inset),
        (rect.left + inset, rect.bottom - inset - height),
        (rect.right - inset - width, rect.bottom - inset - height),
    )
    for image, spot in zip(variants, spots):
        surface.blit(image, spot)


def separator(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Gold rule with a centre diamond, fitted inside ``rect``."""
    image = artwork(DECOR_DIR, "separator_gold.png")
    if image is None:
        pygame.draw.line(surface, PALETTE["gold_dark"], rect.topleft, rect.topright, 1)
        return
    height = max(2, min(image.get_height(), rect.height))
    width = min(image.get_width(), rect.width)
    if (width, height) != image.get_size():
        image = pygame.transform.smoothscale(image, (width, height))
    surface.blit(image, (rect.centerx - width // 2, rect.centery - height // 2))
    leftover = (rect.width - width) // 2
    if leftover > 8:
        y = rect.centery
        pygame.draw.line(surface, PALETTE["gold_dark"], (rect.left, y),
                         (rect.left + leftover - 4, y), 1)
        pygame.draw.line(surface, PALETTE["gold_dark"], (rect.right - leftover + 4, y),
                         (rect.right, y), 1)


def bar(surface: pygame.Surface, rect: pygame.Rect, ratio: float,
         colour: tuple[int, int, int], segments: int = 0) -> None:
    """Framed resource bar: recessed track, filled core, gold caps and notches."""
    ratio = max(0.0, min(1.0, ratio))
    inset = 1 if rect.height < 9 else 2
    pygame.draw.rect(surface, (8, 8, 11), rect)
    inner = rect.inflate(-2 * inset, -2 * inset)
    if inner.width > 0 and inner.height > 0:
        pygame.draw.rect(surface, (26, 24, 27), inner)
        fill = pygame.Rect(inner.x, inner.y, int(inner.width * ratio), inner.height)
        if fill.width > 0:
            pygame.draw.rect(surface, colour, fill)
            pygame.draw.rect(surface, tuple(min(255, c + 46) for c in colour),
                             (fill.x, fill.y, fill.width, max(1, fill.height // 3)))
            pygame.draw.rect(surface, tuple(max(0, c - 34) for c in colour),
                             (fill.x, fill.bottom - max(1, fill.height // 4), fill.width,
                              max(1, fill.height // 4)))
    pygame.draw.rect(surface, PALETTE["gold_dark"], rect, 1)
    if segments > 1 and inner.width > segments:
        step = inner.width / segments
        for index in range(1, segments):
            x = int(inner.x + index * step)
            pygame.draw.line(surface, (12, 12, 15), (x, inner.y), (x, inner.bottom - 1), 1)


def fit_text(font: pygame.font.Font, text: str, max_width: int,
             ellipsis: str = "...") -> str:
    """Trim with an ellipsis so a line never spills past the panel that owns it."""
    if font.size(text)[0] <= max_width:
        return text
    trimmed = text
    while trimmed and font.size(trimmed + ellipsis)[0] > max_width:
        trimmed = trimmed[:-1]
    return f"{trimmed.rstrip()}{ellipsis}" if trimmed else ellipsis


def button_surface(state: str, size: tuple[int, int]) -> pygame.Surface | None:
    return sliced(BUTTON_DIR, "button_%s.png" % state, size[0], size[1], BUTTON_SLICE)


def button(surface: pygame.Surface, rect: pygame.Rect, state: str = "normal",
           alpha: int = 255) -> None:
    image = button_surface(state, rect.size)
    if image is None:
        image = button_surface("normal", rect.size)
    if image is None:
        pygame.draw.rect(surface, (30, 26, 28), rect)
        pygame.draw.rect(surface, PALETTE["gold"], rect, 2)
        return
    if alpha < 255:
        image = image.copy()
        image.set_alpha(alpha)
    surface.blit(image, rect.topleft)


@lru_cache(maxsize=48)
def _scaled_icon(name: str, size: int) -> pygame.Surface | None:
    source = artwork(ICON_DIR, "%s.png" % name)
    if source is None or size <= 0:
        return None
    if source.get_size() == (size, size):
        return source.copy()
    return pygame.transform.smoothscale(source, (size, size))


def icon(name: str, size: int = 32) -> pygame.Surface | None:
    """A UI glyph scaled to ``size``; None when the file is missing.

    Callers dim icons with ``set_alpha``, so a fresh surface is handed back even
    though the scaled artwork itself is cached.
    """
    image = _scaled_icon(name, int(size))
    return image.copy() if image is not None else None


@lru_cache(maxsize=24)
def _mask_master(kind: str) -> pygame.Surface | None:
    """The atlas-cut master when it is present, else the legacy square icon."""
    for pattern in ("mask_%s_v2.png", "mask_%s.png"):
        source = artwork(MASK_DIR, pattern % kind)
        if source is not None:
            return source
    return None


def mask_icon(kind: str, size: int = 48) -> pygame.Surface | None:
    """One of the five canonical cursed masks, or None if its art is absent.

    The masters are portrait, so they are fitted into the square slot instead of
    stretched to it: a squashed oni loses the horn spread the silhouette is read
    by. The returned surface is always ``size`` square because every caller blits
    it at a position computed from that size.
    """
    normalized = str(getattr(kind, "value", kind)).lower()
    source = _mask_master(normalized)
    if source is None or size <= 0:
        return None
    scale = min(size / source.get_width(), size / source.get_height())
    width = max(1, round(source.get_width() * scale))
    height = max(1, round(source.get_height() * scale))
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.blit(pygame.transform.smoothscale(source, (width, height)),
             ((size - width) // 2, (size - height) // 2))
    return out


@lru_cache(maxsize=24)
def _ability_master(kind: str) -> pygame.Surface | None:
    return artwork(ABILITY_DIR, "ability_%s.png" % kind)


def ability_icon(kind: str, size: int = 40) -> pygame.Surface | None:
    """One of the five atlas-cut ability seals, or None if its art is absent.

    The framed squares are near-square, so like the mask masters they are
    fitted into the slot instead of stretched to it.
    """
    normalized = str(getattr(kind, "value", kind)).lower()
    source = _ability_master(normalized)
    if source is None or size <= 0:
        return None
    scale = min(size / source.get_width(), size / source.get_height())
    width = max(1, round(source.get_width() * scale))
    height = max(1, round(source.get_height() * scale))
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.blit(pygame.transform.smoothscale(source, (width, height)),
             ((size - width) // 2, (size - height) // 2))
    return out


def mask_locked(kind: str, size: int = 48) -> pygame.Surface | None:
    """A sealed mask: dimmed, with a paper talisman laid across it."""
    icon_surface = mask_icon(kind, size)
    if icon_surface is None:
        return None
    sealed = icon_surface.copy()
    sealed.set_alpha(84)
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.blit(sealed, (0, 0))
    seal = artwork(DECOR_DIR, "seal_ofuda.png")
    if seal is not None:
        small = pygame.transform.smoothscale(seal, (max(8, size // 3), max(12, size // 2)))
        small = pygame.transform.rotate(small, -18)
        out.blit(small, small.get_rect(center=(size // 2, size // 2)))
    return out


def mask_equipped(kind: str, size: int = 48) -> pygame.Surface | None:
    """The equipped mask, ringed in gold so the choice reads at a glance."""
    icon_surface = mask_icon(kind, size)
    if icon_surface is None:
        return None
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    ring = out.get_rect().inflate(-2, -2)
    pygame.draw.rect(out, PALETTE["gold_light"], ring, 2, border_radius=6)
    out.blit(icon_surface, (0, 0))
    return out
