"""Regression checks for the pack-reference main menu and the EXTRAS state."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.game_state import GameManager, GameState
from onikage.main_menu import MainMenu


class MainMenuStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.display.set_mode((1280, 720))
        pygame.font.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.display.quit()

    def test_default_menu_lists_the_five_reference_entries(self) -> None:
        menu = MainMenu()
        self.assertEqual(
            [button.action for button in menu.buttons],
            ["new_game", "continue", "settings", "extras", "exit"],
        )

    def test_resume_prepends_when_a_session_exists(self) -> None:
        menu = MainMenu()
        menu.set_resume_available(True)
        try:
            self.assertEqual(
                [button.action for button in menu.buttons],
                ["resume", "new_game", "continue", "settings", "extras", "exit"],
            )
        finally:
            menu.set_resume_available(False)

    def test_title_and_subtitle_are_never_covered_by_buttons(self) -> None:
        menu = MainMenu()
        subtitle_bottom = menu._line_y + 14 + menu.subtitle_font.get_height()
        self.assertLessEqual(subtitle_bottom, menu.buttons[0].rect.top)
        menu.set_resume_available(True)
        try:
            first = menu.buttons[0].rect
            self.assertLessEqual(subtitle_bottom, first.top)
            self.assertLessEqual(menu._line_y + 2, first.top)
        finally:
            menu.set_resume_available(False)

    def test_menu_and_extras_panels_render_without_error(self) -> None:
        menu = MainMenu()
        menu.elapsed = 3.0
        surface = pygame.Surface((1280, 720))
        menu.draw(surface)
        menu.draw_extras_panel(surface)
        menu.draw_settings_panel(surface, fullscreen=False)
        self.assertGreater(
            len({surface.get_at((x, y))[:3] for x in range(0, 1280, 113) for y in range(0, 720, 97)}),
            8,
        )

    def test_extras_click_returns_back_only_on_the_button(self) -> None:
        menu = MainMenu()
        self.assertIsNone(menu.handle_extras_click((10, 10)))
        self.assertEqual(menu.handle_extras_click(menu.back_button.center), "back")


class ExtrasStateTests(unittest.TestCase):
    def test_menu_and_extras_transitions_are_allowed(self) -> None:
        manager = GameManager()
        manager.transition_to(GameState.EXTRAS)
        self.assertEqual(manager.current_state, GameState.EXTRAS)
        manager.transition_to(GameState.MENU)
        self.assertEqual(manager.current_state, GameState.MENU)

    def test_exploration_cannot_jump_to_extras(self) -> None:
        manager = GameManager()
        manager.transition_to(GameState.EXPLORATION)
        with self.assertRaises(ValueError):
            manager.transition_to(GameState.EXTRAS)


if __name__ == "__main__":
    unittest.main()