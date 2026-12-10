"""Safe-respawn regression suite: SPAWN-001..012, SPAWN-016, BUG-001/002/003."""

from __future__ import annotations

import math
import unittest

import pygame

from respawn_fixtures import make_game, first_living_enemy, engage, defeat
from onikage.burning_village import BurningVillageWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.game import Game, TravelOption
from onikage.quests import QuestStatus
from onikage.village import VillageWorld


class RespawnSystemTests(unittest.TestCase):
    def assert_safe(self, game, position):
        self.assertTrue(
            game._respawn_candidate_is_safe(position),
            f"respawn {position} failed safety validation",
        )
        rect = pygame.Rect(position, game.player.rect.size)
        for enemy in game.world.visible_enemies:
            if enemy.health <= 0:
                continue
            self.assertGreaterEqual(
                pygame.Vector2(rect.center).distance_to(enemy.center),
                Game.RESPAWN_CLEARANCE,
                "respawn landed inside an enemy's engagement envelope",
            )
            if enemy.is_guardian:
                self.assertFalse(enemy.arena.colliderect(rect))

    def test_spawn_001_death_during_normal_encounter(self):
        game = make_game()
        enemy = first_living_enemy(game)
        # Stand right beside the hostile so the pre-fight spot is unsafe.
        unsafe = (enemy.center.x - 40, enemy.center.y - 20)
        game.player.position.update(unsafe)
        game.player.rect.topleft = unsafe
        defeat(game, enemy)
        self.assertNotEqual(tuple(game.player.position), unsafe)
        self.assert_safe(game, tuple(game.player.position))

    def test_spawn_002_death_during_quest_encounter(self):
        game = make_game()
        quest = game.quest_log.get("grave_for_the_nameless")
        quest.discovered = True
        quest.status = QuestStatus.ACTIVE
        target = quest.definition.stages[quest.stage_index].objectives[0].target
        enemy = game.world.enemy_by_id(target) or first_living_enemy(game)
        defeat(game, enemy)
        self.assert_safe(game, tuple(game.player.position))
        self.assertEqual(quest.status, QuestStatus.ACTIVE)
        self.assertEqual(quest.stage_index, 0)

    def test_spawn_003_death_during_guardian_boss_fight(self):
        game = make_game(BurningVillageWorld())
        guardian = next(e for e in game.world.visible_enemies if e.is_guardian)
        guardian.activate()
        inside = (guardian.arena.centerx - 12, guardian.arena.centery - 18)
        game.player.position.update(inside)
        game.player.rect.topleft = inside
        defeat(game, guardian)
        rect = pygame.Rect(game.player.position, game.player.rect.size)
        self.assertFalse(guardian.arena.colliderect(rect))
        self.assert_safe(game, tuple(game.player.position))

    def test_spawn_004_death_surrounded_by_multiple_enemies(self):
        game = make_game()
        entry = game.world.ENTRY_POINT
        living = [e for e in game.world.visible_enemies if e.health > 0][:3]
        for index, enemy in enumerate(living):
            angle = index * (2 * math.pi / 3)
            enemy.place_at(int(entry[0] + 100 * math.cos(angle)) - 4,
                           int(entry[1] + 100 * math.sin(angle)) - 23)
        game.world.sync_enemy_obstacles()
        game.world.safe_position = tuple(entry)
        defeat(game, first_living_enemy(game))
        self.assert_safe(game, tuple(game.player.position))

    def test_spawn_005_checkpoint_near_wall_or_building(self):
        game = make_game()
        building = game.world.buildings[0]
        game.world.safe_position = (building.centerx - 12, building.centery - 18)
        defeat(game, first_living_enemy(game))
        rect = pygame.Rect(game.player.position, game.player.rect.size)
        self.assertFalse(any(rect.colliderect(o) for o in game.world.obstacles))
        self.assert_safe(game, tuple(game.player.position))

    def test_spawn_006_checkpoint_near_npc_interaction(self):
        game = make_game()
        npc = game.world.npcs[0]
        game.world.safe_position = (npc.interaction_area.centerx - 12, npc.interaction_area.centery - 18)
        defeat(game, first_living_enemy(game))
        rect = pygame.Rect(game.player.position, game.player.rect.size)
        self.assertFalse(any(rect.colliderect(n.interaction_area) for n in game.world.npcs))
        self.assert_safe(game, tuple(game.player.position))

    def test_spawn_007_previously_safe_checkpoint_becomes_obstructed(self):
        game = make_game()
        game._activate_shrine_checkpoint((790, 710))
        stored = game.world.safe_position
        self.assertTrue(game._respawn_candidate_is_safe(stored))
        # Drop a living hostile directly onto the stored checkpoint.
        blocker = first_living_enemy(game)
        blocker.place_at(int(stored[0]) - 4, int(stored[1]) - 23)
        game.world.sync_enemy_obstacles()
        self.assertFalse(game._respawn_candidate_is_safe(stored))
        defeat(game, first_living_enemy(game))
        self.assert_safe(game, tuple(game.player.position))
        self.assertNotEqual(tuple(game.player.position), stored)

    def test_spawn_008_saved_checkpoint_outside_map_boundaries(self):
        game = make_game()
        game.world.safe_position = (-500.0, -500.0)
        defeat(game, first_living_enemy(game))
        position = tuple(game.player.position)
        self.assert_safe(game, position)
        world_w, world_h = game.world.WORLD_SIZE
        self.assertTrue(0 <= position[0] <= world_w and 0 <= position[1] <= world_h)

    def test_spawn_009_repeated_death_in_same_region(self):
        game = make_game()
        for _ in range(3):
            defeat(game, first_living_enemy(game))
            self.assert_safe(game, tuple(game.player.position))
            self.assertIsNone(game.combat)
            self.assertFalse(game.player.combat_locked)

    def test_spawn_010_death_after_traveling_to_another_region(self):
        game = make_game()
        game._travel(TravelOption(BurningVillageWorld, "burning_village", BurningVillageWorld.ENTRY_POINT, "Travel."))
        self.assertIsInstance(game.world, BurningVillageWorld)
        defeat(game, first_living_enemy(game))
        position = tuple(game.player.position)
        self.assert_safe(game, position)
        world_w, world_h = game.world.WORLD_SIZE
        self.assertTrue(0 <= position[0] <= world_w and 0 <= position[1] <= world_h)

    def test_spawn_011_death_after_activating_shrine_checkpoint(self):
        game = make_game()
        game._activate_shrine_checkpoint((790, 710))
        checkpoint = game.world.safe_position
        self.assertEqual(game.world.checkpoint_id, "shrine:790,710")
        defeat(game, first_living_enemy(game))
        self.assertEqual(tuple(game.player.position), checkpoint)
        self.assert_safe(game, checkpoint)

    def test_spawn_012_death_before_activating_any_checkpoint(self):
        game = make_game()
        self.assertIsNone(game.world.checkpoint_id)
        defeat(game, first_living_enemy(game))
        self.assertEqual(tuple(game.player.position), tuple(game.world.ENTRY_POINT))
        self.assert_safe(game, tuple(game.player.position))

    def test_spawn_016_combat_cleanup_after_respawn(self):
        game = make_game()
        game._slash_effect_started = 5.0
        game._slash_effect_heavy = True
        game.encounter_director.queue = ["kagehama_shade_stalker_02"]
        defeat(game, first_living_enemy(game))
        self.assertIsNone(game.combat)
        self.assertIsNone(game._combat_checkpoint)
        self.assertFalse(game.player.combat_locked)
        self.assertEqual(game._slash_effect_started, -1.0)
        self.assertFalse(game._slash_effect_heavy)
        self.assertIsNone(game.encounter_director.active_id)
        # Movement works again: a manual step is not blocked by a combat lock.
        self.assertFalse(game.player.combat_locked)

    def test_bug_001_engage_does_not_overwrite_the_checkpoint(self):
        game = make_game()
        game.world.safe_position = (802.0, 760.0)
        game.world.checkpoint_id = "shrine:790,710"
        enemy = first_living_enemy(game)
        game.player.position.update(enemy.center.x - 30, enemy.center.y)
        engage(game, enemy)
        self.assertEqual(game.world.safe_position, (802.0, 760.0))
        self.assertEqual(game.world.checkpoint_id, "shrine:790,710")

    def test_bug_002_candidate_validation_rejects_unsafe_spots(self):
        game = make_game()
        world_w, world_h = game.world.WORLD_SIZE
        self.assertFalse(game._respawn_candidate_is_safe((-40, -40)))
        self.assertFalse(game._respawn_candidate_is_safe((world_w + 40, world_h + 40)))
        building = game.world.buildings[0]
        self.assertFalse(game._respawn_candidate_is_safe((building.centerx - 12, building.centery - 18)))
        enemy = first_living_enemy(game)
        self.assertFalse(game._respawn_candidate_is_safe((enemy.center.x - 12, enemy.center.y - 18)))
        self.assertTrue(game._respawn_candidate_is_safe(tuple(game.world.ENTRY_POINT)))

    def test_bug_003_respawn_revalidates_the_stored_checkpoint(self):
        game = make_game()
        game.world.safe_position = (-100.0, -100.0)
        resolved = game._safe_respawn_position()
        self.assertTrue(game._respawn_candidate_is_safe(resolved))
        self.assertNotEqual(resolved, (-100.0, -100.0))


if __name__ == "__main__":
    unittest.main()