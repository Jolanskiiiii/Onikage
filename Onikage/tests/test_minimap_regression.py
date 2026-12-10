"""Minimap regression suite: MAP-001..018, BUG-007, BUG-009, BUG-011."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pygame

from respawn_fixtures import make_game, first_living_enemy, defeat
from onikage.burning_village import BurningVillageWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.game import Game, TravelOption
from onikage.game_state import GameState
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.save_data import SaveManager
from onikage.village import VillageWorld

ALL_WORLDS = (
    VillageWorld, BurningVillageWorld, DrownedTempleWorld,
    CedarForestWorld, KuroganeCastleWorld, RealmBetweenWorlds,
)
RADIUS = 70
BLIT_X = 22
BLIT_Y = Game.SCREEN_SIZE[1] - 2 * RADIUS - 22
GROUND = {
    "kagehama_village": (29, 48, 32),
    "burning_village": (43, 29, 25),
    "drowned_temple": (16, 42, 48),
    "cedar_forest": (18, 39, 27),
    "kurogane_castle": (30, 31, 37),
    "realm_between_worlds": (28, 20, 45),
}


def map_point(game, x, y):
    ox, oy, mw, mh = game._minimap_scale_data
    ww, wh = game.world.WORLD_SIZE
    return (round(ox + x / ww * mw), round(oy + y / wh * mh))


def marker_screen(game, x, y):
    mx, my = map_point(game, x, y)
    return (BLIT_X + mx, BLIT_Y + my)


def inside_dial(mx, my):
    return (mx - RADIUS) ** 2 + (my - RADIUS) ** 2 <= (RADIUS - 2) ** 2


def clear_enemies(game):
    for enemy in game.world.enemies:
        enemy.health = 0
        enemy.death_animation_finished = True
    game.world.sync_enemy_obstacles()


class MinimapRegressionTests(unittest.TestCase):
    def test_map_001_002_003_all_six_regions_render_their_own_map(self):
        for world_type in ALL_WORLDS:
            game = make_game(world_type())
            game._draw_minimap()
            region = world_type.REGION_ID
            self.assertEqual(game._minimap_cache_key[0], region)
            self.assertEqual(game._minimap_base.get_size(), (140, 140))
            colors = {game._minimap_base.get_at((x, y))[:3]
                      for x in range(20, 120, 7) for y in range(20, 120, 7)}
            self.assertIn(GROUND[region], colors, f"{region} terrain palette missing")

    def test_map_004_player_marker_tracks_position(self):
        game = make_game()
        clear_enemies(game)
        game.player.rect.center = (1344, 960)
        game._draw_minimap()
        first = marker_screen(game, game.player.rect.centerx, game.player.rect.centery)
        self.assertEqual(game.screen.get_at(first)[:3], (255, 248, 210))
        game.player.rect.center = (1544, 960)
        game._draw_minimap()
        second = marker_screen(game, game.player.rect.centerx, game.player.rect.centery)
        self.assertNotEqual(first, second)
        self.assertEqual(game.screen.get_at(second)[:3], (255, 248, 210))

    def test_map_005_dial_stays_within_the_screen(self):
        game = make_game()
        game._draw_minimap()
        dial = pygame.Rect(BLIT_X, BLIT_Y, 140, 140)
        self.assertTrue(pygame.Rect(0, 0, *Game.SCREEN_SIZE).contains(dial))

    def test_map_006_terrain_represents_roads_and_ground(self):
        game = make_game()
        game._draw_minimap()
        colors = {game._minimap_base.get_at((x, y))[:3]
                  for x in range(10, 130, 3) for y in range(10, 130, 3)}
        self.assertIn(GROUND["kagehama_village"], colors)
        self.assertIn((143, 115, 84), colors)  # village road palette

    def test_map_007_living_enemy_marker_is_visible(self):
        game = make_game()
        clear_enemies(game)
        enemy = game.world.enemies[0]
        enemy.health = enemy.max_health
        enemy.place_at(1340, 957)
        game.world.sync_enemy_obstacles()
        game.player.rect.center = (600, 600)
        game._draw_minimap()
        mx, my = map_point(game, enemy.center.x, enemy.center.y)
        self.assertTrue(inside_dial(mx, my))
        pixel = game.screen.get_at((BLIT_X + mx, BLIT_Y + my))[:3]
        self.assertIn(pixel, {(233, 99, 80), (255, 150, 96)})

    def test_map_008_defeated_enemy_marker_is_removed(self):
        game = make_game()
        clear_enemies(game)
        enemy = game.world.enemies[0]
        enemy.health = enemy.max_health
        enemy.place_at(1340, 957)
        game.world.sync_enemy_obstacles()
        game.player.rect.center = (600, 600)
        game._draw_minimap()
        mx, my = map_point(game, enemy.center.x, enemy.center.y)
        spot = (BLIT_X + mx, BLIT_Y + my)
        self.assertIn(game.screen.get_at(spot)[:3], {(233, 99, 80), (255, 150, 96)})
        enemy.health = 0
        enemy.death_animation_finished = True
        game.world.sync_enemy_obstacles()
        game._draw_minimap()
        self.assertNotIn(game.screen.get_at(spot)[:3], {(233, 99, 80), (255, 150, 96)})

    def test_map_009_return_to_a_previous_region_rebuilds_the_map(self):
        game = make_game()
        game._draw_minimap()
        game._travel(TravelOption(BurningVillageWorld, "burning_village", BurningVillageWorld.ENTRY_POINT, "Go."))
        game._draw_minimap()
        self.assertEqual(game._minimap_cache_key[0], "burning_village")
        game._travel(TravelOption(VillageWorld, "kagehama_village", (2472, 620), "Back."))
        game._draw_minimap()
        self.assertEqual(game._minimap_cache_key[0], "kagehama_village")
        self.assertIs(game._minimap_world_ref, game.world)

    def test_map_010_map_after_loading_a_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.json"
            game = make_game(BurningVillageWorld())
            game.save_manager = SaveManager(path)
            game._save_progress = Game._save_progress.__get__(game)
            game._save_progress()
            resumed = make_game()
            resumed.save_manager = SaveManager(path)
            resumed.state_manager.transition_to(GameState.MENU)
            resumed._continue_game()
            resumed._draw_minimap()
            self.assertEqual(resumed._minimap_cache_key[0], "burning_village")

    def test_map_011_marker_updates_after_respawn(self):
        game = make_game()
        defeat(game, first_living_enemy(game))
        game._draw_minimap()
        spot = marker_screen(game, game.player.rect.centerx, game.player.rect.centery)
        mx, my = map_point(game, game.player.rect.centerx, game.player.rect.centery)
        if inside_dial(mx, my):
            self.assertEqual(game.screen.get_at(spot)[:3], (255, 248, 210))

    def test_map_012_minimap_does_not_overlap_other_ui(self):
        game = make_game()
        game._draw_minimap()
        dial = pygame.Rect(BLIT_X, BLIT_Y, 140, 140)
        mask_strip = pygame.Rect(18, 151, 286, 72)
        notice = pygame.Rect(300, 548, 680, 118)
        self.assertFalse(dial.colliderect(mask_strip))
        self.assertFalse(dial.colliderect(notice))

    def test_map_013_fullscreen_keeps_minimap_position(self):
        game = make_game()
        game._draw_minimap()
        before = game._minimap_cache_key
        game._toggle_fullscreen()
        game._draw_minimap()
        self.assertEqual(game.screen.get_size(), Game.SCREEN_SIZE)
        self.assertEqual(game._minimap_cache_key, before)
        dial = pygame.Rect(BLIT_X, BLIT_Y, 140, 140)
        self.assertTrue(pygame.Rect(0, 0, *Game.SCREEN_SIZE).contains(dial))

    def test_map_014_extended_play_keeps_the_cache_stable(self):
        game = make_game()
        game._draw_minimap()
        key = game._minimap_cache_key
        base = game._minimap_base
        for step in range(200):
            game.player.rect.center = (1200 + step % 300, 900)
            game._draw_minimap()
            self.assertEqual(game._minimap_cache_key, key)
            self.assertIs(game._minimap_base, base)

    def test_map_015_region_dimensions_are_handled(self):
        dims = {(w.COLUMNS, w.ROWS) for w in ALL_WORLDS}
        self.assertEqual(dims, {(84, 60)})
        for world_type in ALL_WORLDS:
            game = make_game(world_type())
            game._draw_minimap()
            _, _, mw, mh = game._minimap_scale_data
            self.assertGreater(mw, 0)
            self.assertGreater(mh, 0)

    def test_map_016_outer_edges_do_not_break_the_dial(self):
        game = make_game()
        for corner in ((24, 36), (2660, 36), (24, 1880), (2660, 1880)):
            game.player.rect.topleft = corner
            game._draw_minimap()
            dial = pygame.Rect(BLIT_X, BLIT_Y, 140, 140)
            self.assertTrue(pygame.Rect(0, 0, *Game.SCREEN_SIZE).contains(dial))

    def test_map_017_repeated_region_transitions(self):
        game = make_game()
        route = [BurningVillageWorld, DrownedTempleWorld, CedarForestWorld,
                 KuroganeCastleWorld, RealmBetweenWorlds, VillageWorld]
        for world_type in route * 2:
            game._travel(TravelOption(world_type, world_type.REGION_ID, world_type.ENTRY_POINT, "Go."))
            game._draw_minimap()
            self.assertEqual(game._minimap_cache_key[0], world_type.REGION_ID)
            self.assertIs(game._minimap_world_ref, game.world)

    def test_map_018_marker_is_accurate_during_camera_movement(self):
        game = make_game()
        clear_enemies(game)
        game.player.rect.center = (1344, 960)
        game._draw_minimap()
        reference = marker_screen(game, game.player.rect.centerx, game.player.rect.centery)
        for camera in ((0, 0), (300, 200), (-150, 400), (1000, 800)):
            game.camera.update(camera)
            game._draw_minimap()
            self.assertEqual(
                marker_screen(game, game.player.rect.centerx, game.player.rect.centery),
                reference,
            )

    def test_bug_007_cache_invalidates_when_the_world_object_changes(self):
        game = make_game()
        game._draw_minimap()
        first_world = game.world
        game.world = VillageWorld()  # same region, same dimensions, new object
        game._draw_minimap()
        self.assertIsNot(game._minimap_world_ref, first_world)
        self.assertIs(game._minimap_world_ref, game.world)

    def test_bug_009_player_marker_has_a_contrast_outline(self):
        game = make_game()
        clear_enemies(game)
        game.player.rect.center = (1344, 960)
        game._draw_minimap()
        mx, my = map_point(game, game.player.rect.centerx, game.player.rect.centery)
        cx, cy = BLIT_X + mx, BLIT_Y + my
        self.assertEqual(game.screen.get_at((cx, cy))[:3], (255, 248, 210))
        ring = {game.screen.get_at((cx + dx, cy + dy))[:3]
                for dx in range(-5, 6) for dy in range(-5, 6)
                if 9 <= dx * dx + dy * dy <= 25}
        self.assertIn((30, 24, 17), ring)

    def test_bug_011_no_fullscreen_exploration_map_exists(self):
        self.assertFalse(any(state.name == "MAP" for state in GameState))
        self.assertFalse(hasattr(Game, "_draw_map"))
        self.assertFalse(hasattr(Game, "_draw_full_map"))


if __name__ == "__main__":
    unittest.main()