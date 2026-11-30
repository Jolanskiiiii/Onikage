import unittest
from pathlib import Path


class KuroganeCastleChapterSourceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parents[1]

    def test_castle_world_defines_fallen_shogun_and_return_gate(self):
        source = (self.root / "onikage" / "kurogane_castle.py").read_text(encoding="utf-8")
        self.assertIn('self.wraith.name = "Fallen Shogun"', source)
        self.assertIn("RETURN_GATE", source)
        self.assertIn("CHAPTER V", source)

    def test_game_routes_and_restores_castle_region(self):
        from onikage.campaign import GUARDIAN_BY_REGION
        from onikage.encounters import GUARDIAN_BY_MASK_NAME
        from onikage.game import WORLD_TYPES
        from onikage.kurogane_castle import KuroganeCastleWorld
        from onikage.masks import MaskType

        self.assertIs(WORLD_TYPES["kurogane_castle"], KuroganeCastleWorld)
        self.assertEqual(GUARDIAN_BY_REGION["kurogane_castle"], "fallen_shogun")
        self.assertEqual(GUARDIAN_BY_MASK_NAME["Fallen Shogun"], "guardian_fallen_shogun")
        source = (self.root / "onikage" / "game.py").read_text(encoding="utf-8")
        self.assertIn("def _travel(self, option: TravelOption)", source)
        self.assertIn("MaskType.PRIDE", source)


if __name__ == "__main__":
    unittest.main()
