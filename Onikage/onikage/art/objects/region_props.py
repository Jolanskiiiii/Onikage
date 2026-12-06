"""Region-specific hand-pixelled environmental props for ONIKAGE."""
from functools import lru_cache
from pathlib import Path
import pygame

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "region_props"
V2_DIR = ASSET_DIR / "v2"

@lru_cache(maxsize=32)
def sprite(name: str) -> pygame.Surface:
    return pygame.image.load(str(ASSET_DIR / name)).convert_alpha()


@lru_cache(maxsize=192)
def prop_surface(name: str) -> pygame.Surface:
    """Load a reference-pack prop, falling back to the sheet beside ``ASSET_DIR``."""
    path = V2_DIR / name
    if path.exists():
        return pygame.image.load(str(path)).convert_alpha()
    return sprite(name)


@lru_cache(maxsize=192)
def prop_metrics(name: str) -> tuple[int, int, int]:
    """Sprite width, opaque ground line and full height, measured once per file."""
    image = prop_surface(name)
    return image.get_width(), image.get_bounding_rect().bottom, image.get_height()


# Reference-pack variants per layout slot, cut from the 32px pack sheets. Sizes are the
# native reference pixels; these props are decorative, so no collider depends on them.
PROP_VARIANTS = {
    "kagehama_village": {
        "houses": ("kagehama_house_v3.png", "kagehama_street_house_v3.png",
                   "kagehama_house_merchant_v3.png", "kagehama_street_teahouse_v3.png",
                   "kagehama_house_shop_v3.png", "kagehama_street_shrine_v3.png"),
        "trees": ("kagehama_tree_v2.png", "kagehama_tree_v2b.png", "kagehama_sakura_v2.png",
                  "kagehama_maple_v2.png", "kagehama_bamboo_v2.png"),
        "fences": ("kagehama_fence_v2.png", "kagehama_fence_v2b.png"),
        "lanterns": ("kagehama_lantern_v2.png", "kagehama_lantern_v2b.png"),
        "props": ("kagehama_stele_v2.png", "kagehama_signpost_v2.png", "kagehama_jizo_v2.png",
                  "kagehama_flowers_v2.png", "kagehama_flowers_v2b.png",
                  "kagehama_barrel_v2.png", "kagehama_crate_v2.png"),
        "landmarks": ("kagehama_torii_v2.png", "kagehama_watchtower_v2.png",
                      "kagehama_well_v2.png"),
    },
    "burning_village": {
        "houses": ("burning_village_house_v2.png", "burning_village_house_v2b.png",
                   "burning_village_house_v2c.png", "burning_village_house_v2d.png"),
        "trees": ("burning_village_tree_v2.png", "burning_village_tree_v2b.png",
                  "burning_village_tree_v2c.png"),
        "fences": ("burning_village_fence_v2.png", "burning_village_fence_v2b.png"),
        "lanterns": ("burning_village_lantern_v2.png",),
        "props": ("burning_village_banner_v2.png", "burning_village_beams_v2.png",
                  "burning_village_brazier_v2.png", "burning_village_rocks_v2.png",
                  "burning_village_smoke_v2.png", "burning_village_stump_v2.png"),
        "landmarks": ("burning_village_bonfire_v2.png", "burning_village_torii_v2.png"),
    },
    "drowned_temple": {
        "houses": ("drowned_temple_temple_v2.png", "drowned_temple_house_v2.png"),
        "trees": ("drowned_temple_coral_v2.png", "drowned_temple_coral_v2b.png",
                  "drowned_temple_coral_v2c.png", "drowned_temple_pillar_v2.png"),
        "fences": ("drowned_temple_railing_v2.png", "drowned_temple_railing_v2b.png"),
        "lanterns": ("drowned_temple_lantern_v2.png",),
    },
    "cedar_forest": {
        "houses": ("cedar_forest_shrine_v2.png",),
        "trees": ("cedar_forest_cedar_v2.png", "cedar_forest_maple_v2.png",
                  "cedar_forest_bamboo_v2.png", "cedar_forest_bush_v2.png",
                  "cedar_forest_fern_v2.png"),
        "fences": ("cedar_forest_fence_v2.png", "cedar_forest_fence_v2b.png"),
        "lanterns": ("cedar_forest_lantern_v2.png", "cedar_forest_lantern_v2b.png"),
    },
    "kurogane_castle": {
        "houses": ("kurogane_castle_wall_v2.png", "kurogane_castle_wall_v2b.png",
                   "kurogane_castle_wall_v2c.png", "kurogane_castle_wall_v2d.png"),
        "trees": ("kurogane_castle_tree_v2.png", "kurogane_castle_tree_v2b.png",
                  "kurogane_castle_tree_v2c.png"),
        "fences": ("kurogane_castle_railing_v2.png", "kurogane_castle_fence_v2.png"),
        "lanterns": ("kurogane_castle_lantern_v2.png", "kurogane_castle_lantern_v2b.png"),
    },
    "realm_between_worlds": {
        "houses": ("realm_between_worlds_house_v2.png", "realm_between_worlds_shrine_v2.png",
                   "realm_between_worlds_house_v2b.png"),
        "trees": ("realm_between_worlds_tree_v2.png", "realm_between_worlds_tree_v2b.png",
                  "realm_between_worlds_bush_v2.png", "realm_between_worlds_crystal_v2.png"),
        "fences": ("realm_between_worlds_fence_v2.png", "realm_between_worlds_fence_v2b.png"),
        "lanterns": ("realm_between_worlds_lantern_v2.png",
                     "realm_between_worlds_lantern_v2b.png"),
    },
}

LEGACY_PROP_NAMES = {
    "houses": "{region}_house.png",
    "trees": "{region}_tree.png",
    "fences": "kagehama_fence.png",
    "lanterns": "kagehama_lantern.png",
    "props": "{region}_tree.png",
    "landmarks": "{region}_house.png",
}

# Every layout slot names its own sprite so a route redesign can be re-dressed without
# the variant cycle silently repainting a different silhouette over a cleared path.
# Houses and landmarks are painted where no route tile falls, tall props may let a
# canopy hang over a path but their plinth must stand on turf, and fences are anchored
# from their top-left corner.
REGION_LAYOUTS = {
    "kagehama_village": {
        # Kagehama's eight homes are collider lots painted by draw_village_building,
        # not scenery, so the houses slot stays empty and the pack's homes are wired
        # through VillageWorld.HOUSE_SPRITES instead.
        "houses": [],
        "trees": [
            ("kagehama_bamboo_v2.png", 1813, 1600),
        ],
        # The settlement's four property-line fences keep their lots and only change
        # art, so the village still reads as parcelled ground.
        "fences": [
            ("kagehama_fence_v2.png", 350, 430),
            ("kagehama_fence_v2b.png", 1040, 430),
            ("kagehama_fence_v2.png", 330, 790),
            ("kagehama_fence_v2b.png", 1450, 790),
        ],
        "lanterns": [
            ("kagehama_lantern_v2.png", 1710, 416),
            ("kagehama_lantern_v2b.png", 1349, 384),
        ],
        "props": [
            ("kagehama_stele_v2.png", 40, 448),
            ("kagehama_signpost_v2.png", 1037, 1024),
            ("kagehama_jizo_v2.png", 1828, 1152),
            ("kagehama_flowers_v2.png", 1417, 1888),
            ("kagehama_barrel_v2.png", 675, 800),
            ("kagehama_flowers_v2b.png", 2477, 448),
            ("kagehama_crate_v2.png", 542, 1760),
        ],
        "landmarks": [
            ("kagehama_watchtower_v2.png", 2597, 1120),
            ("kagehama_well_v2.png", 1811, 384),
        ],
    },
    "burning_village": {
        "houses": [
            ("burning_village_house_v2.png", 2530, 1660),
            ("burning_village_house_v2b.png", 1250, 1650),
            ("burning_village_house_v2c.png", 740, 1650),
            ("burning_village_house_v2d.png", 2400, 1040),
            ("burning_village_house_v2.png", 1940, 950),
        ],
        "trees": [
            ("burning_village_tree_v2.png", 170, 410),
            ("burning_village_tree_v2b.png", 470, 820),
            ("burning_village_tree_v2c.png", 1480, 330),
            ("burning_village_tree_v2.png", 1930, 730),
            ("burning_village_tree_v2b.png", 1970, 1800),
            ("burning_village_tree_v2c.png", 580, 1800),
            ("burning_village_tree_v2.png", 1690, 1810),
            ("burning_village_tree_v2b.png", 1440, 1650),
            ("burning_village_tree_v2c.png", 2370, 1800),
            ("burning_village_tree_v2.png", 2470, 720),
            ("burning_village_tree_v2b.png", 1020, 1800),
            ("burning_village_tree_v2c.png", 1300, 1820),
            ("burning_village_tree_v2.png", 2050, 1470),
            ("burning_village_tree_v2b.png", 1570, 1430),
            ("burning_village_tree_v2c.png", 1140, 1440),
            ("burning_village_tree_v2.png", 360, 1840),
            ("burning_village_tree_v2b.png", 2330, 1150),
        ],
        "fences": [
            ("burning_village_fence_v2.png", 480, 740),
            ("burning_village_fence_v2b.png", 1300, 260),
            ("burning_village_fence_v2.png", 1040, 1800),
            ("burning_village_fence_v2b.png", 2310, 1800),
            ("burning_village_fence_v2.png", 1940, 1820),
            ("burning_village_fence_v2b.png", 2300, 820),
            ("burning_village_fence_v2.png", 680, 1800),
            ("burning_village_fence_v2b.png", 1470, 1800),
        ],
        "lanterns": [
            ("burning_village_lantern_v2.png", 600, 470),
            ("burning_village_lantern_v2.png", 1240, 740),
            ("burning_village_lantern_v2.png", 460, 1820),
            ("burning_village_lantern_v2.png", 2540, 1800),
            ("burning_village_lantern_v2.png", 2170, 1800),
            ("burning_village_lantern_v2.png", 2340, 1640),
            ("burning_village_lantern_v2.png", 2060, 730),
            ("burning_village_lantern_v2.png", 1800, 1800),
            ("burning_village_lantern_v2.png", 860, 1800),
            ("burning_village_lantern_v2.png", 2330, 720),
            ("burning_village_lantern_v2.png", 1540, 1800),
        ],
        "props": [
            ("burning_village_banner_v2.png", 1550, 1640),
            ("burning_village_beams_v2.png", 1880, 1430),
            ("burning_village_brazier_v2.png", 580, 1650),
            ("burning_village_rocks_v2.png", 840, 1430),
            ("burning_village_smoke_v2.png", 330, 1480),
            ("burning_village_stump_v2.png", 2070, 1660),
            ("burning_village_banner_v2.png", 2070, 1110),
            ("burning_village_beams_v2.png", 2360, 820),
            ("burning_village_brazier_v2.png", 1090, 1650),
            ("burning_village_rocks_v2.png", 2620, 700),
            ("burning_village_smoke_v2.png", 2420, 1450),
            ("burning_village_stump_v2.png", 1710, 1850),
            ("burning_village_banner_v2.png", 1830, 1180),
            ("burning_village_beams_v2.png", 1250, 1510),
            ("burning_village_brazier_v2.png", 1830, 780),
            ("burning_village_rocks_v2.png", 2460, 1150),
            ("burning_village_smoke_v2.png", 1440, 1420),
            ("burning_village_stump_v2.png", 2620, 1740),
            ("burning_village_banner_v2.png", 340, 1730),
            ("burning_village_beams_v2.png", 2550, 890),
        ],
        "landmarks": [
            ("burning_village_bonfire_v2.png", 1990, 1260),
            ("burning_village_torii_v2.png", 1900, 1630),
            ("burning_village_bonfire_v2.png", 1910, 1080),
        ],
    },
    "drowned_temple": {
        "houses": [
            ("drowned_temple_temple_v2.png", 300, 250),
            ("drowned_temple_house_v2.png", 1320, 260),
        ],
        "trees": [
            ("drowned_temple_coral_v2.png", 190, 430),
            ("drowned_temple_coral_v2b.png", 1480, 430),
            ("drowned_temple_coral_v2c.png", 300, 900),
            ("drowned_temple_water_v2.png", 620, 700),
        ],
        "fences": [
            ("drowned_temple_railing_v2.png", 260, 760),
            ("drowned_temple_railing_v2b.png", 1450, 760),
        ],
        "lanterns": [
            ("drowned_temple_lantern_v2.png", 560, 470),
            ("drowned_temple_lantern_v2.png", 1220, 470),
        ],
        "props": [
            ("drowned_temple_bell_v2.png", 900, 1312),
            ("drowned_temple_buddha_v2.png", 1367, 480),
            ("drowned_temple_fox_v2.png", 1898, 512),
            ("drowned_temple_fox_v2b.png", 41, 480),
            ("drowned_temple_splash_v2.png", 573, 800),
            ("drowned_temple_pagoda_v2.png", 1248, 1216),
            ("drowned_temple_pillar_v2.png", 1160, 300),
            ("drowned_temple_pillar_v2b.png", 1247, 832),
        ],
        "landmarks": [
            ("drowned_temple_range_v2.png", 940, 305),
            ("drowned_temple_shrine_gate_v2.png", 2077, 928),
            ("drowned_temple_well_v2.png", 72, 896),
        ],
    },
    "cedar_forest": {
        "houses": [
            ("cedar_forest_shrine_v2.png", 170, 250),
            ("cedar_forest_shrine_v2.png", 1740, 888),
        ],
        "trees": [
            ("cedar_forest_cedar_v2.png", 180, 360),
            ("cedar_forest_maple_v2.png", 540, 280),
            ("cedar_forest_bamboo_v2.png", 590, 740),
            ("cedar_forest_bush_v2.png", 920, 260),
            ("cedar_forest_fern_v2.png", 1350, 390),
            ("cedar_forest_cedar_v2.png", 1570, 760),
            ("cedar_forest_maple_v2.png", 600, 900),
            ("cedar_forest_grove_v2.png", 2085, 896),
        ],
        "fences": [
            ("cedar_forest_fence_v2.png", 520, 730),
            ("cedar_forest_fence_v2b.png", 1320, 450),
        ],
        "lanterns": [
            ("cedar_forest_lantern_v2.png", 650, 450),
            ("cedar_forest_lantern_v2b.png", 1270, 680),
        ],
        "props": [
            ("cedar_forest_rocks_v2.png", 1098, 416),
            ("cedar_forest_jizo_v2.png", 1044, 1184),
            ("cedar_forest_logs_v2.png", 529, 416),
            ("cedar_forest_gravestone_v2.png", 1485, 896),
            ("cedar_forest_banner_v2.png", 33, 480),
            ("cedar_forest_stump_v2.png", 1912, 576),
            ("cedar_forest_berry_v2.png", 1143, 800),
        ],
        "landmarks": [
            ("cedar_forest_bridge_v2.png", 114, 896),
        ],
    },
    "kurogane_castle": {
        "houses": [
            ("kurogane_castle_wall_v2.png", 180, 250),
            ("kurogane_castle_wall_v2b.png", 1320, 250),
            ("kurogane_castle_wall_v2c.png", 1100, 1024),
            ("kurogane_castle_wall_v2d.png", 595, 288),
        ],
        "trees": [
            ("kurogane_castle_tree_v2.png", 160, 440),
            ("kurogane_castle_tree_v2b.png", 1510, 430),
            ("kurogane_castle_tree_v2c.png", 480, 400),
        ],
        "fences": [
            ("kurogane_castle_railing_v2.png", 400, 740),
            ("kurogane_castle_fence_v2.png", 1420, 740),
        ],
        "lanterns": [
            ("kurogane_castle_lantern_v2.png", 500, 470),
            ("kurogane_castle_lantern_v2b.png", 1150, 440),
        ],
        "props": [
            ("kurogane_castle_warrior_v2.png", 938, 1120),
            ("kurogane_castle_lion_v2.png", 45, 480),
            ("kurogane_castle_lion_v2b.png", 1255, 310),
            ("kurogane_castle_banner_v2.png", 1893, 672),
            ("kurogane_castle_barrels_v2.png", 1494, 864),
            ("kurogane_castle_spears_v2.png", 1378, 352),
            ("kurogane_castle_brazier_v2.png", 452, 864),
        ],
        "landmarks": [
            ("kurogane_castle_keep_v2.png", 975, 290),
            ("kurogane_castle_roofline_v2.png", 220, 160),
            ("kurogane_castle_gatehouse_v3.png", 2032, 960),
            ("kurogane_castle_gate_v2.png", 171, 928),
            ("kurogane_castle_watchtower_v2.png", 1922, 512),
        ],
    },
    "realm_between_worlds": {
        "houses": [
            ("realm_between_worlds_house_v2.png", 180, 250),
            ("realm_between_worlds_shrine_v2.png", 832, 768),
            ("realm_between_worlds_house_v2b.png", 1492, 384),
        ],
        "trees": [
            ("realm_between_worlds_tree_v2.png", 180, 400),
            ("realm_between_worlds_tree_v2b.png", 600, 830),
            ("realm_between_worlds_bush_v2.png", 1660, 400),
            ("realm_between_worlds_crystal_v2.png", 1600, 820),
            ("realm_between_worlds_island_v2.png", 890, 150),
            ("realm_between_worlds_island_v2b.png", 1660, 190),
            ("realm_between_worlds_island_v2c.png", 400, 930),
        ],
        "fences": [
            ("realm_between_worlds_fence_v2.png", 520, 720),
            ("realm_between_worlds_fence_v2b.png", 1240, 310),
        ],
        "lanterns": [
            ("realm_between_worlds_lantern_v2.png", 740, 410),
            ("realm_between_worlds_lantern_v2b.png", 1240, 650),
        ],
        "props": [
            ("realm_between_worlds_rubble_v2.png", 1415, 896),
            ("realm_between_worlds_brazier_v2.png", 1905, 608),
            ("realm_between_worlds_flowers_v2.png", 58, 480),
            ("realm_between_worlds_pillar_v2.png", 476, 896),
        ],
        "landmarks": [
            ("realm_between_worlds_temple_v2.png", 2171, 1024),
            ("realm_between_worlds_nightfall_v2.png", 1240, 256),
            ("realm_between_worlds_portal_v2.png", 883, 320),
            ("realm_between_worlds_torii_v2b.png", 115, 928),
            ("realm_between_worlds_bridge_v2.png", 1012, 1184),
            ("realm_between_worlds_arch_v2.png", 469, 416),
        ],
    },
}

PROP_KINDS = ("houses", "trees", "fences", "lanterns", "props", "landmarks")
# Kinds whose painted pixels must keep the whole route clear, versus the tall
# dressing that may overhang a path as long as its plinth stands on turf.
FULL_CLEAR = ("houses", "fences", "landmarks", "props")
BASE_CLEAR = ("trees", "lanterns")


@lru_cache(maxsize=1024)
def _resolved_name(region: str, kind: str, name: str) -> str:
    """Pack sprite actually available, settled once so drawing never re-stats the disk."""
    if (V2_DIR / name).exists() or (ASSET_DIR / name).exists():
        return name
    return LEGACY_PROP_NAMES[kind].format(region=region)


def layout_entry(region: str, kind: str, index: int) -> tuple[str, int, int]:
    """Resolve a layout slot to the sprite actually painted there."""
    name, x, y = REGION_LAYOUTS[region][kind][index]
    return _resolved_name(region, kind, name), x, y


def prop_name(region: str, kind: str, index: int) -> str:
    """Deterministic variant pick that degrades to the legacy sheet when v2 is absent."""
    return layout_entry(region, kind, index)[0]


SLOT_KINDS = {"region_house": "houses", "region_tree": "trees", "region_fence": "fences",
              "region_lantern": "lanterns", "region_prop": "props",
              "region_landmark": "landmarks"}


def grounded_origin(
    name: str,
    x: int,
    y: int,
    camera: pygame.Vector2,
) -> tuple[int, int]:
    """Screen top-left that puts a sprite's opaque ground line on the world anchor."""
    width, ground, _height = prop_metrics(name)
    return x - round(camera.x) - width // 2, y - round(camera.y) - ground


def blit_grounded(
    surface: pygame.Surface,
    name: str,
    x: int,
    y: int,
    camera: pygame.Vector2,
    flip: bool = False,
) -> None:
    """Paint a reference prop bottom-centred on a world anchor."""
    image = prop_surface(name)
    if flip:
        image = pygame.transform.flip(image, True, False)
    surface.blit(image, grounded_origin(name, x, y, camera))


# The v2 manifest documents every pack prop as anchored through this name.
_grounded_origin = grounded_origin


def prop_rect(kind: str, name: str, x: int, y: int) -> pygame.Rect:
    """World rectangle a layout slot paints, in the same space the renderer blits into."""
    width, ground, height = prop_metrics(name)
    if kind == "fences":
        return pygame.Rect(x, y, width, height)
    return pygame.Rect(x - width // 2, y - ground, width, height)


def prop_base(kind: str, name: str, x: int, y: int, depth: int = 8) -> pygame.Rect:
    """Ground strip a prop actually stands on, used to keep plinths off the routes."""
    bounds = prop_rect(kind, name, x, y)
    return pygame.Rect(bounds.x, bounds.bottom - depth, bounds.width, depth)


def region_depth_entries(region: str, view: pygame.Rect) -> list[tuple[int, int, str, object]]:
    data = REGION_LAYOUTS.get(region)
    if not data:
        return []
    entries: list[tuple[int, int, str, object]] = []
    for slot, kind in SLOT_KINDS.items():
        for index in range(len(data.get(kind, ()))):
            name, x, y = layout_entry(region, kind, index)
            if kind == "fences":
                bounds = prop_rect(kind, name, x, y)
                if not bounds.colliderect(view):
                    continue
                entries.append((y + bounds.height, x, slot, (name, x, y, False)))
                continue
            if not prop_rect(kind, name, x, y).colliderect(view):
                continue
            entries.append((y, x, slot, (name, x, y, kind == "trees" and index % 2 == 1)))
    return entries


def draw_region_prop(
    surface: pygame.Surface,
    kind: str,
    payload: object,
    camera: pygame.Vector2,
) -> None:
    name, x, y, flip = payload
    if kind == "region_fence":
        surface.blit(prop_surface(name), (x - round(camera.x), y - round(camera.y)))
        return
    blit_grounded(surface, name, x, y, camera, flip)
