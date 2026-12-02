from pathlib import Path
import unittest
import pygame


class TerrainAtlasCleanTests(unittest.TestCase):
    """The reference art ships with painted light outlines; the cut must not keep them."""

    def test_ground_and_road_tile_edges_have_no_transparent_or_pale_grid(self):
        path = (Path(__file__).parents[1] / "onikage" / "art" / "tiles"
                / "kagehama_ground_atlas_v2.png")
        atlas = pygame.image.load(str(path))
        self.assertEqual(atlas.get_size(), (480, 64))
        for row in range(2):
            for column in range(15):
                ox, oy = column * 32, row * 32
                edge, pale = 0, 0
                for local_y in range(32):
                    for local_x in range(32):
                        if local_x not in (0, 1, 30, 31) and local_y not in (0, 1, 30, 31):
                            continue
                        r, g, b, a = atlas.get_at((ox + local_x, oy + local_y))
                        self.assertEqual(a, 255, f"Transparent tile seam at {(column, row, local_x, local_y)}")
                        edge += 1
                        if min(r, g, b) >= 145 and max(r, g, b) - min(r, g, b) <= 25:
                            pale += 1
                # A few pale pixels are flower/highlight content; a painted outline covers the whole border.
                self.assertLess(pale, edge // 4, f"Pale tile outline on cell {(column, row)}: {pale}/{edge}")
