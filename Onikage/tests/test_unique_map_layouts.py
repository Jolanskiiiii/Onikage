"""Checks for region-specific route topology and callable road predicates."""
import ast
from collections import deque
from pathlib import Path
import unittest

import pygame

from onikage.art.objects.region_props import REGION_LAYOUTS, draw_region_prop, sprite
from onikage.burning_village import BurningVillageWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.encounters import VILLAGE_SPAWN_RELOCATIONS
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.quest_content import QUEST_SITES
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.village import TREE_GROUND_OFFSET, VILLAGE_FENCE_LAYOUT, VillageWorld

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


REGION_WORLDS = (
    BurningVillageWorld,
    DrownedTempleWorld,
    CedarForestWorld,
    KuroganeCastleWorld,
    RealmBetweenWorlds,
)
ALL_WORLDS = (VillageWorld, *REGION_WORLDS)


class MapPlacementRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))
        pygame.font.init()

    @staticmethod
    def _tiles(rect):
        for row in range(rect.top // 32, (rect.bottom - 1) // 32 + 1):
            for column in range(rect.left // 32, (rect.right - 1) // 32 + 1):
                yield column, row

    @staticmethod
    def _prop_base(image, x, y):
        bounds = image.get_rect()
        bounds.topleft = (x - image.get_width() // 2,
                          y - image.get_bounding_rect().bottom)
        return pygame.Rect(bounds.x, bounds.bottom - 8, bounds.width, 8)

    def test_regional_prop_pixels_meet_their_declared_ground_anchor(self):
        canvas = pygame.Surface((256, 256), pygame.SRCALPHA)
        for region in REGION_LAYOUTS:
            names = (
                ("region_house", f"{region}_house.png"),
                ("region_tree", f"{region}_tree.png"),
                ("region_lantern", "kagehama_lantern.png"),
            )
            for kind, name in names:
                with self.subTest(region=region, kind=kind):
                    canvas.fill((0, 0, 0, 0))
                    draw_region_prop(canvas, kind, (name, 128, 200, False),
                                     pygame.Vector2(0, 0))
                    self.assertEqual(canvas.get_bounding_rect().bottom, 200)

    def test_enemy_spawns_avoid_terrain_sites_npcs_and_each_other(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            dynamic_ids = {id(enemy.rect) for enemy in world.enemies}
            static_obstacles = [
                obstacle for obstacle in world.obstacles
                if id(obstacle) not in dynamic_ids
            ]
            enemies = [enemy for enemy in world.enemies if enemy.health > 0]
            region_id = "kagehama_village" if world_type is VillageWorld else world.REGION_ID
            for enemy in enemies:
                with self.subTest(world=world_type.__name__, enemy=enemy.spawn_id or enemy.name):
                    self.assertFalse(any(
                        enemy.rect.colliderect(obstacle)
                        for obstacle in static_obstacles
                    ))
                    self.assertFalse(any(
                        enemy.rect.colliderect(npc.interaction_area)
                        for npc in world.npcs
                    ))
                    for (region, target), (x, y, _label, _description) in QUEST_SITES.items():
                        if region == region_id:
                            self.assertFalse(
                                enemy.rect.colliderect(pygame.Rect(x - 4, y - 4, 8, 8)),
                                target,
                            )
            for index, first in enumerate(enemies):
                for second in enemies[index + 1:]:
                    with self.subTest(
                        world=world_type.__name__, first=first.spawn_id, second=second.spawn_id,
                    ):
                        self.assertFalse(first.rect.colliderect(second.rect))

    def test_village_settlement_stays_clear_of_enemy_visuals(self):
        world = VillageWorld()
        for enemy in world.enemies:
            x, y = enemy.sprite_position
            visual = pygame.Rect(x - 40, y - 60, 120, 100)
            with self.subTest(enemy=enemy.spawn_id):
                self.assertFalse(visual.colliderect(world.SETTLEMENT_AREA))

    def test_village_enemies_keep_minimum_outskirts_spacing(self):
        world = VillageWorld()
        for index, first in enumerate(world.enemies):
            for second in world.enemies[index + 1:]:
                with self.subTest(first=first.spawn_id, second=second.spawn_id):
                    self.assertGreaterEqual(
                        pygame.Vector2(first.sprite_position).distance_to(second.sprite_position),
                        144,
                    )

    def test_dense_areas_present_at_most_four_enemies(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            living = [enemy for enemy in world.enemies if enemy.health > 0]
            anchor = max(living, key=lambda enemy: sum(
                pygame.Vector2(enemy.rect.center).distance_to(other.rect.center)
                <= world.ENEMY_PRESENTATION_RADIUS
                for other in living
            ))
            world.update_ai(0, anchor.rect.copy())
            with self.subTest(world=world_type.__name__, anchor=anchor.spawn_id):
                self.assertIn(anchor, world.presented_enemies)
                self.assertLessEqual(len(world.presented_enemies), world.MAX_PRESENTED_ENEMIES)
                self.assertTrue(all(
                    pygame.Vector2(anchor.rect.center).distance_to(enemy.rect.center)
                    <= world.ENEMY_PRESENTATION_RADIUS
                    for enemy in world.presented_enemies
                ))

    def test_active_combat_enemy_stays_presented_within_the_cap(self):
        world = VillageWorld()
        anchor = world.enemy_by_id("kagehama_grave_acolyte_36")
        world.update_ai(0, anchor.rect.copy())
        distant = next(enemy for enemy in world.enemies if enemy not in world.presented_enemies)

        world.update_ai(0, anchor.rect.copy(), active_enemy=distant)

        self.assertIn(distant, world.presented_enemies)
        self.assertLessEqual(len(world.presented_enemies), world.MAX_PRESENTED_ENEMIES)

    def test_every_village_encounter_activates_when_approached(self):
        world = VillageWorld()
        self.assertEqual(len(world.enemies), 96)
        for enemy in world.enemies:
            with self.subTest(enemy=enemy.spawn_id):
                world.update_ai(0, enemy.rect.copy())
                self.assertIn(enemy, world.presented_enemies)

    def test_dormant_enemies_stay_frozen_non_blocking_and_non_interactive(self):
        world = VillageWorld()
        anchor = world.enemy_by_id("kagehama_grave_acolyte_36")
        world.update_ai(0, anchor.rect.copy())
        dormant = next(enemy for enemy in world.enemies if enemy not in world.presented_enemies)
        position = dormant.sprite_position
        patrol_time = dormant.patrol_time

        world.update_ai(0.25, anchor.rect.copy())

        self.assertEqual(dormant.sprite_position, position)
        self.assertEqual(dormant.patrol_time, patrol_time)
        self.assertNotIn(dormant.rect, world.obstacles)
        self.assertIsNone(world.find_enemy(dormant.rect.center))

    def test_legacy_crowded_village_snapshot_relocates_living_affected_enemies(self):
        world = VillageWorld()
        crowded = world.enemy_by_id("kagehama_cedar_wraith")
        defeated = world.enemy_by_id("kagehama_wraith_02")
        previous_layout = world.enemy_by_id("kagehama_wraith_03")
        world.restore_snapshot({
            "enemy_layout_version": 1,
            "enemies": {
                crowded.spawn_id: {"health": 17, "x": 640, "y": 560, "reward_granted": True},
                defeated.spawn_id: {"health": 0, "x": 640, "y": 560},
                previous_layout.spawn_id: {"health": 23, "x": 1800, "y": 1300},
            },
        })

        self.assertEqual(crowded.sprite_position, VILLAGE_SPAWN_RELOCATIONS[crowded.spawn_id])
        self.assertEqual(crowded.health, 17)
        self.assertTrue(crowded.reward_granted)
        self.assertEqual(defeated.sprite_position, (640, 560))
        self.assertEqual(defeated.health, 0)
        self.assertEqual(defeated.animation, "death")
        self.assertEqual(previous_layout.sprite_position, VILLAGE_SPAWN_RELOCATIONS[previous_layout.spawn_id])
        self.assertEqual(previous_layout.health, 23)

    def test_current_village_snapshot_preserves_enemy_positions(self):
        world = VillageWorld()
        enemy = world.enemy_by_id("kagehama_cedar_wraith")
        enemy.place_at(640, 560)
        snapshot = world.snapshot()
        enemy.place_at(*VILLAGE_SPAWN_RELOCATIONS[enemy.spawn_id])

        world.restore_snapshot(snapshot)

        self.assertEqual(snapshot["enemy_layout_version"], world.ENEMY_LAYOUT_VERSION)
        self.assertEqual(enemy.sprite_position, (640, 560))

    def test_every_quest_site_and_enemy_is_reachable_from_entry(self):
        target_count = 0
        for world_type in ALL_WORLDS:
            world = world_type()
            dynamic_ids = {id(enemy.rect) for enemy in world.enemies}
            obstacles = [
                obstacle for obstacle in world.obstacles
                if id(obstacle) not in dynamic_ids
            ]
            body = pygame.Rect(0, 0, 24, 36)

            def walkable(cell):
                body.topleft = (cell[0] * 16 - 12, cell[1] * 16 - 18)
                return (
                    0 <= body.left and body.right <= world.WORLD_SIZE[0]
                    and 0 <= body.top and body.bottom <= world.WORLD_SIZE[1]
                    and not any(body.colliderect(obstacle) for obstacle in obstacles)
                )

            cells = {
                (column, row)
                for row in range(world.ROWS * 2)
                for column in range(world.COLUMNS * 2)
                if walkable((column, row))
            }
            entry = getattr(world, "ENTRY_POINT", (755, 580))
            entry_cell = (round((entry[0] + 12) / 16), round((entry[1] + 18) / 16))
            start = min(cells, key=lambda cell: (
                abs(cell[0] - entry_cell[0]) + abs(cell[1] - entry_cell[1])
            ))
            reachable = {start}
            queue = deque([start])
            while queue:
                x, y = queue.popleft()
                for neighbor in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if neighbor in cells and neighbor not in reachable:
                        reachable.add(neighbor)
                        queue.append(neighbor)

            def has_approach(x, y, distance):
                center = (round(x / 16), round(y / 16))
                return any(
                    (
                        pygame.Vector2(cell[0] * 16, cell[1] * 16)
                        .distance_to((x, y)) <= distance
                    )
                    for cell in reachable
                    if abs(cell[0] - center[0]) <= 7
                    and abs(cell[1] - center[1]) <= 7
                )

            region_id = "kagehama_village" if world_type is VillageWorld else world.REGION_ID
            for (region, target), (x, y, _label, _description) in QUEST_SITES.items():
                if region == region_id:
                    target_count += 1
                    with self.subTest(world=world_type.__name__, target=target):
                        self.assertTrue(has_approach(x, y, 48))
            for enemy in world.enemies:
                target_count += 1
                with self.subTest(world=world_type.__name__, enemy=enemy.spawn_id or enemy.name):
                    self.assertTrue(has_approach(*enemy.sprite_position, 92))
        self.assertEqual(target_count, 785)

    def test_regional_props_avoid_road_tiles(self):
        for world_type in REGION_WORLDS:
            world = world_type()
            data = REGION_LAYOUTS[world.REGION_ID]
            for kind in ("houses", "trees", "lanterns"):
                name = (f"{world.REGION_ID}_house.png" if kind == "houses"
                        else f"{world.REGION_ID}_tree.png" if kind == "trees"
                        else "kagehama_lantern.png")
                image = sprite(name)
                for x, y in data[kind]:
                    with self.subTest(world=world_type.__name__, kind=kind, position=(x, y)):
                        self.assertFalse(any(
                            world._is_road(column, row)
                            for column, row in self._tiles(self._prop_base(image, x, y))
                        ))
            fence = sprite("kagehama_fence.png")
            for x, y in data["fences"]:
                with self.subTest(world=world_type.__name__, kind="fence", position=(x, y)):
                    self.assertFalse(any(
                        world._is_road(column, row)
                        for column, row in self._tiles(fence.get_rect().move(x, y))
                    ))

    def test_roads_do_not_cross_building_footprints(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            for building in world.buildings:
                for column, row in self._tiles(building):
                    if world._is_road(column, row):
                        self.fail(f"{world_type.__name__} road crosses {building}")

    def test_village_tree_colliders_stay_off_roads(self):
        world = VillageWorld()
        for x, y, _height in world.trees:
            collider = pygame.Rect(x - 10, y + TREE_GROUND_OFFSET - 12, 20, 12)
            self.assertFalse(any(
                world._is_road(column, row)
                for column, row in self._tiles(collider)
            ))

    def test_village_fences_stay_off_roads(self):
        world = VillageWorld()
        fence = sprite("kagehama_fence.png")
        for x, y, _flip in VILLAGE_FENCE_LAYOUT:
            self.assertFalse(any(
                world._is_road(column, row)
                for column, row in self._tiles(fence.get_rect().move(x, y))
            ))

    def test_shrine_colliders_match_visible_shrines_and_stay_off_roads(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            for x, y, kind in world.decorations:
                if kind != "shrine":
                    continue
                collider = pygame.Rect(x - 4, y + 34, 52, 10)
                with self.subTest(world=world_type.__name__, position=(x, y)):
                    self.assertTrue(world.is_near_shrine((x, y + 44)))
                    self.assertIn(collider, world.obstacles)
                    self.assertFalse(any(
                        world._is_road(column, row)
                        for column, row in self._tiles(collider)
                    ))

    def test_regions_do_not_inherit_village_only_content(self):
        for world_type in REGION_WORLDS:
            world = world_type()
            with self.subTest(world=world_type.__name__):
                self.assertFalse(world.show_village_sign)
                self.assertFalse(world.show_villager)
                self.assertFalse(world.show_village_quests)
                self.assertFalse(world.show_scorched_pass_gate)
                self.assertEqual(world.trees, [])
                if world_type is not BurningVillageWorld:
                    self.assertEqual(world.buildings, [])

    def test_regional_terrain_colliders_survive_scenery_refresh(self):
        terrain_attrs = {
            BurningVillageWorld: ("fire_pits",),
            DrownedTempleWorld: ("water",),
            CedarForestWorld: ("thickets",),
            KuroganeCastleWorld: ("rubble",),
            RealmBetweenWorlds: ("fragments",),
        }
        for world_type, attrs in terrain_attrs.items():
            world = world_type()
            for attr in attrs:
                for rect in getattr(world, attr):
                    with self.subTest(world=world_type.__name__, terrain=attr, rect=rect):
                        self.assertIn(rect, world.obstacles)

    def test_every_guardian_animation_advances_once_per_update(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            before = world.wraith.animation_time
            world.update(0.25)
            with self.subTest(world=world_type.__name__):
                self.assertAlmostEqual(world.wraith.animation_time, before + 0.25)

    def test_entry_routes_reach_each_guardian_and_return_gate(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            entry = getattr(world, "ENTRY_POINT", (150, 580))
            start = (round(entry[0] / 16), round(entry[1] / 16))
            body = pygame.Rect(0, 0, 24, 36)

            def walkable(cell):
                body.topleft = (cell[0] * 16 - 12, cell[1] * 16 - 18)
                return (
                    0 <= body.left and body.right <= world.WORLD_SIZE[0]
                    and 0 <= body.top and body.bottom <= world.WORLD_SIZE[1]
                    and not any(body.colliderect(obstacle) for obstacle in world.obstacles)
                )

            reachable = {start}
            queue = deque([start])
            while queue:
                x, y = queue.popleft()
                for neighbor in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if neighbor not in reachable and walkable(neighbor):
                        reachable.add(neighbor)
                        queue.append(neighbor)

            guardian = (round(world.wraith.rect.centerx / 16),
                        round(world.wraith.rect.bottom / 16))
            with self.subTest(world=world_type.__name__, target="guardian"):
                self.assertTrue(any(
                    (guardian[0] + dx, guardian[1] + dy) in reachable
                    for dx in range(-3, 4) for dy in range(-3, 4)
                ))
            if hasattr(world, "RETURN_GATE"):
                gate = world.RETURN_GATE.center
                gate_cell = (round(gate[0] / 16), round(gate[1] / 16))
                with self.subTest(world=world_type.__name__, target="return_gate"):
                    self.assertIn(gate_cell, reachable)


if __name__ == "__main__":
    unittest.main()
