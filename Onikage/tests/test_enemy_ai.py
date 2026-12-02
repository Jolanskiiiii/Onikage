"""Enemy awareness, territory, and engagement scenarios for the exploration AI."""

import os
import unittest
from unittest.mock import Mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.burning_village import BurningVillageWorld
from onikage.campaign import CampaignProgress
from onikage.combat import RealtimeCombat
from onikage.drowned_temple import DrownedTempleWorld
from onikage.encounters import ARCHETYPES, SPAWN_BY_ID, EncounterDirector, EncounterSpawn
from onikage.enemy import Enemy
from onikage.enemy_ai import (
    ARCHETYPE_PERSONALITIES,
    BEHAVIOR_PROFILES,
    EnemyState,
    PerceptionContext,
    GUARDIAN_ARENA_SIZE,
    GUARDIAN_AWAKENING_SECONDS,
    in_field_of_vision,
    line_of_sight,
    personality_for,
)
from onikage.game import Game
from onikage.game_state import GameManager, GameState
from onikage.masks import MaskManager, MaskType
from onikage.player import Player
from onikage.quests import QuestLog
from onikage.village import VillageWorld


DT = 1.0 / 60.0


class HeadlessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((640, 360))


def spawn_enemy(archetype_id: str, x: int = 400, y: int = 400) -> Enemy:
    spawn = EncounterSpawn(f"test_{archetype_id}", "kagehama_village", archetype_id, x, y)
    return Enemy.from_spawn(spawn)


def player_at(center_x: float, center_y: float) -> pygame.Rect:
    return pygame.Rect(round(center_x) - 12, round(center_y) - 18, 24, 36)


def context(player_rect: pygame.Rect, blockers=(), **flags) -> PerceptionContext:
    return PerceptionContext(player_rect, list(blockers), **flags)


def hold(enemy: Enemy, direction: str = "down") -> None:
    """Keep a patrolling enemy standing still so facing is deterministic."""
    enemy._patrol_wait = 1.0
    enemy.direction = direction


def run(enemy: Enemy, frames: int, player_rect: pygame.Rect, ctx=None, obstacles=(), pre=None) -> None:
    for _ in range(frames):
        if pre is not None:
            pre()
        enemy.update(DT, player_rect, list(obstacles), ctx)


class EnemyAwarenessScenarioTests(HeadlessTest):
    def setUp(self):
        self.bandit = spawn_enemy("bandit")
        self.anchor = self.bandit.spawn_anchor.copy()
        self.in_front = player_at(self.anchor.x, self.anchor.y + 100)
        self.behind = player_at(self.anchor.x, self.anchor.y - 100)

    def test_1_idle_bandit_ignores_player_outside_its_range(self):
        far = player_at(self.anchor.x, self.anchor.y + 320)
        run(self.bandit, 240, far, context(far))
        self.assertIn(self.bandit.state, (EnemyState.IDLE, EnemyState.PATROL))
        self.assertFalse(self.bandit.has_line_of_sight)
        self.assertLessEqual(self.bandit.center.distance_to(self.anchor), 48 + 8)
        self.assertIsNone(self.bandit.indicator)

    def test_2_player_in_field_of_vision_raises_suspicion(self):
        run(self.bandit, 2, self.in_front, context(self.in_front), pre=lambda: hold(self.bandit))
        self.assertIs(self.bandit.state, EnemyState.ALERT)
        self.assertEqual(self.bandit.indicator[0], "?")
        self.assertLess(self.bandit.indicator[1], 1.0)

    def test_2b_player_behind_a_bandit_is_not_seen(self):
        run(self.bandit, 120, self.behind, context(self.behind), pre=lambda: hold(self.bandit))
        self.assertIn(self.bandit.state, (EnemyState.IDLE, EnemyState.PATROL))
        self.assertFalse(self.bandit.has_line_of_sight)

    def test_2c_player_beside_a_bandit_is_sensed_regardless_of_facing(self):
        beside = player_at(self.anchor.x + 30, self.anchor.y)
        run(self.bandit, 2, beside, context(beside), pre=lambda: hold(self.bandit, "down"))
        self.assertIs(self.bandit.state, EnemyState.ALERT)

    def test_3_sustained_visibility_makes_bandit_hostile(self):
        run(self.bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(self.bandit))
        self.assertIs(self.bandit.state, EnemyState.HOSTILE)
        self.assertEqual(self.bandit.indicator, ("!", 1.0))
        self.assertTrue(self.bandit.shout_pending)

    def test_4_wall_blocks_sight_and_breaks_pursuit(self):
        wall = pygame.Rect(self.anchor.x - 30, self.anchor.y + 40, 60, 40)
        self.assertFalse(line_of_sight(self.anchor, pygame.Vector2(self.in_front.center), [wall]))
        run(self.bandit, 240, self.in_front, context(self.in_front, [wall]), pre=lambda: hold(self.bandit))
        self.assertIn(self.bandit.state, (EnemyState.IDLE, EnemyState.PATROL))

        run(self.bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(self.bandit))
        self.assertIs(self.bandit.state, EnemyState.HOSTILE)
        last_seen = pygame.Vector2(self.in_front.center)
        hidden = player_at(self.anchor.x + 40, self.anchor.y + 100)
        run(self.bandit, 160, hidden, context(hidden, [wall.inflate(80, 0)]))
        self.assertIs(self.bandit.state, EnemyState.INVESTIGATE)
        self.assertFalse(self.bandit.has_line_of_sight)
        self.assertEqual(tuple(self.bandit.last_known_position), tuple(last_seen))

    def test_5_bandit_investigates_last_known_spot_not_live_position(self):
        run(self.bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(self.bandit))
        last_seen = pygame.Vector2(self.in_front.center)
        wall = pygame.Rect(self.anchor.x - 60, self.anchor.y + 40, 400, 40)
        hidden = player_at(self.anchor.x + 300, self.anchor.y + 100)
        start_distance = self.bandit.center.distance_to(last_seen)
        run(self.bandit, 165, hidden, context(hidden, [wall]))
        self.assertIs(self.bandit.state, EnemyState.INVESTIGATE)
        self.assertEqual(tuple(self.bandit.investigate_position), tuple(last_seen))
        self.assertLess(self.bandit.center.distance_to(last_seen), start_distance)
        self.assertGreater(self.bandit.center.distance_to(hidden.center), 150)

    def test_6_bandit_gives_up_beyond_maximum_chase_distance(self):
        chasing = self.in_front.copy()

        def drag_player_away():
            chasing.center = (round(self.bandit.center.x), round(self.bandit.center.y + 120))

        run(self.bandit, 60 * 12, chasing, context(chasing), pre=drag_player_away)
        self.assertIn(self.bandit.state, (EnemyState.RETURN, EnemyState.IDLE, EnemyState.PATROL))
        self.assertLessEqual(self.bandit.center.distance_to(self.anchor), 222)

    def test_7_bandit_returns_to_original_patrol_location(self):
        run(self.bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(self.bandit))
        self.assertIs(self.bandit.state, EnemyState.HOSTILE)
        far = player_at(self.anchor.x + 600, self.anchor.y)
        for _ in range(60 * 10):
            if self.bandit.state is not EnemyState.HOSTILE:
                break
            self.bandit.update(DT, far, [], context(far))
        self.assertIn(self.bandit.state, (EnemyState.INVESTIGATE, EnemyState.RETURN))
        run(self.bandit, 60 * 15, far, context(far))
        self.assertIn(self.bandit.state, (EnemyState.IDLE, EnemyState.PATROL))
        self.assertLessEqual(self.bandit.center.distance_to(self.anchor), self.bandit.profile.patrol_radius + 6)

    def test_7b_returning_enemy_reaches_its_anchor_before_patrolling_again(self):
        run(self.bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(self.bandit))
        far = player_at(self.anchor.x + 600, self.anchor.y)
        reached = False
        for _ in range(60 * 15):
            self.bandit.update(DT, far, [], context(far))
            if self.bandit.center.distance_to(self.anchor) < 6:
                reached = True
                break
        self.assertTrue(reached)
        self.bandit.update(DT, far, [], context(far))
        self.assertIn(self.bandit.state, (EnemyState.IDLE, EnemyState.PATROL))

    def test_8_forest_spirit_behaves_differently_from_bandit(self):
        spirit = spawn_enemy("forest_spirit")
        bandit_profile = self.bandit.profile
        spirit_profile = spirit.profile
        self.assertGreater(spirit_profile.detection_delay, bandit_profile.detection_delay)
        self.assertGreater(spirit_profile.hearing_range, bandit_profile.hearing_range)
        self.assertGreater(spirit_profile.patrol_radius, bandit_profile.patrol_radius)
        self.assertEqual(spirit_profile.alert_radius, 0)
        self.assertGreater(spirit_profile.cursed_sense, bandit_profile.cursed_sense)
        self.assertLess(spawn_enemy("oni_brute").profile.detection_delay, bandit_profile.detection_delay)

        spirit.center
        spirit_anchor = spirit.spawn_anchor
        seen = player_at(spirit_anchor.x, spirit_anchor.y + 100)
        for _ in range(75):
            hold(self.bandit)
            hold(spirit)
            self.bandit.update(DT, seen, [], context(seen))
            spirit.update(DT, seen, [], context(seen))
        self.assertIs(self.bandit.state, EnemyState.HOSTILE)
        self.assertIs(spirit.state, EnemyState.ALERT)

    def test_9_guardian_stays_dormant_until_activated_and_never_leaves_arena(self):
        guardian = Enemy.from_spawn(SPAWN_BY_ID["guardian_ashen_oni"])
        self.assertTrue(guardian.is_guardian)
        self.assertFalse(guardian.awakened)
        self.assertEqual(guardian.arena.size, GUARDIAN_ARENA_SIZE)
        self.assertEqual(guardian.arena.center, (round(guardian.spawn_anchor.x), round(guardian.spawn_anchor.y)))
        near = player_at(guardian.center.x + 60, guardian.center.y)
        run(guardian, 120, near, context(near))
        self.assertIs(guardian.state, EnemyState.IDLE)
        self.assertFalse(guardian.awakened)
        self.assertEqual(tuple(guardian.sprite_position), (1160, 565))

        self.assertTrue(guardian.activate())
        self.assertFalse(guardian.activate())
        self.assertGreater(guardian.awakening, 0)
        run(guardian, 90, near, context(near))
        self.assertEqual(guardian.awakening, 0)
        self.assertIs(guardian.state, EnemyState.HOSTILE)

        outside = player_at(guardian.arena.right + 200, guardian.center.y)
        run(guardian, 60 * 10, outside, context(outside))
        for _ in range(3):
            guardian.update(DT, outside, [], context(outside))
            self.assertTrue(guardian.arena.contains(guardian.rect))
        self.assertTrue(
            guardian.state is EnemyState.RETURN
            or (guardian.state is EnemyState.IDLE and not guardian.awakened)
        )

    def test_9b_guardian_wakes_only_when_player_enters_its_arena(self):
        world = BurningVillageWorld()
        guardian = world.enemy_by_id("guardian_ashen_oni")
        world.set_active_enemy_ids({"guardian_ashen_oni"})
        self.assertEqual(world.dormant_guardians(), [guardian])
        outside = pygame.Rect(guardian.arena.right + 40, guardian.arena.centery - 18, 24, 36)
        for _ in range(120):
            for dormant in world.dormant_guardians():
                if dormant.arena.colliderect(outside.inflate(-8, -8)):
                    dormant.activate()
            world.update_ai(DT, outside, None, context(outside))
        self.assertFalse(guardian.awakened)
        inside = pygame.Rect(guardian.arena.centerx - 60, guardian.arena.centery - 18, 24, 36)
        for dormant in world.dormant_guardians():
            if dormant.arena.colliderect(inside.inflate(-8, -8)):
                dormant.activate()
        events = world.update_ai(DT, inside, None, context(inside))
        self.assertTrue(guardian.awakened)
        self.assertIn((guardian, "awakening"), events)
        self.assertEqual(world.dormant_guardians(), [])

    def test_10_only_shouting_profiles_raise_an_alert(self):
        for archetype_id, shouts in (("cursed_samurai", False), ("bandit", True)):
            with self.subTest(archetype=archetype_id):
                first = spawn_enemy(archetype_id)
                second = spawn_enemy(archetype_id, 400, 560)
                hold(second, "right")
                seen = player_at(first.center.x, first.center.y + 100)
                for _ in range(80):
                    hold(first)
                    hold(second, "right")
                    first.update(DT, seen, [], context(seen))
                    second.update(DT, seen, [], context(seen))
                self.assertIs(first.state, EnemyState.HOSTILE)
                self.assertIs(first.shout_pending, shouts)
                self.assertIn(second.state, (EnemyState.IDLE, EnemyState.PATROL))

    def test_10b_world_shout_reaches_only_nearby_allies_with_line_of_sight(self):
        world = BurningVillageWorld()
        shouter = world.enemy_by_id("burning_village_bandit_01")
        ally = world.enemy_by_id("burning_village_bandit_02")
        ally.rect.center = (shouter.rect.centerx + 90, shouter.rect.centery)
        ally.sprite_position = (ally.rect.x - 4, ally.rect.y - 23)
        distant = world.enemy_by_id("burning_village_bandit_03")
        distant.rect.center = (shouter.rect.centerx + 400, shouter.rect.centery)
        distant.sprite_position = (distant.rect.x - 4, distant.rect.y - 23)
        world.set_active_enemy_ids({shouter.spawn_id, ally.spawn_id, distant.spawn_id})
        player = player_at(shouter.rect.centerx, shouter.rect.centery + 100)
        ctx = context(player)
        for _ in range(80):
            hold(shouter)
            hold(ally, "right")
            world.update_ai(DT, player, None, ctx)
        self.assertIs(shouter.state, EnemyState.HOSTILE)
        self.assertIs(ally.state, EnemyState.ALERT)
        self.assertLess(ally.sight_time, ally.profile.detection_delay)
        self.assertIn(distant.state, (EnemyState.IDLE, EnemyState.PATROL))

    def test_10b_shout_is_blocked_by_walls(self):
        world = BurningVillageWorld()
        shouter = world.enemy_by_id("burning_village_bandit_01")
        ally = world.enemy_by_id("burning_village_bandit_02")
        ally.rect.center = (shouter.rect.centerx + 90, shouter.rect.centery)
        ally.sprite_position = (ally.rect.x - 4, ally.rect.y - 23)
        world.set_active_enemy_ids({shouter.spawn_id, ally.spawn_id})
        player = player_at(shouter.rect.centerx, shouter.rect.centery + 100)
        wall = pygame.Rect(shouter.rect.centerx + 20, shouter.rect.centery - 60, 40, 120)
        world.obstacles.append(wall)
        ctx = context(player)
        for _ in range(80):
            hold(shouter)
            hold(ally, "right")
            world.update_ai(DT, player, None, ctx)
        self.assertIs(shouter.state, EnemyState.HOSTILE)
        self.assertIn(ally.state, (EnemyState.IDLE, EnemyState.PATROL))

    def test_10c_hostile_neighbour_does_not_drag_others_in_without_shout(self):
        world = DrownedTempleWorld()
        first = world.enemy_by_id("drowned_temple_temple_shade_01")
        second = world.enemy_by_id("drowned_temple_temple_shade_02")
        second.rect.center = (first.rect.centerx + 126, first.rect.centery)
        second.sprite_position = (second.rect.x - 4, second.rect.y - 23)
        world.set_active_enemy_ids({first.spawn_id, second.spawn_id})
        player = player_at(first.rect.centerx, first.rect.centery + 80)
        for _ in range(80):
            hold(second, "right")
            world.update_ai(DT, player, None, context(player))
        self.assertIs(first.state, EnemyState.HOSTILE)
        self.assertIs(second.state, EnemyState.IDLE)


class EnemyAwarenessRuleTests(HeadlessTest):
    def setUp(self):
        self.bandit = spawn_enemy("bandit")
        self.anchor = self.bandit.spawn_anchor.copy()
        self.in_front = player_at(self.anchor.x, self.anchor.y + 100)

    def test_sprinting_is_heard_from_behind_and_draws_investigation(self):
        behind = player_at(self.anchor.x, self.anchor.y - 100)
        run(self.bandit, 3, behind, context(behind, sprinting=True), pre=lambda: hold(self.bandit))
        self.assertIs(self.bandit.state, EnemyState.INVESTIGATE)
        self.assertEqual(tuple(self.bandit.investigate_position), tuple(pygame.Vector2(behind.center)))

    def test_walking_behind_a_bandit_is_silent(self):
        behind = player_at(self.anchor.x, self.anchor.y - 100)
        run(self.bandit, 60, behind, context(behind), pre=lambda: hold(self.bandit))
        self.assertIn(self.bandit.state, (EnemyState.IDLE, EnemyState.PATROL))

    def test_hearing_respects_range_and_cursed_pulses(self):
        far = pygame.Vector2(self.anchor.x + 400, self.anchor.y)
        self.assertFalse(self.bandit.hear(far, 500))
        self.assertTrue(self.bandit.hear(self.anchor + pygame.Vector2(0, 80), 500))
        self.assertFalse(self.bandit.hear(self.anchor, 500, cursed_only=True))
        wraith = spawn_enemy("wraith")
        self.assertTrue(wraith.hear(wraith.center + pygame.Vector2(0, 200), 260, cursed_only=True))
        self.assertFalse(wraith.hear(wraith.center + pygame.Vector2(0, 260), 260, cursed_only=True))

    def test_cursed_mask_widens_cursed_enemy_senses(self):
        wraith = spawn_enemy("wraith")
        wraith_anchor = wraith.spawn_anchor
        distant = player_at(wraith_anchor.x, wraith_anchor.y + 200)
        run(wraith, 60, distant, context(distant), pre=lambda: hold(wraith))
        self.assertIn(wraith.state, (EnemyState.IDLE, EnemyState.PATROL))
        run(wraith, 60, distant, context(distant, cursed_mask=True), pre=lambda: hold(wraith))
        self.assertIn(wraith.state, (EnemyState.ALERT, EnemyState.HOSTILE))

    def test_detection_cooldown_prevents_state_flapping(self):
        bandit = self.bandit
        run(bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(bandit))
        self.assertIs(bandit.state, EnemyState.HOSTILE)
        far = player_at(self.anchor.x + 600, self.anchor.y)
        for _ in range(60 * 12):
            if bandit.state is EnemyState.RETURN:
                break
            bandit.update(DT, far, [], context(far))
        self.assertIs(bandit.state, EnemyState.RETURN)
        self.assertGreater(bandit.cooldown, 0)
        transitions = []
        previous = bandit.state
        touching = self.in_front.copy()

        def follow():
            touching.center = (round(bandit.center.x), round(bandit.center.y + 30))

        for frame in range(60 * 6):
            follow()
            bandit.update(DT, touching, [], context(touching))
            if bandit.state is not previous:
                transitions.append((frame, previous, bandit.state))
                previous = bandit.state
        alerted = [frame for frame, _, state in transitions if state is EnemyState.ALERT]
        self.assertTrue(alerted, transitions)
        self.assertGreaterEqual(alerted[0], 60)
        self.assertLessEqual(len(transitions), 3)

    def test_chasing_enemy_respects_walls(self):
        bandit = self.bandit
        wall = pygame.Rect(self.anchor.x - 80, self.anchor.y + 30, 160, 30)
        run(bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(bandit))
        self.assertIs(bandit.state, EnemyState.HOSTILE)
        for _ in range(240):
            bandit.update(DT, self.in_front, [wall], context(self.in_front, [wall]))
            self.assertFalse(bandit.rect.colliderect(wall))
            self.assertGreater(bandit.center.distance_to(self.in_front.center), bandit.preferred_range)

    def test_hostile_enemy_in_reach_becomes_pending_engagement(self):
        world = BurningVillageWorld()
        bandit = world.enemy_by_id("burning_village_bandit_01")
        world.set_active_enemy_ids({bandit.spawn_id})
        player = player_at(bandit.rect.centerx, bandit.rect.centery + bandit.preferred_range - 6)
        hold(bandit)
        world.update_ai(DT, player, None, context(player))
        self.assertIs(world.pending_engagement(), None)
        for _ in range(60 * 3):
            world.update_ai(DT, player, None, context(player))
        self.assertIs(bandit.state, EnemyState.HOSTILE)
        self.assertIs(world.pending_engagement(), bandit)

    def test_restore_resets_awareness_and_returns_home(self):
        bandit = self.bandit
        run(bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(bandit))
        self.assertIs(bandit.state, EnemyState.HOSTILE)
        bandit._move_axis(30, 0, [])
        data = bandit.to_dict()
        self.assertEqual(set(data), {"health", "x", "y", "reward_granted", "defeated"})
        bandit.restore(data)
        self.assertIn(bandit.state, (EnemyState.IDLE, EnemyState.PATROL))
        self.assertIsNone(bandit.last_known_position)
        self.assertEqual(bandit.ai_state, bandit.state.value)
        self.assertEqual(bandit.health, bandit.max_health)

    def test_defeated_enemy_enters_defeated_state(self):
        self.bandit.health = 0
        self.bandit.update(DT, self.in_front, [])
        self.assertIs(self.bandit.state, EnemyState.DEFEATED)
        self.assertIsNone(self.bandit.indicator)

    def test_every_archetype_has_a_known_behaviour_profile(self):
        self.assertEqual(set(ARCHETYPE_PERSONALITIES), set(ARCHETYPES))
        for archetype_id, personality in ARCHETYPE_PERSONALITIES.items():
            with self.subTest(archetype=archetype_id):
                self.assertEqual(personality_for(archetype_id), personality)
                self.assertIn(personality, BEHAVIOR_PROFILES)
        for spawn_id in ("guardian_ashen_oni", "guardian_nameless_one"):
            self.assertTrue(Enemy.from_spawn(SPAWN_BY_ID[spawn_id]).is_guardian)
        self.assertFalse(Enemy.from_spawn(SPAWN_BY_ID["bell_warden"]).is_guardian)
        with self.assertRaises(ValueError):
            personality_for("unknown")

    def test_line_of_sight_helpers(self):
        wall = pygame.Rect(0, -20, 20, 40)
        self.assertTrue(line_of_sight(pygame.Vector2(-50, 0), pygame.Vector2(-10, 0), [wall]))
        self.assertFalse(line_of_sight(pygame.Vector2(-50, 0), pygame.Vector2(50, 0), [wall]))
        self.assertTrue(line_of_sight(pygame.Vector2(-50, 30), pygame.Vector2(50, 30), [wall]))
        self.assertTrue(in_field_of_vision(pygame.Vector2(), "down", pygame.Vector2(10, 100), 0.5))
        self.assertFalse(in_field_of_vision(pygame.Vector2(), "down", pygame.Vector2(100, 10), 0.5))
        self.assertTrue(in_field_of_vision(pygame.Vector2(), "down", pygame.Vector2(100, 10), 3.2))

    def test_slow_enemies_still_move_each_frame(self):
        brute = spawn_enemy("oni_brute", 400, 1000)
        player = player_at(brute.center.x, brute.center.y + 100)
        for _ in range(60):
            brute.update(DT, player, [], context(player))
        self.assertGreater(brute.center.y, brute.spawn_anchor.y + 20)

    def test_indicators_render_for_suspicious_and_hostile_states(self):
        bandit = self.bandit
        camera = pygame.Vector2(bandit.sprite_position[0] - 80, bandit.sprite_position[1] - 100)

        def render():
            surface = pygame.Surface((200, 200), pygame.SRCALPHA)
            bandit.draw_indicator(surface, camera)
            return {
                surface.get_at((x, y))[:3]
                for y in range(200) for x in range(200)
                if surface.get_at((x, y))[3]
            }

        self.assertEqual(render(), set())
        run(bandit, 2, self.in_front, context(self.in_front), pre=lambda: hold(bandit))
        self.assertIn((226, 178, 96), render())
        self.assertNotIn((232, 96, 82), render())
        run(bandit, 80, self.in_front, context(self.in_front), pre=lambda: hold(bandit))
        self.assertIn((232, 96, 82), render())


class GameAwarenessIntegrationTests(HeadlessTest):
    def make_game(self, world):
        game = Game.__new__(Game)
        game.player = Player(0, 0)
        game.world = world
        game.campaign = CampaignProgress()
        game.combat = None
        game.state_manager = GameManager()
        game.state_manager.transition_to(GameState.EXPLORATION)
        game.encounter_director = EncounterDirector()
        game.quest_log = QuestLog()
        game.notice = ""
        game.notice_time = 0.0
        game.audio = Mock()
        game.camera = pygame.Vector2()
        game._save_progress = Mock(return_value=True)
        return game

    def test_guardian_engagement_requires_arena_entry(self):
        world = BurningVillageWorld()
        game = self.make_game(world)
        guardian = world.enemy_by_id("guardian_ashen_oni")
        game.player.rect.center = (guardian.arena.right + 120, guardian.arena.centery)
        for _ in range(120):
            game._advance_enemy_awareness(DT)
        self.assertFalse(guardian.awakened)
        self.assertIsNone(game.combat)

        game.player.rect.center = (guardian.rect.centerx, guardian.rect.centery + guardian.preferred_range - 20)
        game._advance_enemy_awareness(DT)
        self.assertTrue(guardian.awakened)
        self.assertIn("awakens", game.notice)
        game.audio.play_alert.assert_called_with("awakening")
        frames = int((GUARDIAN_AWAKENING_SECONDS + guardian.profile.engage_delay) / DT) + 10
        for _ in range(frames):
            game._advance_enemy_awareness(DT)
        self.assertIsInstance(game.combat, RealtimeCombat)
        self.assertIs(game.combat.enemy, guardian)

    def test_pressing_engage_on_dormant_guardian_activates_it(self):
        world = BurningVillageWorld()
        game = self.make_game(world)
        guardian = world.enemy_by_id("guardian_ashen_oni")
        game.player.rect.center = (guardian.rect.centerx, guardian.rect.centery + 40)
        game._engage_enemy(guardian)
        self.assertTrue(guardian.awakened)
        self.assertIs(game.combat.enemy, guardian)

    def test_mask_change_emits_cursed_pulse_to_cursed_enemies(self):
        world = VillageWorld()
        game = self.make_game(world)
        wraith = world.enemy_by_id("kagehama_wraith_05")
        world.set_active_enemy_ids({wraith.spawn_id})
        game.player.rect.center = (wraith.rect.centerx, wraith.rect.centery + 180)
        game.player.mask_manager.owned.update({MaskType.WRATH, MaskType.GRIEF})
        game._cycle_mask(1)
        self.assertIs(wraith.state, EnemyState.INVESTIGATE)


if __name__ == "__main__":
    unittest.main()
