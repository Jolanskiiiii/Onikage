"""Regression checks for the supplied ONIKAGE asset extraction and loaders."""

from collections import deque
import io
import os
from pathlib import Path
import struct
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
from onikage.art.enemies import illustrated_frames
from onikage.art.enemies.common_enemy_sprites import (
    ENEMY_IDS,
    FRAME_SIZE as COMMON_FRAME_SIZE,
    common_enemy_frame,
)
from onikage.art.enemies.pack_enemy_sprites import (
    PACK_ENEMY_IDS,
    pack_enemy_frame,
)
from onikage.encounters import SPAWN_BY_ID
from onikage.enemy import (
    _BOSS_MASTER_HEIGHT as BOSS_MASTER_HEIGHT,
    _ILLUSTRATED_SPRITE_KEYS as ILLUSTRATED_SPRITE_KEYS,
    _boss_sprite as boss_sprite,
    Enemy,
)


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "onikage" / "art"
CHARACTERS = ART / "characters"
ENEMIES = ART / "enemies"
SHEET_NAMES = ("jin", "masanori", "yurei", "hana")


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
            "hana": (238, 195, 169),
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

    def test_hana_loader_prefers_the_directional_sheet(self) -> None:
        sheet = pygame.image.load(str(CHARACTERS / "hana_sheet.png"))
        for direction in DIRECTIONS:
            for frame in range(FRAME_COUNT):
                expected = sheet.subsurface(
                    pygame.Rect(
                        frame * FRAME_SIZE[0],
                        DIRECTIONS.index(direction) * FRAME_SIZE[1],
                        FRAME_SIZE[0],
                        FRAME_SIZE[1],
                    )
                )
                self.assertEqual(
                    pygame.image.tobytes(npc_frame("hana", direction, frame), "RGBA"),
                    pygame.image.tobytes(expected, "RGBA"),
                )

    def test_hana_falls_back_to_the_single_pose_asset(self) -> None:
        try:
            with patch(
                "onikage.art.characters.npc_sprites._load_sheet",
                return_value=None,
            ):
                npc_frame.cache_clear()
                right = npc_frame("hana", "right", 0)
                left = npc_frame("hana", "left", 0)
                self.assertEqual(right.get_size(), (40, 54))
                self.assertEqual(
                    pygame.image.tobytes(left, "RGBA"),
                    pygame.image.tobytes(
                        pygame.transform.flip(right, True, False), "RGBA"
                    ),
                )
        finally:
            npc_frame.cache_clear()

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


class DeliveredIllustrationTests(unittest.TestCase):
    """The atlas-cut Water Spirit, Shadow Wraith and guardian illustrations."""

    STRIPS = {
        "water_spirit_v2.png": "temple_shade",
        "shadow_wraith_v2.png": "shadow_assassin",
    }
    GUARDIANS = ("ashen_oni", "weeping_bride", "fallen_shogun", "nameless_one")

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    def assert_opaque_content(self, surface: pygame.Surface) -> None:
        bounds = surface.get_bounding_rect()
        self.assertGreater(bounds.width, 0)
        self.assertGreater(bounds.height, 0)

    def test_each_strip_slices_into_three_distinct_poses(self) -> None:
        for name, kind in self.STRIPS.items():
            with self.subTest(strip=name):
                sheet = pygame.image.load(str(ENEMIES / name)).convert_alpha()
                frames = illustrated_frames.strip_frames(sheet)
                self.assertEqual(len(frames), 3)
                self.assertEqual(
                    len({pygame.image.tobytes(frame, "RGBA") for frame in frames}), 3
                )
                for frame in frames:
                    self.assert_opaque_content(frame)

    def test_illustrated_poses_cycle_on_three_frames(self) -> None:
        for kind in ("temple_shade", "shadow_assassin"):
            with self.subTest(kind=kind):
                poses = [self._pose(kind, index) for index in range(3)]
                self.assertEqual(len({pygame.image.tobytes(p, "RGBA") for p in poses}), 3)
                self.assertEqual(
                    pygame.image.tobytes(self._pose(kind, 3), "RGBA"),
                    pygame.image.tobytes(poses[0], "RGBA"),
                )

    def _pose(self, kind: str, index: int) -> pygame.Surface:
        if kind in ENEMY_IDS:
            return common_enemy_frame(kind, "down", index)
        return pack_enemy_frame(kind, "idle", "down", index)

    def test_the_illustrated_keys_are_the_only_three_frame_families(self) -> None:
        self.assertEqual(set(ILLUSTRATED_SPRITE_KEYS), {"temple_shade", "shadow_assassin"})

    def test_the_supplied_poses_stay_on_disk_as_the_fallback(self) -> None:
        for kind in ("temple_shade", "shadow_assassin"):
            with self.subTest(kind=kind):
                self.assertTrue((ENEMIES / f"{kind}.png").is_file(), kind)
        for guardian in self.GUARDIANS:
            with self.subTest(guardian=guardian):
                self.assertTrue((ENEMIES / f"{guardian}.png").is_file(), guardian)

    def test_loaders_fall_back_when_the_strip_is_missing(self) -> None:
        try:
            with patch(
                "onikage.art.enemies.common_enemy_sprites._illustrated_frames",
                return_value=(),
            ):
                common_enemy_frame.cache_clear()
                sprite = common_enemy_frame("temple_shade", "down", 1)
                self.assertEqual(sprite.get_size(), COMMON_FRAME_SIZE)
                self.assertEqual(
                    pygame.image.tobytes(sprite, "RGBA"),
                    pygame.image.tobytes(common_enemy_frame("temple_shade", "down", 2), "RGBA"),
                )
            with patch(
                "onikage.art.enemies.pack_enemy_sprites._illustrated_frames",
                return_value=(),
            ):
                pack_enemy_frame.cache_clear()
                sprite = pack_enemy_frame("shadow_assassin", "idle", "down", 1)
                self.assertEqual(
                    pygame.image.tobytes(sprite, "RGBA"),
                    pygame.image.tobytes(
                        pack_enemy_frame("shadow_assassin", "idle", "down", 2), "RGBA"
                    ),
                )
        finally:
            common_enemy_frame.cache_clear()
            pack_enemy_frame.cache_clear()

    def test_guardian_illustrations_replace_the_masters_at_a_shared_height(self) -> None:
        for guardian in self.GUARDIANS:
            with self.subTest(guardian=guardian):
                source = pygame.image.load(str(ENEMIES / f"{guardian}_v2.png"))
                self.assertGreater(source.get_height(), BOSS_MASTER_HEIGHT)
                sprite = boss_sprite(guardian, 1.0)
                self.assertEqual(sprite.get_height(), BOSS_MASTER_HEIGHT)
                self.assertGreater(sprite.get_width(), 40)
                self.assert_opaque_content(sprite)


class ArchetypeSpriteKeyTests(unittest.TestCase):
    BOSS_SPRITE_KEYS = {
        "ashen_oni",
        "weeping_bride",
        "hollow_stalker",
        "fallen_shogun",
        "nameless_one",
        "undertide_matron",
    }

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    def test_every_archetype_sprite_key_resolves_to_a_loader_family(self) -> None:
        from onikage.encounters import ARCHETYPES

        valid = self.BOSS_SPRITE_KEYS | set(ENEMY_IDS) | set(PACK_ENEMY_IDS) | {"wraith"}
        for archetype_id, archetype in ARCHETYPES.items():
            with self.subTest(archetype=archetype_id):
                self.assertIn(archetype.sprite_key, valid)

    def test_matron_ghost_illustration_replaces_the_wraith_pose(self) -> None:
        source = pygame.image.load(str(ENEMIES / "undertide_matron_v2.png"))
        self.assertGreater(source.get_height(), BOSS_MASTER_HEIGHT)
        sprite = boss_sprite("undertide_matron", 1.0)
        self.assertEqual(sprite.get_height(), BOSS_MASTER_HEIGHT)
        bounds = sprite.get_bounding_rect()
        self.assertGreater(bounds.width, 40)

    def test_matron_falls_back_to_the_wraith_pose(self) -> None:
        from onikage.enemy import _BOSS_SPRITES

        self.assertEqual(_BOSS_SPRITES["undertide_matron"], "shadow_assassin.png")
        self.assertTrue((ENEMIES / "shadow_assassin.png").is_file())


class GuardianCombatStripTests(unittest.TestCase):
    """The delivered four-pose guardian strips and the boss path that consumes them."""

    GUARDIANS = ("ashen_oni", "weeping_bride", "hollow_stalker", "fallen_shogun", "nameless_one")
    POSES = ("idle", "attack", "hurt", "death")

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    @staticmethod
    def strip(key: str) -> pygame.Surface:
        return pygame.image.load(str(ENEMIES / f"{key}_combat.png")).convert_alpha()

    @staticmethod
    def cells(sheet: pygame.Surface) -> list[pygame.Surface]:
        cell = sheet.get_width() // 4
        return [sheet.subsurface((index * cell, 0, cell, sheet.get_height()))
                for index in range(4)]

    def test_each_guardian_ships_four_poses_on_one_ground_line(self) -> None:
        for key in self.GUARDIANS:
            with self.subTest(guardian=key):
                sheet = self.strip(key)
                self.assertEqual(sheet.get_width() % 4, 0, key)
                self.assertFalse(
                    any(1 <= alpha <= 7 for alpha in pygame.image.tobytes(sheet, "RGBA")[3::4]),
                    f"{key} kept an unkeyed halo",
                )
                boxes = [cell.get_bounding_rect() for cell in self.cells(sheet)]
                for box in boxes:
                    self.assertGreater(box.width, 40, key)
                    self.assertGreater(box.height, 40, key)
                    self.assertLessEqual(abs(box.bottom - sheet.get_height()), 1, key)
                self.assertLess(boxes[3].height, boxes[0].height, f"{key} never collapsed")

    def test_combat_frames_keep_the_standing_pose_at_the_master_height(self) -> None:
        from onikage.enemy import _boss_combat_frames

        for key in self.GUARDIANS:
            with self.subTest(guardian=key):
                frames = _boss_combat_frames(key, 1.0)
                self.assertEqual(len(frames), 4, key)
                self.assertEqual({frame.get_size() for frame in frames}, {frames[0].get_size()})
                standing = frames[0].get_bounding_rect().height
                self.assertTrue(76 <= standing <= 84, (key, standing))
                self.assertLess(frames[3].get_bounding_rect().height, standing, key)

    def test_the_engine_states_map_onto_the_delivered_poses(self) -> None:
        from onikage.enemy import _COMBAT_POSES, _COMBAT_POSE_FRAMES

        self.assertEqual(_COMBAT_POSES, self.POSES)
        self.assertEqual(set(Enemy.ANIMATION_SECONDS), set(_COMBAT_POSE_FRAMES))
        self.assertTrue(all(0 <= index < 4 for index in _COMBAT_POSE_FRAMES.values()))

    def test_matron_falls_back_without_a_combat_strip(self) -> None:
        from onikage.enemy import _boss_combat_frames

        self.assertEqual(_boss_combat_frames("undertide_matron", 1.0), ())
        self.assertEqual(boss_sprite("undertide_matron", 1.0).get_height(), BOSS_MASTER_HEIGHT)

    def test_a_guardian_draws_the_pose_the_combat_state_asked_for(self) -> None:
        from onikage.enemy import _COMBAT_POSE_FRAMES

        poses = []
        for index in range(4):
            pose = pygame.Surface((60, 60), pygame.SRCALPHA)
            pose.fill((20 + index * 60, 255 - index * 50, 120, 255))
            poses.append(pose)
        enemy = Enemy.from_spawn(SPAWN_BY_ID["guardian_ashen_oni"])
        enemy.place_at(150, 150)
        with patch("onikage.enemy._boss_combat_frames", return_value=tuple(poses)):
            for state, index in _COMBAT_POSE_FRAMES.items():
                with self.subTest(state=state):
                    canvas = pygame.Surface((300, 300), pygame.SRCALPHA)
                    enemy.set_animation(state)
                    # The hurt flash alternates, so sample it between the two halves.
                    enemy.animation_time = 0.1 if state == "hurt" else 0.0
                    enemy.draw(canvas, pygame.Vector2(0, 0))
                    self.assertEqual(canvas.get_at((174, 150)), poses[index].get_at((30, 30)))

    def test_cached_poses_survive_the_hurt_flash_and_the_death_fade(self) -> None:
        from onikage.enemy import _boss_combat_frames

        frames = _boss_combat_frames("ashen_oni", 0.84)
        hurt_before = pygame.image.tobytes(frames[2], "RGBA")
        death_alpha = frames[3].get_alpha()
        enemy = Enemy.from_spawn(SPAWN_BY_ID["guardian_ashen_oni"])
        enemy.place_at(150, 150)
        canvas = pygame.Surface((300, 300), pygame.SRCALPHA)
        enemy.set_animation("hurt")
        enemy.draw(canvas, pygame.Vector2(0, 0))
        enemy.set_animation("death")
        enemy.animation_time = 0.4
        enemy.draw(canvas, pygame.Vector2(0, 0))
        self.assertEqual(pygame.image.tobytes(frames[2], "RGBA"), hurt_before)
        self.assertEqual(frames[3].get_alpha(), death_alpha)

    def test_the_collapse_pose_stays_upright_while_the_fallback_tumbles(self) -> None:
        from onikage.enemy import _boss_combat_frames

        poses = []
        for _ in range(4):
            pose = pygame.Surface((60, 60), pygame.SRCALPHA)
            pose.fill((200, 120, 40, 255))
            poses.append(pose)
        enemy = Enemy.from_spawn(SPAWN_BY_ID["guardian_ashen_oni"])
        enemy.place_at(150, 150)
        enemy.set_animation("death")
        enemy.animation_time = 0.5
        canvas = pygame.Surface((300, 300), pygame.SRCALPHA)
        with patch("onikage.enemy._boss_combat_frames", return_value=tuple(poses)):
            enemy.draw(canvas, pygame.Vector2(0, 0))
            self.assertEqual(enemy._sprite_height, 60)

        matron = Enemy.from_spawn(SPAWN_BY_ID["drowned_temple_undertide_matron"])
        self.assertEqual(_boss_combat_frames("undertide_matron", matron.sprite_scale * 0.84), ())
        matron.place_at(150, 150)
        matron.set_animation("idle")
        matron.draw(canvas, pygame.Vector2(0, 0))
        standing = matron._sprite_height
        matron.set_animation("death")
        matron.animation_time = 0.5
        matron.draw(canvas, pygame.Vector2(0, 0))
        self.assertGreater(matron._sprite_height, standing)


class DeliveredFxTests(unittest.TestCase):
    """The atlas-cut combat FX and the slash-effect loader that consumes it."""

    FX = ART / "fx"
    PIECES = ("slash_arc", "burst_ring", "burst_spark")

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    def test_each_piece_exists_with_clean_corners_and_red_content(self) -> None:
        for name in self.PIECES:
            with self.subTest(piece=name):
                path = self.FX / f"{name}.png"
                self.assertTrue(path.is_file(), name)
                sprite = pygame.image.load(str(path)).convert_alpha()
                width, height = sprite.get_size()
                self.assertGreater(width, 8)
                self.assertGreater(height, 8)
                for x, y in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
                    self.assertEqual(sprite.get_at((x, y)).a, 0, (name, x, y))
                opaque = [
                    sprite.get_at((x, y))
                    for y in range(height)
                    for x in range(width)
                    if sprite.get_at((x, y)).a > 0
                ]
                self.assertGreater(len(opaque), 400, name)
                red_dominant = sum(1 for p in opaque if p.r > p.g and p.r > p.b)
                self.assertGreater(red_dominant / len(opaque), 0.6, name)

    def test_fx_loader_returns_none_without_the_file(self) -> None:
        from onikage import game as game_module

        self.assertIsNone(game_module._fx_art("no_such_piece"))
        self.assertIsNone(game_module._fx_rotated("no_such_piece", 90.0))

    def test_slash_effect_layers_the_painted_arc_for_katana_and_wrath(self) -> None:
        from onikage.game import Game
        from onikage.masks import MaskType

        for mask in (None, MaskType.WRATH):
            with self.subTest(mask=mask):
                game = Game()
                game._start_new_game()
                game.player.rect.center = (160, 120)
                game.camera = pygame.Vector2(0, 0)
                game.screen = pygame.Surface((320, 240))
                game._slash_effect_mask = mask
                game._slash_effect_direction = "right"
                game._slash_effect_heavy = False
                game._slash_effect_started = 5.0
                game.visual_time = 5.1

                game._draw_slash_effects()
                with_fx = pygame.image.tobytes(game.screen, "RGBA")

                game.screen.fill((0, 0, 0))
                with patch("onikage.game._fx_art", return_value=None), patch(
                    "onikage.game._fx_rotated", return_value=None
                ):
                    game._draw_slash_effects()
                without_fx = pygame.image.tobytes(game.screen, "RGBA")

                self.assertNotEqual(with_fx, without_fx)

    def test_other_masks_keep_their_procedural_language(self) -> None:
        from onikage.game import Game
        from onikage.masks import MaskType

        game = Game()
        game._start_new_game()
        game.player.rect.center = (160, 120)
        game.camera = pygame.Vector2(0, 0)
        game.screen = pygame.Surface((320, 240))
        game._slash_effect_mask = MaskType.GRIEF
        game._slash_effect_direction = "down"
        game._slash_effect_heavy = False
        game._slash_effect_started = 5.0
        game.visual_time = 5.1

        game._draw_slash_effects()
        with_fx = pygame.image.tobytes(game.screen, "RGBA")

        game.screen.fill((0, 0, 0))
        with patch("onikage.game._fx_rotated", return_value=None), patch(
            "onikage.game._fx_art", return_value=None
        ):
            game._draw_slash_effects()
        without_fx = pygame.image.tobytes(game.screen, "RGBA")

        self.assertEqual(with_fx, without_fx)


class DeliveredAbilitySealTests(unittest.TestCase):
    """The atlas-cut mask-ability seals and the inventory that consumes them."""

    KINDS = ("wrath", "grief", "fear", "pride", "deception")

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    def test_each_seal_exists_and_fits_a_square_slot(self) -> None:
        from onikage.art.ui.panels import ability_icon

        for kind in self.KINDS:
            with self.subTest(kind=kind):
                path = ART / "ui" / "abilities" / f"ability_{kind}.png"
                self.assertTrue(path.is_file(), kind)
                master = pygame.image.load(str(path)).convert_alpha()
                self.assertGreaterEqual(min(master.get_size()), 40, kind)
                icon = ability_icon(kind, 40)
                self.assertIsNotNone(icon, kind)
                self.assertEqual(icon.get_size(), (40, 40))
                opaque = sum(
                    1 for y in range(40) for x in range(40) if icon.get_at((x, y)).a > 0
                )
                self.assertGreater(opaque, 800, kind)

    def test_a_sealed_mask_dims_its_seal(self) -> None:
        from onikage.art.ui.panels import ability_icon

        open_seal = ability_icon("pride", 40)
        sealed = ability_icon("pride", 40, locked=True)
        self.assertIsNotNone(open_seal)
        self.assertIsNotNone(sealed)
        self.assertIn(open_seal.get_alpha(), (None, 255))
        self.assertEqual(sealed.get_alpha(), 84)

    def test_missing_seal_art_returns_none(self) -> None:
        from onikage.art.ui.panels import ability_icon

        self.assertIsNone(ability_icon("no_such_mask", 40))

    def test_inventory_cards_draw_the_seals(self) -> None:
        from onikage.game import Game

        game = Game()
        game._start_new_game()
        game.screen = pygame.Surface((1280, 720))
        game._draw_inventory()
        with_seals = pygame.image.tobytes(game.screen, "RGBA")

        game.screen.fill((0, 0, 0))
        with patch("onikage.game.ability_icon", return_value=None):
            game._draw_inventory()
        without_seals = pygame.image.tobytes(game.screen, "RGBA")

        self.assertNotEqual(with_seals, without_seals)


class AppIconTests(unittest.TestCase):
    """The exe and window mark is composed from supplied art and packs a real .ico."""

    ICON_DIR = Path(__file__).parents[1] / "onikage" / "art" / "ui"
    SIZES = (256, 128, 64, 48, 32, 24, 16)

    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))
        cls.master = pygame.image.load(str(cls.ICON_DIR / "app_icon.png")).convert_alpha()
        cls.entries = cls._directory((cls.ICON_DIR / "app_icon.ico").read_bytes())

    @staticmethod
    def _directory(raw: bytes) -> dict[int, tuple[int, bytes]]:
        reserved, kind, count = struct.unpack_from("<HHH", raw, 0)
        if (reserved, kind) != (0, 1):
            raise AssertionError(f"not an icon container: reserved={reserved} type={kind}")
        entries: dict[int, tuple[int, bytes]] = {}
        for index in range(count):
            width, height, _, _, _, _, size, offset = struct.unpack_from(
                "<BBBBHHII", raw, 6 + index * 16)
            entries[width or 256] = (height or 256, raw[offset:offset + size])
        return entries

    @staticmethod
    def _decode(size: int, payload: bytes) -> pygame.Surface:
        if payload[:4] == b"\x89PNG":
            return pygame.image.load(io.BytesIO(payload)).convert_alpha()
        header = struct.unpack_from("<IiiHHIIiiII", payload, 0)
        stride = ((size + 31) // 32) * 4
        xor_len = size * size * 4
        and_len = stride * size
        assert header[1:3] == (size, size * 2), header
        assert (header[3], header[4], header[5]) == (1, 32, 0), header
        assert header[6] == xor_len + and_len, header
        assert not any(payload[40 + xor_len:40 + xor_len + and_len]), "AND mask must stay empty"
        xor = payload[40:40 + xor_len]
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        for y in range(size):
            row = (size - 1 - y) * size * 4
            for x in range(size):
                i = row + x * 4
                surface.set_at((x, y), (xor[i + 2], xor[i + 1], xor[i], xor[i + 3]))
        return surface

    def test_the_master_is_a_square_mark_with_its_corners_cut_away(self):
        self.assertEqual(self.master.get_size(), (256, 256))
        for corner in ((0, 0), (255, 0), (0, 255), (255, 255)):
            self.assertEqual(self.master.get_at(corner).a, 0, corner)
        self.assertGreater(self.master.get_at((128, 128)).a, 200)

    def test_the_container_carries_every_size_windows_asks_for(self):
        self.assertEqual(sorted(self.entries, reverse=True), list(self.SIZES))
        for size, (height, _) in self.entries.items():
            self.assertEqual(height, size)

    def test_every_entry_is_the_master_downscaled_and_nothing_else(self):
        for size in self.SIZES:
            with self.subTest(size=size):
                _, payload = self.entries[size]
                decoded = pygame.image.tobytes(self._decode(size, payload), "RGBA")
                expected = pygame.image.tobytes(
                    pygame.transform.smoothscale(self.master, (size, size)), "RGBA")
                self.assertEqual(len(decoded), len(expected))
                self.assertLessEqual(max(abs(a - b) for a, b in zip(decoded, expected)), 2)

    def test_the_window_is_given_the_icon_when_the_game_starts(self):
        from onikage.game import Game

        with patch("pygame.display.set_icon") as set_icon:
            Game()
        set_icon.assert_called_once()
        (icon,), _ = set_icon.call_args
        self.assertEqual(icon.get_size(), (256, 256))
        self.assertEqual(pygame.image.tobytes(icon, "RGBA"),
                         pygame.image.tobytes(self.master, "RGBA"))

    def test_a_missing_icon_leaves_the_window_alone(self):
        import onikage.game as game_module
        from onikage.game import Game

        with patch.object(game_module, "_window_icon", return_value=None), \
                patch("pygame.display.set_icon") as set_icon:
            Game()
        set_icon.assert_not_called()


if __name__ == "__main__":
    unittest.main()
