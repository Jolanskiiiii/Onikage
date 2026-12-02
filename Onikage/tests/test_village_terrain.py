"""Regression tests for the Kagehama ground atlas cut from the 32px starter pack."""

from pathlib import Path
import unittest

import pygame

from onikage.art.tiles import village as village_tiles
from onikage.village import VillageWorld

ATLAS = Path(__file__).parents[1] / "onikage" / "art" / "tiles" / "kagehama_ground_atlas_v2.png"


def luminance(color):
    return color[0] * 0.3 + color[1] * 0.59 + color[2] * 0.11


def cell(atlas, column, row):
    return atlas.subsurface((column * 32, row * 32, 32, 32))


def mean_colour(surface, box):
    x, y, width, height = box
    total = [0, 0, 0]
    for row in range(height):
        for column in range(width):
            colour = surface.get_at((x + column, y + row))
            total[0] += colour[0]
            total[1] += colour[1]
            total[2] += colour[2]
    count = width * height
    return tuple(value / count for value in total)


class GroundAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        cls.surface = pygame.display.set_mode((64, 64))

    @classmethod
    def tearDownClass(cls):
        pygame.display.quit()

    def test_atlas_is_the_documented_15_by_2_grid_of_opaque_32px_cells(self):
        atlas = pygame.image.load(str(ATLAS))
        self.assertEqual(atlas.get_size(), (480, 64))
        for row in range(2):
            for column in range(15):
                tile = cell(atlas, column, row)
                for y in range(32):
                    for x in range(32):
                        self.assertEqual(tile.get_at((x, y))[3], 255, f"hole at {(column, row, x, y)}")

    def test_cells_have_no_painted_frame_left_by_the_inset_crop(self):
        atlas = pygame.image.load(str(ATLAS))
        for row in range(2):
            for column in range(15):
                tile = cell(atlas, column, row)
                border = [luminance(tile.get_at((x, y))) for y in range(32) for x in range(32)
                          if x < 2 or y < 2 or x >= 30 or y >= 30]
                inner = [luminance(tile.get_at((x, y))) for y in range(8, 24) for x in range(8, 24)]
                ratio = (sum(border) / len(border)) / (sum(inner) / len(inner))
                self.assertGreater(ratio, 0.75, f"dark frame in cell {(column, row)}: {ratio:.2f}")

    def test_every_named_cell_is_used_by_the_terrain(self):
        terrain = village_tiles.make_village_terrain(32)
        self.assertEqual(len(terrain.grass), len(village_tiles.PLAIN_GRASS))
        self.assertEqual(len(terrain.accents), len(village_tiles.ACCENT_GRASS))
        self.assertEqual(len(terrain.earth), len(village_tiles.EARTH))
        self.assertEqual(len(terrain.paving), len(village_tiles.PAVING))
        for tile in terrain.grass + terrain.accents + terrain.earth + terrain.paving:
            self.assertEqual(tile.get_size(), (32, 32))
        self.assertIs(terrain.road_tiles(True), terrain.paving)
        self.assertIs(terrain.road_tiles(False), terrain.earth)

    def test_terrain_falls_back_when_the_atlas_is_not_installed(self):
        original = village_tiles.ATLAS_NAME
        village_tiles.make_village_terrain.cache_clear()
        try:
            village_tiles.ATLAS_NAME = "not_installed_atlas.png"
            terrain = village_tiles.make_village_terrain(32)
        finally:
            village_tiles.ATLAS_NAME = original
            village_tiles.make_village_terrain.cache_clear()
        self.assertTrue(terrain.grass and terrain.earth and terrain.paving)
        self.assertEqual(terrain.accents, ())


class VillageTerrainDrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        cls.surface = pygame.display.set_mode((64, 64))
        cls.world = VillageWorld()

    @classmethod
    def tearDownClass(cls):
        pygame.display.quit()

    def test_variant_hash_scatters_tiles_without_diagonal_repeats(self):
        area = [[VillageWorld._tile_variant(column, row) % 6 for column in range(40)] for row in range(40)]
        counts = {value: sum(row.count(value) for row in area) for value in range(6)}
        for value, count in counts.items():
            self.assertGreater(count, 1600 * 0.10, f"variant {value} is too rare: {counts}")
        diagonal = [area[row][row] for row in range(40)]
        self.assertGreater(len(set(diagonal)), 2, "variants repeat along the main diagonal")

    def test_edge_surface_only_keeps_road_texture_on_flagged_sides(self):
        edge = VillageWorld._road_edge_surface(1 << 0, True, 0)
        for y in range(3):
            for x in range(32):
                self.assertEqual(edge.get_at((x, y))[3], 255, f"missing road edge at {(x, y)}")
        for y in range(10, 32):
            for x in range(32):
                self.assertEqual(edge.get_at((x, y))[3], 0, f"road edge bleeds into grass at {(x, y)}")

    def test_edge_surface_is_cached_and_deterministic(self):
        first = VillageWorld._road_edge_surface(0b0101, False, 2)
        second = VillageWorld._road_edge_surface(0b0101, False, 2)
        self.assertIs(first, second)
        other = VillageWorld._road_edge_surface(0b0101, False, 3)
        self.assertNotEqual(pygame.image.tobytes(first, "RGBA"), pygame.image.tobytes(other, "RGBA"))

    def test_ground_renders_road_and_grass_with_the_expected_colours(self):
        road_column, road_row = 40, 20
        self.assertTrue(VillageWorld._is_road(road_column, road_row))
        self.assertIn(road_row, village_tiles.MAIN_STREET_ROWS)
        grass_cell = next(
            (column, row)
            for row in range(30, 58)
            for column in range(20, 70)
            if not VillageWorld._is_road(column, row) and VillageWorld._road_neighbours(column, row)[0] == 0
        )
        grass_column, grass_row = grass_cell
        surface = pygame.Surface((64, 64))
        surface.fill((0, 0, 0))
        self.world._draw_tiles(
            surface, pygame.Vector2(road_column * 32, road_row * 32)
        )
        variant = VillageWorld._tile_variant(road_column, road_row)
        paving = self.world.terrain.paving[variant % len(self.world.terrain.paving)]
        self.assertEqual(mean_colour(surface, (12, 12, 8, 8)), mean_colour(paving, (12, 12, 8, 8)))
        surface.fill((0, 0, 0))
        self.world._draw_tiles(
            surface, pygame.Vector2(grass_column * 32, grass_row * 32)
        )
        variant = VillageWorld._tile_variant(grass_column, grass_row)
        grass = self.world.terrain.grass[variant % len(self.world.terrain.grass)]
        self.assertEqual(mean_colour(surface, (12, 12, 8, 8)), mean_colour(grass, (12, 12, 8, 8)))
        black = sum(
            1 for y in range(64) for x in range(64) if surface.get_at((x, y))[:3] == (0, 0, 0)
        )
        self.assertEqual(black, 0, "uncovered ground pixels")


if __name__ == "__main__":
    unittest.main()
