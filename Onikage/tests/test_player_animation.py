"""Regression checks for Akihiro's 4 x 5 animation atlas and how the player picks a pose.

The atlas columns are screen facings and the rows are animation states, which is
transposed relative to the superseded ``akihiro_sheet.png``. Three rows were
re-anchored by hand after delivery because their art floated above the ground line,
and two stray flecks were erased, so the assertions below guard both repairs.
"""

import unittest
from pathlib import Path

import pygame

from onikage.art.characters.player_sprite import (
    ANIMATIONS,
    DIRECTIONS,
    player_animation_frame,
    player_frame,
)
from onikage.combat import RealtimeCombat
from onikage.encounters import SPAWN_BY_ID
from onikage.enemy import Enemy
from onikage.player import Player

SHEET = Path(__file__).parents[1] / "onikage" / "art" / "characters" / "akihiro_sheet_v2.png"
CELL = (48, 64)
BASELINE = 63


def _component_boxes(cell: pygame.Surface) -> list[pygame.Rect]:
    """Bounding box of each connected opaque region, largest first."""
    width, height = cell.get_size()
    opaque = {
        (x, y)
        for y in range(height)
        for x in range(width)
        if cell.get_at((x, y)).a > 0
    }
    boxes = []
    while opaque:
        stack = [next(iter(opaque))]
        region = []
        while stack:
            x, y = stack.pop()
            if (x, y) not in opaque:
                continue
            opaque.discard((x, y))
            region.append((x, y))
            stack.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        xs = [p[0] for p in region]
        ys = [p[1] for p in region]
        boxes.append((len(region), pygame.Rect(min(xs), min(ys),
                                               max(xs) - min(xs) + 1,
                                               max(ys) - min(ys) + 1)))
    return [box for _, box in sorted(boxes, key=lambda item: -item[0])]


def _touches(body: pygame.Rect, box: pygame.Rect) -> bool:
    """True when ``box`` is inside ``body`` or reaches it within one pixel."""
    return body.inflate(2, 2).colliderect(box)


class PlayerAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        pygame.display.set_mode((1280, 720))

    def test_contract_lists_facings_as_columns_and_states_as_rows(self) -> None:
        self.assertEqual(DIRECTIONS, ("down", "left", "up", "right"))
        self.assertEqual(ANIMATIONS, ("idle", "walk", "attack", "hurt", "death"))
        self.assertTrue(SHEET.is_file(), SHEET)
        self.assertEqual(pygame.image.load(str(SHEET)).get_size(),
                         (CELL[0] * len(DIRECTIONS), CELL[1] * len(ANIMATIONS)))

    def test_every_pose_is_present_and_non_empty(self) -> None:
        for animation in ANIMATIONS:
            for direction in DIRECTIONS:
                with self.subTest(animation=animation, direction=direction):
                    frame = player_animation_frame(animation, direction)
                    self.assertEqual(frame.get_size(), CELL)
                    box = frame.get_bounding_rect()
                    self.assertGreater(box.width, 8)
                    self.assertGreater(box.height, 8)

    def test_poses_rest_on_the_ground_line(self) -> None:
        """A floating hurt or death pose makes Akihiro hop when hit and lie in mid air."""
        sheet = pygame.image.load(str(SHEET)).convert_alpha()
        for row, animation in enumerate(ANIMATIONS):
            for column, direction in enumerate(DIRECTIONS):
                with self.subTest(animation=animation, direction=direction):
                    cell = sheet.subsurface(
                        column * CELL[0], row * CELL[1], CELL[0], CELL[1]
                    )
                    bottom = cell.get_bounding_rect().bottom
                    # Every state, including the swing, is translated as a block onto
                    # the same line, so a lifted row fails here rather than reading as
                    # "the blade is just the lowest pixel".
                    self.assertGreaterEqual(bottom, BASELINE)
                    self.assertLessEqual(bottom, BASELINE + 1)

    def test_no_cell_carries_pixels_detached_from_the_body(self) -> None:
        """The delivered sheet left a stray fleck beside two poses; those are gone."""
        sheet = pygame.image.load(str(SHEET)).convert_alpha()
        for row, animation in enumerate(ANIMATIONS):
            for column, direction in enumerate(DIRECTIONS):
                with self.subTest(animation=animation, direction=direction):
                    cell = sheet.subsurface(
                        column * CELL[0], row * CELL[1], CELL[0], CELL[1]
                    ).copy()
                    boxes = _component_boxes(cell)
                    self.assertTrue(boxes, "cell is empty")
                    body = boxes[0]
                    for box in boxes[1:]:
                        # Pixels enclosed by the silhouette may form their own region,
                        # but nothing may sit clear of it.
                        self.assertTrue(
                            _touches(body, box),
                            "detached component %s outside body %s" % (box, body),
                        )

    def test_unknown_names_fall_back_to_the_idle_pose(self) -> None:
        self.assertEqual(
            player_animation_frame("sleep", "northwest").get_at((0, 0)),
            player_animation_frame("idle", "down").get_at((0, 0)),
        )

    def test_frames_alternate_between_idle_and_stride(self) -> None:
        for frame, expected in ((0, "idle"), (1, "walk"), (2, "idle"), (3, "walk")):
            with self.subTest(frame=frame):
                self.assertEqual(
                    player_frame("down", frame).get_at((24, 30)),
                    player_animation_frame(expected, "down").get_at((24, 30)),
                )

    def test_cached_pose_is_a_copy(self) -> None:
        """Dimming one frame must not dim every later frame of the same pose."""
        first = player_animation_frame("idle", "down")
        first.set_alpha(40)
        self.assertEqual(player_animation_frame("idle", "down").get_alpha(), 255)


class PlayerPoseSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        pygame.init()
        pygame.display.set_mode((1280, 720))
        self.player = Player(100, 100)

    def test_states_take_priority_worst_first(self) -> None:
        self.assertEqual(self.player.animation(), "idle")
        self.player.moving = True
        self.assertEqual(self.player.animation(), "walk")
        self.player.attack_pose = True
        self.assertEqual(self.player.animation(), "attack")
        self.player.hurt_time = 0.3
        self.assertEqual(self.player.animation(), "hurt")
        self.player.health = 0
        self.assertEqual(self.player.animation(), "death")

    def test_hurt_pose_expires(self) -> None:
        self.player.hurt_time = 0.3
        self.player.update(1 / 60, pygame.key.get_pressed(), [], movement_locked=True)
        self.assertLess(self.player.hurt_time, 0.3)
        for _ in range(20):
            self.player.update(1 / 60, pygame.key.get_pressed(), [], movement_locked=True)
        self.assertEqual(self.player.hurt_time, 0.0)
        self.assertEqual(self.player.animation(), "idle")

    def test_draw_does_not_move_the_collision_body(self) -> None:
        before = self.player.rect.copy()
        self.player.draw(pygame.Surface((200, 200), pygame.SRCALPHA), (100, 100))
        self.player.attack_pose = True
        self.player.draw(pygame.Surface((200, 200), pygame.SRCALPHA), (100, 100))
        self.assertEqual(self.player.rect, before)


class CombatVisualStateTests(unittest.TestCase):
    def setUp(self) -> None:
        pygame.init()
        pygame.display.set_mode((1280, 720))

    def make_combat(self) -> RealtimeCombat:
        player = Player(100, 100)
        enemy = Enemy.from_spawn(SPAWN_BY_ID["kagehama_abandoned_prior"])
        enemy.place_at(180, 100)
        combat = RealtimeCombat(player, enemy)
        combat.target_assist.enabled = False
        return combat

    def test_swing_pose_tracks_the_attack_instance(self) -> None:
        combat = self.make_combat()
        self.assertFalse(combat.player.attack_pose)
        self.assertTrue(combat.start_light(pygame.Vector2(180, 100)))
        combat.update(1 / 60)
        self.assertTrue(combat.player.attack_pose)
        self.assertEqual(combat.player.animation(), "attack")
        for _ in range(120):
            combat.update(1 / 60)
        self.assertIsNone(combat.player_attack)
        self.assertFalse(combat.player.attack_pose)

    def test_finished_fight_does_not_leave_the_swing_pose_on(self) -> None:
        combat = self.make_combat()
        combat.start_light(pygame.Vector2(180, 100))
        combat.update(1 / 60)
        self.assertTrue(combat.player.attack_pose)
        combat.enemy.vitality.current = 0
        combat.update(1 / 60)
        combat.update(1 / 60)
        if combat.finished:
            self.assertFalse(combat.player.attack_pose)


if __name__ == "__main__":
    unittest.main()
