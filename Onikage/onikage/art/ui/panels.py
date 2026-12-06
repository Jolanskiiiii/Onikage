"""Reusable frame, portrait, and item-icon surfaces for the game UI.

Frames and icons now come from the sliced asset pack in `theme`; the procedural
painters that used to be the only source are kept as fallbacks so a missing PNG
degrades the look instead of raising.
"""

from functools import lru_cache

import pygame

from onikage.art.ui import theme

DEFAULT_FILL = (18, 19, 23)
DEFAULT_BORDER = (164, 125, 75)
_ITEM_ICON_NAMES = {
    "katana": "katana",
    "ration": "ration",
    "mask": "mask",
    "shrine": "shrine",
    "weapon": "weapon",
    "health": "health",
    "stamina": "stamina",
    "experience": "experience",
    "energy": "energy",
    "level": "level",
    "quest": "quest",
    "talk": "talk",
    "inventory": "inventory",
    "interaction": "interaction",
    "scroll": "scroll",
    "gear": "gear",
    "torii": "torii",
    "book": "book",
    "power": "power",
    "material": "material",
    "equipment": "equipment",
    "consumable": "consumable",
}


def draw_frame(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: tuple[int, int, int] = DEFAULT_FILL,
    border: tuple[int, int, int] = DEFAULT_BORDER,
    variant: str = "main",
    motif: str | None = None,
) -> None:
    """Draw the shared lacquered panel, tinted and edged to suit its screen."""
    theme.panel(surface, rect, variant, motif)
    if fill != DEFAULT_FILL:
        wash = pygame.Surface(rect.size, pygame.SRCALPHA)
        wash.fill(fill)
        wash.set_alpha(112)
        surface.blit(wash, rect.topleft)
    if border != DEFAULT_BORDER:
        pygame.draw.rect(surface, border, rect, 1)


def panel(surface: pygame.Surface, rect: pygame.Rect, variant: str = "main",
          motif: str | None = None) -> None:
    """Draw a themed panel without recolouring it."""
    theme.panel(surface, rect, variant, motif)


@lru_cache(maxsize=10)
def _mask_icon_base(kind: str, size: int) -> pygame.Surface:
    """Create a crisp, mask-specific icon matching the five canonical masks."""
    size = max(16, int(size))
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    palettes = {
        "wrath": ((116, 39, 34), (230, 111, 57), (244, 190, 112)),
        "grief": ((47, 73, 91), (119, 164, 184), (207, 226, 226)),
        "fear": ((34, 69, 55), (88, 145, 105), (185, 216, 151)),
        "pride": ((111, 82, 39), (190, 151, 75), (242, 218, 154)),
        "deception": ((72, 48, 91), (147, 104, 177), (218, 188, 235)),
    }
    base, accent, highlight = palettes.get(kind, palettes["wrath"])
    cx = size // 2
    # The common silhouette keeps all five icons visually related.
    shell = [
        (cx, int(size * .06)), (int(size * .82), int(size * .20)),
        (int(size * .76), int(size * .77)), (cx, int(size * .96)),
        (int(size * .24), int(size * .77)), (int(size * .18), int(size * .20)),
    ]
    pygame.draw.polygon(surface, (12, 12, 15), [(x + 1, y + 1) for x, y in shell])
    pygame.draw.polygon(surface, base, shell)
    pygame.draw.polygon(surface, accent, [
        (cx, int(size * .15)), (int(size * .72), int(size * .25)),
        (int(size * .67), int(size * .70)), (cx, int(size * .85)),
        (int(size * .33), int(size * .70)), (int(size * .28), int(size * .25)),
    ])
    # Eye cuts and central ridge.
    eye_y = int(size * .43)
    eye_w = max(2, size // 7)
    pygame.draw.polygon(surface, (13, 14, 17), [
        (int(size * .27), eye_y), (int(size * .46), eye_y - 2),
        (int(size * .43), eye_y + eye_w), (int(size * .29), eye_y + eye_w),
    ])
    pygame.draw.polygon(surface, (13, 14, 17), [
        (int(size * .73), eye_y), (int(size * .54), eye_y - 2),
        (int(size * .57), eye_y + eye_w), (int(size * .71), eye_y + eye_w),
    ])
    pygame.draw.line(surface, highlight, (cx, int(size * .27)), (cx, int(size * .68)), max(1, size // 16))
    pygame.draw.line(surface, highlight, (int(size * .36), int(size * .75)), (cx, int(size * .82)), 1)
    pygame.draw.line(surface, highlight, (int(size * .64), int(size * .75)), (cx, int(size * .82)), 1)
    if kind == "wrath":
        pygame.draw.polygon(surface, highlight, [(int(size*.22), int(size*.23)), (int(size*.08), int(size*.02)), (int(size*.37), int(size*.20))])
        pygame.draw.polygon(surface, highlight, [(int(size*.78), int(size*.23)), (int(size*.92), int(size*.02)), (int(size*.63), int(size*.20))])
    elif kind == "grief":
        pygame.draw.circle(surface, highlight, (int(size*.78), int(size*.72)), max(1, size//12))
    elif kind == "fear":
        pygame.draw.line(surface, highlight, (int(size*.18), int(size*.30)), (int(size*.08), int(size*.52)), 1)
        pygame.draw.line(surface, highlight, (int(size*.82), int(size*.30)), (int(size*.92), int(size*.52)), 1)
    elif kind == "pride":
        pygame.draw.line(surface, highlight, (cx, int(size*.08)), (cx, int(size*.20)), 2)
    elif kind == "deception":
        pygame.draw.circle(surface, highlight, (cx, int(size*.75)), max(1, size//14), 1)
    return surface


def mask_icon(kind: str, size: int = 48) -> pygame.Surface:
    """Return a mask-specific icon for the canonical Five Masks."""
    normalized = str(getattr(kind, "value", kind)).lower()
    image = theme.mask_icon(normalized, int(size))
    if image is not None:
        return image
    return _mask_icon_base(normalized, int(size)).copy()


def mask_slot_icon(kind: str, size: int, equipped: bool = False,
                   locked: bool = False) -> pygame.Surface:
    """Icon for one mask slot, with the equipped and sealed states drawn in."""
    normalized = str(getattr(kind, "value", kind)).lower()
    if locked:
        image = theme.mask_locked(normalized, int(size))
        if image is not None:
            return image
    elif equipped:
        image = theme.mask_equipped(normalized, int(size))
        if image is not None:
            return image
    return mask_icon(normalized, size)


def ability_icon(kind: str, size: int = 40, locked: bool = False) -> pygame.Surface | None:
    """The mask's atlas-cut ability seal; dimmed when the mask is still sealed.

    Returns None when the art is missing so callers keep their text-only look.
    """
    normalized = str(getattr(kind, "value", kind)).lower()
    image = theme.ability_icon(normalized, int(size))
    if image is None:
        return None
    if locked:
        image.set_alpha(84)
    return image


@lru_cache(maxsize=1)
def hana_portrait() -> pygame.Surface:
    portrait = pygame.Surface((32, 32), pygame.SRCALPHA)
    portrait.fill((46, 42, 39))
    pygame.draw.rect(portrait, (124, 92, 61), (2, 2, 28, 28))
    pygame.draw.rect(portrait, (69, 88, 82), (4, 4, 24, 24))
    pygame.draw.rect(portrait, (39, 32, 31), (8, 5, 16, 13))
    pygame.draw.rect(portrait, (25, 24, 28), (7, 6, 18, 11))
    pygame.draw.rect(portrait, (189, 145, 107), (10, 10, 12, 10))
    pygame.draw.rect(portrait, (204, 163, 119), (11, 10, 10, 8))
    pygame.draw.rect(portrait, (25, 23, 25), (10, 8, 12, 3))
    pygame.draw.rect(portrait, (184, 51, 52), (9, 7, 14, 2))
    pygame.draw.rect(portrait, (30, 27, 30), (13, 14, 2, 1))
    pygame.draw.rect(portrait, (30, 27, 30), (18, 14, 2, 1))
    pygame.draw.rect(portrait, (108, 48, 50), (7, 20, 18, 10))
    pygame.draw.polygon(portrait, (158, 66, 59), [(7, 21), (16, 18), (25, 21), (23, 29), (9, 29)])
    pygame.draw.line(portrait, (213, 173, 104), (16, 20), (16, 29), 1)
    pygame.draw.rect(portrait, (222, 182, 111), (23, 20, 2, 2))
    return pygame.transform.scale(portrait, (64, 64))


@lru_cache(maxsize=24)
def _item_icon_base(kind: str) -> pygame.Surface:
    icon = pygame.Surface((48, 48), pygame.SRCALPHA)
    pygame.draw.rect(icon, (22, 23, 27), (1, 1, 46, 46))
    pygame.draw.rect(icon, (118, 91, 60), (2, 2, 44, 44), 1)

    if kind == "katana":
        pygame.draw.line(icon, (36, 35, 38), (11, 38), (36, 8), 6)
        pygame.draw.line(icon, (179, 197, 194), (13, 36), (36, 8), 3)
        pygame.draw.line(icon, (230, 229, 208), (14, 34), (34, 9), 1)
        pygame.draw.line(icon, (151, 46, 46), (8, 40), (15, 33), 4)
        pygame.draw.line(icon, (218, 179, 105), (12, 32), (18, 36), 2)
    elif kind == "ration":
        pygame.draw.rect(icon, (87, 60, 42), (10, 11, 28, 30))
        pygame.draw.rect(icon, (152, 105, 63), (12, 14, 24, 25))
        pygame.draw.rect(icon, (190, 145, 83), (14, 12, 20, 4))
        pygame.draw.rect(icon, (122, 53, 46), (19, 20, 10, 10))
        pygame.draw.rect(icon, (220, 187, 120), (22, 22, 4, 6))
        pygame.draw.rect(icon, (225, 203, 148), (17, 33, 14, 2))
    elif kind == "mask":
        pygame.draw.polygon(icon, (30, 36, 42), [(8, 13), (15, 7), (33, 7), (40, 14), (36, 36), (24, 43), (12, 36)])
        pygame.draw.polygon(icon, (124, 54, 48), [(12, 15), (17, 10), (31, 10), (36, 15), (33, 33), (24, 39), (15, 33)])
        pygame.draw.polygon(icon, (28, 29, 34), [(14, 20), (20, 18), (22, 24), (18, 27)])
        pygame.draw.polygon(icon, (28, 29, 34), [(26, 24), (28, 18), (34, 20), (30, 27)])
        pygame.draw.polygon(icon, (203, 166, 106), [(8, 13), (13, 8), (15, 15)])
        pygame.draw.polygon(icon, (203, 166, 106), [(33, 15), (37, 8), (40, 14)])
    else:
        pygame.draw.polygon(icon, (48, 37, 35), [(6, 15), (24, 8), (42, 15), (38, 20), (10, 20)])
        pygame.draw.rect(icon, (128, 45, 45), (11, 20, 5, 23))
        pygame.draw.rect(icon, (128, 45, 45), (32, 20, 5, 23))
        pygame.draw.rect(icon, (170, 61, 52), (7, 18, 34, 4))
        pygame.draw.line(icon, (215, 136, 90), (13, 23), (13, 39), 1)
        pygame.draw.line(icon, (215, 136, 90), (34, 23), (34, 39), 1)
    return icon


def item_icon(kind: str, size: int = 48) -> pygame.Surface:
    """Themed glyph when the pack has one, procedural painter when it does not."""
    image = ui_icon(kind, size)
    if image is not None:
        return image
    base = _item_icon_base(kind)
    if size == 48:
        return base.copy()
    return pygame.transform.smoothscale(base, (size, size))


def ui_icon(name: str, size: int = 24) -> pygame.Surface | None:
    """Themed glyph from the icon pack, or None when the caller must fall back."""
    return theme.icon(_ITEM_ICON_NAMES.get(name, name), size)
