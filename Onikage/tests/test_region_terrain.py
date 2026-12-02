"""Regression tests for the five regional ground atlases cut from the 32px starter pack."""

from pathlib import Path
import tempfile
import unittest

import pygame

from onikage.art.tiles import region_tiles
from onikage.art.tiles.edges import (EDGE_VARIANTS, neighbour_mask, road_edge_overlay,
                                      tile_variant)
from onikage.art.tiles.region_tiles import atlas_path, draw_region_tiles
from onikage.art.tiles.village import make_village_terrain
from onikage.village import VillageWorld

REGIONS = ("cedar_forest", "burning_village", "drowned_temple", "kurogane_castle",
           "realm_between_worlds")
DIR = Path(__file__).parents[1] / "onikage" / "art" / "tiles" / "regions"


def luminance(color):
    return color[0] * 0.3 + color[1] * 0.59 + color[2] * 0.11


def tile(atlas, index):
    return atlas.subsurface((index * 32, 0, 32, 32))


def mean_luminance(surface):
    total = sum(luminance(surface.get_at((x, y))) for y in range(32) for x in range(32))
    return total / 1024


class RegionAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        cls.surface = pygame.display.set_mode((64, 64))

    @classmethod
    def tearDownClass(cls):
        pygame.display.quit()

    def test_every_region_ships_the_reference_pack_cut(self):
        for region in REGIONS:
            path = atlas_path(region)
            self.assertEqual(path.name, f"{region}_tiles_v2.png")
            self.assertTrue(path.is_file(), path)
            atlas = pygame.image.load(str(path))
            self.assertEqual(atlas.get_size(), (256, 32))
            for index in range(8):
                for y in range(32):
                    for x in range(32):
                        self.assertEqual(atlas.get_at((index * 32 + x, y)).a, 255,
                                         f"{region} tile {index} is not opaque")

    def test_loader_falls_back_to_the_legacy_sheet(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "cedar_forest_tiles.png").write_bytes(
                (DIR / "cedar_forest_tiles.png").read_bytes())
            original = region_tiles._ATLAS_DIR
            region_tiles._ATLAS_DIR = Path(folder)
            try:
                self.assertEqual(region_tiles.atlas_path("cedar_forest").name,
                                 "cedar_forest_tiles.png")
            finally:
                region_tiles._ATLAS_DIR = original

    def test_no_tile_keeps_a_painted_frame(self):
        for region in REGIONS:
            atlas = pygame.image.load(str(DIR / f"{region}_tiles_v2.png"))
            for index in range(8):
                cell = tile(atlas, index)
                border = [luminance(cell.get_at((x, y))) for y in range(32) for x in range(32)
                          if x < 2 or y < 2 or x > 29 or y > 29]
                inner = [luminance(cell.get_at((x, y))) for y in range(2, 30) for x in range(2, 30)]
                ratio = (sum(border) / len(border)) / (sum(inner) / len(inner))
                self.assertGreater(ratio, 0.85, f"{region} tile {index} dark edge {ratio:.2f}")
                self.assertLess(ratio, 1.30, f"{region} tile {index} bright edge {ratio:.2f}")

    def test_ground_and_path_families_stay_tonal_and_readable(self):
        for region in REGIONS:
            atlas = pygame.image.load(str(DIR / f"{region}_tiles_v2.png"))
            for kind, indices in (("ground", range(4)), ("path", range(4, 8))):
                tones = [mean_luminance(tile(atlas, i)) for i in indices]
                self.assertLess(max(tones) / min(tones), 2.4,
                                f"{region} {kind} tones too spread: {tones}")
            ground = sum(mean_luminance(tile(atlas, i)) for i in range(4)) / 4
            path = sum(mean_luminance(tile(atlas, i)) for i in range(4, 8)) / 4
            self.assertGreater(path, ground, f"{region} path ({path}) not brighter than ground")


class RegionRendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        cls.surface = pygame.display.set_mode((64, 64))

    @classmethod
    def tearDownClass(cls):
        pygame.display.quit()

    def setUp(self):
        region_tiles._tiles.cache_clear()
        region_tiles._road_edge_surface.cache_clear()

    @staticmethod
    def corridor(column, row):
        """A two-tile-wide vertical road at columns 4-5."""
        return 4 <= column <= 5

    def test_tile_variant_scatters_all_four_indices_without_stripes(self):
        counts = [0, 0, 0, 0]
        for row in range(40):
            for column in range(40):
                counts[tile_variant(column, row) % 4] += 1
        for index, count in enumerate(counts):
            self.assertGreater(count, 1600 * 0.15, f"variant {index} used only {count} times")
        diagonal = {tile_variant(i, i) % 4 for i in range(40)}
        self.assertGreater(len(diagonal), 2, f"diagonal repeats {sorted(diagonal)}")

    def test_neighbour_mask_uses_documented_bit_order(self):
        one = lambda column, row: (column, row) == (4, 10)
        self.assertEqual(neighbour_mask(one, 3, 10), 1 << 1)   # road to the east
        self.assertEqual(neighbour_mask(one, 4, 9), 1 << 2)    # road to the south
        self.assertEqual(neighbour_mask(one, 5, 10), 1 << 3)   # road to the west
        self.assertEqual(neighbour_mask(one, 3, 9), 1 << 5)    # road to the south-east
        self.assertEqual(neighbour_mask(one, 2, 2), 0)         # nothing nearby

    def test_road_edge_is_blended_into_the_touching_ground_tile(self):
        drawn = pygame.Surface((32, 32))
        draw_region_tiles(drawn, pygame.Vector2(3 * 32, 10 * 32), 32, 12, 24,
                          self.corridor, "cedar_forest")
        plain = pygame.Surface((32, 32))
        draw_region_tiles(plain, pygame.Vector2(3 * 32, 10 * 32), 32, 12, 24,
                          lambda c, r: False, "cedar_forest")
        east = sum(1 for y in range(32) if drawn.get_at((31, y)) != plain.get_at((31, y)))
        self.assertGreater(east, 20, f"only {east} of 32 east-edge pixels took road texture")
        self.assertEqual(drawn.get_at((0, 16)), plain.get_at((0, 16)),
                         "west edge changed even though no road touches it")

    def test_regions_and_village_share_one_edge_builder(self):
        earth = make_village_terrain(32).earth[2]
        expected = road_edge_overlay(earth, 1 << 0, 2, 32, seed=(1 << 0) * 31 + 2 * 7)
        actual = VillageWorld._road_edge_surface(1 << 0, False, 2)
        self.assertEqual(pygame.image.tobytes(actual, "RGBA"),
                         pygame.image.tobytes(expected, "RGBA"))

    def test_edge_overlay_covers_only_the_touching_side(self):
        tiles = region_tiles._tiles("kurogane_castle")
        overlay = region_tiles._road_edge_surface("kurogane_castle", 1 << 2, 0, 1)
        for y in range(22):
            self.assertEqual(overlay.get_at((16, y)).a, 0, f"row {y} painted for a south mask")
        for y in range(28, 32):
            self.assertEqual(overlay.get_at((16, y)).a, 255, f"south edge missing at y={y}")
        self.assertEqual(tiles[4].get_size(), (32, 32))

    def test_every_region_map_resolves_an_atlas(self):
        from onikage.burning_village import BurningVillageWorld
        from onikage.cedar_forest import CedarForestWorld
        from onikage.drowned_temple import DrownedTempleWorld
        from onikage.kurogane_castle import KuroganeCastleWorld
        from onikage.realm_between_worlds import RealmBetweenWorlds

        for world in (BurningVillageWorld, CedarForestWorld, DrownedTempleWorld,
                      KuroganeCastleWorld, RealmBetweenWorlds):
            self.assertTrue(atlas_path(world.REGION_ID).is_file(), world.REGION_ID)

    def test_edge_variants_stay_within_the_shared_budget(self):
        self.assertEqual(EDGE_VARIANTS, 6)


if __name__ == "__main__":
    unittest.main()
