import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.burning_village import BurningVillageWorld
from onikage.campaign import CampaignProgress, REGION_ORDER
from onikage.cedar_forest import CedarForestWorld
from onikage.directions import DIRECTION_VECTORS
from onikage.drowned_temple import DrownedTempleWorld
from onikage.game import InteractionTarget, Game
from onikage.game_state import GameManager, GameState
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.masks import MaskType
from onikage.player import Player
from onikage.quest_content import QUEST_DEFINITIONS
from onikage.quests import Quest, QuestLog, QuestStatus
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.village import MaskPickup, VillageWorld


class ContextualInteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((640, 360))

    def make_game(self):
        game = Game.__new__(Game)
        game.player = Player(755, 580)
        game.world = VillageWorld()
        game.campaign = CampaignProgress()
        game.combat = None
        game.audio = Mock()
        game.state_manager = GameManager()
        game.state_manager.transition_to(GameState.EXPLORATION)
        game.dialogue = Mock()
        game.quest_log = QuestLog()
        game.notice = ""
        game.notice_time = 0.0
        game.camera = Mock(x=0.0, y=0.0)
        game._camera_target = Mock(return_value=pygame.Vector2(0, 0))
        game._save_progress = Mock(return_value=True)
        game.screen = pygame.Surface((640, 360))
        game.small_font = pygame.font.Font(None, 16)
        return game

    def face_point(self, game, point, direction="down"):
        ground = pygame.Vector2(point) - DIRECTION_VECTORS[direction] * 32
        game.player.rect.topleft = (
            round(ground.x) - game.player.rect.width // 2,
            round(ground.y) - game.player.rect.height,
        )
        game.player.position.update(game.player.rect.topleft)
        game.player.direction = direction

    def test_enemy_has_priority_and_exposes_engage_key(self):
        game = self.make_game()
        enemy = SimpleNamespace(rect=pygame.Rect(850, 440, 30, 40))
        pickup = SimpleNamespace(rect=pygame.Rect(860, 450, 20, 20))
        game.world = SimpleNamespace(
            TRAVEL_GATE=pygame.Rect(10_000, 10_000, 32, 32),
            find_enemy=Mock(return_value=enemy),
            find_weapon_pickup=Mock(return_value=pickup),
            find_mask_pickup=Mock(),
            find_villager=Mock(),
            find_interaction=Mock(),
        )

        target = game._resolve_interaction_target()

        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("enemy", "C", "ENGAGE"))
        self.assertIs(target.payload, enemy)
        game.world.find_weapon_pickup.assert_not_called()
        game.world.find_interaction.assert_not_called()

    def test_sign_shrine_and_quest_prompts_use_their_own_labels(self):
        cases = (
            ((806, 606), "sign", "READ"),
            ((812, 749), "shrine", "PRAY"),
            ((890, 875), "quest", "INSPECT"),
        )
        for point, kind, label in cases:
            with self.subTest(kind=kind):
                game = self.make_game()
                self.face_point(game, point)
                target = game._resolve_interaction_target()
                self.assertIsNotNone(target)
                self.assertEqual((target.kind, target.key, target.label), (kind, "E", label))

    def test_weapon_prompt_matches_pickup_execution(self):
        game = self.make_game()
        pickup = game.world.weapon_pickups[0]
        self.face_point(game, pickup.rect.center)
        game._acquire_weapon = Mock(return_value=True)

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("weapon", "E", "PICK UP"))
        game._interact()

        self.assertNotIn(pickup, game.world.weapon_pickups)
        game._acquire_weapon.assert_called_once_with(pickup.weapon_type)
        self.assertIn("Found", game.notice)

    def test_mask_prompt_changes_from_inspect_to_take_after_unlock(self):
        game = self.make_game()
        pickup = MaskPickup(MaskType.WRATH, pygame.Rect(300, 650, 26, 22))
        game.world.mask_pickups.append(pickup)
        self.face_point(game, pickup.rect.center)

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("mask", "E", "INSPECT"))
        game._interact()
        self.assertIn("seal", game.notice)
        self.assertIn(pickup, game.world.mask_pickups)

        game.player.mask_manager.progression.add("guardian_defeated:wrath")
        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual(target.label, "TAKE MASK")
        game._interact()
        self.assertNotIn(pickup, game.world.mask_pickups)
        self.assertIn(MaskType.WRATH, game.player.mask_manager.owned)
        game._save_progress.assert_called_once_with()

    def test_villager_prompt_starts_the_target_dialogue(self):
        game = self.make_game()
        game.quest_log.register_all(QUEST_DEFINITIONS)
        villager = game.world.villager
        self.face_point(game, villager.interaction_area.center)

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("villager", "E", "TALK"))
        game._interact()

        # Nothing is in play yet, so Hana is still making her request rather than repeating it.
        game.dialogue.start.assert_called_once_with(villager.name, villager.lines)
        self.assertEqual(game.state_manager.current_state, GameState.DIALOGUE)

    def test_quest_prompt_completes_the_same_active_quest(self):
        game = self.make_game()
        game.quest_log.add(Quest(
            "names_on_stone",
            "Names on Stone",
            "Hana",
            "Restore the memorial.",
            "Visit the memorial.",
        ))
        game.quest_log.accept("names_on_stone")
        self.face_point(game, game.world.quest_sites["names_on_stone"][0])

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual(target.label, "INSPECT")
        game._interact()

        self.assertEqual(game.quest_log.get("names_on_stone").status, QuestStatus.COMPLETED)
        self.assertTrue(game.notice.startswith("Quest complete:"))
        game._save_progress.assert_called_once_with()

    def test_all_forward_gates_resolve_to_the_next_chapter(self):
        routes = (
            (VillageWorld, "kagehama_village", "burning_village", BurningVillageWorld),
            (BurningVillageWorld, "burning_village", "drowned_temple", DrownedTempleWorld),
            (DrownedTempleWorld, "drowned_temple", "cedar_forest", CedarForestWorld),
            (CedarForestWorld, "cedar_forest", "kurogane_castle", KuroganeCastleWorld),
            (KuroganeCastleWorld, "kurogane_castle", "realm_between_worlds", RealmBetweenWorlds),
        )
        for world_type, current, destination, destination_type in routes:
            with self.subTest(current=current):
                game = self.make_game()
                game.world = world_type()
                game.campaign = CampaignProgress(
                    current_region=current,
                    unlocked_regions=list(REGION_ORDER),
                )
                game.player.rect.topleft = game.world.TRAVEL_GATE.center

                target = game._resolve_interaction_target()

                self.assertIsNotNone(target)
                self.assertEqual((target.kind, target.key, target.label), ("travel", "E", "TRAVEL"))
                self.assertEqual(target.payload.region_id, destination)
                self.assertIs(target.payload.world_type, destination_type)

    def test_travel_prompt_and_execution_share_the_same_destination(self):
        game = self.make_game()
        game.campaign.complete_prologue()
        game.player.rect.topleft = game.world.TRAVEL_GATE.center

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual(target.payload.region_id, "burning_village")
        game._interact()

        self.assertIsInstance(game.world, BurningVillageWorld)
        self.assertEqual(game.campaign.current_region, "burning_village")
        self.assertEqual(game.player.rect.topleft, BurningVillageWorld.ENTRY_POINT)
        self.assertEqual(game.player.position, pygame.Vector2(BurningVillageWorld.ENTRY_POINT))
        game.camera.update.assert_called_once()
        game._save_progress.assert_called_once_with()

    def test_locked_gate_prompt_reports_its_requirement_without_travel(self):
        game = self.make_game()
        game.player.rect.topleft = game.world.TRAVEL_GATE.center

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("locked_gate", "E", "INSPECT"))
        game._interact()

        self.assertIn("shrine prayer", game.notice)
        self.assertIsInstance(game.world, VillageWorld)
        self.assertEqual(game.campaign.current_region, "kagehama_village")
        game._save_progress.assert_not_called()

    def test_return_gate_prompt_restores_the_previous_chapter(self):
        game = self.make_game()
        game.world = BurningVillageWorld()
        game.campaign.complete_prologue()
        game.campaign.travel_to("burning_village")
        self.face_point(game, game.world.RETURN_GATE.center, "left")

        target = game._resolve_interaction_target()
        self.assertIsNotNone(target)
        self.assertEqual((target.kind, target.key, target.label), ("travel", "E", "RETURN"))
        game._interact()

        self.assertIs(type(game.world), VillageWorld)
        self.assertEqual(game.campaign.current_region, "kagehama_village")
        self.assertTrue(game.world.TRAVEL_GATE.contains(game.player.rect))
        game._save_progress.assert_called_once_with()

    def test_combat_hides_prompts_and_blocks_interactions(self):
        game = self.make_game()
        self.face_point(game, game.world.sign_rect.center)
        game.combat = SimpleNamespace(finished=False)
        game.small_font = Mock(wraps=game.small_font)

        self.assertIsNone(game._resolve_interaction_target())
        game._draw_interaction_prompt()
        game.small_font.render.assert_not_called()
        game._interact()
        self.assertEqual(game.notice, "Nothing nearby to interact with.")

    def test_offscreen_and_non_exploration_prompts_are_hidden(self):
        game = self.make_game()
        target = InteractionTarget("sign", "E", "READ", (-500, -500))
        game.small_font = Mock(wraps=game.small_font)
        with patch.object(game, "_resolve_interaction_target", return_value=target):
            game._draw_interaction_prompt()
        game.small_font.render.assert_not_called()

        game.state_manager.transition_to(GameState.INVENTORY)
        with patch.object(game, "_resolve_interaction_target") as resolver:
            game._draw_interaction_prompt()
        resolver.assert_not_called()

    def test_prompt_clamps_to_the_screen_and_renders_key_and_label(self):
        game = self.make_game()
        target = InteractionTarget("shrine", "E", "PRAY", (10, 10))
        game.small_font = Mock(wraps=game.small_font)
        with patch.object(game, "_resolve_interaction_target", return_value=target), patch(
            "onikage.game.draw_frame"
        ) as draw_frame:
            game._draw_interaction_prompt()

        rendered = [call.args[0] for call in game.small_font.render.call_args_list]
        self.assertEqual(rendered, ["[E]", "PRAY"])
        panel = draw_frame.call_args.args[1]
        self.assertTrue(game.screen.get_rect().contains(panel))

    def test_no_target_has_no_prompt_and_reports_no_interaction(self):
        game = self.make_game()
        self.face_point(game, (300, 1100))

        self.assertIsNone(game._resolve_interaction_target())
        game._interact()
        self.assertEqual(game.notice, "Nothing nearby to interact with.")

    def test_active_combat_does_not_restart_battle_or_replace_notice(self):
        game = self.make_game()
        game.combat = SimpleNamespace(finished=False)
        game.notice = "Fight in progress."
        with patch.object(game, "_resolve_interaction_target") as resolver:
            game._start_battle()
        resolver.assert_not_called()
        self.assertEqual(game.notice, "Fight in progress.")

    def test_missing_player_or_world_ignores_interaction_keys(self):
        game = self.make_game()
        with patch.object(game, "_resolve_interaction_target") as resolver:
            game.player = None
            game._interact()
            game._start_battle()
            game.player = Player(0, 0)
            game.world = None
            game._interact()
            game._start_battle()
        resolver.assert_not_called()

    def test_engage_key_uses_the_same_enemy_target(self):
        game = self.make_game()
        enemy = SimpleNamespace(rect=pygame.Rect(850, 440, 30, 40))
        target = InteractionTarget("enemy", "C", "ENGAGE", (865, 428), enemy)
        game._engage_enemy = Mock()
        with patch.object(game, "_resolve_interaction_target", return_value=target):
            game._start_battle()
        game._engage_enemy.assert_called_once_with(enemy)

    def test_world_interact_delegates_to_the_structured_lookup(self):
        world = VillageWorld()
        for point in (world.sign_rect.center, (812, 749), (890, 875), (300, 1100)):
            with self.subTest(point=point):
                interaction = world.find_interaction(point)
                expected = interaction[2] if interaction is not None else None
                self.assertEqual(world.interact(point), expected)


if __name__ == "__main__":
    unittest.main()
