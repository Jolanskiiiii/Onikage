import unittest

import pygame

from onikage.art.effects.ground_shadows import (
    _ground_shadow_surface,
    draw_ground_shadow,
)
from onikage.art.environments.village import (
    _connected_house_sprite,
    draw_village_building,
)
from onikage.art.objects.village import (
    draw_village_object,
    _lantern_glow_origin,
    _lantern_ground_glow_origin,
)

from onikage.npc import NPC
from onikage.village import VillageWorld


class VillageVisualAlignmentTests(unittest.TestCase):
    def test_ground_shadow_surface_has_soft_alpha_edges_and_cached_reuse(self):
        shadow = _ground_shadow_surface(31, 9, 86)
        self.assertIs(shadow, _ground_shadow_surface(31, 9, 86))
        self.assertEqual(shadow.get_size(), (31, 9))
        self.assertEqual(shadow.get_at((0, 4)).a, 0)
        self.assertGreater(shadow.get_at((15, 4)).a, 0)
        self.assertLessEqual(shadow.get_at((15, 4)).a, 86)

    def test_ground_shadow_draw_is_confined_to_requested_footprint(self):
        canvas = pygame.Surface((64, 32), pygame.SRCALPHA)
        draw_ground_shadow(canvas, (10, 8, 31, 9), opacity=80)
        self.assertEqual(canvas.get_at((0, 0)).a, 0)
        self.assertGreater(canvas.get_at((25, 12)).a, 0)
        self.assertEqual(canvas.get_at((50, 12)).a, 0)

    def test_house_foundation_connects_across_its_full_width(self):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))
        for name in (
            "kagehama_house.png",
            "kagehama_house_b.png",
            "kagehama_house_c.png",
        ):
            with self.subTest(name=name):
                image = _connected_house_sprite(name)
                foundation_row = max(
                    row for row in range(image.get_height())
                    if any(image.get_at((column, row)).a == 255
                           for column in range(image.get_width()))
                )
                shadow_row = next(
                    row for row in range(foundation_row + 1, image.get_height())
                    if any(image.get_at((column, row)).a
                           for column in range(image.get_width()))
                )
                for column in range(image.get_width()):
                    if image.get_at((column, foundation_row)).a != 255:
                        continue
                    for row in range(foundation_row, shadow_row):
                        self.assertGreater(image.get_at((column, row)).a, 0)

    def test_village_houses_have_continuous_ground_contact(self):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))
        variants = (
            pygame.Rect(0, 0, 190, 132),
            pygame.Rect(160, 0, 190, 132),
            pygame.Rect(0, 120, 190, 132),
        )
        for rect in variants:
            with self.subTest(rect=rect):
                canvas = pygame.Surface((400, 320), pygame.SRCALPHA)
                draw_village_building(canvas, rect, pygame.Vector2(0, 0))
                bounds = canvas.get_bounding_rect()
                visible_rows = [
                    row for row in range(bounds.top, bounds.bottom)
                    if any(canvas.get_at((column, row)).a for column in range(bounds.left, bounds.right))
                ]
                self.assertEqual(visible_rows, list(range(bounds.top, bounds.bottom)))
                self.assertGreaterEqual(bounds.bottom, rect.bottom)
                self.assertLessEqual(bounds.bottom, rect.bottom + 4)

    def test_refined_shrine_and_barrel_shadows_render(self):
        for kind in ("shrine", "barrel"):
            with self.subTest(kind=kind):
                canvas = pygame.Surface((96, 96), pygame.SRCALPHA)
                draw_village_object(canvas, 24, 20, kind, pygame.Vector2(0, 0))
                self.assertNotEqual(canvas.get_bounding_rect(), pygame.Rect(0, 0, 0, 0))

    def test_lantern_glow_center_matches_flame_anchor(self):
        origin = _lantern_glow_origin(200, 150)
        glow_center = (origin[0] + 32, origin[1] + 32)
        self.assertEqual(glow_center, (212, 159))

    def test_ground_glow_is_centered_on_lantern_ground_contact(self):
        origin = _lantern_ground_glow_origin(200, 150)
        self.assertEqual(origin, (148, 147))
        self.assertEqual((origin[0] + 64, origin[1] + 36), (212, 183))

    def test_decoration_ground_anchors_match_rendered_bases(self):
        self.assertEqual(VillageWorld._decoration_ground_y(100, "lantern"), 133)
        self.assertEqual(VillageWorld._decoration_ground_y(100, "shrine"), 144)
        self.assertEqual(VillageWorld._decoration_ground_y(100, "barrel"), 130)

    def test_tree_ground_anchor_includes_shadow_contact(self):
        self.assertEqual(VillageWorld._tree_ground_y(200, 36), 207)

    def test_sign_collision_covers_supports_and_ground_footprint(self):
        world = VillageWorld.__new__(VillageWorld)
        world.sign_position = (788, 574)
        world.sign_rect = pygame.Rect(794, 594, 24, 24)
        self.assertEqual(world.sign_ground_y, 618)
        self.assertEqual(world.sign_rect.bottom, world.sign_ground_y)
        self.assertTrue(world.sign_rect.collidepoint(798, 615))
        self.assertTrue(world.sign_rect.collidepoint(814, 615))

    def test_hana_collision_bottom_matches_sprite_ground_anchor(self):
        hana = NPC(970, 590, "Hana, Village Keeper", ("Hello",))
        self.assertEqual(hana.rect.bottom, hana.position[1] + 36)

    def test_depth_entries_are_sorted_by_ground_row_then_x(self):
        entries = [
            (140, 80, "lantern", "later"),
            (120, 90, "tree", "right"),
            (120, 30, "sign", "left"),
        ]
        ordered = VillageWorld._sort_depth_entries(entries)
        self.assertEqual([entry[3] for entry in ordered], ["left", "right", "later"])

    def test_entity_in_front_uses_ground_row_not_sprite_top(self):
        self.assertFalse(VillageWorld._is_foreground_depth(200, 200))
        self.assertFalse(VillageWorld._is_foreground_depth(199, 200))
        self.assertTrue(VillageWorld._is_foreground_depth(201, 200))

    def test_lantern_and_shrine_anchors_match_their_drawn_ground_bases(self):
        self.assertEqual(VillageWorld._decoration_ground_y(550, "lantern"), 583)
        self.assertEqual(VillageWorld._decoration_ground_y(710, "shrine"), 754)


class NpcAnimationTests(unittest.TestCase):
    def _jin(self) -> NPC:
        return NPC(650, 1010, "Jin, Traveling Merchant", ("Hello",))

    def test_npc_faces_the_player_inside_interaction_range(self):
        npc = self._jin()
        base = pygame.Vector2(npc.position[0] + 12, npc.position[1] + 18)
        cases = {
            (-60, 0): "left",
            (60, 0): "right",
            (0, -60): "up",
            (0, 60): "down",
        }
        for offset, expected in cases.items():
            with self.subTest(offset=offset):
                player = pygame.Rect(
                    int(base.x + offset[0] - 8), int(base.y + offset[1] - 10), 16, 20)
                npc.direction = "down"
                npc.update(0.016, player)
                self.assertEqual(npc.direction, expected)

    def test_npc_keeps_facing_when_player_is_far_away(self):
        npc = self._jin()
        npc.direction = "up"
        npc.update(0.016, pygame.Rect(2000, 2000, 16, 20))
        self.assertEqual(npc.direction, "up")

    def test_npc_idle_animation_cycles_through_three_frames(self):
        npc = self._jin()
        player = pygame.Rect(2000, 2000, 16, 20)
        seen = set()
        for _ in range(6):
            npc.update(npc.IDLE_FRAME_TIME + 0.01, player)
            seen.add(npc.frame)
        self.assertEqual(seen, {0, 1, 2})
        npc.update(npc.IDLE_FRAME_TIME, player)
        self.assertEqual(npc.frame, 1)

    def test_npc_draw_uses_three_distinct_idle_frames(self):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))
        npc = self._jin()
        draws = []
        for frame in range(3):
            npc.frame = frame
            canvas = pygame.Surface((64, 64), pygame.SRCALPHA)
            npc.draw(canvas, pygame.Vector2(650 - 32, 1010 - 32))
            draws.append(pygame.image.tobytes(canvas, "RGBA"))
        self.assertEqual(len(set(draws)), 3)

    def test_world_update_ai_advances_npc_animation(self):
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((320, 240))
        world = VillageWorld()
        world.active_enemy_ids = set()
        npc = world.villager
        start_frame = npc.frame
        world.update_ai(1.0, pygame.Rect(0, 0, 1, 1))
        self.assertNotEqual(npc.frame, start_frame)


if __name__ == "__main__":
    unittest.main()
