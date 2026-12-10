from __future__ import annotations

from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

import pygame

from onikage.burning_village import BurningVillageWorld
from onikage.campaign import LORE_FRAGMENTS, REGION_ORDER, CampaignProgress
from onikage.cedar_forest import CedarForestWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.art.fonts.ui import create_ui_fonts
from onikage.encounters import SPAWNS, SPAWN_BY_ID
from onikage.game import Game, TravelOption
from onikage.game_state import GameManager, GameState
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.masks import MaskManager
from onikage.player import Player
from onikage.progression import (
    PlayerProgression,
    apply_reward,
    damage_reduction,
    experience_for_level,
    experience_to_next_level,
    max_health_for_level,
    max_stamina_for_level,
    outgoing_damage_multiplier,
)
from onikage.quest_content import (
    QUEST_BY_ID,
    QUEST_DEFINITIONS,
    QUEST_SITES,
    _CASEFILE_ROLE_SETS,
)
from onikage.quests import QuestLog, QuestReward, QuestStatus
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.save_data import SAVE_VERSION, SaveData
from onikage.village import VillageWorld
from onikage.weapons import WEAPON_DEFINITIONS, WeaponInventory, WeaponType


ROOT = Path(__file__).resolve().parents[1]
MAIN_IDS = (
    "village_shrine_prayer",
    "ashes_of_home",
    "names_below_water",
    "path_of_fear",
    "empty_throne",
    "world_without_names",
)
CASEFILE_IDS = (
    "well_of_counted_names", "millers_final_measure", "bridge_of_borrowed_voices",
    "field_that_refused_rain", "watchmans_extra_bell", "road_before_the_gate",
    "arsonists_ashprint", "oven_without_bread", "cart_that_came_back",
    "child_behind_the_smoke", "captains_unburned_seal", "last_house_standing",
    "second_ferry_coin", "temples_unpaid_prayer", "lock_beneath_the_altar",
    "widows_river_name", "bell_below_the_silt", "channel_that_remembered",
    "hunters_second_quiver", "tree_with_two_shadows", "traveler_who_came_back",
    "antler_covenant", "path_marked_in_ash", "forests_last_witness",
    "servants_second_bowl", "order_beneath_the_order", "captains_empty_armor",
    "bell_ringers_true_name", "crowns_hidden_thread", "gate_within_the_gate",
    "memory_that_kept_rain", "reflection_that_followed", "name_left_in_the_dust",
    "door_with_two_handles", "witness_who_forgot", "road_after_the_bell",
)
REGIONAL_COUNTS = {
    "kagehama_village": 16,
    "burning_village": 15,
    "drowned_temple": 15,
    "cedar_forest": 15,
    "kurogane_castle": 15,
    "realm_between_worlds": 14,
}
GIVERS = {
    "Hana, Village Keeper",
    "Jin, Traveling Merchant",
    "Masanori, Village Elder",
    "Yurei, Name Keeper",
    "Yurei, Forest Witness",
    "Masanori, Castle Warden",
    "Hana's Echo",
}
GUARDIANS = {
    "burning_village": "guardian_ashen_oni",
    "drowned_temple": "guardian_weeping_bride",
    "cedar_forest": "guardian_hollow_stalker",
    "kurogane_castle": "guardian_fallen_shogun",
    "realm_between_worlds": "guardian_nameless_one",
}
WORLDS = {
    "kagehama_village": VillageWorld,
    "burning_village": BurningVillageWorld,
    "drowned_temple": DrownedTempleWorld,
    "cedar_forest": CedarForestWorld,
    "kurogane_castle": KuroganeCastleWorld,
    "realm_between_worlds": RealmBetweenWorlds,
}


class QuestContentTests(unittest.TestCase):
    def test_exact_registry_size_and_regional_counts(self):
        self.assertIsInstance(QUEST_DEFINITIONS, tuple)
        self.assertEqual(len(QUEST_DEFINITIONS), 90)
        self.assertEqual(Counter(quest.region for quest in QUEST_DEFINITIONS), REGIONAL_COUNTS)
        self.assertEqual(len(QUEST_BY_ID), 90)
        self.assertEqual(set(QUEST_BY_ID), {quest.quest_id for quest in QUEST_DEFINITIONS})
        for quest in QUEST_DEFINITIONS:
            self.assertIs(QUEST_BY_ID[quest.quest_id], quest)

    def test_legacy_ids_and_all_giver_names_are_preserved(self):
        self.assertTrue({"village_shrine_prayer", "names_on_stone", "merchants_lost_ledger"} <= set(QUEST_BY_ID))
        self.assertEqual({quest.giver for quest in QUEST_DEFINITIONS}, GIVERS)

    def test_objective_targets_and_sites_are_valid(self):
        required_sites = set()
        for quest in QUEST_DEFINITIONS:
            for stage in quest.stages:
                for objective in stage.objectives:
                    with self.subTest(quest=quest.quest_id, objective=objective.key):
                        self.assertGreaterEqual(objective.count, 1)
                        self.assertTrue(objective.description)
                        if objective.kind == "defeat":
                            self.assertIn(objective.target, SPAWN_BY_ID)
                            self.assertEqual(SPAWN_BY_ID[objective.target].region, quest.region)
                            self.assertEqual(objective.count, 1)
                        elif objective.kind in {"inspect", "collect"}:
                            if objective.target == "village_shrine":
                                self.assertEqual(quest.quest_id, "village_shrine_prayer")
                            else:
                                key = (quest.region, objective.target)
                                self.assertIn(key, QUEST_SITES)
                                required_sites.add(key)
                        elif objective.kind == "talk":
                            self.assertIn(objective.target, GIVERS)
        self.assertEqual(required_sites, set(QUEST_SITES))
        self.assertNotIn(("kagehama_village", "village_shrine"), QUEST_SITES)

    def test_turn_ins_match_givers_and_final_talk_objectives(self):
        for quest in QUEST_DEFINITIONS:
            with self.subTest(quest=quest.quest_id):
                self.assertEqual(quest.turn_in, quest.giver)
                self.assertEqual(len(quest.stages[-1].objectives), 1)
                final = quest.stages[-1].objectives[0]
                self.assertEqual((final.kind, final.target), ("talk", quest.turn_in))

    def test_main_chain_and_guardian_endings(self):
        for index, quest_id in enumerate(MAIN_IDS):
            quest = QUEST_BY_ID[quest_id]
            expected = () if index == 0 else (MAIN_IDS[index - 1],)
            self.assertEqual(quest.prerequisites, expected)
            if index == 0:
                self.assertEqual(len(quest.stages), 2)
                first = quest.stages[0].objectives[0]
                self.assertEqual((first.kind, first.target), ("inspect", "village_shrine"))
                self.assertNotEqual(first.kind, "defeat")
            else:
                guardian_stage = quest.stages[-2]
                self.assertEqual(
                    [(objective.kind, objective.target) for objective in guardian_stage.objectives],
                    [("defeat", GUARDIANS[quest.region])],
                )
                earlier_kinds = {objective.kind for stage in quest.stages[:-2] for objective in stage.objectives}
                self.assertTrue({"inspect", "collect", "defeat"} <= earlier_kinds)
                self.assertTrue(any(
                    SPAWN_BY_ID[objective.target].kind == "standard"
                    for stage in quest.stages[:-2] for objective in stage.objectives
                    if objective.kind == "defeat"
                ))
                self.assertTrue(any(
                    SPAWN_BY_ID[objective.target].kind == "miniboss"
                    for stage in quest.stages[:-2] for objective in stage.objectives
                    if objective.kind == "defeat"
                ))

    def test_side_quests_are_substantial_stories(self):
        for quest in QUEST_DEFINITIONS:
            if quest.quest_id in MAIN_IDS:
                continue
            with self.subTest(quest=quest.quest_id):
                self.assertIn(len(quest.stages), (2, 3, 4, 5, 8))
                kinds = {objective.kind for stage in quest.stages for objective in stage.objectives}
                self.assertTrue({"defeat", "talk"} <= kinds)
                self.assertTrue(kinds & {"inspect", "collect"})
                self.assertGreater(len(quest.description), 40)

    def test_each_region_has_five_expanded_investigations(self):
        expanded = [
            quest for quest in QUEST_DEFINITIONS
            if quest.quest_id not in MAIN_IDS and len(quest.stages) in (4, 5)
        ]
        self.assertEqual(len(expanded), 30)
        self.assertEqual(Counter(quest.region for quest in expanded), {region: 5 for region in REGION_ORDER})
        for quest in expanded:
            defeats = [
                objective.target for stage in quest.stages for objective in stage.objectives
                if objective.kind == "defeat"
            ]
            self.assertEqual(len(defeats), 3)
            self.assertEqual(sum(SPAWN_BY_ID[target].kind == "miniboss" for target in defeats), 1 if quest.quest_id in {
                "unburied_warning", "bellmakers_debt", "last_lamp_at_dusk",
                "names_in_the_soot", "furnace_for_no_one", "ashes_that_speak",
                "ferrymans_last_fare", "debt_paid_in_salt", "channel_that_closed",
                "hunters_empty_quiver", "tree_that_would_not_witness", "path_with_no_shadow",
                "servants_empty_bowl", "bell_rope_still_warm", "gate_that_opened_inward",
                "memory_of_rain", "name_spoken_backward", "witness_after_the_end",
            } else 0)

    def test_second_arc_casefiles_have_twelve_dedicated_standard_enemies(self):
        casefiles = [quest for quest in QUEST_DEFINITIONS if len(quest.stages) == 8]
        self.assertEqual(len(casefiles), 36)
        self.assertEqual({quest.quest_id for quest in casefiles}, set(CASEFILE_IDS))
        self.assertEqual(Counter(quest.region for quest in casefiles), {region: 6 for region in REGION_ORDER})
        for quest in casefiles:
            with self.subTest(quest=quest.quest_id):
                objectives = [objective for stage in quest.stages for objective in stage.objectives]
                defeats = [objective for objective in objectives if objective.kind == "defeat"]
                sites = [
                    objective.target for objective in objectives
                    if objective.kind in {"inspect", "collect"}
                ]
                self.assertEqual(len(objectives), 15)
                self.assertEqual(len(defeats), 12)
                self.assertEqual(len({objective.target for objective in defeats}), 12)
                self.assertTrue(all(SPAWN_BY_ID[objective.target].kind == "standard" for objective in defeats))
                start_index = 7 + (CASEFILE_IDS.index(quest.quest_id) % 6) * 6
                self.assertEqual(
                    {objective.target.rsplit("_", 1)[1] for objective in defeats},
                    {f"{index:02d}" for index in range(start_index, start_index + 6)},
                )
                self.assertEqual(len(sites), 2)
                self.assertEqual(len(set(sites)), 2)
                self.assertTrue(all((quest.region, target) in QUEST_SITES for target in sites))

    def test_every_objective_sentence_belongs_to_one_quest(self):
        """The casefiles used to share twelve phrases, so 432 objectives read alike."""
        self.assertEqual(set(_CASEFILE_ROLE_SETS), set(CASEFILE_IDS))
        for quest_id, roles in _CASEFILE_ROLE_SETS.items():
            with self.subTest(quest=quest_id):
                self.assertEqual(len(roles), 12)
                self.assertEqual(len(set(roles)), 12)
                self.assertTrue(all(role and not role.endswith(".") for role in roles))
        owners: dict[str, set[str]] = {}
        for quest in QUEST_DEFINITIONS:
            for stage in quest.stages:
                for objective in stage.objectives:
                    owners.setdefault(objective.description, set()).add(quest.quest_id)
        shared = {text: sorted(ids) for text, ids in owners.items() if len(ids) > 1}
        self.assertEqual(shared, {})

    def test_starting_region_givers_have_a_request_on_a_fresh_save(self):
        log = QuestLog()
        log.register_all(QUEST_DEFINITIONS)
        givers = {quest.giver for quest in QUEST_DEFINITIONS if quest.region == "kagehama_village"}
        for giver in sorted(givers):
            with self.subTest(giver=giver):
                self.assertTrue(log.available_for(giver, "kagehama_village"))
        self.assertEqual(QUEST_BY_ID["orchard_covenant"].prerequisites, ())
        self.assertEqual(
            [quest.quest_id for quest in log.available_for("Masanori, Village Elder", "kagehama_village")],
            ["orchard_covenant"],
        )

    def test_expanded_registry_totals(self):
        self.assertEqual(sum(len(quest.stages) for quest in QUEST_DEFINITIONS), 489)
        self.assertEqual(sum(
            len(stage.objectives) for quest in QUEST_DEFINITIONS for stage in quest.stages
        ), 852)
        self.assertEqual(len(QUEST_SITES), 176)
        self.assertEqual(len(SPAWNS), 609)
        self.assertEqual(Counter(spawn.kind for spawn in SPAWNS), {
            "standard": 574,
            "miniboss": 30,
            "guardian": 5,
        })

    def test_prerequisites_are_reachable_and_region_local(self):
        for quest in QUEST_DEFINITIONS:
            for required in quest.prerequisites:
                self.assertIn(required, QUEST_BY_ID)
                self.assertTrue(required in MAIN_IDS or QUEST_BY_ID[required].region == quest.region)

        visited = set()
        visiting = set()

        def visit(quest_id):
            self.assertNotIn(quest_id, visiting, "Prerequisite cycle detected")
            if quest_id in visited:
                return
            visiting.add(quest_id)
            for required in QUEST_BY_ID[quest_id].prerequisites:
                visit(required)
            visiting.remove(quest_id)
            visited.add(quest_id)

        for quest_id in QUEST_BY_ID:
            visit(quest_id)
        self.assertEqual(visited, set(QUEST_BY_ID))
        initially_available = [quest for quest in QUEST_DEFINITIONS if not quest.prerequisites]
        self.assertGreater(len(initially_available), 1)

    def test_later_regions_have_a_primary_giver(self):
        expected = {
            "burning_village": "Jin, Traveling Merchant",
            "drowned_temple": "Yurei, Name Keeper",
            "cedar_forest": "Yurei, Forest Witness",
            "kurogane_castle": "Masanori, Castle Warden",
            "realm_between_worlds": "Hana's Echo",
        }
        for region, giver in expected.items():
            quests = [quest for quest in QUEST_DEFINITIONS if quest.region == region]
            self.assertGreater(sum(quest.giver == giver for quest in quests), len(quests) / 2)

    def test_every_quest_giver_is_present_in_its_region(self):
        for region, world_type in WORLDS.items():
            names = {npc.name for npc in world_type().npcs}
            for quest in QUEST_DEFINITIONS:
                if quest.region == region:
                    with self.subTest(region=region, quest=quest.quest_id):
                        self.assertIn(quest.giver, names)

    def test_encounters_are_one_time_and_not_shared(self):
        targets = [
            objective.target
            for quest in QUEST_DEFINITIONS
            for stage in quest.stages
            for objective in stage.objectives
            if objective.kind == "defeat"
        ]
        self.assertEqual(len(targets), len(set(targets)))
        kinds = Counter(SPAWN_BY_ID[target].kind for target in targets)
        self.assertGreater(kinds["standard"], 0)
        self.assertGreater(kinds["miniboss"], 0)
        self.assertEqual(kinds["guardian"], 5)

    def test_stage_activation_covers_every_encounter_in_small_fixed_groups(self):
        activated: set[str] = set()
        largest_group = 0
        for definition in QUEST_DEFINITIONS:
            log = QuestLog()
            log.register(definition)
            quest = log.get(definition.quest_id)
            quest.status = QuestStatus.ACTIVE
            for stage_index in range(len(definition.stages)):
                quest.stage_index = stage_index
                targets = log.current_defeat_targets()
                activated.update(targets)
                largest_group = max(largest_group, len(targets))
        expected = {
            objective.target
            for definition in QUEST_DEFINITIONS
            for stage in definition.stages
            for objective in stage.objectives
            if objective.kind == "defeat"
        }
        self.assertEqual(activated, expected)
        self.assertLessEqual(largest_group, 3)

    def test_reward_fields_are_valid(self):
        for quest in QUEST_DEFINITIONS:
            reward = quest.rewards
            with self.subTest(quest=quest.quest_id):
                for value in (reward.experience, reward.rations, reward.upgrade_tokens):
                    self.assertIsInstance(value, int)
                    self.assertNotIsInstance(value, bool)
                    self.assertGreaterEqual(value, 0)
                if reward.weapon is not None:
                    self.assertIn(WeaponType(reward.weapon), WeaponType)
                if reward.lore is not None:
                    self.assertIn(reward.lore, LORE_FRAGMENTS)

    def test_site_coverage_bounds_and_accessibility(self):
        positions = []
        main_sites = {
            objective.target
            for quest_id in MAIN_IDS
            for stage in QUEST_BY_ID[quest_id].stages
            for objective in stage.objectives
            if objective.kind in {"inspect", "collect"} and objective.target != "village_shrine"
        }
        for (region, target), site in QUEST_SITES.items():
            with self.subTest(region=region, target=target):
                self.assertIn(region, REGION_ORDER)
                self.assertEqual(len(site), 4)
                x, y, label, description = site
                self.assertIsInstance(x, int)
                self.assertIsInstance(y, int)
                self.assertTrue(0 <= x < 2688)
                self.assertTrue(0 <= y < 1920)
                self.assertTrue(label)
                self.assertTrue(description)
                positions.append((region, x, y))
                world = WORLDS[region]()
                body = pygame.Rect(x - 12, y - 18, 24, 36)
                self.assertFalse(any(body.colliderect(obstacle) for obstacle in world.obstacles))
                if target in main_sites:
                    self.assertTrue(world._is_road(x // world.TILE_SIZE, y // world.TILE_SIZE))
        self.assertEqual(len(positions), len(set(positions)))


class QuestGuidanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode(Game.SCREEN_SIZE)
        pygame.font.init()

    def make_game(self):
        game = Game.__new__(Game)
        game.world = VillageWorld()
        game.player = Player(755, 580)
        game.quest_log = QuestLog()
        game.quest_log.register_all(QUEST_DEFINITIONS)
        game.campaign = CampaignProgress(unlocked_regions=list(REGION_ORDER))
        game.state_manager = GameManager()
        game.state_manager.transition_to(GameState.EXPLORATION)
        game.region_states = {}
        game.camera = pygame.Vector2()
        game.notice = ""
        game.notice_time = 0.0
        game.audio = Mock()
        game._save_progress = Mock(return_value=True)
        game.journal_selection = 0
        game.journal_scroll = 0
        game.screen = pygame.Surface(Game.SCREEN_SIZE)
        game.overlay_surface = pygame.Surface(Game.SCREEN_SIZE, pygame.SRCALPHA)
        game.title_font, game.body_font, game.small_font = create_ui_fonts()
        return game

    def activate(self, game, quest_id, *, ready=False):
        quest = game.quest_log.get(quest_id)
        quest.discovered = True
        quest.status = QuestStatus.READY_TO_TURN_IN if ready else QuestStatus.ACTIVE
        return quest

    def test_defeated_enemies_supply_credit_when_a_stage_is_reached(self):
        game = self.make_game()
        quest = self.activate(game, "grave_for_the_nameless")
        targets = [
            "kagehama_shade_stalker_02",
            "kagehama_grave_acolyte_02",
            "kagehama_shade_stalker_03",
        ]
        for target in targets:
            enemy = next(enemy for enemy in game.world.enemies if enemy.spawn_id == target)
            enemy.health = 0

        game._sync_quest_defeats()
        game._sync_quest_defeats()

        self.assertEqual(quest.stage_index, 2)
        self.assertEqual(quest.counters, {})
        self.assertEqual(quest.status, QuestStatus.ACTIVE)

    def test_expanded_save_registry_preserves_legacy_quest_progress(self):
        legacy = SaveData().to_dict()
        legacy["version"] = 1
        legacy["active_quest_ids"] = ["names_on_stone"]
        legacy["completed_quest_ids"] = ["merchants_lost_ledger"]

        loaded = SaveData.from_dict(legacy)
        log = QuestLog()
        log.register_all(QUEST_DEFINITIONS)
        log.restore(loaded.quests, loaded.active_quest_ids, loaded.completed_quest_ids)

        self.assertEqual(loaded.version, SAVE_VERSION)
        self.assertEqual(len(log.quests), 90)
        self.assertEqual(log.get("names_on_stone").status, QuestStatus.ACTIVE)
        self.assertEqual(log.get("merchants_lost_ledger").status, QuestStatus.COMPLETED)
        self.assertEqual(log.get("unburied_warning").status, QuestStatus.AVAILABLE)

    def test_expanded_enemy_and_quest_state_round_trips_together(self):
        game = self.make_game()
        quest = self.activate(game, "grave_for_the_nameless")
        enemy = game.world.enemy_by_id("kagehama_shade_stalker_02")
        enemy.health = 0
        game._sync_quest_defeats()
        saved = SaveData(
            active_quest_ids=[quest.quest_id],
            quests=game.quest_log.to_dict(),
            region_states={"kagehama_village": game.world.snapshot()},
        )

        loaded = SaveData.from_dict(saved.to_dict())
        world = VillageWorld()
        world.restore_snapshot(loaded.region_states["kagehama_village"])
        log = QuestLog()
        log.register_all(QUEST_DEFINITIONS)
        log.restore(loaded.quests, loaded.active_quest_ids, loaded.completed_quest_ids)

        self.assertEqual(world.enemy_by_id(enemy.spawn_id).health, 0)
        restored = log.get(quest.quest_id)
        self.assertEqual(restored.status, QuestStatus.ACTIVE)
        self.assertEqual(restored.stage_index, 0)
        self.assertEqual(restored.counters, {"defeat:kagehama_shade_stalker_02": 1})

    def test_every_quest_stage_fits_the_journal_and_hud_flow(self):
        """The detail column and the HUD card size to their text, so no row may
        paint over the next one and no line may be dropped."""
        _, body_font, small_font = create_ui_fonts()
        log = QuestLog()
        log.register_all(QUEST_DEFINITIONS)
        for definition in QUEST_DEFINITIONS:
            quest = log.get(definition.quest_id)
            quest.status = QuestStatus.ACTIVE
            desc = min(3, len(Game._wrap_lines(definition.description, small_font, 536)))
            for stage_index in range(len(definition.stages)):
                quest.stage_index = stage_index
                objective = Game._wrap_lines(quest.current_objective, body_font, 536)
                with self.subTest(quest=definition.quest_id, stage=stage_index):
                    self.assertLessEqual(len(objective), 4)
                    label_y = 112 + 24 * (desc - 1) + 27
                    objective_y = label_y + 27
                    giver_y = objective_y + 28 * (len(objective) - 1) + 35
                    self.assertLessEqual(giver_y + 48 + 21, 412)
                    hud_lines = len(Game._wrap_lines(quest.current_objective, small_font, 372))
                    self.assertLessEqual(18 + 70 + 24 * (hud_lines - 1), Game.SCREEN_SIZE[1] - 40)

    def test_quest_offer_and_journal_text_fit_their_panels(self):
        _, body_font, small_font = create_ui_fonts()

        def line_count(text, font, width):
            lines = 0
            current = ""
            for word in text.split():
                candidate = f"{current} {word}".strip()
                if font.size(candidate)[0] > width and current:
                    lines += 1
                    current = word
                else:
                    current = candidate
            return lines + bool(current)

        for definition in QUEST_DEFINITIONS:
            with self.subTest(quest=definition.quest_id):
                self.assertLessEqual(body_font.size(definition.title)[0], 690)
                self.assertLessEqual(small_font.size(definition.title)[0], 270)
                self.assertLessEqual(line_count(definition.description, small_font, 690), 3)
                self.assertLessEqual(line_count(definition.description, small_font, 536), 3)
                offer_objective = "; ".join(
                    objective.description or f"{objective.kind.title()} {objective.target.replace('_', ' ')}"
                    for objective in definition.stages[0].objectives
                )
                self.assertLessEqual(line_count(offer_objective, body_font, 690), 3)
                reward = definition.rewards
                details = []
                if reward.experience:
                    details.append(f"{reward.experience} XP")
                if reward.rations:
                    details.append(f"{reward.rations} ration" + ("s" if reward.rations != 1 else ""))
                if reward.upgrade_tokens:
                    details.append(f"{reward.upgrade_tokens} upgrade seals")
                if reward.weapon:
                    details.append(WEAPON_DEFINITIONS[WeaponType(reward.weapon)].display_name)
                reward_text = "REWARD  " + ("  ·  ".join(details) if details else "None")
                self.assertLessEqual(small_font.size(reward_text)[0], 690)
                self.assertLessEqual(small_font.size(reward_text)[0], 536)
                giver = f"{definition.region.upper()}  ·  {definition.giver}"
                self.assertLessEqual(small_font.size(giver)[0], 536)

    def test_site_enemy_npc_and_shrine_targets_use_world_coordinates(self):
        game = self.make_game()
        merchant = self.activate(game, "merchants_lost_ledger")
        expected_sites = []
        for objective in merchant.definition.stages[0].objectives:
            site = game.world.quest_sites[objective.target]
            expected_sites.append((
                "site", objective.target, site[0][0], site[0][1],
                site[1].split(":", 1)[0],
            ))
        self.assertEqual(game._objective_targets(merchant), expected_sites)

        bell = self.activate(game, "bell_without_a_ringer")
        bell.stage_index = 1
        enemy_targets = game._objective_targets(bell)
        self.assertEqual(len(enemy_targets), 3)
        for kind, spawn_id, x, y, label in enemy_targets:
            enemy = game.world.enemy_by_id(spawn_id)
            self.assertEqual((kind, x, y, label), (
                "enemy", enemy.rect.centerx, enemy.rect.centery, enemy.name,
            ))

        merchant.status = QuestStatus.READY_TO_TURN_IN
        jin = next(npc for npc in game.world.npcs if npc.name == merchant.definition.turn_in)
        self.assertEqual(game._objective_targets(merchant), [(
            "npc", jin.name, jin.position[0], jin.position[1], jin.name,
        )])

        shrine = self.activate(game, "village_shrine_prayer")
        self.assertEqual(game._objective_targets(shrine), [(
            "site", "village_shrine", game.world.shrine_rect.centerx,
            game.world.shrine_rect.top, "Village Shrine",
        )])

    def test_tracked_quest_priority_is_deterministic(self):
        game = self.make_game()
        side = self.activate(game, "merchants_lost_ledger")
        main = self.activate(game, "village_shrine_prayer")
        self.assertIs(game._tracked_quest(), main)
        game.quest_log.set_tracked(side.quest_id, True)
        self.assertIs(game._tracked_quest(), side)
        side.tracked = False
        ready = self.activate(game, "names_on_stone", ready=True)
        self.assertIs(game._tracked_quest(), ready)
        ready.status = QuestStatus.COMPLETED
        self.assertIs(game._tracked_quest(), main)
        main.status = QuestStatus.COMPLETED
        self.assertIs(game._tracked_quest(), side)

    def test_visible_site_guidance_tracks_the_current_objective(self):
        game = self.make_game()
        merchant = self.activate(game, "merchants_lost_ledger")
        game.quest_log.set_tracked(merchant.quest_id, True)
        game._refresh_quest_guidance()
        self.assertEqual(game.world.visible_quest_sites, {
            objective.target for objective in merchant.definition.stages[0].objectives
        })
        merchant.status = QuestStatus.READY_TO_TURN_IN
        game._refresh_quest_guidance()
        self.assertEqual(game.world.visible_quest_sites, set())

    def test_journal_keyboard_mouse_and_wheel_selection_scroll(self):
        game = self.make_game()
        for definition in QUEST_DEFINITIONS[:8]:
            game.quest_log.discover(definition.quest_id)
        game.journal_selection = 7
        game.journal_scroll = 4
        game._handle_quest_log_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_DOWN}))
        self.assertEqual((game.journal_selection, game.journal_scroll), (7, 4))
        game._handle_quest_log_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_PAGEUP}))
        self.assertEqual((game.journal_selection, game.journal_scroll), (3, 3))
        game._handle_quest_log_event(pygame.event.Event(pygame.MOUSEWHEEL, {"y": -2}))
        self.assertEqual(game.journal_selection, 1)
        game._handle_quest_log_event(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (250, 405)},
        ))
        self.assertEqual(game.journal_selection, 2)

    def test_journal_tracking_and_exploration_hotkey_are_exclusive(self):
        game = self.make_game()
        for definition in QUEST_DEFINITIONS[:8]:
            game.quest_log.discover(definition.quest_id)
        first = self.activate(game, QUEST_DEFINITIONS[0].quest_id)
        second = self.activate(game, "merchants_lost_ledger")
        game.journal_selection = 0
        game._track_selected_quest()
        self.assertTrue(first.tracked)
        game.journal_selection = game._journal_quests().index(second)
        game._track_selected_quest()
        self.assertFalse(first.tracked)
        self.assertTrue(second.tracked)
        with patch("pygame.event.get", return_value=[pygame.event.Event(
            pygame.KEYDOWN, {"key": pygame.K_t},
        )]):
            game._handle_events()
        self.assertTrue(first.tracked)
        self.assertFalse(second.tracked)

    def test_hud_renders_staged_counters_experience_and_rations(self):
        game = self.make_game()
        merchant = self.activate(game, "merchants_lost_ledger")
        game.quest_log.set_tracked(merchant.quest_id, True)
        game.player.experience = 10
        game.player.rations = 3
        game.small_font = Mock(wraps=game.small_font)
        game.body_font = Mock(wraps=game.body_font)
        game._draw_hud()
        rendered = [call.args[0] for call in game.small_font.render.call_args_list]
        # The readout column paints a dim key and its brighter numbers as separate
        # glyphs so they can be right-aligned; assert both halves are present.
        self.assertIn("XP", rendered)
        self.assertIn("10/50", rendered)
        self.assertTrue(any("RATIONS 3" in text for text in rendered))
        objective_lines = [
            call.args[0]
            for font in (game.body_font, game.small_font)
            for call in font.render.call_args_list
        ]
        self.assertTrue(any("Recover the ledger" in text for text in objective_lines))
        self.assertTrue(any("0/1" in text for text in objective_lines))

    def test_quest_offer_uses_pending_request_and_turn_in_labels(self):
        game = self.make_game()
        game.pending_quest_id = "merchants_lost_ledger"
        game.title_font = Mock(wraps=game.title_font)
        game.body_font = Mock(wraps=game.body_font)
        game.small_font = Mock(wraps=game.small_font)
        game._draw_quest_offer()
        self.assertIn("A NEW REQUEST", [
            call.args[0] for call in game.title_font.render.call_args_list
        ])
        self.assertIn("The Merchant's Lost Ledger", [
            call.args[0] for call in game.body_font.render.call_args_list
        ])
        merchant = self.activate(game, "merchants_lost_ledger", ready=True)
        game.title_font.reset_mock()
        game.small_font.reset_mock()
        game._draw_quest_offer()
        self.assertIn("REQUEST COMPLETE", [
            call.args[0] for call in game.title_font.render.call_args_list
        ])
        self.assertIn("TURN IN", [call.args[0] for call in game.small_font.render.call_args_list])
        self.assertEqual(merchant.status, QuestStatus.READY_TO_TURN_IN)

    def test_travel_preserves_the_regional_checkpoint(self):
        game = self.make_game()
        game.world.safe_position = (802.0, 760.0)
        game.world.checkpoint_id = "shrine:790,710"
        game.player.position.update(900, 620)
        game.player.rect.topleft = (900, 620)
        option = TravelOption(
            BurningVillageWorld, "burning_village", (1640, 580), "Travel test.",
        )
        game._travel(option)
        outgoing = game.region_states["kagehama_village"]
        self.assertEqual(outgoing["safe_position"], [802.0, 760.0])
        self.assertEqual(outgoing["checkpoint_id"], "shrine:790,710")
        self.assertIsInstance(game.world, BurningVillageWorld)
        self.assertEqual(tuple(game.world.safe_position), BurningVillageWorld.ENTRY_POINT)
        self.assertIsNone(game.world.checkpoint_id)
        self.assertEqual(tuple(game.player.position), option.entry_point)
        game._save_progress.assert_called_once_with()

    def test_travel_leaves_taken_loot_on_the_shelf(self):
        """Each chapter is built from the same base map, so each one re-declares the Yari."""
        game = self.make_game()
        self.assertEqual([pickup.weapon_type for pickup in game.world.weapon_pickups], [WeaponType.YARI])
        game.player.weapon_inventory.acquire(WeaponType.YARI)
        game._prune_owned_pickups()
        self.assertEqual(game.world.weapon_pickups, [])

        game._travel(TravelOption(
            BurningVillageWorld, "burning_village", (1640, 580), "Travel test.",
        ))
        self.assertEqual(game.world.weapon_pickups, [])


class ProgressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))

    def test_experience_thresholds_and_derived_statistics(self):
        self.assertEqual(experience_for_level(1), 50)
        self.assertEqual(experience_for_level(2), 80)
        self.assertEqual(experience_for_level(20), 2330)
        self.assertEqual(max_health_for_level(1), 100)
        self.assertEqual(max_health_for_level(20), 290)
        self.assertEqual(max_stamina_for_level(1), 100)
        self.assertEqual(max_stamina_for_level(20), 195)
        self.assertEqual(outgoing_damage_multiplier(1), 1.0)
        self.assertAlmostEqual(outgoing_damage_multiplier(20), 1.76)
        self.assertEqual(damage_reduction(1), 0.0)
        self.assertAlmostEqual(damage_reduction(20), 0.38)
        self.assertEqual(damage_reduction(25), 0.40)

    def test_repeated_level_ups_and_remaining_experience(self):
        progression = PlayerProgression()
        self.assertEqual(progression.experience_to_next_level, 50)
        self.assertEqual(progression.gain_experience(49), [])
        level_ups = progression.gain_experience(201)
        self.assertEqual([entry["level"] for entry in level_ups], [2, 3, 4])
        self.assertEqual(level_ups[-1], {"level": 4, "max_health": 130, "max_stamina": 115})
        self.assertEqual(progression.experience, 0)
        self.assertEqual(experience_to_next_level(progression.level, progression.experience), 170)
        self.assertEqual(progression.max_health, 130)
        self.assertEqual(progression.max_stamina, 115)
        self.assertAlmostEqual(progression.outgoing_damage_multiplier, 1.12)
        self.assertAlmostEqual(progression.damage_reduction, 0.06)

    def test_level_cap_and_input_validation(self):
        progression = PlayerProgression(level=19)
        self.assertEqual(len(progression.gain_experience(100000)), 1)
        self.assertEqual(progression.level, 20)
        self.assertEqual(progression.experience, 0)
        self.assertEqual(progression.experience_to_next_level, 0)
        self.assertEqual(progression.gain_experience(500), [])
        with self.assertRaises(ValueError):
            PlayerProgression(level=21)
        with self.assertRaises(ValueError):
            PlayerProgression(experience=-1)
        with self.assertRaises(ValueError):
            progression.gain_experience(-1)
        with self.assertRaises(ValueError):
            experience_for_level(0)

    def test_reward_application_is_complete_and_caller_controlled(self):
        player = PlayerProgression()
        campaign = CampaignProgress()
        weapons = WeaponInventory()
        masks = MaskManager()
        reward = QuestReward(
            experience=130,
            rations=2,
            upgrade_tokens=3,
            weapon="yari",
            lore="prologue",
        )
        level_ups = apply_reward(player, reward, campaign, weapons, masks)
        self.assertEqual([entry["level"] for entry in level_ups], [2, 3])
        self.assertEqual((player.level, player.experience, player.rations), (3, 0, 2))
        self.assertEqual(masks.upgrade_tokens, 3)
        self.assertIn(WeaponType.YARI, weapons.owned)
        self.assertEqual(campaign.lore_unlocked, ["prologue"])

        # There is no internal duplicate guard: a caller that turns in twice
        # grants repeatable rewards twice, while inventory/lore stay unique.
        apply_reward(player, reward, campaign, weapons, masks)
        self.assertEqual((player.level, player.experience, player.rations), (4, 10, 4))
        self.assertEqual(masks.upgrade_tokens, 6)
        self.assertEqual(weapons.owned, {WeaponType.KATANA, WeaponType.YARI})
        self.assertEqual(campaign.lore_unlocked, ["prologue"])

    def test_ration_rewards_stop_where_the_save_validator_stops(self):
        player = PlayerProgression()
        campaign = CampaignProgress()
        weapons = WeaponInventory()
        masks = MaskManager()
        player.rations = 998
        apply_reward(player, QuestReward(experience=10, rations=5), campaign, weapons, masks)
        self.assertEqual(player.rations, 999)
        # SaveData.from_dict rejects rations above 999 and SaveManager.save round-trips
        # before writing, so an overflow would silently kill every later save.
        loaded = SaveData.from_dict(SaveData(rations=player.rations).to_dict())
        self.assertEqual(loaded.rations, 999)

    def test_reward_application_supports_the_existing_player_without_quest_mutation(self):
        player = Player(100, 100)
        campaign = CampaignProgress()
        weapons = WeaponInventory()
        masks = MaskManager()
        quest_log = QuestLog()
        quest_log.register(QUEST_BY_ID["village_shrine_prayer"])
        before = quest_log.to_dict()
        apply_reward(
            player,
            QuestReward(experience=60, rations=1, upgrade_tokens=1, lore="prologue"),
            campaign,
            weapons,
            masks,
        )
        self.assertEqual((player.level, player.experience), (2, 10))
        self.assertEqual((player.max_health, player.max_stamina), (110, 105))
        self.assertEqual(player.rations, 4)
        self.assertEqual(quest_log.to_dict(), before)
        self.assertEqual(quest_log.get("village_shrine_prayer").status, QuestStatus.AVAILABLE)

    def test_unknown_rewards_fail_before_mutating_state(self):
        for reward in (
            QuestReward(experience=50, weapon="unknown"),
            QuestReward(experience=50, lore="unknown"),
        ):
            with self.subTest(reward=reward):
                player = PlayerProgression()
                campaign = CampaignProgress()
                weapons = WeaponInventory()
                masks = MaskManager()
                with self.assertRaises(ValueError):
                    apply_reward(player, reward, campaign, weapons, masks)
                self.assertEqual((player.level, player.experience, player.rations), (1, 0, 0))
                self.assertEqual(masks.upgrade_tokens, 0)
                self.assertEqual(campaign.lore_unlocked, [])

    def test_progression_import_does_not_load_pygame(self):
        code = """
import builtins
original_import = builtins.__import__
def guarded_import(name, *args, **kwargs):
    if name == "pygame" or name.startswith("pygame."):
        raise RuntimeError("progression imported Pygame")
    return original_import(name, *args, **kwargs)
builtins.__import__ = guarded_import
import onikage.progression
"""
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
