"""Checks for region-specific route topology and callable road predicates."""
import ast
from collections import deque
import json
from pathlib import Path
import unittest

import pygame

from onikage.art.environments.village import (
    VILLAGE_HOUSE, VILLAGE_TREES, draw_village_building, house_blocker, house_bounds,
    tree_base, village_tree_name,
)
from onikage.art.objects.region_props import (
    BASE_CLEAR, FULL_CLEAR, PROP_KINDS, PROP_VARIANTS, REGION_LAYOUTS, SLOT_KINDS, V2_DIR,
    draw_region_prop, layout_entry, prop_base, prop_name, prop_rect, prop_surface,
    region_depth_entries, sprite,
)
from onikage.burning_village import BurningVillageWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.encounters import VILLAGE_SPAWN_RELOCATIONS
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.quest_content import QUEST_SITES
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.village import TREE_GROUND_OFFSET, VillageWorld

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
# Kagehama dresses its ground from the same layout tables as the chapters, so its
# props are held to the same road and renderer contracts.
PROP_WORLDS = (VillageWorld, *REGION_WORLDS)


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
        canvas = pygame.Surface((700, 460), pygame.SRCALPHA)
        for region in REGION_LAYOUTS:
            for kind, draw_kind in (("houses", "region_house"), ("trees", "region_tree"),
                                    ("lanterns", "region_lantern"), ("props", "region_prop"),
                                    ("landmarks", "region_landmark")):
                for index in range(len(REGION_LAYOUTS[region][kind])):
                    name = prop_name(region, kind, index)
                    with self.subTest(region=region, kind=kind, name=name):
                        canvas.fill((0, 0, 0, 0))
                        draw_region_prop(canvas, draw_kind, (name, 350, 400, False),
                                         pygame.Vector2(0, 0))
                        self.assertEqual(canvas.get_bounding_rect().bottom, 400)
            for index in range(len(REGION_LAYOUTS[region]["fences"])):
                name = prop_name(region, "fences", index)
                image = prop_surface(name)
                with self.subTest(region=region, kind="fences", name=name):
                    canvas.fill((0, 0, 0, 0))
                    draw_region_prop(canvas, "region_fence", (name, 20, 300, False),
                                     pygame.Vector2(0, 0))
                    self.assertEqual(canvas.get_bounding_rect().bottom,
                                     300 + image.get_bounding_rect().bottom)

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

    def test_enemy_activation_does_not_change_with_player_distance(self):
        for world_type in ALL_WORLDS:
            world = world_type()
            enemy = next(enemy for enemy in world.enemies if enemy.health > 0)
            world.set_active_enemy_ids({enemy.spawn_id})
            expected = tuple(world.visible_enemies)
            anchors = (
                enemy.rect.copy(),
                pygame.Rect(world.WORLD_SIZE[0] - 24, world.WORLD_SIZE[1] - 36, 24, 36),
            )
            for anchor in anchors:
                with self.subTest(world=world_type.__name__, anchor=anchor.center):
                    world.update_ai(0.25, anchor)
                    self.assertEqual(tuple(world.visible_enemies), expected)
                    self.assertIn(enemy, world.visible_enemies)
                    self.assertIn(enemy.rect, world.obstacles)
                    self.assertIs(world.find_enemy(enemy.rect.center), enemy)

    def test_future_quest_enemies_do_not_block_or_accept_targeting(self):
        world = VillageWorld()
        ambient = world.enemy_by_id("kagehama_wraith_03")
        future = world.enemy_by_id("kagehama_wraith_02")
        world.set_active_enemy_ids({ambient.spawn_id})

        self.assertEqual(world.visible_enemies, [ambient])
        self.assertIn(ambient.rect, world.obstacles)
        self.assertNotIn(future.rect, world.obstacles)
        self.assertIs(world.find_enemy(ambient.rect.center), ambient)
        self.assertIsNone(world.find_enemy(future.rect.center))

    def test_next_quest_stage_activates_its_fixed_enemy_group(self):
        world = VillageWorld()
        first = world.enemy_by_id("kagehama_wraith_02")
        second = world.enemy_by_id("kagehama_wraith_04")
        third = world.enemy_by_id("kagehama_wraith_05")
        warden = world.enemy_by_id("bell_warden")
        world.set_active_enemy_ids({first.spawn_id})
        first.health = 0
        first.set_animation("death")
        positions = {enemy.spawn_id: enemy.sprite_position for enemy in (second, third, warden)}
        world.set_active_enemy_ids({second.spawn_id, third.spawn_id, warden.spawn_id})

        self.assertEqual(
            {enemy.spawn_id: enemy.sprite_position for enemy in (second, third, warden)},
            positions,
        )
        world.update_ai(0.25, pygame.Rect(0, 0, 24, 36))
        self.assertEqual(
            {enemy.spawn_id for enemy in world.visible_enemies},
            {second.spawn_id, third.spawn_id, warden.spawn_id, first.spawn_id},
        )

    def test_starter_ambience_is_visible_and_blocking_from_a_new_game(self):
        from onikage.game import ALWAYS_VISIBLE_ENEMY_IDS, AMBIENT_ENEMY_IDS

        world = VillageWorld()
        world.set_active_enemy_ids(set(AMBIENT_ENEMY_IDS) | set(ALWAYS_VISIBLE_ENEMY_IDS))
        for spawn_id in ALWAYS_VISIBLE_ENEMY_IDS:
            with self.subTest(spawn_id=spawn_id):
                enemy = world.enemy_by_id(spawn_id)
                self.assertIsNotNone(enemy)
                self.assertGreater(enemy.health, 0)
                self.assertIn(enemy, world.visible_enemies)
                self.assertIn(enemy.rect, world.obstacles)
                self.assertIs(world.find_enemy(enemy.rect.center), enemy)
        defeated = world.enemy_by_id("kagehama_wraith_05")
        defeated.health = 0
        defeated.set_animation("death")
        self.assertIn(defeated, world.visible_enemies)
        for _ in range(200):
            defeated.update(0.02, pygame.Rect(0, 0, 1, 1), [])
        self.assertTrue(defeated.death_animation_finished)
        world.update_ai(0.02, pygame.Rect(0, 0, 1, 1))
        self.assertNotIn(defeated, world.visible_enemies)
        self.assertNotIn(defeated.rect, world.obstacles)

    def test_starter_ambience_stays_out_of_the_playable_settlement(self):
        from onikage.game import ALWAYS_VISIBLE_ENEMY_IDS

        world = VillageWorld()
        for spawn_id in ALWAYS_VISIBLE_ENEMY_IDS:
            with self.subTest(spawn_id=spawn_id):
                enemy = world.enemy_by_id(spawn_id)
                self.assertIsNotNone(enemy)
                x, y = enemy.sprite_position
                visual = pygame.Rect(x - 40, y - 60, 120, 100)
                self.assertFalse(visual.colliderect(world.SETTLEMENT_AREA))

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
        self.assertTrue(defeated.death_animation_finished)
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
        """The wired reference props, not just the legacy sheets, must clear roads.

        A painted sprite is what the player reads as an obstacle, so the kinds listed
        as fully clear are tested across every pixel they cover, while trees and
        lanterns are tested at their plinth and may still let a canopy hang over a route.
        """
        self.assertEqual(
            (frozenset(FULL_CLEAR), frozenset(BASE_CLEAR)),
            ({"houses", "fences", "landmarks", "props"}, {"trees", "lanterns"}))
        self.assertEqual(set(PROP_KINDS), set(FULL_CLEAR) | set(BASE_CLEAR))
        for world_type in PROP_WORLDS:
            world = world_type()
            data = REGION_LAYOUTS[world.REGION_ID]
            for kind in PROP_KINDS:
                self.assertIn(kind, data)
                for index in range(len(data[kind])):
                    name, x, y = layout_entry(world.REGION_ID, kind, index)
                    self.assertEqual(name, prop_name(world.REGION_ID, kind, index))
                    probe = (prop_base(kind, name, x, y) if kind in BASE_CLEAR
                             else prop_rect(kind, name, x, y))
                    with self.subTest(world=world_type.__name__, kind=kind,
                                      name=name, position=(x, y)):
                        self.assertTrue(probe.left >= 0 and probe.right <= world.WORLD_SIZE[0])
                        self.assertTrue(0 < probe.bottom <= world.WORLD_SIZE[1])
                        self.assertFalse(any(
                            world._is_road(column, row)
                            for column, row in self._tiles(probe)
                        ))

    def test_every_layout_slot_reaches_the_depth_renderer(self):
        """A slot the renderer never emits is scenery the player cannot see.

        The layout tables and the draw loop speak different vocabularies: layouts are
        keyed by kind ("houses"), the renderer by slot ("region_house"). A layout can
        therefore be perfectly road-clean and still paint nothing at all.
        """
        for world_type in PROP_WORLDS:
            world = world_type()
            region = world.REGION_ID
            data = REGION_LAYOUTS[region]
            slot_of = {kind: slot for slot, kind in SLOT_KINDS.items()}
            painted = {(slot_of[kind], name, x, y)
                       for kind in PROP_KINDS
                       for index in range(len(data[kind]))
                       for name, x, y in [layout_entry(region, kind, index)]}
            entries = region_depth_entries(region, pygame.Rect(0, 0, *world.WORLD_SIZE))
            with self.subTest(world=world_type.__name__):
                self.assertEqual(len(painted), len(entries))
                self.assertEqual(
                    painted,
                    {(slot, *payload[:3]) for _y, _x, slot, payload in entries})
                self.assertTrue(all(slot.startswith("region_") for _y, _x, slot, _p in entries))

    def test_chapter_exits_are_painted_from_the_reference_pack(self):
        """An exit the player can only read as interface is an unused asset."""
        for world_type in REGION_WORLDS:
            world = world_type()
            travel_paint = prop_rect("landmarks", world.PASS_GATE_PROP,
                                     *world.PASS_GATE_ANCHOR)
            anchor = world.return_gate_anchor()
            with self.subTest(world=world_type.__name__):
                self.assertTrue((V2_DIR / world.PASS_GATE_PROP).exists())
                # The travel arch must sit inside its own chapter's interaction zone,
                # which Kagehama pushes out to the road's eastern exit.
                self.assertTrue(world.TRAVEL_GATE.contains(travel_paint))
                self.assertIsNotNone(anchor)
                self.assertTrue((V2_DIR / world.RETURN_GATE_PROP).exists())
                paint = prop_rect("landmarks", world.RETURN_GATE_PROP, *anchor)
                self.assertTrue(pygame.Rect(0, 0, *world.WORLD_SIZE).contains(paint))
                self.assertTrue(paint.colliderect(world.RETURN_GATE.inflate(40, 60)))

    def test_travel_gates_sit_on_their_own_chapter_road(self):
        """An exit arch must be somewhere the player can actually walk to."""
        for world_type in REGION_WORLDS:
            world = world_type()
            gate = world.TRAVEL_GATE
            road = sum(1 for c in range(gate.left // world.TILE_SIZE, gate.right // world.TILE_SIZE + 1)
                       for r in range(gate.top // world.TILE_SIZE, gate.bottom // world.TILE_SIZE + 1)
                       if world._is_road(c, r))
            anchor_col = world.PASS_GATE_ANCHOR[0] // world.TILE_SIZE
            anchor_row = world.PASS_GATE_ANCHOR[1] // world.TILE_SIZE
            with self.subTest(world=world_type.__name__):
                self.assertGreaterEqual(road, 12)
                self.assertTrue(world._is_road(anchor_col, anchor_row))

    def test_burning_village_dresses_its_eastern_and_southern_ground(self):
        """The chapter opened onto empty turf east of the wall and below the lots."""
        world = BurningVillageWorld()
        data = REGION_LAYOUTS[world.REGION_ID]
        painted = [prop_rect(kind, *layout_entry(world.REGION_ID, kind, index))
                   for kind in PROP_KINDS for index in range(len(data[kind]))]
        east = sum(1 for rect in painted if rect.centerx >= 1792)
        south = sum(1 for rect in painted if rect.centery >= 1280)
        with self.subTest("coverage"):
            self.assertGreaterEqual(east, 12)
            self.assertGreaterEqual(south, 14)
        # The bazaar street only reads as somewhere the fire reached if it is lined.
        street = pygame.Rect(1792, 544, 800, 700)
        with self.subTest("eastern route dressed"):
            self.assertGreaterEqual(
                sum(1 for rect in painted if rect.colliderect(street)), 8)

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

    def test_chapter_house_paint_stays_off_its_own_roads(self):
        """Each chapter homes its lots with its own sprites against its own routes.

        The painted silhouette is what blocks the player, so a roof overhanging a
        path would hide Akihiro while he walks it. The whole home, ridge included,
        has to clear the route network.
        """
        for world_type in ALL_WORLDS:
            world = world_type()
            for index, (rect, (dx, dy)) in enumerate(zip(world.buildings, world.house_shift)):
                name = world.house_sprite(index)
                blocker = house_blocker(rect, dx, dy, name)
                with self.subTest(world=world_type.__name__, house=rect.topleft, sprite=name):
                    self.assertFalse(any(
                        world._is_road(column, row)
                        for column, row in self._tiles(blocker)
                    ))

    def test_chapter_house_colliders_follow_their_nudge(self):
        """The blocking collider must be the nudged home's silhouette, not the lot."""
        for world_type in ALL_WORLDS:
            world = world_type()
            for index, (rect, (dx, dy)) in enumerate(zip(world.buildings, world.house_shift)):
                blocker = house_blocker(rect, dx, dy, world.house_sprite(index))
                with self.subTest(world=world_type.__name__, lot=index):
                    self.assertIn(blocker, world.obstacles)

    def test_house_colliders_cover_every_painted_pixel(self):
        """No part of a home may stay walkable.

        The reference homes are front-facing elevations sorted in front of anyone
        standing north of their base line, so a collider that stops short of the
        artwork lets the player step into a wall and vanish behind it.
        """
        for world_type in (VillageWorld, BurningVillageWorld):
            world = world_type()
            for index, (rect, (dx, dy)) in enumerate(zip(world.buildings, world.house_shift)):
                name = world.house_sprite(index)
                lot = rect.move(dx, dy)
                camera = pygame.Vector2(lot.centerx - 576, lot.centery - 324)
                canvas = pygame.Surface((1152, 648), pygame.SRCALPHA)
                draw_village_building(canvas, lot, camera, 0, name)
                painted = canvas.get_bounding_rect().move(round(camera.x), round(camera.y))
                blocker = house_blocker(rect, dx, dy, name)
                with self.subTest(world=world_type.__name__, lot=index, sprite=name):
                    self.assertTrue(painted.width and painted.height)
                    self.assertEqual(painted, blocker)

    def test_no_home_paints_over_a_quest_marker_or_a_standing_enemy(self):
        """A solid home must not swallow anything the campaign needs the player to reach.

        The collider now covers the whole silhouette, so a marker or an enemy left
        inside a home is unreachable rather than merely hidden behind the artwork.
        """
        for world_type in ALL_WORLDS:
            world = world_type()
            if not world.buildings:
                continue
            blockers = [
                house_blocker(rect, dx, dy, world.house_sprite(index))
                for index, (rect, (dx, dy)) in enumerate(zip(world.buildings, world.house_shift))
            ]
            region = "kagehama_village" if world_type is VillageWorld else world.REGION_ID
            for (site_region, target), (x, y, _label, _description) in QUEST_SITES.items():
                if site_region != region:
                    continue
                marker = pygame.Rect(x - 24, y - 24, 48, 48)
                with self.subTest(world=world_type.__name__, site=target):
                    self.assertFalse(any(marker.colliderect(b) for b in blockers))
            for enemy in world.enemies:
                with self.subTest(world=world_type.__name__,
                                  enemy=enemy.spawn_id or enemy.name):
                    self.assertFalse(any(enemy.rect.colliderect(b) for b in blockers))

    def test_each_chapter_homes_its_lots_with_its_own_art(self):
        """A ruined chapter cannot be roofed with Kagehama's intact homes."""
        for world_type in ALL_WORLDS:
            world = world_type()
            if not world.buildings:
                continue
            region = getattr(world, "REGION_ID", None)
            allowed = PROP_VARIANTS[region]["houses"] if region else (VILLAGE_HOUSE,)
            for index in range(len(world.buildings)):
                with self.subTest(world=world_type.__name__, lot=index):
                    self.assertIn(world.house_sprite(index), allowed)

    def test_village_canopy_paint_stays_off_roads(self):
        """Reference canopies are far wider than the trunks, so paint is tested."""
        world = VillageWorld()
        for x, y, _height in world.trees:
            with self.subTest(tree=(x, y)):
                self.assertFalse(any(
                    world._is_road(column, row)
                    for column, row in self._tiles(tree_base(x, y))
                ))

    def test_village_fences_stay_off_roads(self):
        """Kagehama's four property lines are pack art now, so the wide rails are tested."""
        world = VillageWorld()
        for index in range(len(REGION_LAYOUTS["kagehama_village"]["fences"])):
            name, x, y = layout_entry("kagehama_village", "fences", index)
            with self.subTest(fence=name, position=(x, y)):
                self.assertFalse(any(
                    world._is_road(column, row)
                    for column, row in self._tiles(prop_rect("fences", name, x, y))
                ))

    def test_chapter_landmark_paint_stays_off_roads(self):
        """Landmarks are paint-only, so their whole sprite is tested, not just an anchor pixel."""
        for world_type in ALL_WORLDS:
            world = world_type()
            for x, y, kind in world.decorations:
                if kind in {"lantern", "shrine", "barrel"}:
                    continue
                image = world._landmark_surface(kind)
                rect = pygame.Rect(x - image.get_width() // 2, y - image.get_height() + 8,
                                   image.get_width(), image.get_height())
                with self.subTest(world=world_type.__name__, kind=kind, position=(x, y)):
                    self.assertFalse(any(
                        world._is_road(column, row)
                        for column, row in self._tiles(rect)
                    ))

    def test_chapter_landmarks_stand_on_their_declared_ground_row(self):
        """The blit lift is only a depth key while each sprite base is its last row."""
        canvas = pygame.Surface((320, 320), pygame.SRCALPHA)
        for kind in VillageWorld.LANDMARK_PROPS:
            image = VillageWorld._landmark_surface(kind)
            with self.subTest(kind=kind):
                self.assertEqual(image.get_bounding_rect().bottom, image.get_height())
                canvas.fill((0, 0, 0, 0))
                VillageWorld._draw_landmark(canvas, 160, 160, kind, pygame.Vector2(0, 0))
                self.assertEqual(canvas.get_bounding_rect().bottom,
                                 160 + VillageWorld.LANDMARK_LIFT)

    def test_chapter_prop_bases_stay_off_roads(self):
        """Tall props may overhang a path, but their plinths must stand on turf."""
        lantern = sprite("kagehama_lantern.png").get_bounding_rect()
        for world_type in ALL_WORLDS:
            world = world_type()
            for x, y, kind in world.decorations:
                if kind == "lantern":
                    rect = pygame.Rect(x - 9 + lantern.left, y + 33 - 8, lantern.width, 8)
                elif kind == "shrine":
                    rect = pygame.Rect(x - 8, y + 36, 58, 8)
                elif kind == "barrel":
                    rect = pygame.Rect(x - 5, y + 24, 35, 8)
                else:
                    continue
                with self.subTest(world=world_type.__name__, kind=kind, position=(x, y)):
                    self.assertFalse(any(
                        world._is_road(column, row)
                        for column, row in self._tiles(rect)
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


class ReferencePropLibraryTests(unittest.TestCase):
    """The cut reference props ship as new files and stay described by their manifest."""

    ROLES = {"tree", "house", "fence", "lantern", "flora", "rock", "statue",
             "prop", "wall", "landmark", "composite"}

    # Cut apart into kagehama_house_merchant/shop_v2 and kagehama_street_*_v2.
    CUT_APART_ROWS = {"kagehama_houses_v2.png", "kagehama_street_v2.png"}

    @classmethod
    def setUpClass(cls):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))
        cls.manifest = json.loads((V2_DIR / "manifest.json").read_text(encoding="utf-8"))

    def test_manifest_lists_exactly_the_pngs_on_disk(self):
        on_disk = {path.name for path in V2_DIR.glob("*.png")}
        self.assertEqual(set(self.manifest["assets"]), on_disk)
        self.assertEqual(self.manifest["asset_count"], len(on_disk))

    def test_manifest_records_a_measured_size_and_source_for_each_prop(self):
        for name, entry in sorted(self.manifest["assets"].items()):
            with self.subTest(name=name):
                self.assertIn(entry["role"], self.ROLES)
                self.assertEqual(
                    pygame.image.load(str(V2_DIR / name)).get_size(),
                    tuple(entry["size"]))
                self.assertEqual(len(entry["source_box"]), 4)
                self.assertGreaterEqual(entry["source_index"], 0)
                self.assertTrue(
                    entry["source_sheet"].endswith("_props.png")
                    or entry["source_sheet"] in self.manifest["delivered_sheets"])
                self.assertIn(entry["anchor"], (
                    "bottom-centre via region_props._grounded_origin",
                    "bottom row via VillageWorld._draw_landmark"))

    def test_legacy_sheets_were_left_untouched(self):
        legacy = V2_DIR.parent
        for name in ("kagehama_house.png", "kagehama_tree.png", "kagehama_fence.png",
                     "kagehama_lantern.png"):
            with self.subTest(name=name):
                self.assertTrue((legacy / name).exists())
                self.assertFalse((V2_DIR / name).exists())

    def test_every_wired_prop_variant_is_a_library_entry(self):
        """Wiring must name real library entries, and composites may only fill group slots.

        A reference group that paints several silhouettes at once is honest scenery
        along a tree line or a horizon, but it cannot stand in for one home or one rail.
        """
        wired: dict[str, set[str]] = {VILLAGE_HOUSE: {"houses"}}
        for name in VILLAGE_TREES:
            wired.setdefault(name, set()).add("trees")
        for region, kinds in PROP_VARIANTS.items():
            for kind, names in kinds.items():
                for name in names:
                    wired.setdefault(name, set()).add(kind)
            for kind in PROP_KINDS:
                for index in range(len(REGION_LAYOUTS[region][kind])):
                    wired.setdefault(prop_name(region, kind, index), set()).add(kind)
        for name, slots in sorted(wired.items()):
            entry = self.manifest["assets"].get(name)
            with self.subTest(name=name):
                if entry is None:
                    self.assertTrue((V2_DIR.parent / name).exists())
                    continue
                self.assertTrue((V2_DIR / name).exists())
                if entry["role"] == "composite":
                    self.assertTrue(
                        slots <= {"trees", "landmarks"},
                        f"{name} paints a whole group but is wired into {sorted(slots)}")

    def test_every_pack_prop_is_painted_by_some_chapter(self):
        """An asset no chapter draws is an asset the player never sees.

        The two Kagehama rows are the deliberate exception: their buildings were cut
        apart into the five homes the village now actually stands on, so the whole-row
        sheets are provenance rather than scenery.
        """
        painted = set(VILLAGE_TREES)
        # Kagehama's chapter landmarks come from the same library but reach the
        # screen through VillageWorld._landmark_surface, not a region layout slot.
        painted.update(name for name, _mirrored in VillageWorld.LANDMARK_PROPS.values())
        for world_type in ALL_WORLDS:
            world = world_type()
            view = pygame.Rect(0, 0, *world.WORLD_SIZE)
            for _depth, _x, _slot, payload in region_depth_entries(world.REGION_ID, view):
                painted.add(payload[0])
            for index in range(len(world.buildings)):
                painted.add(world.house_sprite(index))
            painted.add(world.PASS_GATE_PROP)
            if world.RETURN_GATE_PROP:
                painted.add(world.RETURN_GATE_PROP)
        shipped = {name for name, entry in self.manifest["assets"].items()
                   if entry["role"] != "composite"}
        with self.subTest("single silhouettes"):
            self.assertFalse(shipped - painted - self.CUT_APART_ROWS)
        groups = {name for name, entry in self.manifest["assets"].items()
                  if entry["role"] == "composite"} - self.CUT_APART_ROWS
        with self.subTest("reference groups"):
            self.assertFalse(groups - painted)


if __name__ == "__main__":
    unittest.main()
