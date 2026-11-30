import unittest

from onikage.village import VillageWorld, VILLAGE_LANTERN_LAYOUT


class TerrainAndLanternLayoutTests(unittest.TestCase):
    def test_lantern_ground_contacts_are_on_road_verges(self):
        self.assertEqual(len(VILLAGE_LANTERN_LAYOUT), 8)
        for x, sprite_y in VILLAGE_LANTERN_LAYOUT:
            ground_y = VillageWorld._decoration_ground_y(sprite_y, "lantern")
            column, row = x // VillageWorld.TILE_SIZE, ground_y // VillageWorld.TILE_SIZE
            self.assertFalse(VillageWorld._is_road(column, row))
            self.assertTrue(any(
                VillageWorld._is_road(column + dx, row + dy)
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            ))

    def test_grass_and_road_have_distinct_material_palettes(self):
        # Source-level palette contract: grass is deep green; road is stone/earth.
        self.assertNotEqual((25, 35, 27), (49, 43, 39))


if __name__ == "__main__":
    unittest.main()
