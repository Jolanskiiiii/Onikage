"""Checkpoint persistence suite: SPAWN-013, SPAWN-014, BUG-004, BUG-005."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from respawn_fixtures import make_game, first_living_enemy, defeat
from onikage.burning_village import BurningVillageWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.game import Game, TravelOption
from onikage.game_state import GameState
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.save_data import SaveData, SaveManager
from onikage.village import VillageWorld

ALL_WORLDS = (
    VillageWorld, BurningVillageWorld, DrownedTempleWorld,
    CedarForestWorld, KuroganeCastleWorld, RealmBetweenWorlds,
)


def with_real_saves(game, path):
    game.save_manager = SaveManager(path)
    game._save_progress = Game._save_progress.__get__(game)
    return game


class CheckpointPersistenceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / "save.json"

    def tearDown(self):
        self._tmp.cleanup()

    def test_spawn_013_save_exit_continue_keeps_checkpoint(self):
        game = with_real_saves(make_game(), self.path)
        game._activate_shrine_checkpoint((790, 710))
        checkpoint = game.world.safe_position
        self.assertTrue(game._save_progress())

        resumed = make_game()
        resumed.save_manager = SaveManager(self.path)
        resumed.state_manager.transition_to(GameState.MENU)
        resumed._continue_game()
        self.assertEqual(resumed.world.checkpoint_id, "shrine:790,710")
        self.assertEqual(tuple(resumed.world.safe_position), checkpoint)

    def test_spawn_014_legacy_save_without_checkpoint_migrates_to_entry(self):
        legacy = {
            "version": 2,
            "player": {"x": 755, "y": 580, "health": 100, "stamina": 100,
                       "level": 1, "experience": 0, "rations": 3, "direction": "right"},
            "region_states": {
                "kagehama_village": {"enemies": {}, "claimed_sites": [], "claimed_loot": []},
            },
        }
        data = SaveData.from_dict(legacy)
        state = data.region_states["kagehama_village"]
        self.assertEqual(state["safe_position"], [755.0, 580.0])
        self.assertIsNone(state["checkpoint_id"])
        world = VillageWorld()
        world.restore_snapshot(state)
        self.assertEqual(tuple(world.safe_position), VillageWorld.ENTRY_POINT)
        self.assertIsNone(world.checkpoint_id)

    def test_bug_004_shrine_checkpoint_survives_save_load_and_death(self):
        game = with_real_saves(make_game(), self.path)
        game._activate_shrine_checkpoint((790, 710))
        checkpoint = game.world.safe_position
        game._save_progress()

        resumed = make_game()
        resumed.save_manager = SaveManager(self.path)
        resumed.state_manager.transition_to(GameState.MENU)
        resumed._continue_game()
        defeat(resumed, first_living_enemy(resumed))
        self.assertEqual(tuple(resumed.player.position), checkpoint)
        self.assertTrue(resumed._respawn_candidate_is_safe(checkpoint))

    def test_bug_005_each_region_keeps_its_own_checkpoint(self):
        game = with_real_saves(make_game(), self.path)
        game._activate_shrine_checkpoint((790, 710))
        village_checkpoint = game.world.safe_position
        game._travel(TravelOption(BurningVillageWorld, "burning_village", BurningVillageWorld.ENTRY_POINT, "Travel."))
        game._activate_shrine_checkpoint((790, 710))
        burning_checkpoint = game.world.safe_position
        self.assertNotEqual(village_checkpoint, burning_checkpoint)
        game._travel(TravelOption(VillageWorld, "kagehama_village", (2472, 620), "Return."))
        self.assertEqual(tuple(game.world.safe_position), village_checkpoint)
        self.assertEqual(game.world.checkpoint_id, "shrine:790,710")
        self.assertEqual(
            tuple(game.region_states["burning_village"]["safe_position"]), burning_checkpoint
        )

    def test_checkpoint_id_round_trips_through_save_validation(self):
        game = with_real_saves(make_game(), self.path)
        game._activate_shrine_checkpoint((790, 710))
        game._save_progress()
        data = SaveManager(self.path).load()
        self.assertEqual(data.region_states["kagehama_village"]["checkpoint_id"], "shrine:790,710")

    def test_invalid_checkpoint_id_is_rejected(self):
        raw = SaveData().to_dict()
        raw["region_states"] = {
            "kagehama_village": {
                "enemies": {}, "claimed_sites": [], "claimed_loot": [],
                "safe_position": [755.0, 580.0], "checkpoint_id": 12345,
            },
        }
        with self.assertRaises(ValueError):
            SaveData.from_dict(raw)

    def test_restore_snapshot_defaults_to_each_regions_entry(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            world.restore_snapshot({})
            self.assertEqual(tuple(world.safe_position), tuple(world_type.ENTRY_POINT))
            self.assertIsNone(world.checkpoint_id)

    def test_snapshot_carries_checkpoint_id(self):
        world = VillageWorld()
        world.safe_position = (802.0, 760.0)
        world.checkpoint_id = "shrine:790,710"
        snap = world.snapshot()
        self.assertEqual(snap["checkpoint_id"], "shrine:790,710")
        self.assertEqual(snap["safe_position"], [802.0, 760.0])
        restored = VillageWorld()
        restored.restore_snapshot(snap)
        self.assertEqual(restored.checkpoint_id, "shrine:790,710")
        self.assertEqual(tuple(restored.safe_position), (802.0, 760.0))


if __name__ == "__main__":
    unittest.main()