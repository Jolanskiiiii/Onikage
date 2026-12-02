"""Regression checks for the supplied ONIKAGE asset extraction and loaders."""

from collections import deque
import os
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from onikage.art.characters.npc_sprites import (
    DIRECTIONS,
    FRAME_COUNT,
    FRAME_SIZE,
    NPC_IDS,
    PORTRAIT_IDS,
    npc_frame,
    portrait_frame,
)
from onikage.art.enemies.common_enemy_sprites import (
    ENEMY_IDS,
    common_enemy_frame,
)
from onikage.art.enemies.pack_enemy_sprites import (
    PACK_ENEMY_IDS,
    pack_enemy_frame,
)


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "onikage" / "art"
CHARACTERS = ART / "characters"
ENEMIES = ART / "enemies"
SHEET_NAMES = ("jin", "masanori", "yurei")


def is_near_white(pixel: tuple[int, int, int, int]) -> bool:
    red, green, blue, alpha = pixel
    return (
        alpha >= 250
        and min(red, green, blue) >= 240
        and max(red, green, blue) - min(red, green, blue) <= 8
    )


def has_border_connected_near_white(surface: pygame.Surface) -> bool:
    """Return whether extraction residue connects to any image border."""
    width, height = surface.get_size()
    pixels = pygame.image.tobytes(surface, "RGBA")
    queue = deque()
    seen = bytearray(width * height)
    for x in range(width):
        for index in (x, (height - 1) * width + x):
            offset = index * 4
            if is_near_white(tuple(pixels[offset : offset + 4])):
                seen[index] = 1
                queue.append(index)
    for y in range(height):
        for index in (y * width, y * width + width - 1):
            offset = index * 4
            if is_near_white(tuple(pixels[offset : offset + 4])):
                seen[index] = 1
                queue.append(index)
    while queue:
        index = queue.popleft()
        x, y = index % width, index // width
        for next_y in range(max(0, y - 1), min(height, y + 2)):
            for next_x in range(max(0, x - 1), min(width, x + 2)):
                next_index = next_y * width + next_x
                if seen[next_index]:
                    continue
                offset = next_index * 4
                if is_near_white(tuple(pixels[offset : offset + 4])):
                    seen[next_index] = 1
                    queue.append(next_index)
    return bool(queue)


def alpha_signature(surface: pygame.Surface) -> tuple:
    bounds = surface.get_bounding_rect()
    crop = surface.subsurface(bounds)
    mask = bytes(1 if crop.get_at((x, y)).a > 16 else 0 for y in range(crop.get_height()) for x in range(crop.get_width()))
    return crop.get_size(), mask


class SuppliedAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.display.quit()

    def assert_opaque_content(self, surface: pygame.Surface) -> None:
        bounds = surface.get_bounding_rect()
        self.assertGreater(bounds.width, 0)
        self.assertGreater(bounds.height, 0)

    def test_npc_sheet_files_and_grid(self) -> None:
        self.assertEqual(NPC_IDS, ("hana", "jin", "masanori", "yurei"))
        self.assertEqual(DIRECTIONS, ("down", "left", "right", "up"))
        self.assertEqual(FRAME_SIZE, (35, 54))
        self.assertEqual(FRAME_COUNT, 3)
        for name in SHEET_NAMES:
            with self.subTest(name=name):
                path = CHARACTERS / f"{name}_sheet.png"
                self.assertTrue(path.is_file(), path)
                sheet = pygame.image.load(str(path))
                self.assertEqual(sheet.get_size(), (105, 216))
                for row in range(4):
                    for column in range(3):
                        cell = sheet.subsurface(
                            pygame.Rect(column * 35, row * 54, 35, 54)
                        )
                        self.assert_opaque_content(cell)
                        self.assertFalse(has_border_connected_near_white(cell))

    def test_each_supplied_sheet_has_three_distinct_walk_frames(self) -> None:
        for name in SHEET_NAMES:
            sheet = pygame.image.load(str(CHARACTERS / f"{name}_sheet.png"))
            for row, direction in enumerate(DIRECTIONS):
                frames = [
                    pygame.image.tobytes(
                        sheet.subsurface(pygame.Rect(column * 35, row * 54, 35, 54)),
                        "RGBA",
                    )
                    for column in range(3)
                ]
                with self.subTest(name=name, direction=direction):
                    self.assertEqual(len(set(frames)), 3)

    def test_npc_direction_rows_match_left_right_back_layout(self) -> None:
        skin = {
            "jin": (225, 181, 137),
            "masanori": (221, 172, 126),
            "yurei": (239, 207, 190),
        }
        for name in SHEET_NAMES:
            with self.subTest(name=name):

                def face_center(direction: str, frame: int) -> float:
                    cell = npc_frame(name, direction, frame)
                    positions = []
                    target = skin[name]
                    for y in range(30):
                        for x in range(cell.get_width()):
                            pixel = cell.get_at((x, y))
                            if (
                                abs(pixel.r - target[0]) < 30
                                and abs(pixel.g - target[1]) < 30
                                and abs(pixel.b - target[2]) < 30
                            ):
                                positions.append(x)
                    return sum(positions) / len(positions) if positions else 0.0

                def face_pixels(direction: str, frame: int) -> int:
                    cell = npc_frame(name, direction, frame)
                    target = skin[name]
                    return sum(
                        1
                        for y in range(30)
                        for x in range(cell.get_width())
                        if abs(cell.get_at((x, y)).r - target[0]) < 30
                        and abs(cell.get_at((x, y)).g - target[1]) < 30
                        and abs(cell.get_at((x, y)).b - target[2]) < 30
                    )

                for frame in range(3):
                    self.assertLess(face_center("left", frame), face_center("right", frame))
                self.assertLess(face_pixels("up", 0), face_pixels("left", 0))
                self.assertLess(face_pixels("up", 0), face_pixels("right", 0))

    def test_common_enemy_files_are_transparent_and_native_size(self) -> None:
        self.assertEqual(
            ENEMY_IDS,
            ("cursed_samurai", "bandit", "oni_brute", "forest_spirit", "temple_shade"),
        )
        for kind in ENEMY_IDS:
            with self.subTest(kind=kind):
                path = ENEMIES / f"{kind}.png"
                self.assertTrue(path.is_file(), path)
                sprite = pygame.image.load(str(path))
                self.assertEqual(sprite.get_size(), (72, 80))
                self.assert_opaque_content(sprite)
                self.assertFalse(has_border_connected_near_white(sprite))
                pixels = pygame.image.tobytes(sprite, "RGBA")
                border_indices = list(range(72)) + list(range(72 * 79, 72 * 80))
                border_indices += [y * 72 for y in range(80)]
                border_indices += [y * 72 + 71 for y in range(80)]
                self.assertTrue(all(pixels[index * 4 + 3] == 0 for index in border_indices))

    def test_common_enemy_silhouettes_are_distinct(self) -> None:
        signatures = [
            alpha_signature(pygame.image.load(str(ENEMIES / f"{kind}.png")))
            for kind in ENEMY_IDS
        ]
        self.assertEqual(len(set(signatures)), len(ENEMY_IDS))

    def test_portrait_files(self) -> None:
        self.assertEqual(
            PORTRAIT_IDS,
            ("akihiro", "hana", "jin", "masanori", "yurei"),
        )
        for name in PORTRAIT_IDS:
            with self.subTest(name=name):
                path = CHARACTERS / "portraits" / f"{name}.png"
                self.assertTrue(path.is_file(), path)
                portrait = pygame.image.load(str(path))
                self.assertEqual(portrait.get_size(), (64, 64))
                self.assert_opaque_content(portrait)
                self.assertFalse(has_border_connected_near_white(portrait))

    def test_hana_portrait_contains_the_full_flower_crop(self) -> None:
        portrait = portrait_frame("hana")
        flower_pixels = sum(
            pixel.a > 200
            and pixel.r > 170
            and 70 < pixel.g < 190
            and 90 < pixel.b < 210
            for y in range(64)
            for x in range(32)
            for pixel in (portrait.get_at((x, y)),)
        )
        self.assertGreater(flower_pixels, 100)

    def test_npc_loader_caches_and_normalizes(self) -> None:
        for name in SHEET_NAMES:
            first = npc_frame(name, "down", 0)
            self.assertEqual(first.get_size(), (35, 54))
            self.assertIs(first, npc_frame(name, "down", 0))
            self.assertEqual(
                pygame.image.tobytes(first, "RGBA"),
                pygame.image.tobytes(npc_frame(name, "invalid", 0), "RGBA"),
            )
            self.assertEqual(
                pygame.image.tobytes(first, "RGBA"),
                pygame.image.tobytes(npc_frame(name, "down", 3), "RGBA"),
            )
        with self.assertRaises(ValueError):
            npc_frame("unknown", "down", 0)

    def test_hana_loader_uses_existing_asset_with_integer_downscale(self) -> None:
        right = npc_frame("hana", "right", 0)
        left = npc_frame("hana", "left", 0)
        self.assertEqual(right.get_size(), (40, 54))
        self.assertEqual(
            pygame.image.tobytes(left, "RGBA"),
            pygame.image.tobytes(pygame.transform.flip(right, True, False), "RGBA"),
        )
        self.assertEqual(
            pygame.image.tobytes(right, "RGBA"),
            pygame.image.tobytes(npc_frame("hana", "right", 2), "RGBA"),
        )

    def test_portrait_loader_is_cached(self) -> None:
        for name in PORTRAIT_IDS:
            portrait = portrait_frame(name)
            self.assertEqual(portrait.get_size(), (64, 64))
            self.assertIs(portrait, portrait_frame(name))

    def test_npc_loader_has_procedural_fallback(self) -> None:
        try:
            with patch(
                "onikage.art.characters.npc_sprites._load_sheet",
                return_value=None,
            ):
                npc_frame.cache_clear()
                frames = [npc_frame("jin", "down", frame) for frame in range(3)]
                self.assertEqual(frames[0].get_size(), (35, 54))
                self.assert_opaque_content(frames[0])
                self.assertEqual(
                    len({pygame.image.tobytes(frame, "RGBA") for frame in frames}),
                    3,
                )
        finally:
            npc_frame.cache_clear()

    def test_common_enemy_loader_direction_and_frame_contract(self) -> None:
        for kind in ENEMY_IDS:
            right = common_enemy_frame(kind, "right", 0)
            self.assertEqual(right.get_size(), (72, 80))
            self.assertIs(right, common_enemy_frame(kind, "right", 0))
            self.assertEqual(
                pygame.image.tobytes(right, "RGBA"),
                pygame.image.tobytes(common_enemy_frame(kind, "invalid", 99), "RGBA"),
            )
            left = common_enemy_frame(kind, "left", 0)
            self.assertEqual(
                pygame.image.tobytes(left, "RGBA"),
                pygame.image.tobytes(pygame.transform.flip(right, True, False), "RGBA"),
            )
        with self.assertRaises(ValueError):
            common_enemy_frame("unknown", "down", 0)

    def test_common_enemy_loader_has_procedural_fallback(self) -> None:
        try:
            with patch(
                "onikage.art.enemies.common_enemy_sprites._load_sprite",
                return_value=None,
            ):
                common_enemy_frame.cache_clear()
                for kind in ENEMY_IDS:
                    fallback = common_enemy_frame(kind, "down", 0)
                    self.assertEqual(fallback.get_size(), (72, 80))
                    self.assert_opaque_content(fallback)
        finally:
            common_enemy_frame.cache_clear()


class PackEnemyAssetsTests(unittest.TestCase):
    PACK_SPRITE_SIZES = {
        "wraith_pack": (41, 61),
        "cursed_villager": (44, 61),
        "ronin_spirit": (43, 61),
        "oni_minion": (43, 61),
        "bandit_pack": (43, 61),
        "shadow_assassin": (45, 61),
    }

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.display.quit()

    def assert_opaque_content(self, surface: pygame.Surface) -> None:
        bounds = surface.get_bounding_rect()
        self.assertGreater(bounds.width, 0)
        self.assertGreater(bounds.height, 0)

    def test_pack_enemy_files_exist_with_fully_transparent_borders(self) -> None:
        for kind in PACK_ENEMY_IDS:
            with self.subTest(kind=kind):
                path = ENEMIES / f"{kind}.png"
                self.assertTrue(path.is_file(), path)
                sprite = pygame.image.load(str(path))
                self.assertEqual(sprite.get_size(), self.PACK_SPRITE_SIZES[kind])
                self.assert_opaque_content(sprite)
                width, height = sprite.get_size()
                pixels = pygame.image.tobytes(sprite, "RGBA")
                for y in range(height):
                    for x in range(width):
                        if x in (0, width - 1) or y in (0, height - 1):
                            alpha = pixels[(y * width + x) * 4 + 3]
                            self.assertEqual(alpha, 0, f"{kind} border pixel at ({x}, {y})")

    def test_pack_enemy_sprites_have_no_ink_halo(self) -> None:
        # The pack panel painted enemies on a dark ink splash; left in place it
        # renders as a black plaque on the map. Body colours are all bright, so
        # dim opaque pixels should only be outlines and interior shading.
        for kind in PACK_ENEMY_IDS:
            with self.subTest(kind=kind):
                sprite = pygame.image.load(str(ENEMIES / f"{kind}.png")).convert_alpha()
                width, height = sprite.get_size()
                opaque = dim = 0
                for y in range(height):
                    for x in range(width):
                        r, g, b, a = sprite.get_at((x, y))
                        if a:
                            opaque += 1
                            if max(r, g, b) <= 30:
                                dim += 1
                self.assertGreater(opaque, 900)
                self.assertLess(dim / opaque, 0.45)

    def test_pack_enemy_loader_contract(self) -> None:
        for kind in PACK_ENEMY_IDS:
            with self.subTest(kind=kind):
                base_width, base_height = self.PACK_SPRITE_SIZES[kind]
                idle = pack_enemy_frame(kind, "idle", "down", 0)
                self.assertEqual(idle.get_size(), (base_width + 6, base_height + 6))
                self.assertIs(idle, pack_enemy_frame(kind, "idle", "down", 0))
                self.assert_opaque_content(idle)
                walk = [pack_enemy_frame(kind, "walk", "down", frame) for frame in range(4)]
                self.assertGreaterEqual(
                    len({pygame.image.tobytes(frame, "RGBA") for frame in walk}), 2
                )
                left = pack_enemy_frame(kind, "walk", "left", 0)
                right = pack_enemy_frame(kind, "walk", "right", 0)
                self.assertEqual(
                    pygame.image.tobytes(left, "RGBA"),
                    pygame.image.tobytes(pygame.transform.flip(right, True, False), "RGBA"),
                )
                self.assertEqual(
                    pygame.image.tobytes(pack_enemy_frame(kind, "invalid", "down", 0), "RGBA"),
                    pygame.image.tobytes(idle, "RGBA"),
                )
        with self.assertRaises(ValueError):
            pack_enemy_frame("unknown", "idle", "down", 0)

    def test_pack_enemy_loader_has_procedural_fallback(self) -> None:
        from onikage.art.enemies import pack_enemy_sprites

        try:
            with patch(
                "onikage.art.enemies.pack_enemy_sprites.pygame.image.load",
                side_effect=pygame.error("supplied asset missing"),
            ):
                pack_enemy_frame.cache_clear()
                pack_enemy_sprites._load_sprite.cache_clear()
                for kind in PACK_ENEMY_IDS:
                    with self.subTest(kind=kind):
                        fallback = pack_enemy_frame(kind, "walk", "down", 1)
                        self.assertEqual(fallback.get_size(), (42, 62))
                        self.assert_opaque_content(fallback)
        finally:
            pack_enemy_frame.cache_clear()
            pack_enemy_sprites._load_sprite.cache_clear()


class ArchetypeSpriteKeyTests(unittest.TestCase):
    BOSS_SPRITE_KEYS = {
        "ashen_oni",
        "weeping_bride",
        "hollow_stalker",
        "fallen_shogun",
        "nameless_one",
    }

    def test_every_archetype_sprite_key_resolves_to_a_loader_family(self) -> None:
        from onikage.encounters import ARCHETYPES

        valid = self.BOSS_SPRITE_KEYS | set(ENEMY_IDS) | set(PACK_ENEMY_IDS) | {"wraith"}
        for archetype_id, archetype in ARCHETYPES.items():
            with self.subTest(archetype=archetype_id):
                self.assertIn(archetype.sprite_key, valid)


if __name__ == "__main__":
    unittest.main()
