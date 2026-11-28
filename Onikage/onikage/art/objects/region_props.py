"""Region-specific hand-pixelled environmental props for ONIKAGE."""
from functools import lru_cache
from pathlib import Path
import pygame

ASSET_DIR = Path(__file__).resolve().parents[1] / "assets" / "region_props"

@lru_cache(maxsize=32)
def sprite(name: str) -> pygame.Surface:
    return pygame.image.load(str(ASSET_DIR / name)).convert_alpha()

REGION_LAYOUTS = {
    "burning_village": {
        "houses": [(450, 760), (1250, 760)],
        "trees": [(170, 410), (470, 820), (1480, 330), (1640, 850)],
        "fences": [(480, 740), (1300, 260)],
        "lanterns": [(600, 470), (1240, 740)],
    },
    "drowned_temple": {
        "houses": [(300, 250), (1320, 260)],
        "trees": [(190, 430), (1480, 430), (300, 900)],
        "fences": [(260, 760), (1450, 760)],
        "lanterns": [(560, 470), (1220, 470)],
    },
    "cedar_forest": {
        "houses": [(170, 250), (1420, 760)],
        "trees": [(180, 360), (540, 280), (590, 740), (920, 260),
                  (1350, 390), (1570, 760), (600, 900)],
        "fences": [(560, 730), (1320, 450)],
        "lanterns": [(650, 450), (1270, 680)],
    },
    "kurogane_castle": {
        "houses": [(180, 250), (1320, 250), (1100, 960)],
        "trees": [(160, 440), (1510, 430), (480, 400)],
        "fences": [(430, 740), (1420, 740)],
        "lanterns": [(500, 470), (1150, 440)],
    },
    "realm_between_worlds": {
        "houses": [(180, 250), (760, 760)],
        "trees": [(180, 400), (600, 830), (1660, 400), (1600, 820)],
        "fences": [(520, 720), (1240, 310)],
        "lanterns": [(740, 410), (1240, 650)],
    },
}


def _grounded_origin(
    image: pygame.Surface,
    x: int,
    y: int,
    camera: pygame.Vector2,
) -> tuple[int, int]:
    return (
        x - round(camera.x) - image.get_width() // 2,
        y - round(camera.y) - image.get_bounding_rect().bottom,
    )


def region_depth_entries(region: str, view: pygame.Rect) -> list[tuple[int, int, str, object]]:
    data = REGION_LAYOUTS.get(region)
    if not data:
        return []
    entries: list[tuple[int, int, str, object]] = []
    for x, y in data["houses"]:
        image = sprite(f"{region}_house.png")
        bounds = image.get_rect()
        bounds.topleft = (x - image.get_width() // 2,
                          y - image.get_bounding_rect().bottom)
        if bounds.colliderect(view):
            entries.append((y, x, "region_house", (f"{region}_house.png", x, y, False)))
    for index, (x, y) in enumerate(data["trees"]):
        name = f"{region}_tree.png"
        image = sprite(name)
        flip = index % 2 == 1
        bounds = image.get_rect()
        bounds.topleft = (x - image.get_width() // 2,
                          y - image.get_bounding_rect().bottom)
        if bounds.colliderect(view):
            entries.append((y, x, "region_tree", (name, x, y, flip)))
    for x, y in data["fences"]:
        image = sprite("kagehama_fence.png")
        bounds = image.get_rect().move(x, y)
        if bounds.colliderect(view):
            flip = region in ("burning_village", "kurogane_castle")
            entries.append((y + image.get_bounding_rect().bottom, x, "region_fence",
                            ("kagehama_fence.png", x, y, flip)))
    for x, y in data["lanterns"]:
        image = sprite("kagehama_lantern.png")
        bounds = image.get_rect()
        bounds.topleft = (x - image.get_width() // 2,
                          y - image.get_bounding_rect().bottom)
        if bounds.colliderect(view):
            entries.append((y, x, "region_lantern", ("kagehama_lantern.png", x, y, False)))
    return entries


def draw_region_prop(
    surface: pygame.Surface,
    kind: str,
    payload: object,
    camera: pygame.Vector2,
) -> None:
    name, x, y, flip = payload
    image = sprite(name)
    if flip:
        image = pygame.transform.flip(image, True, False)
    if kind == "region_fence":
        origin = (x - round(camera.x), y - round(camera.y))
    else:
        origin = _grounded_origin(image, x, y, camera)
    surface.blit(image, origin)
