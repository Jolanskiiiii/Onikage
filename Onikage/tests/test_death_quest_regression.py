"""Death + quest regression suite: SPAWN-015 and campaign/reward/item preservation."""

from __future__ import annotations

import unittest

from respawn_fixtures import make_game, first_living_enemy, engage, force_result, defeat
from onikage.burning_village import BurningVillageWorld
from onikage.masks import MaskType
from onikage.quests import QuestStatus
from onikage.weapons import WeaponType


class DeathQuestRegressionTests(unittest.TestCase):
    def test_spawn_015_quest_progression_survives_death(self):
        game = make_game()
        quest = game.quest_log.get("grave_for_the_nameless")
        quest.discovered = True
        quest.status = QuestStatus.ACTIVE
        quest.stage_index = 1
        objective = quest.definition.stages[1].objectives[0]
        quest.counters[objective.key] = 1
        defeat(game, first_living_enemy(game))
        self.assertEqual(quest.status, QuestStatus.ACTIVE)
        self.assertEqual(quest.stage_index, 1)
        self.assertEqual(quest.counters[objective.key], 1)

    def test_completed_quests_are_not_reset_by_death(self):
        game = make_game()
        quest = game.quest_log.get("merchants_lost_ledger")
        quest.discovered = True
        quest.status = QuestStatus.COMPLETED
        defeat(game, first_living_enemy(game))
        self.assertEqual(quest.status, QuestStatus.COMPLETED)

    def test_victory_rewards_are_not_duplicated_after_a_later_death(self):
        game = make_game()
        enemy = first_living_enemy(game)
        engage(game, enemy)
        force_result(game, "victory")
        game._resolve_combat()
        experience_after_win = game.player.experience
        self.assertTrue(enemy.reward_granted)
        # Revive the same foe and win again: the reward must not pay out twice.
        enemy.health = enemy.max_health
        engage(game, enemy)
        force_result(game, "victory")
        game._resolve_combat()
        self.assertEqual(game.player.experience, experience_after_win)
        # A subsequent death must not roll back the already-granted reward flag.
        defeat(game, first_living_enemy(game))
        self.assertTrue(enemy.reward_granted)

    def test_permanent_items_are_kept_after_death(self):
        game = make_game()
        game.player.weapon_inventory.acquire(WeaponType.ODACHI)
        game.player.mask_manager.defeat_guardian(MaskType.WRATH)
        defeat(game, first_living_enemy(game))
        self.assertIn(WeaponType.ODACHI, game.player.weapon_inventory.owned)
        self.assertIn(MaskType.WRATH, game.player.mask_manager.owned)

    def test_boss_encounter_state_is_restored_on_defeat(self):
        game = make_game(BurningVillageWorld())
        guardian = next(e for e in game.world.visible_enemies if e.is_guardian)
        guardian.activate()
        engage(game, guardian)
        guardian.health = 40
        force_result(game, "defeat")
        game._resolve_combat()
        self.assertEqual(guardian.health, guardian.max_health)
        self.assertFalse(guardian.reward_granted)
        self.assertNotIn("ashen_oni", game.campaign.defeated_guardians)

    def test_campaign_unlocks_survive_death(self):
        game = make_game()
        game.campaign.unlock_region("burning_village")
        defeat(game, first_living_enemy(game))
        self.assertIn("burning_village", game.campaign.unlocked_regions)

    def test_defeat_does_not_auto_engage_the_next_encounter(self):
        game = make_game()
        game.encounter_director.queue = ["kagehama_shade_stalker_02"]
        defeat(game, first_living_enemy(game))
        self.assertIsNone(game.combat)
        self.assertIsNone(game.encounter_director.active_id)
        self.assertFalse(game.player.combat_locked)


if __name__ == "__main__":
    unittest.main()