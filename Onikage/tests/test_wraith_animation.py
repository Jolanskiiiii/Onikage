import os
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from onikage.art.enemies.wraith_sprite import (
    ANIMATIONS,
    DIRECTIONS,
    wraith_animation_frame,
)
from onikage.enemy import Enemy


class WraithAnimationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1, 1))

    def test_sprite_atlas_exists_and_contains_five_animation_rows(self):
        atlas = Path(__file__).parents[1] / "onikage" / "art" / "enemies" / "wraith_sheet.png"
        self.assertTrue(atlas.is_file())
        self.assertEqual(ANIMATIONS, ("idle", "walk", "attack", "hurt", "death"))
        self.assertEqual(DIRECTIONS, ("down", "left", "up", "right"))

    def test_every_animation_direction_returns_a_transparent_sprite(self):
        for animation in ANIMATIONS:
            for direction in DIRECTIONS:
                with self.subTest(animation=animation, direction=direction):
                    frame = wraith_animation_frame(animation, direction, 0)
                    self.assertEqual(frame.get_size(), (72, 80))
                    self.assertIsNotNone(frame.get_flags())
                    self.assertGreater(frame.get_bounding_rect().width, 0)

    def test_enemy_animation_changes_without_changing_collision_geometry(self):
        enemy = Enemy(100, 200)
        original_rect = enemy.rect.copy()
        enemy.set_animation("attack", "left")
        self.assertEqual(enemy.animation, "attack")
        self.assertEqual(enemy.direction, "left")
        self.assertEqual(enemy.rect, original_rect)

    def test_death_animation_finishes_after_the_extended_hold(self):
        enemy = Enemy(100, 200)
        enemy.set_animation("death")
        enemy.update(0.9)
        self.assertFalse(enemy.death_animation_finished)
        for _ in range(40):
            enemy.update(1 / 60)
        self.assertTrue(enemy.death_animation_finished)

    def test_the_corpse_has_faded_out_by_the_frame_it_is_culled(self):
        enemy = Enemy(100, 200)
        enemy.place_at(100, 200)
        enemy.set_animation("death")
        camera = pygame.Vector2(enemy.sprite_position[0] - 80, enemy.sprite_position[1] - 80)

        def visible_pixels(canvas: pygame.Surface) -> int:
            canvas.fill((0, 0, 0, 0))
            enemy.draw(canvas, camera)
            # Rows above the ground anchor only: the contact shadow is opaque by design.
            band = pygame.image.tobytes(canvas, "RGBA")[3:116 * 160 * 4:4]
            return sum(1 for alpha in band if alpha > 8)

        half = pygame.Surface((160, 160), pygame.SRCALPHA)
        for _ in range(30):
            enemy.update(1 / 60)
        self.assertGreater(visible_pixels(half), 200)

        end = pygame.Surface((160, 160), pygame.SRCALPHA)
        while not enemy.death_animation_finished:
            enemy.update(1 / 60)
        self.assertEqual(visible_pixels(end), 0)


if __name__ == "__main__":
    unittest.main()
