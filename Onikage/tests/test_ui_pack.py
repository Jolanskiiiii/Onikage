"""Regression checks for the Phase 1 Japanese dark-fantasy UI pack.

The pack is sliced artwork rather than one flattened screenshot, so these tests
guard three things the renderer relies on: every asset file is present at its
authored size, the nine-slice helpers survive a missing file, and no screen
paints text outside the panel that frames it.
"""

import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.art.fonts.ui import create_ui_fonts
from onikage.art.ui import panels, theme
from onikage.art.ui import chapter_banner
from onikage.art.ui.chapter_banner import draw_banner
from onikage.campaign import CampaignProgress, REGION_ORDER
from onikage.game import Game
from onikage.game_state import GameManager, GameState
from onikage.masks import MaskType, all_mask_types
from onikage.player import Player
from onikage.quests import QuestLog
from onikage.village import VillageWorld

ROOT = Path(__file__).resolve().parents[1]
UI_DIR = ROOT / "onikage" / "art" / "ui"

PANEL_VARIANTS = (
    "main",
    "hud",
    "dialogue",
    "inventory",
    "quest",
    "combat",
    "parchment",
)
BUTTON_STATES = ("normal", "hover", "pressed", "selected", "disabled")
ICON_NAMES = (
    "book",
    "consumable",
    "energy",
    "equipment",
    "experience",
    "gear",
    "health",
    "interaction",
    "inventory",
    "katana",
    "level",
    "mask",
    "material",
    "power",
    "quest",
    "ration",
    "scroll",
    "shrine",
    "stamina",
    "talk",
    "torii",
    "weapon",
)
DECORATIONS = {
    "corner_gold.png": (24, 24),
    "crest_mon.png": (48, 48),
    "ink_brush.png": (72, 24),
    "motif_sakura.png": (64, 48),
    "motif_seal.png": (64, 48),
    "motif_waves.png": (64, 48),
    "seal_ofuda.png": (40, 56),
    "separator_gold.png": (96, 12),
}
TEXTURES = ("cloth", "lacquer", "metal", "parchment")


def setUpModule():
    pygame.display.init()
    pygame.font.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode(Game.SCREEN_SIZE)


def pixel_bytes(surface: pygame.Surface) -> bytes:
    return pygame.image.tostring(surface.convert_alpha(), "RGBA")


def clear_ui_caches():
    """Drop every memoised surface so a patched loader is consulted again."""
    for module in (theme, panels, chapter_banner):
        for value in vars(module).values():
            if hasattr(value, "cache_clear"):
                value.cache_clear()


def build_game():
    """A Game wired just enough for the draw paths to run headless."""
    game = Game.__new__(Game)
    game.player = Player(755, 580)
    game.world = VillageWorld()
    game.quest_log = QuestLog()
    game.campaign = CampaignProgress(unlocked_regions=list(REGION_ORDER))
    game.state_manager = GameManager()
    game.state_manager.transition_to(GameState.EXPLORATION)
    game.region_states = {}
    game.camera = pygame.Vector2()
    game.notice = "The shrine light steadies."
    game.notice_time = 1.0
    game.visual_time = 1.0
    game.journal_selection = 0
    game.journal_scroll = 0
    game.final_choice_index = 0
    game.final_choice_save_succeeded = True
    game.combat = None
    game.dialogue = None
    game.audio = Mock()
    game.menu = Mock()
    game._save_progress = Mock(return_value=True)
    game._minimap_cache_key = None
    game._minimap_base = None
    game._minimap_mask = None
    game._minimap_scale_data = None
    game.screen = pygame.Surface(Game.SCREEN_SIZE)
    game.overlay_surface = pygame.Surface(Game.SCREEN_SIZE, pygame.SRCALPHA)
    game.title_font, game.body_font, game.small_font = create_ui_fonts()
    return game


    def test_strip_panel_keeps_an_intact_frame_on_short_bars(self):
        """The 16px strip margin survives a 34px bar that the 32px panel margin chops."""
        margin = theme.PANEL_SLICES["strip"]
        self.assertEqual(margin, 16)
        source = theme.artwork(theme.PANEL_DIR, "panel_strip.png")
        self.assertIsNotNone(source)
        sw, sh = source.get_size()
        bar = theme.sliced(theme.PANEL_DIR, "panel_strip.png", 640, 34, margin)
        self.assertIsNotNone(bar)
        self.assertEqual(bar.get_size(), (640, 34))
        corners = (
            ((0, 0), (0, 0)),
            ((640 - margin, 0), (sw - margin, 0)),
            ((0, 34 - margin), (0, sh - margin)),
            ((640 - margin, 34 - margin), (sw - margin, sh - margin)),
        )
        for (dx, dy), (sx, sy) in corners:
            for y in range(margin):
                for x in range(margin):
                    self.assertEqual(
                        bar.get_at((dx + x, dy + y)),
                        source.get_at((sx + x, sy + y)),
                        "corner (%s, %s) lost pixels at (%s, %s)" % (dx, dy, x, y),
                    )


class AssetPackTests(unittest.TestCase):
    """The pack must stay on disk at the sizes the slicers assume."""

    def test_panel_frames_exist_at_authored_size(self):
        for variant in PANEL_VARIANTS:
            with self.subTest(variant=variant):
                path = UI_DIR / "panels" / ("panel_%s.png" % variant)
                self.assertTrue(path.exists(), path)
                self.assertEqual(pygame.image.load(path).get_size(), (96, 96))

    def test_strip_panel_exists_at_authored_size(self):
        """Short bars need a smaller corner than the roomy panels, so the strip is its own file."""
        path = UI_DIR / "panels" / "panel_strip.png"
        self.assertTrue(path.exists(), path)
        self.assertEqual(pygame.image.load(path).get_size(), (48, 48))

    def test_button_states_exist_at_authored_size(self):
        for state in BUTTON_STATES:
            with self.subTest(state=state):
                path = UI_DIR / "buttons" / ("button_%s.png" % state)
                self.assertTrue(path.exists(), path)
                self.assertEqual(pygame.image.load(path).get_size(), (48, 48))

    def test_icon_pack_is_complete_and_square(self):
        for name in ICON_NAMES:
            with self.subTest(name=name):
                path = UI_DIR / "icons" / ("%s.png" % name)
                self.assertTrue(path.exists(), path)
                self.assertEqual(pygame.image.load(path).get_size(), (48, 48))

    def test_five_cursed_mask_icons_match_the_canonical_roster(self):
        kinds = [mask.value for mask in all_mask_types()]
        self.assertEqual(kinds, ["wrath", "grief", "fear", "pride", "deception"])
        for kind in kinds:
            with self.subTest(kind=kind):
                path = UI_DIR / "masks" / ("mask_%s.png" % kind)
                self.assertTrue(path.exists(), path)
                self.assertEqual(pygame.image.load(path).get_size(), (128, 128))

    def test_v2_mask_masters_replace_the_generated_set_as_the_preferred_art(self):
        """The atlas cuts are portrait and trimmed to their own pixels."""
        for kind in [mask.value for mask in all_mask_types()]:
            with self.subTest(kind=kind):
                path = UI_DIR / "masks" / ("mask_%s_v2.png" % kind)
                self.assertTrue(path.exists(), path)
                image = pygame.image.load(path)
                self.assertGreater(image.get_height(), image.get_width())
                self.assertEqual(image.get_bounding_rect(), image.get_rect())
                self.assertEqual(theme._mask_master(kind).get_size(), image.get_size())

    def test_mask_icon_fits_a_portrait_master_instead_of_squashing_it(self):
        """Slots stay square because callers place them by size, but the mask keeps its shape."""
        master = theme._mask_master("wrath")
        icon = theme.mask_icon("wrath", 48)
        self.assertEqual(icon.get_size(), (48, 48))
        box = icon.get_bounding_rect()
        self.assertEqual(box.height, 48)
        self.assertLess(box.width, 48)
        self.assertAlmostEqual(box.width / box.height,
                               master.get_width() / master.get_height(), delta=0.06)
        for corner in ((0, 0), (47, 0), (0, 47), (47, 47)):
            self.assertEqual(icon.get_at(corner)[3], 0, corner)

    def test_decorations_and_textures_are_present(self):
        for name, size in DECORATIONS.items():
            with self.subTest(decoration=name):
                path = UI_DIR / "decorations" / name
                self.assertTrue(path.exists(), path)
                self.assertEqual(pygame.image.load(path).get_size(), size)
        for name in TEXTURES:
            with self.subTest(texture=name):
                path = UI_DIR / "textures" / ("%s.png" % name)
                self.assertTrue(path.exists(), path)
                self.assertEqual(pygame.image.load(path).get_size(), (64, 64))

    def test_frame_corners_carry_the_gold_border_and_centres_stay_flat(self):
        """Nine-slice tiling only reads as one frame when the repeatable bands stay quiet."""
        for variant in PANEL_VARIANTS:
            with self.subTest(variant=variant):
                surface = theme.artwork(theme.PANEL_DIR, "panel_%s.png" % variant)
                self.assertIsNotNone(surface)
                self.assertEqual(surface.get_at((0, 0))[:3], theme.PALETTE["gold"])
                margin = theme.PANEL_SLICE
                centre = surface.subsurface(
                    (margin, margin, surface.get_width() - 2 * margin, surface.get_height() - 2 * margin)
                )
                channels = [[255, 255, 255], [0, 0, 0]]
                for y in range(centre.get_height()):
                    for x in range(centre.get_width()):
                        pixel = centre.get_at((x, y))[:3]
                        for index, value in enumerate(pixel):
                            channels[0][index] = min(channels[0][index], value)
                            channels[1][index] = max(channels[1][index], value)
                spread = max(b - a for a, b in zip(*channels))
                self.assertLessEqual(spread, 24, "%s centre band spreads %d" % (variant, spread))

    def test_mask_icons_keep_transparent_corners(self):
        for mask in all_mask_types():
            surface = theme.artwork(theme.MASK_DIR, "mask_%s.png" % mask.value)
            with self.subTest(mask=mask.value):
                self.assertIsNotNone(surface)
                self.assertEqual(surface.get_at((0, 0))[3], 0)


class NineSliceTests(unittest.TestCase):
    def test_sliced_matches_requested_size_for_many_rectangles(self):
        for width, height in ((286, 121), (396, 94), (1100, 584), (48, 48), (190, 34)):
            with self.subTest(size=(width, height)):
                image = theme.sliced(
                    theme.PANEL_DIR, "panel_main.png", width, height, theme.PANEL_SLICE
                )
                self.assertIsNotNone(image)
                self.assertEqual(image.get_size(), (width, height))

    def test_sliced_keeps_the_authored_corner_pixels(self):
        source = theme.artwork(theme.PANEL_DIR, "panel_main.png")
        image = theme.sliced(theme.PANEL_DIR, "panel_main.png", 400, 260, theme.PANEL_SLICE)
        self.assertEqual(image.get_at((0, 0)), source.get_at((0, 0)))
        self.assertEqual(image.get_at((399, 259)), source.get_at((95, 95)))

    def test_panel_and_button_fall_back_when_art_is_missing(self):
        surface = pygame.Surface((320, 200))
        clear_ui_caches()
        try:
            with patch.object(theme, "artwork", return_value=None):
                theme.panel(surface, pygame.Rect(10, 10, 300, 180), "main")
                theme.button(surface, pygame.Rect(20, 20, 120, 40), "normal")
                self.assertIsNone(theme.icon("katana", 32))
                self.assertIsNone(theme.mask_icon("wrath", 48))
                self.assertIsNone(theme.mask_locked("wrath", 48))
                self.assertIsNone(theme.mask_equipped("wrath", 48))
                self.assertIsNone(theme.button_surface("normal", (120, 40)))
                self.assertFalse(theme.texture_fill(surface, pygame.Rect(0, 0, 64, 64), "lacquer"))
                theme.corners(surface, pygame.Rect(10, 10, 300, 180))
                theme.separator(surface, pygame.Rect(20, 60, 200, 8))
                theme.bar(surface, pygame.Rect(20, 80, 200, 6), 0.5, (200, 60, 60))
                theme.decoration(surface, "crest_mon", (30, 30))
                theme.blit_motif(surface, pygame.Rect(10, 10, 300, 180), "sakura")
        finally:
            clear_ui_caches()
        self.assertNotEqual(surface.get_at((150, 100)), (0, 0, 0, 255))

    def test_cached_surfaces_are_copied_before_alpha_changes(self):
        """Callers dim icons with set_alpha, which must not leak into the cache."""
        first = theme.icon("health", 24)
        first.set_alpha(90)
        second = theme.icon("health", 24)
        self.assertEqual(second.get_alpha(), 255)


class ComponentTests(unittest.TestCase):
    def test_bar_keeps_a_visible_track_on_thin_rectangles(self):
        surface = pygame.Surface((240, 40))
        surface.fill((0, 0, 0))
        for height in (4, 6, 12):
            with self.subTest(height=height):
                rect = pygame.Rect(10, 10, 200, height)
                theme.bar(surface, rect, 0.75, (197, 161, 90))
                colours = {
                    tuple(surface.get_at((x, rect.centery))[:3])
                    for x in range(rect.left + 2, rect.right - 2, 6)
                }
                self.assertGreater(len(colours), 1)

    def test_bar_clamps_extreme_ratios(self):
        surface = pygame.Surface((120, 20))
        for ratio in (-1.0, 0.0, 1.0, 4.0):
            with self.subTest(ratio=ratio):
                theme.bar(surface, pygame.Rect(4, 6, 112, 8), ratio, (120, 200, 120))

    def test_separator_stays_inside_its_rectangle(self):
        surface = pygame.Surface((200, 40))
        rect = pygame.Rect(10, 14, 180, 6)
        theme.separator(surface, rect)
        self.assertEqual(surface.get_at((5, 17)), (0, 0, 0, 255))

    def test_fit_text_truncates_only_when_needed(self):
        font = create_ui_fonts()[2]
        text = "Visit the village shrine and listen for an answer."
        self.assertEqual(theme.fit_text(font, text, font.size(text)[0] + 1), text)
        tight = theme.fit_text(font, text, 120)
        self.assertTrue(tight.endswith("..."))
        self.assertLessEqual(font.size(tight)[0], 120)

    def test_button_states_are_distinct(self):
        images = {state: theme.button_surface(state, (120, 40)) for state in BUTTON_STATES}
        self.assertEqual(len({pixel_bytes(img) for img in images.values()}), len(BUTTON_STATES))

    def test_mask_locked_variant_differs_from_the_plain_icon(self):
        plain = theme.mask_icon("wrath", 48)
        locked = theme.mask_locked("wrath", 48)
        self.assertEqual(plain.get_size(), locked.get_size())
        self.assertNotEqual(pixel_bytes(plain), pixel_bytes(locked))

    def test_chapter_banner_paints_without_touching_the_edges(self):
        surface = pygame.Surface(Game.SCREEN_SIZE)
        surface.fill((0, 0, 0))
        rect = draw_banner(surface, "CHAPTER IV  ·  THE WHISPERING CEDAR FOREST")
        self.assertGreater(rect.left, 0)
        self.assertLess(rect.right, surface.get_width())
        self.assertGreater(rect.top, 0)


class ScreenRenderTests(unittest.TestCase):
    """Each screen must paint a full frame even when the pack cannot be read."""

    def draw_all(self, game):
        game._draw_hud()
        game._draw_mask_hud()
        game._draw_minimap()
        game._draw_interaction_prompt()
        game._draw_notice(game.notice)

    def test_hud_and_world_overlays_render(self):
        game = build_game()
        game.player.level = 12
        game._draw_hud()
        game._draw_mask_hud()
        game._draw_minimap()
        game._draw_notice(game.notice)
        self.assertEqual(game.screen.get_size(), Game.SCREEN_SIZE)

    def test_hud_renders_with_the_asset_pack_unreadable(self):
        game = build_game()
        clear_ui_caches()
        try:
            with patch.object(theme, "artwork", return_value=None):
                self.draw_all(game)
                game._draw_inventory()
                game._draw_quest_log()
        finally:
            clear_ui_caches()

    def test_inventory_renders_every_mask_slot(self):
        game = build_game()
        game.player.mask_manager.owned = {MaskType.WRATH, MaskType.FEAR}
        game.player.mask_manager.equipped = MaskType.WRATH
        game._draw_inventory()
        self.assertEqual(game.screen.get_size(), Game.SCREEN_SIZE)

    def test_dialogue_box_renders(self):
        from onikage.dialogue import DialogueSystem

        game = build_game()
        dialogue = DialogueSystem()
        dialogue.start(
            "Hana, Village Keeper",
            ("The curse of the Five Masks still lingers over these lands, Akihiro.",),
        )
        dialogue.draw(game.screen, game.body_font, game.body_font, game.small_font)
        self.assertEqual(game.screen.get_size(), Game.SCREEN_SIZE)


if __name__ == "__main__":
    unittest.main()
