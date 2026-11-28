"""Checks for region-specific route topology and callable road predicates."""
import ast
from pathlib import Path
import unittest

from onikage.burning_village import BurningVillageWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.village import VillageWorld

ROOT = Path(__file__).parents[1] / "onikage"


class UniqueMapLayoutTests(unittest.TestCase):
    def _road_method(self, filename, class_name):
        tree = ast.parse((ROOT / filename).read_text(encoding="utf-8"))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
        method = next(n for n in cls.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "_is_road")
        return ast.dump(method, include_attributes=False)

    def test_each_region_has_its_own_route_topology(self):
        layouts = {
            "village": self._road_method("village.py", "VillageWorld"),
            "burning": self._road_method("burning_village.py", "BurningVillageWorld"),
            "temple": self._road_method("drowned_temple.py", "DrownedTempleWorld"),
            "forest": self._road_method("cedar_forest.py", "CedarForestWorld"),
            "castle": self._road_method("kurogane_castle.py", "KuroganeCastleWorld"),
            "realm": self._road_method("realm_between_worlds.py", "RealmBetweenWorlds"),
        }
        self.assertEqual(len(set(layouts.values())), len(layouts))

    def test_every_region_road_predicate_accepts_tile_coordinates(self):
        worlds = (
            VillageWorld,
            BurningVillageWorld,
            DrownedTempleWorld,
            CedarForestWorld,
            KuroganeCastleWorld,
            RealmBetweenWorlds,
        )
        for world in worlds:
            with self.subTest(world=world.__name__):
                self.assertIsInstance(world._is_road(0, 0), bool)


if __name__ == "__main__":
    unittest.main()
