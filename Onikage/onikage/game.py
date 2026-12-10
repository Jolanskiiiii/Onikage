import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pygame

from onikage.art.audio.manager import AudioManager
from onikage.art.audio.settings import AudioSettings
from onikage.art.audio.settings import AudioSettingsStore
from onikage.art.fonts.ui import create_ui_fonts
from onikage.art.ui import theme
from onikage.art.ui.panels import (
    ability_icon,
    draw_frame,
    item_icon,
    mask_icon,
    mask_slot_icon,
)
from onikage.game_state import GameManager, GameState
from onikage.combat import RealtimeCombat
from onikage.campaign import CampaignProgress, LORE_FRAGMENTS
from onikage.dialogue import DialogueSystem
from onikage.enemy import Enemy
from onikage.enemy_ai import ALERT_SOUND_AWAKENING, ALERT_SOUND_WARNING, PerceptionContext
from onikage.npc_dialogue import conversation_for
from onikage.main_menu import MainMenu
from onikage.masks import (
    SHRINE_PROGRESS,
    WRAITH_PROGRESS,
    MaskAbilityKind,
    MaskManager,
    MaskType,
    all_mask_types,
    create_mask,
)
from onikage.player import Player
from onikage.progression import apply_reward, experience_for_level
from onikage.quest_content import MAIN_QUEST_IDS, QUEST_DEFINITIONS
from onikage.quests import Quest, QuestLog, QuestObjective, QuestStatus
from onikage.encounters import EncounterDirector, GUARDIAN_BY_MASK_NAME, SPAWNS
from onikage.save_data import SaveData, SaveManager
from onikage.village import VillageWorld
from onikage.burning_village import BurningVillageWorld
from onikage.drowned_temple import DrownedTempleWorld
from onikage.cedar_forest import CedarForestWorld
from onikage.kurogane_castle import KuroganeCastleWorld
from onikage.realm_between_worlds import RealmBetweenWorlds
from onikage.weapons import (
    WEAPON_DEFINITIONS,
    WEAPON_ORDER,
    WeaponInventory,
    WeaponType,
)


_FX_ART = Path(__file__).resolve().parent / "art" / "fx"
_SLASH_ARC_ANGLES = {"right": 0.0, "down": 90.0, "left": 180.0, "up": 270.0}


@lru_cache(maxsize=8)
def _fx_art(name: str) -> pygame.Surface | None:
    path = _FX_ART / f"{name}.png"
    if not path.is_file():
        return None
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, OSError):
        return None


@lru_cache(maxsize=8)
def _fx_rotated(name: str, angle: float) -> pygame.Surface | None:
    sprite = _fx_art(name)
    if sprite is None or angle == 0.0:
        return sprite
    return pygame.transform.rotate(sprite, angle)


@dataclass(frozen=True)
class InteractionTarget:
    kind: str
    key: str
    label: str
    anchor: tuple[int, int]
    payload: object = None
    message: str | None = None


@dataclass(frozen=True)
class TravelOption:
    world_type: type[VillageWorld]
    region_id: str
    entry_point: tuple[int, int]
    notice: str
    notice_time: float = 4.0


@dataclass(frozen=True)
class EndingOption:
    ending: str
    title: str
    summary: str
    accent: tuple[int, int, int]


WORLD_TYPES = {
    "kagehama_village": VillageWorld,
    "burning_village": BurningVillageWorld,
    "drowned_temple": DrownedTempleWorld,
    "cedar_forest": CedarForestWorld,
    "kurogane_castle": KuroganeCastleWorld,
    "realm_between_worlds": RealmBetweenWorlds,
}
MAIN_QUEST_BY_REGION = {
    "kagehama_village": "village_shrine_prayer",
    "burning_village": "ashes_of_home",
    "drowned_temple": "names_below_water",
    "cedar_forest": "path_of_fear",
    "kurogane_castle": "empty_throne",
    "realm_between_worlds": "world_without_names",
}
QUEST_ENEMY_IDS = frozenset(
    objective.target
    for definition in QUEST_DEFINITIONS
    for stage in definition.stages
    for objective in stage.objectives
    if objective.kind == "defeat"
)
AMBIENT_ENEMY_IDS = frozenset(
    spawn.encounter_id for spawn in SPAWNS
    if spawn.encounter_id not in QUEST_ENEMY_IDS
)
# A small fixed set of enemies visible from a new game so the Kagehama map
# does not look deserted before quests activate their combat groups.
ALWAYS_VISIBLE_ENEMY_IDS = frozenset({
    "kagehama_wraith_05",
    "kagehama_wraith_07",
    "kagehama_grave_acolyte_29",
    "kagehama_shade_stalker_30",
})


ENDING_OPTIONS = (
    EndingOption(
        "humanity",
        "HUMANITY",
        "Seal the masks and return the stolen names.",
        (210, 176, 108),
    ),
    EndingOption(
        "curse",
        "CURSE",
        "Claim the masks and become their keeper.",
        (190, 82, 79),
    ),
    EndingOption(
        "exile",
        "EXILE",
        "Carry the curse beyond the known world.",
        (137, 122, 181),
    ),
)

_UI_ART = Path(__file__).resolve().parent / "art" / "ui"


@lru_cache(maxsize=1)
def _window_icon() -> pygame.Surface | None:
    path = _UI_ART / "app_icon.png"
    if not path.is_file():
        return None
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, OSError):
        return None


class Game:
    """Owns the Pygame window and controls the current screen."""

    SCREEN_SIZE = (1280, 720)
    TARGET_FPS = 60
    AUTOSAVE_INTERVAL_SECONDS = 30.0
    ALERT_AUDIBLE_RANGE = 460.0
    # Beyond the widest chase_range in enemy_ai (260) so a respawn never lands
    # inside an enemy's pursuit or engagement envelope.
    RESPAWN_CLEARANCE = 320.0
    FINAL_CHOICE_CARDS = (
        pygame.Rect(76, 200, 362, 220),
        pygame.Rect(458, 200, 362, 220),
        pygame.Rect(840, 200, 362, 220),
    )
    FINAL_CHOICE_CONFIRM = pygame.Rect(530, 612, 220, 46)
    FINAL_CHOICE_RETURN = pygame.Rect(510, 558, 260, 50)

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("ONIKAGE: The Curse of the Five Masks")
        self.screen = pygame.display.set_mode(self.SCREEN_SIZE)
        icon = _window_icon()
        if icon is not None:
            pygame.display.set_icon(icon)
        self.overlay_surface = pygame.Surface(self.SCREEN_SIZE, pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self.menu = MainMenu()
        self.state_manager = GameManager()
        self.running = True
        self.fullscreen = False
        self.world: VillageWorld | None = None
        self.player: Player | None = None
        self.camera = pygame.Vector2()
        self.dialogue = DialogueSystem()
        self.combat: RealtimeCombat | None = None
        self.audio = AudioManager(store=AudioSettingsStore())
        self._dragging_slider: str | None = None
        self.quest_log = QuestLog()
        self.quest_log.register_all(QUEST_DEFINITIONS)
        self.region_states: dict[str, dict] = {}
        self.play_seconds = 0.0
        self.pending_quest_id: str | None = None
        self.journal_selection = 0
        self.journal_scroll = 0
        self.encounter_director = EncounterDirector()
        self._combat_checkpoint: dict | None = None
        self.notice = ""
        self.notice_time = 0.0
        self.visual_time = 0.0
        self._slash_seen_attack = None
        self._slash_effect_started = 0.0
        self._slash_effect_mask = None
        self._slash_effect_direction = "down"
        self._slash_effect_combo = 1
        self._slash_effect_heavy = False
        self._minimap_cache_key = None
        self._minimap_base = None
        self._minimap_mask = None
        self._minimap_scale_data = None
        self.save_manager = SaveManager()
        self.campaign = CampaignProgress()
        self.final_choice_index = 0
        self.final_choice_save_succeeded: bool | None = None
        self._autosave_elapsed = 0.0
        saved_game = self.save_manager.load()
        self.menu.set_continue_available(
            saved_game is not None,
            "Continue your journey" if saved_game is not None else None,
        )

        self.title_font, self.body_font, self.small_font = create_ui_fonts()
        self.state_manager.on_change = self._refresh_audio_scene
        self._refresh_audio_scene()

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(self.TARGET_FPS) / 1000.0
            self._handle_events()
            self.menu.update(dt)
            self.audio.update(dt)
            self._update(dt)
            self._draw()
            pygame.display.flip()

        self.audio.shutdown()
        pygame.quit()

    def _refresh_audio_scene(self) -> None:
        """Match music and ambience to the screen, region, and boss fights."""
        state = self.state_manager.current_state
        if state in (GameState.MENU, GameState.SETTINGS, GameState.EXTRAS):
            self.audio.play_music("menu")
            self.audio.set_ambience(None)
            return
        region = self.campaign.current_region
        boss_fight = self.combat is not None and getattr(self.combat.enemy, "is_boss", False)
        self.audio.play_music("boss" if boss_fight else region)
        self.audio.set_ambience(None if boss_fight else region)

    def _set_audio_level(self, key: str, pos: tuple[int, int]) -> None:
        value = self.menu.settings_slider_value(key, pos)
        self.audio.apply_settings(self.audio.settings.replaced(**{key: value}))

    def _step_audio_setting(self, key: str, direction: int) -> None:
        if key == "muted":
            muted = not self.audio.settings.muted
            self.audio.apply_settings(self.audio.settings.replaced(muted=muted))
            return
        if key == "restore":
            if direction > 0:
                self.audio.reset_settings()
            return
        current = getattr(self.audio.settings, key)
        stepped = round(max(0.0, min(1.0, current + direction * 0.1)), 2)
        self.audio.apply_settings(self.audio.settings.replaced(**{key: stepped}))

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._save_progress()
                self.running = False
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self._toggle_fullscreen()
                continue

            state = self.state_manager.current_state
            if state == GameState.MENU:
                action = self.menu.handle_event(event)
                if action == "resume":
                    self.state_manager.transition_to(GameState.EXPLORATION)
                elif action == "new_game":
                    self._start_new_game()
                elif action == "continue":
                    self._continue_game()
                elif action == "settings":
                    self.state_manager.transition_to(GameState.SETTINGS)
                elif action == "extras":
                    self.state_manager.transition_to(GameState.EXTRAS)
                elif action == "exit":
                    self._save_progress()
                    self.running = False
            elif state == GameState.FINAL_CHOICE:
                self._handle_final_choice_event(event)
            elif state == GameState.SETTINGS:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.state_manager.transition_to(GameState.MENU)
                elif event.type == pygame.KEYDOWN and event.key in (
                    pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                ):
                    if event.key in (pygame.K_UP, pygame.K_DOWN):
                        self.menu.move_settings_selection(-1 if event.key == pygame.K_UP else 1)
                    else:
                        self._step_audio_setting(
                            self.menu.settings_selection_key(),
                            1 if event.key == pygame.K_RIGHT else -1,
                        )
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    key = self.menu.settings_slider_at(event.pos)
                    if key is not None:
                        self._dragging_slider = key
                        self.menu.settings_selection = self.menu.SETTINGS_ROWS.index(key)
                        self._set_audio_level(key, event.pos)
                        continue
                    result = self.menu.handle_settings_click(event.pos)
                    if result == "back":
                        self.state_manager.transition_to(GameState.MENU)
                    elif result == "fullscreen":
                        self._toggle_fullscreen()
                    elif result in self.menu.SETTINGS_ROWS:
                        self.menu.settings_selection = self.menu.SETTINGS_ROWS.index(result)
                        self._step_audio_setting(result, 1)
                elif event.type == pygame.MOUSEMOTION and self._dragging_slider is not None:
                    self._set_audio_level(self._dragging_slider, event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self._dragging_slider = None
            elif state == GameState.EXTRAS:
                if event.type == pygame.KEYDOWN and (
                    event.key in (pygame.K_ESCAPE, pygame.K_RETURN)
                ):
                    self.state_manager.transition_to(GameState.MENU)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.menu.handle_extras_click(event.pos) == "back":
                        self.state_manager.transition_to(GameState.MENU)
            elif state == GameState.EXPLORATION:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.player is not None:
                            self.player.mask_manager.cancel_charge()
                        self._save_progress()
                        self.menu.set_resume_available(True)
                        self.state_manager.transition_to(GameState.MENU)
                    elif event.key == pygame.K_i:
                        self.audio.play_ui(opening=True)
                        self.state_manager.transition_to(GameState.INVENTORY)
                    elif event.key == pygame.K_j:
                        self.audio.play_ui(opening=True)
                        self._select_journal_quest(self._tracked_quest())
                        self.state_manager.transition_to(GameState.QUEST_LOG)
                    elif event.key == pygame.K_t:
                        self._cycle_tracked_quest()
                    elif event.key == pygame.K_e:
                        self._interact()
                    elif event.key == pygame.K_r:
                        self._use_ration()
                    elif event.key == pygame.K_c:
                        self._start_battle()
                    elif event.key == pygame.K_v:
                        self._cycle_mask(1)
                    elif event.key == pygame.K_u:
                        self._upgrade_equipped_mask()
                    elif event.key == pygame.K_q:
                        self._use_mask_ability()
                    elif pygame.K_1 <= event.key <= pygame.K_4:
                        self._select_weapon_slot(event.key - pygame.K_1 + 1)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                    combat = self._combat_for_mouse_attack(event.pos)
                    if combat is not None:
                        aim_point = pygame.Vector2(event.pos) + self.camera
                        if event.button == 1:
                            started = combat.start_light(aim_point)
                        else:
                            started = combat.start_heavy(aim_point)
                        if started:
                            self.audio.play_combat_attack(heavy=event.button == 3)
                elif event.type == pygame.MOUSEWHEEL and event.y:
                    self._cycle_weapon(event.y)
                elif event.type == pygame.KEYUP and event.key == pygame.K_q:
                    if self.combat is not None and self.player is not None:
                        aim_point = pygame.Vector2(pygame.mouse.get_pos()) + self.camera
                        if self.player.mask_manager.charging:
                            started = self.combat.release_mask_charge(aim_point)
                            if started:
                                self.audio.play_combat_attack(heavy=True)
            elif state == GameState.INVENTORY:
                if event.type == pygame.KEYDOWN and event.key in (
                    pygame.K_ESCAPE,
                    pygame.K_i,
                ):
                    self.audio.play_ui(opening=False)
                    self.state_manager.transition_to(GameState.EXPLORATION)
            elif state == GameState.QUEST_LOG:
                self._handle_quest_log_event(event)
            elif state == GameState.QUEST_OFFER:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    self._accept_pending_quest()
                    self.state_manager.transition_to(GameState.EXPLORATION)
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.pending_quest_id = None
                    self.state_manager.transition_to(GameState.EXPLORATION)
            elif state == GameState.DIALOGUE:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.dialogue.active = False
                    self._finish_conversation()
                elif event.type == pygame.KEYDOWN and event.key in (
                    pygame.K_RETURN,
                    pygame.K_SPACE,
                    pygame.K_e,
                ):
                    if not self.dialogue.advance():
                        self._finish_conversation()

    def _region_id(self) -> str | None:
        """The chapter the player is standing in, or None when nothing is bound."""
        if self.world is not None:
            return getattr(self.world, "REGION_ID", None)
        return getattr(getattr(self, "campaign", None), "current_region", None)

    def _finish_conversation(self) -> None:
        """Close a talk, crediting it and offering whatever the talk just unlocked."""
        speaker = self.dialogue.speaker
        if not speaker:
            self.state_manager.transition_to(GameState.EXPLORATION)
            return
        self._record_quest_event("talk", speaker)
        ready = self.quest_log.ready_for(speaker, self._region_id())
        available = self.quest_log.available_for(speaker, self._region_id())
        if ready or available:
            for quest in (*ready, *available):
                self.quest_log.discover(quest.quest_id)
            self.pending_quest_id = (ready or available)[0].quest_id
            self.state_manager.transition_to(GameState.QUEST_OFFER)
        else:
            self.state_manager.transition_to(GameState.EXPLORATION)

    def _open_final_choice(self) -> bool:
        if (
            self.campaign.ending is not None
            or "nameless_one" not in self.campaign.defeated_guardians
        ):
            return False
        self.final_choice_index = 0
        self.final_choice_save_succeeded = None
        self.audio.play_ui(opening=True)
        self.state_manager.transition_to(GameState.FINAL_CHOICE)
        return True

    def _handle_final_choice_event(self, event: pygame.event.Event) -> None:
        if self.campaign.ending is not None:
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_ESCAPE,
                pygame.K_RETURN,
                pygame.K_SPACE,
                pygame.K_e,
            ):
                self.menu.set_resume_available(True)
                self.state_manager.transition_to(GameState.MENU)
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.FINAL_CHOICE_RETURN.collidepoint(event.pos)
            ):
                self.menu.set_resume_available(True)
                self.state_manager.transition_to(GameState.MENU)
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.notice = "The final choice waits at the Nameless One's altar."
                self.notice_time = 4.0
                self.state_manager.transition_to(GameState.EXPLORATION)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self.final_choice_index = (self.final_choice_index - 1) % len(ENDING_OPTIONS)
                self.audio.play_ui(opening=True)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.final_choice_index = (self.final_choice_index + 1) % len(ENDING_OPTIONS)
                self.audio.play_ui(opening=True)
            elif pygame.K_1 <= event.key <= pygame.K_3:
                self.final_choice_index = event.key - pygame.K_1
                self.audio.play_ui(opening=True)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self._confirm_final_choice()
        elif event.type == pygame.MOUSEMOTION:
            for index, card in enumerate(self.FINAL_CHOICE_CARDS):
                if card.collidepoint(event.pos):
                    self.final_choice_index = index
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, card in enumerate(self.FINAL_CHOICE_CARDS):
                if card.collidepoint(event.pos):
                    self.final_choice_index = index
                    self.audio.play_ui(opening=True)
                    return
            if self.FINAL_CHOICE_CONFIRM.collidepoint(event.pos):
                self._confirm_final_choice()

    def _confirm_final_choice(self) -> None:
        if (
            self.campaign.ending is not None
            or "nameless_one" not in self.campaign.defeated_guardians
        ):
            return
        option = ENDING_OPTIONS[self.final_choice_index]
        ending = option.ending
        self.campaign.choose_ending(ending)
        self.notice = f"Ending chosen: {option.title} — {LORE_FRAGMENTS[f'{ending}_ending']['title']}."
        self.notice_time = 7.0
        self.audio.play_ui(opening=True)
        self.final_choice_save_succeeded = self._save_progress()

    def _start_battle(self) -> None:
        if self.player is None or self.world is None:
            return
        if self.combat is not None and not self.combat.finished:
            return
        target = self._resolve_interaction_target()
        if target is None or target.kind != "enemy":
            self.notice = "No enemy nearby. Approach a hostile and press C."
            self.notice_time = 3.0
            return
        self._engage_enemy(target.payload)

    def _engage_enemy(self, enemy: object) -> None:
        if self.player is None or self.world is None or enemy.health <= 0:
            return
        if self.combat is not None and not self.combat.finished:
            return
        if getattr(enemy, "is_guardian", False):
            enemy.activate()
        if getattr(self, "_combat_checkpoint", None) is None:
            director = getattr(self, "encounter_director", None)
            self._combat_checkpoint = {
                "world": self.world.snapshot(),
                "position": tuple(self.player.position),
                "direction": self.player.direction,
                "health": self.player.health,
                "stamina": self.player.stamina,
                "level": self.player.level,
                "experience": self.player.experience,
                "rations": self.player.rations,
                "weapons": self.player.weapon_inventory.to_dict(),
                "masks": self.player.mask_manager.to_dict(),
                "queue": list(director.queue) if director is not None else [],
            }
        self.player.combat_locked = True
        self.combat = RealtimeCombat(self.player, enemy)
        self._refresh_audio_scene()
        self.notice = f"A {enemy.name} blocks the way."
        self.notice_time = 2.5

    def _combat_for_mouse_attack(
        self,
        screen_position: tuple[int, int],
    ) -> RealtimeCombat | None:
        if self.player is None or self.world is None:
            return None
        if self.combat is not None and not self.combat.finished:
            return self.combat

        aim_point = pygame.Vector2(screen_position) + self.camera
        enemies = sorted(
            (enemy for enemy in self.world.visible_enemies if enemy.health > 0),
            key=lambda enemy: pygame.Vector2(self.player.rect.center).distance_to(enemy.rect.center),
        )
        for enemy in enemies:
            close = pygame.Vector2(self.player.rect.center).distance_to(enemy.rect.center) <= 180
            if close or enemy.interaction_area.collidepoint(aim_point):
                self._engage_enemy(enemy)
                return self.combat
        return None

    def _capture_player_state(self) -> dict:
        return {
            "position": (self.player.position.x, self.player.position.y),
            "direction": self.player.direction,
            "health": self.player.health,
            "stamina": self.player.stamina,
            "level": self.player.level,
            "experience": self.player.experience,
            "rations": self.player.rations,
            "weapons": self.player.weapon_inventory.to_dict(),
            "masks": self.player.mask_manager.to_dict(),
        }

    def _restore_combat_checkpoint(self) -> None:
        checkpoint = getattr(self, "_combat_checkpoint", None)
        if checkpoint is None:
            return
        self.world.restore_snapshot(checkpoint["world"])
        self.player.rect.topleft = checkpoint["position"]
        self.player.position.update(checkpoint["position"])
        self.player.direction = checkpoint["direction"]
        self.player.apply_progression(checkpoint["level"], checkpoint["experience"])
        self.player.health = checkpoint["health"]
        self.player.stamina = checkpoint["stamina"]
        self.player.rations = checkpoint["rations"]
        self.player.weapon_inventory = WeaponInventory.from_dict(checkpoint["weapons"])
        self.player.mask_manager = MaskManager.from_dict(checkpoint["masks"])
        self.player.combat_locked = False
        director = getattr(self, "encounter_director", None)
        if director is not None:
            director.queue = list(checkpoint.get("queue", []))
            director.active_id = None

    def _respawn_candidate_is_safe(self, position: tuple[float, float]) -> bool:
        """Bounds, scenery, NPC areas, living-enemy clearance and guardian arenas."""
        rect = pygame.Rect(position, self.player.rect.size)
        margin = 8
        world_w, world_h = self.world.WORLD_SIZE
        if (rect.left < margin or rect.top < margin
                or rect.right > world_w - margin or rect.bottom > world_h - margin):
            return False
        if any(rect.colliderect(obstacle) for obstacle in self.world.obstacles):
            return False
        if any(rect.colliderect(npc.interaction_area) for npc in self.world.npcs):
            return False
        center = pygame.Vector2(rect.center)
        for enemy in self.world.visible_enemies:
            if enemy.health <= 0:
                continue
            if center.distance_to(enemy.center) < self.RESPAWN_CLEARANCE:
                return False
            if enemy.is_guardian and enemy.arena.colliderect(rect):
                return False
        return True

    def _safe_respawn_position(self) -> tuple[float, float]:
        """Revalidate the stored checkpoint, then fall back: entry, rings, coarse scan."""
        entry = tuple(getattr(self.world, "ENTRY_POINT", (755.0, 580.0)))
        stored = tuple(self.world.safe_position)
        if self._respawn_candidate_is_safe(stored):
            return stored
        if self._respawn_candidate_is_safe(entry):
            return entry
        for radius in (96, 192, 288):
            for dx, dy in ((radius, 0), (-radius, 0), (0, radius), (0, -radius),
                           (radius, radius), (-radius, radius), (radius, -radius), (-radius, -radius)):
                candidate = (entry[0] + dx, entry[1] + dy)
                if self._respawn_candidate_is_safe(candidate):
                    return candidate
        world_w, world_h = self.world.WORLD_SIZE
        for y in range(64, int(world_h) - 64, 64):
            for x in range(64, int(world_w) - 64, 64):
                if self._respawn_candidate_is_safe((x, y)):
                    return (float(x), float(y))
        return entry

    def _activate_shrine_checkpoint(self, shrine: tuple[int, int]) -> None:
        """Store a validated standing spot beside the shrine as the region checkpoint."""
        x, y = shrine
        candidates = [(x + 12, y + 50), (x - 40, y + 48), (x + 56, y + 48), (x + 12, y + 96)]
        for radius in (96, 160):
            candidates.extend(
                (x + dx, y + dy)
                for dx, dy in ((radius, 0), (-radius, 0), (0, radius), (0, -radius),
                               (radius, radius), (-radius, radius), (radius, -radius), (-radius, -radius))
            )
        position = next(
            (candidate for candidate in candidates if self._respawn_candidate_is_safe(candidate)),
            None,
        )
        if position is None:
            position = self._safe_respawn_position()
        self.world.safe_position = (float(position[0]), float(position[1]))
        self.world.checkpoint_id = f"shrine:{x},{y}"

    def _resolve_combat(self) -> None:
        if self.combat is None or not self.combat.finished:
            return
        enemy = self.combat.enemy
        open_final_choice = False
        if self.combat.result == "victory":
            first_reward = not getattr(enemy, "reward_granted", False)
            if first_reward:
                reward = enemy.experience_reward
                level_ups = self.player.gain_experience(reward)
                enemy.reward_granted = True
                self.combat.experience_awarded = True
                self.notice = f"Victory! You gained {reward} experience."
                if level_ups:
                    self.notice += f" Level {self.player.level} reached."
                spawn_id = getattr(enemy, "spawn_id", "")
                archetype_id = getattr(enemy, "archetype_id", "")
                self._record_quest_event("defeat", spawn_id)
                self._record_quest_event("defeat", enemy.name)
                self._record_quest_event("defeat", archetype_id)
                guardian_encounter = GUARDIAN_BY_MASK_NAME.get(enemy.name)
                if guardian_encounter is None and spawn_id.startswith("guardian_"):
                    guardian_encounter = spawn_id
                if guardian_encounter is not None:
                    guardian_id = guardian_encounter.removeprefix("guardian_")
                    mask_type = {
                        "ashen_oni": MaskType.WRATH,
                        "weeping_bride": MaskType.GRIEF,
                        "hollow_stalker": MaskType.FEAR,
                        "fallen_shogun": MaskType.PRIDE,
                        "nameless_one": MaskType.DECEPTION,
                    }[guardian_id]
                    first_victory = self.campaign.record_guardian_victory(guardian_id)
                    open_final_choice = first_victory and guardian_id == "nameless_one"
                    if self.player.mask_manager.defeat_guardian(mask_type):
                        mask = create_mask(mask_type)
                        self.notice += f" {mask.display_name} acquired."
                        self.audio.play_mask_equip()
                    self.player.rations = min(999, self.player.rations + 3)
                    self.player.mask_manager.upgrade_tokens += 2
                    if first_victory:
                        self.notice += f" {enemy.name} is defeated; the road onward is open."
                elif spawn_id == "kagehama_cedar_wraith" or enemy.name == "Cedar-Wood Wraith":
                    if self.player.weapon_inventory.acquire(WeaponType.ODACHI):
                        self.notice += " Odachi acquired."
                    acquired_masks = self.player.mask_manager.advance_story(WRAITH_PROGRESS)
                    if acquired_masks:
                        names = ", ".join(create_mask(mask).display_name for mask in acquired_masks)
                        self.notice += f" {names} mask discovered."
                    self.player.rations = min(999, self.player.rations + 2)
                else:
                    if spawn_id[-2:].isdigit() and int(spawn_id[-2:]) % 5 == 0:
                        self.player.rations = min(999, self.player.rations + 1)
                    if getattr(enemy, "speed", 0) and getattr(enemy, "max_health", 0) >= 150:
                        self.player.mask_manager.upgrade_tokens += 1
                self.world.obstacles = [
                    obstacle for obstacle in self.world.obstacles if obstacle is not enemy.rect
                ]
                self.world.sync_enemy_obstacles()
                enemy.set_animation("death")
                self.notice_time = 5.5
                self._save_progress()
        elif self.combat.result == "defeat":
            self._restore_combat_checkpoint()
            safe = self._safe_respawn_position()
            self.player.rect.topleft = safe
            self.player.position.update(safe)
            self._reset_combat_visuals()
            self.notice = "You retreat to safe ground. Restore your strength and try again."
            self.notice_time = 4.0
            self._save_progress()
        defeated = self.combat.result == "defeat"
        director = getattr(self, "encounter_director", None)
        next_encounter = None
        if director is not None:
            director.complete_active()
            if not defeated:
                next_encounter = director.begin_next()
        self.combat = None
        self.player.combat_locked = False
        self._combat_checkpoint = None
        self._refresh_audio_scene()
        if open_final_choice:
            self._open_final_choice()
        elif next_encounter is not None and self.world is not None and not defeated:
            next_enemy = self.world.enemy_by_id(next_encounter)
            if next_enemy is not None and next_enemy.health > 0:
                self._engage_enemy(next_enemy)

    def _reset_combat_visuals(self) -> None:
        """Drop transient fight feedback so a respawn never inherits slash trails."""
        self._slash_effect_started = -1.0
        self._slash_effect_heavy = False
        self._slash_effect_mask = None
        self._slash_effect_direction = "down"

    def _start_new_game(self) -> None:
        self.world = VillageWorld()
        self.campaign = CampaignProgress()
        self.final_choice_index = 0
        self.final_choice_save_succeeded = None
        self.player = Player(755, 580)
        self.player.direction = "right"
        self.combat = None
        self.player.combat_locked = False
        self.region_states = {}
        self.play_seconds = 0.0
        self.pending_quest_id = None
        self.journal_selection = 0
        self.journal_scroll = 0
        self.encounter_director = EncounterDirector()
        self._combat_checkpoint = None
        self.dialogue.active = False
        self.quest_log = QuestLog()
        self.quest_log.register_all(QUEST_DEFINITIONS)
        self._sync_active_enemies()
        self.camera.update(self._camera_target())
        self.notice = "Speak with Hana at the village shrine to begin your journey."
        self.notice_time = 6.0
        self.state_manager.transition_to(GameState.EXPLORATION)
        self._autosave_elapsed = 0.0
        self._save_progress()

    def _continue_game(self) -> None:
        save = self.save_manager.load()
        if save is None:
            self.menu.set_continue_available(False)
            self.notice = "No saved journey is available."
            self.notice_time = 3.0
            return

        self.campaign = CampaignProgress.from_dict(save.campaign)
        self.world = WORLD_TYPES[self.campaign.current_region]()
        self.player = Player(save.player_x, save.player_y)
        self.player.direction = save.direction
        self.player.apply_progression(save.level, save.experience)
        self.player.health = save.health
        self.player.stamina = save.stamina
        self.player.rations = save.rations
        self.player.weapon_inventory = WeaponInventory.from_dict(save.weapon_inventory)
        self.player.mask_manager = MaskManager.from_dict(save.mask_manager)
        self.player.combat_locked = False
        self.region_states = {
            region: state for region, state in save.region_states.items()
        }
        self.world.restore_snapshot(save.region_states.get(self.campaign.current_region, {}))
        self.play_seconds = save.play_seconds
        self.pending_quest_id = None
        self.journal_selection = 0
        self.journal_scroll = 0
        self.encounter_director = EncounterDirector()
        self._combat_checkpoint = None
        self.combat = None
        self.dialogue.active = False
        self.quest_log = QuestLog()
        self.quest_log.register_all(QUEST_DEFINITIONS)
        self.quest_log.restore(save.quests, save.active_quest_ids, save.completed_quest_ids)
        self._sync_quest_defeats()
        self._sync_active_enemies()
        self._prune_owned_pickups()
        self.notice = "Journey continued."
        self.notice_time = 2.5
        self.camera.update(self._camera_target())
        self.menu.set_resume_available(True)
        if not self._open_final_choice():
            self.state_manager.transition_to(GameState.EXPLORATION)
        self._autosave_elapsed = 0.0
        self._save_progress()

    def _save_progress(self) -> bool:
        """Persist a safe snapshot, restoring the pre-fight checkpoint if needed."""
        if self.player is None or self.world is None:
            return False
        try:
            active_combat = getattr(self, "combat", None)
            checkpoint = (
                getattr(self, "_combat_checkpoint", None)
                if active_combat is not None and not getattr(active_combat, "finished", False)
                else None
            )
            player_state = checkpoint if checkpoint is not None else self._capture_player_state()
            snapshot = None
            if checkpoint is not None:
                snapshot = checkpoint["world"]
            elif callable(getattr(self.world, "snapshot", None)):
                snapshot = self.world.snapshot()
            region = getattr(
                self.world,
                "REGION_ID",
                getattr(getattr(self, "campaign", None), "current_region", "kagehama_village"),
            )
            region_states = dict(getattr(self, "region_states", {}))
            if snapshot is not None:
                region_states[region] = snapshot
            wraith_health = self.world.wraith.health
            if snapshot is not None:
                wraith_id = getattr(self.world.wraith, "spawn_id", "")
                wraith_health = snapshot.get("enemies", {}).get(wraith_id, {}).get("health", wraith_health)
            quest_log = self.quest_log
            snapshots = quest_log.to_dict() if callable(getattr(quest_log, "to_dict", None)) else {}
            self.save_manager.save(
                SaveData(
                    player_x=player_state["position"][0],
                    player_y=player_state["position"][1],
                    direction=player_state["direction"],
                    health=player_state["health"],
                    stamina=player_state["stamina"],
                    level=player_state["level"],
                    experience=player_state["experience"],
                    rations=player_state["rations"],
                    weapon_inventory=player_state["weapons"],
                    mask_manager=player_state["masks"],
                    active_quest_ids=[
                        quest.quest_id for quest in quest_log.quests
                        if quest.status == QuestStatus.ACTIVE
                    ],
                    completed_quest_ids=[
                        quest.quest_id for quest in quest_log.quests
                        if quest.status == QuestStatus.COMPLETED
                    ],
                    quests=snapshots,
                    region_states=region_states,
                    play_seconds=getattr(self, "play_seconds", 0.0),
                    wraith_health=wraith_health,
                    campaign=getattr(self, "campaign", CampaignProgress()).to_dict(),
                )
            )
        except (OSError, TypeError, ValueError, AttributeError) as exc:
            self.notice = "Unable to save your journey. Check available disk space and permissions."
            self.notice_time = 4.0
            return False
        self.menu.set_continue_available(True, "Continue your journey")
        return True

    def _prune_owned_pickups(self) -> None:
        """Hide ground loot the player already carries.

        Every chapter is built from the same base map, so each one re-declares the
        Yari and any mask seeds; without this the taken weapon glimmers again in the
        next region and interacting with it only says it is already owned.
        """
        if self.world is None or self.player is None:
            return
        self.world.weapon_pickups = [
            pickup for pickup in self.world.weapon_pickups
            if pickup.weapon_type not in self.player.weapon_inventory.owned
        ]
        self.world.mask_pickups = [
            pickup for pickup in self.world.mask_pickups
            if pickup.mask_type not in self.player.mask_manager.owned
        ]

    def _sync_active_enemies(self) -> None:
        if self.world is None:
            return
        self.world.set_active_enemy_ids(
            set(AMBIENT_ENEMY_IDS)
            | set(ALWAYS_VISIBLE_ENEMY_IDS)
            | self.quest_log.current_defeat_targets(),
        )

    def _record_quest_event(self, kind: str, target: str, count: int = 1) -> None:
        changed = self.quest_log.record_event(kind, target, count)
        if not changed:
            return
        self._sync_quest_defeats()
        self._sync_active_enemies()
        for quest in changed:
            if quest.status == QuestStatus.READY_TO_TURN_IN and quest.definition is not None:
                self.notice = f"Objective complete. Return to {quest.definition.turn_in}."
                self.notice_time = 4.0
                return
        self.notice = "Quest objective updated."
        self.notice_time = 2.0

    def _sync_quest_defeats(self) -> None:
        for quest in self.quest_log.quests:
            if quest.status != QuestStatus.ACTIVE or quest.definition is None:
                continue
            while quest.status == QuestStatus.ACTIVE:
                stage = quest.definition.stages[quest.stage_index]
                progressed = False
                for objective in stage.objectives:
                    if objective.kind != "defeat":
                        continue
                    current = quest.counters.get(objective.key, 0)
                    if current >= objective.count:
                        continue
                    defeated = sum(
                        1 for enemy in self.world.enemies
                        if enemy.health <= 0 and self._enemy_matches_target(enemy, objective.target)
                    )
                    if defeated:
                        self.quest_log.record_event(
                            "defeat", objective.target,
                            min(defeated, objective.count - current),
                        )
                        progressed = True
                if not progressed:
                    break

    def _accept_pending_quest(self) -> None:
        quest_id = getattr(self, "pending_quest_id", None)
        if quest_id is None:
            return
        quest = self.quest_log.get(quest_id)
        if quest.status == QuestStatus.AVAILABLE:
            self.quest_log.accept(quest_id)
            self._sync_quest_defeats()
            if not any(entry.tracked for entry in self.quest_log.quests):
                self.quest_log.set_tracked(quest_id, True)
            self.notice = f"Accepted: {quest.title}"
            self.audio.play_ui(opening=True)
        elif quest.status == QuestStatus.READY_TO_TURN_IN and quest.definition is not None:
            reward = quest.definition.rewards
            apply_reward(
                self.player,
                reward,
                self.campaign,
                self.player.weapon_inventory,
                self.player.mask_manager,
            )
            self.quest_log.turn_in(quest_id)
            next_quest = self._tracked_quest()
            if next_quest is not None:
                self.quest_log.set_tracked(next_quest.quest_id, True)
            details = []
            if reward.experience:
                details.append(f"{reward.experience} XP")
            if reward.rations:
                details.append(f"{reward.rations} rations")
            if reward.upgrade_tokens:
                details.append(f"{reward.upgrade_tokens} upgrade seals")
            if reward.weapon:
                details.append(WEAPON_DEFINITIONS[WeaponType(reward.weapon)].display_name)
            self.notice = f"Quest complete: {quest.title}."
            if details:
                self.notice += " Reward: " + ", ".join(details) + "."
            self.audio.play_ui(opening=True)
        self._sync_active_enemies()
        self.pending_quest_id = None
        self.notice_time = 5.0
        self._save_progress()

    def _use_ration(self) -> None:
        if self.player is None or self.world is None:
            return
        if self.combat is not None and not self.combat.finished:
            self.notice = "Rations can only be used outside combat."
            self.notice_time = 2.0
            return
        healed = self.player.use_ration()
        if healed <= 0:
            self.notice = "No rations remain, or your health is already full."
            self.notice_time = 2.0
            return
        self.notice = f"Used a travel ration and restored {healed} health."
        self.notice_time = 2.0
        self._save_progress()

    def _acquire_weapon(self, weapon: WeaponType) -> bool:
        if self.player is None:
            return False
        acquired = self.player.weapon_inventory.acquire(weapon)
        if acquired:
            self._save_progress()
        return acquired

    def _select_weapon_slot(self, slot: int) -> None:
        if self.player is None:
            return
        weapon = self.player.weapon_inventory.weapon_for_slot(slot)
        if weapon is None:
            self.notice = f"Weapon slot {slot} is locked. Find or earn that weapon first."
            self.notice_time = 2.5
            return
        self._equip_weapon(weapon)

    def _cycle_weapon(self, direction: int) -> None:
        if self.player is None:
            return
        self._equip_weapon(self.player.weapon_inventory.next_owned(direction))

    def _equip_weapon(self, weapon: WeaponType) -> bool:
        if self.player is None:
            return False
        if self.combat is not None:
            if self.combat.player_attack is not None:
                self.notice = "Finish the current attack before switching weapons."
                self.notice_time = 2.0
                return False
            equipped = self.combat.switch_weapon(weapon)
        else:
            equipped = self.player.weapon_inventory.equip(weapon)
        if not equipped:
            self.notice = "That weapon is not available yet."
            self.notice_time = 2.0
            return False
        self.audio.play_ui(opening=True)
        self.notice = f"Equipped {WEAPON_DEFINITIONS[weapon].display_name}."
        self.notice_time = 1.8
        self._save_progress()
        return True

    def _cycle_mask(self, direction: int) -> None:
        if self.player is None:
            return
        if self.combat is not None:
            selected = self.combat.cycle_mask(direction)
        else:
            selected = self.player.mask_manager.cycle(direction)
            if selected is not None and self.world is not None:
                # Changing a cursed mask stirs the supernatural; cursed enemies feel it.
                self.world.emit_noise(self.player.ground_position, 260.0, cursed_only=True)
        if selected is None:
            self.notice = "No mask is ready to switch to."
            self.notice_time = 1.8
            return
        self.audio.play_mask_equip()
        self.notice = f"Mask transition: {create_mask(selected).display_name}."
        self.notice_time = 2.0
        self._save_progress()

    def _use_mask_ability(self) -> None:
        if self.player is None or self.combat is None:
            self.notice = "Cursed mask abilities can be invoked during an encounter."
            self.notice_time = 2.0
            return
        mask = self.player.mask_manager.mask()
        if mask is None:
            self.notice = "No cursed mask is equipped."
            self.notice_time = 2.0
            return
        if mask.ability.kind == MaskAbilityKind.CHARGED_SLASH:
            if self.combat.begin_mask_charge():
                self.notice = "Hold Q, then release to unleash the charged slash."
                self.notice_time = 2.0
            else:
                self.notice = "The Wrath mask is transitioning, cooling down, or short on energy."
                self.notice_time = 2.0
            return
        aim_point = pygame.Vector2(pygame.mouse.get_pos()) + self.camera
        if self.combat.activate_mask_ability(aim_point, self.world.obstacles if self.world else []):
            self.notice = self.combat.message
            self.notice_time = 2.0
        else:
            self.notice = self.combat.message
            self.notice_time = 2.0

    def _upgrade_equipped_mask(self) -> None:
        if self.player is None or not self.player.mask_manager.upgrade():
            self.notice = "An equipped mask and an upgrade seal are required."
            self.notice_time = 2.0
            return
        mask = self.player.mask_manager.mask()
        self.notice = f"{mask.display_name} upgraded to level {self.player.mask_manager.level()}."
        self.notice_time = 2.5
        self._save_progress()

    def _update(self, dt: float) -> None:
        self.visual_time += dt
        if self.notice_time > 0:
            self.notice_time = max(0.0, self.notice_time - dt)
        if self.state_manager.current_state != GameState.EXPLORATION:
            return
        if self.player is None or self.world is None:
            return
        self.play_seconds = getattr(self, "play_seconds", 0.0) + max(0.0, dt)
        self.player.combat_locked = self.combat is not None and not self.combat.finished

        if self.combat is not None:
            self.combat.update(dt, self.world.obstacles)
            for event in self.combat.drain_events():
                self.audio.play_combat_event(event)
            attack = self.combat.player_attack
            if attack is not None and attack.state.name == "ACTIVE" and id(attack) != self._slash_seen_attack:
                self._slash_seen_attack = id(attack)
                self._slash_effect_started = self.visual_time
                self._slash_effect_direction = attack.direction
                current_mask = self.player.mask_manager.mask()
                self._slash_effect_mask = current_mask.mask_type if current_mask else None
                self._slash_effect_combo = max(1, self.combat.combo.step)
                self._slash_effect_heavy = attack.definition.kind.name in ("HEAVY", "MASK")
            enemy = self.combat.enemy
            if enemy.health <= 0:
                enemy.set_animation("death")
            elif self.combat.enemy_state.hit_reaction_remaining > 0:
                enemy.set_animation("hurt")
            elif self.combat.enemy_attack is not None:
                enemy.set_animation("attack")
            else:
                enemy.set_animation("idle")
            delta = pygame.Vector2(self.player.rect.center) - pygame.Vector2(enemy.rect.center)
            if abs(delta.x) > abs(delta.y):
                enemy.direction = "right" if delta.x > 0 else "left"
            else:
                enemy.direction = "down" if delta.y > 0 else "up"
            if self.combat.hit_stop_active:
                return
            self._resolve_combat()
            if self.state_manager.current_state != GameState.EXPLORATION:
                return
        else:
            self.player.mask_manager.update(dt)

        self.world.update(dt)
        self.world.sync_enemy_obstacles()
        previous_position = self.player.position.copy()
        self.player.update(
            dt,
            pygame.key.get_pressed(),
            self.world.obstacles,
            movement_locked=self.combat.movement_locked if self.combat else False,
        )
        self.audio.update_footsteps(dt, self.player.position != previous_position)
        self._keep_player_in_world()
        self._advance_enemy_awareness(dt)
        target = self._camera_target()
        easing = 1.0 - 0.001 ** dt
        self.camera += (target - self.camera) * easing

        self._update_autosave(dt)
        self._refresh_quest_guidance()

    def _advance_enemy_awareness(self, dt: float) -> None:
        """Perception, guardian wake-ups, shouts, and enemy-initiated engagements."""
        if self.player is None or self.world is None:
            return
        for guardian in self.world.dormant_guardians():
            if guardian.arena.colliderect(self.player.rect.inflate(-8, -8)):
                guardian.activate()
        context = PerceptionContext(
            self.player.rect,
            sprinting=self.player.sprinting,
            cursed_mask=self.player.mask_manager.mask() is not None,
        )
        events = self.world.update_ai(
            dt, self.player.rect, self.combat.enemy if self.combat else None, context
        )
        for enemy, kind in events:
            self._handle_alert(enemy, kind)
        if self.combat is None:
            attacker = self.world.pending_engagement()
            if attacker is not None:
                self._engage_enemy(attacker)
                self.notice = f"{attacker.name} attacks!"
                self.notice_time = 2.5

    def _handle_alert(self, enemy: Enemy, kind: str) -> None:
        if self.player is None:
            return
        distance = pygame.Vector2(self.player.rect.center).distance_to(enemy.center)
        if distance > self.ALERT_AUDIBLE_RANGE:
            return
        self.audio.play_alert(kind)
        if kind == ALERT_SOUND_WARNING and enemy.profile.warning:
            self.notice = f'{enemy.name}: "{enemy.profile.warning}"'
            self.notice_time = 3.0
        elif kind == ALERT_SOUND_AWAKENING:
            self.notice = f"{enemy.name} awakens!"
            self.notice_time = 3.5

    def _tracked_quest(self) -> Quest | None:
        active = [
            quest for quest in self.quest_log.quests
            if quest.status in (QuestStatus.ACTIVE, QuestStatus.READY_TO_TURN_IN)
        ]
        tracked = [quest for quest in active if quest.tracked]
        if tracked:
            return tracked[0]
        ready = [quest for quest in active if quest.status == QuestStatus.READY_TO_TURN_IN]
        if ready:
            return ready[0]
        current_region = getattr(self.world, "REGION_ID", "kagehama_village")
        regional_main = [
            quest for quest in active
            if quest.definition is not None
            and quest.quest_id in MAIN_QUEST_IDS
            and quest.definition.region == current_region
        ]
        if regional_main:
            return regional_main[0]
        return active[0] if active else None

    @staticmethod
    def _enemy_matches_target(enemy, target: str) -> bool:
        return (
            enemy.spawn_id == target
            or enemy.sprite_key == target
            or enemy.name == target
            or (
                target.startswith("guardian_")
                and enemy.name.lower().replace(" ", "_") == target.removeprefix("guardian_")
            )
        )

    def _objective_targets(self, quest: Quest) -> list[tuple[str, str, int, int, str]]:
        if quest.definition is None:
            return []
        definition = quest.definition
        if quest.status == QuestStatus.READY_TO_TURN_IN:
            objectives = (
                QuestObjective("talk", definition.turn_in, 1, f"Return to {definition.turn_in}"),
            )
        else:
            objectives = definition.stages[min(quest.stage_index, len(definition.stages) - 1)].objectives
        targets: list[tuple[str, str, int, int, str]] = []
        for objective in objectives:
            if objective.kind in ("inspect", "collect"):
                if objective.target == "village_shrine":
                    shrine = getattr(self.world, "shrine_rect", None)
                    if shrine is not None:
                        targets.append(("site", objective.target, shrine.centerx, shrine.top, "Village Shrine"))
                else:
                    site = getattr(self.world, "quest_sites", {}).get(objective.target)
                    if site is not None:
                        targets.append((
                            "site", objective.target, site[0][0], site[0][1],
                            site[1].split(":", 1)[0],
                        ))
            elif objective.kind == "defeat":
                candidates = [
                    enemy for enemy in self.world.enemies
                    if enemy.health > 0 and self._enemy_matches_target(enemy, objective.target)
                ]
                if candidates:
                    enemy = min(candidates, key=lambda item: (
                        (item.rect.centerx - self.player.rect.centerx) ** 2
                        + (item.rect.centery - self.player.rect.centery) ** 2
                    ))
                    targets.append((
                        "enemy", enemy.spawn_id, enemy.rect.centerx, enemy.rect.centery, enemy.name,
                    ))
            elif objective.kind == "talk":
                for npc in self.world.npcs:
                    if npc.name == objective.target:
                        targets.append(("npc", npc.name, npc.position[0], npc.position[1], npc.name))
                        break
        return targets

    def _refresh_quest_guidance(self) -> None:
        if self.world is None or not hasattr(self.world, "visible_quest_sites"):
            return
        self._sync_active_enemies()
        quest = self._tracked_quest()
        self.world.visible_quest_sites = {
            target for kind, target, _, _, _ in self._objective_targets(quest)
            if kind == "site"
        } if quest is not None else set()

    def _journal_quests(self) -> list[Quest]:
        return [
            quest for quest in self.quest_log.quests
            if quest.discovered or quest.status != QuestStatus.AVAILABLE
        ]

    def _select_journal_quest(self, quest: Quest | None) -> None:
        entries = self._journal_quests()
        if quest is None or quest not in entries:
            self.journal_selection = 0
            self.journal_scroll = 0
            return
        self.journal_selection = entries.index(quest)
        self.journal_scroll = max(0, min(
            self.journal_selection - 2,
            len(entries) - 4,
        ))

    def _move_journal_selection(self, amount: int) -> None:
        entries = self._journal_quests()
        if not entries:
            return
        self.journal_selection = max(0, min(len(entries) - 1, self.journal_selection + amount))
        if self.journal_selection < self.journal_scroll:
            self.journal_scroll = self.journal_selection
        elif self.journal_selection >= self.journal_scroll + 4:
            self.journal_scroll = self.journal_selection - 3

    def _track_selected_quest(self) -> None:
        entries = self._journal_quests()
        if not entries:
            return
        quest = entries[min(self.journal_selection, len(entries) - 1)]
        if quest.status not in (QuestStatus.ACTIVE, QuestStatus.READY_TO_TURN_IN):
            self.notice = "Only active quests can be tracked."
            self.notice_time = 2.0
            return
        self.quest_log.set_tracked(quest.quest_id, True)
        self.notice = f"Tracking: {quest.title}"
        self.notice_time = 2.0

    def _cycle_tracked_quest(self) -> None:
        entries = [
            quest for quest in self._journal_quests()
            if quest.status in (QuestStatus.ACTIVE, QuestStatus.READY_TO_TURN_IN)
        ]
        if not entries:
            self.notice = "Accept a quest before tracking an objective."
            self.notice_time = 2.0
            return
        current = self._tracked_quest()
        index = entries.index(current) if current in entries else -1
        quest = entries[(index + 1) % len(entries)]
        self.quest_log.set_tracked(quest.quest_id, True)
        self.notice = f"Tracking: {quest.title}"
        self.notice_time = 2.0

    def _handle_quest_log_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_j):
                self.audio.play_ui(opening=False)
                self.state_manager.transition_to(GameState.EXPLORATION)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self._move_journal_selection(-1)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._move_journal_selection(1)
            elif event.key == pygame.K_t:
                self._track_selected_quest()
            elif event.key == pygame.K_PAGEUP:
                self._move_journal_selection(-4)
            elif event.key == pygame.K_PAGEDOWN:
                self._move_journal_selection(4)
        elif event.type == pygame.MOUSEWHEEL:
            self._move_journal_selection(event.y)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            list_panel = pygame.Rect(190, 221, 294, 412)
            if list_panel.collidepoint(event.pos):
                row = (event.pos[1] - (list_panel.y + 50)) // 80
                index = self.journal_scroll + row
                entries = self._journal_quests()
                if 0 <= row < 4 and index < len(entries):
                    self.journal_selection = index

    def _update_autosave(self, dt: float) -> None:
        """Accumulate play time and save every interval outside active combat."""
        if self.state_manager.current_state != GameState.EXPLORATION:
            return
        if self.combat is not None:
            self._autosave_elapsed = 0.0
            return
        self._autosave_elapsed += max(0.0, dt)
        if self._autosave_elapsed >= self.AUTOSAVE_INTERVAL_SECONDS:
            self._autosave_elapsed = 0.0
            self._save_progress()

    def _camera_target(self) -> pygame.Vector2:
        if self.player is None or self.world is None:
            return self.camera.copy()
        target = pygame.Vector2(
            self.player.rect.centerx - self.SCREEN_SIZE[0] / 2,
            self.player.rect.centery - self.SCREEN_SIZE[1] / 2,
        )
        target.x = max(0.0, min(target.x, self.world.WORLD_SIZE[0] - self.SCREEN_SIZE[0]))
        target.y = max(0.0, min(target.y, self.world.WORLD_SIZE[1] - self.SCREEN_SIZE[1]))
        return target

    def _keep_player_in_world(self) -> None:
        if self.player is None or self.world is None:
            return
        self.player.rect.clamp_ip(pygame.Rect(0, 0, *self.world.WORLD_SIZE))
        self.player.position.update(self.player.rect.topleft)

    def _interact(self) -> None:
        if self.player is None or self.world is None:
            return
        target = self._resolve_interaction_target()
        if target is None:
            self.notice = "Nothing nearby to interact with."
            self.notice_time = 2.0
            return
        if target.kind == "travel":
            self._travel(target.payload)
            return
        if target.kind == "final_choice":
            self._open_final_choice()
            return
        if target.kind == "locked_gate":
            self.notice = target.payload
            self.notice_time = 3.0
            return
        if target.kind == "enemy":
            self._engage_enemy(target.payload)
            return
        if target.kind == "weapon":
            pickup = target.payload
            self.world.weapon_pickups.remove(pickup)
            if self._acquire_weapon(pickup.weapon_type):
                weapon_name = WEAPON_DEFINITIONS[pickup.weapon_type].display_name
                self.notice = f"Found {weapon_name}. Press its number key or use the mouse wheel to equip it."
            else:
                self.notice = f"You already own {WEAPON_DEFINITIONS[pickup.weapon_type].display_name}."
            self.notice_time = 3.5
            return
        if target.kind == "mask":
            pickup = target.payload
            if not self.player.mask_manager.can_acquire(pickup.mask_type):
                self.notice = "The mask's seal has not yielded to your journey yet."
                self.notice_time = 2.5
                return
            previous_masks = set(self.player.mask_manager.owned)
            if self.player.mask_manager.acquire(pickup.mask_type):
                self.world.mask_pickups.remove(pickup)
                newly_acquired = self.player.mask_manager.owned - previous_masks
                names = ", ".join(create_mask(mask).display_name for mask in newly_acquired)
                self.notice = f"{names} mask acquired."
                self.notice_time = 3.0
                self._save_progress()
            return
        if target.kind == "villager":
            villager = target.payload
            self.dialogue.start(villager.name, conversation_for(villager, self.quest_log, self._region_id()))
            self.state_manager.transition_to(GameState.DIALOGUE)
            return

        message = target.message or ""
        if target.kind == "quest":
            quest_id, site = target.payload
            legacy_quests = [
                quest for quest in self.quest_log.quests
                if quest.quest_id == quest_id and quest.definition is None
                and quest.status == QuestStatus.ACTIVE
            ]
            for quest_state in legacy_quests:
                self.quest_log.complete(quest_id)
                message = f"Quest complete: {quest_state.title}. {site[1]}"
            matching_quests = [
                quest for quest in self.quest_log.quests
                if quest.status == QuestStatus.ACTIVE
                and quest.definition is not None
                and any(
                    objective.target == quest_id
                    for objective in quest.definition.stages[quest.stage_index].objectives
                )
            ]
            for quest_state in matching_quests:
                objective = next(
                    objective for objective in quest_state.definition.stages[quest_state.stage_index].objectives
                    if objective.target == quest_id
                )
                self._record_quest_event(objective.kind, objective.target)
                if quest_state.status == QuestStatus.READY_TO_TURN_IN:
                    message = f"Objective complete: {quest_state.title}. Return to {quest_state.definition.turn_in}."
            if not any(
                objective.target == quest_id
                for quest in self.quest_log.quests
                if quest.status == QuestStatus.ACTIVE and quest.definition is not None
                for objective in quest.definition.stages[quest.stage_index].objectives
            ):
                self.world.claimed_sites.add(quest_id)
            if not matching_quests and not legacy_quests:
                message = site[1]
            self._save_progress()
        elif target.kind == "shrine":
            self._activate_shrine_checkpoint(target.payload)
            if any(
                quest.status == QuestStatus.ACTIVE
                and quest.quest_id == "village_shrine_prayer"
                for quest in self.quest_log.quests
            ):
                self._record_quest_event("inspect", "village_shrine")
                self._record_quest_event("inspect", "village_shrine_prayer")
                message = "The shrine glows softly. Return to Hana when your prayer is complete."
                self.campaign.complete_prologue()
                if self._acquire_weapon(WeaponType.DUAL_BLADES):
                    message += " Dual Blades acquired."
                acquired_masks = self.player.mask_manager.advance_story(SHRINE_PROGRESS)
                if acquired_masks:
                    names = ", ".join(create_mask(mask).display_name for mask in acquired_masks)
                    message += f" {names} mask discovered."
                self.world.claimed_sites.add("village_shrine")
            else:
                message = "The shrine bells answer your prayer. This ground will hold your checkpoint."
            self._save_progress()
        if message:
            self.notice = message
            self.notice_time = 5.0

    def _resolve_interaction_target(self) -> InteractionTarget | None:
        if self.player is None or self.world is None:
            return None
        if self.combat is not None and not self.combat.finished:
            return None

        point = self.player.interaction_point()
        regional_worlds = (
            BurningVillageWorld,
            DrownedTempleWorld,
            CedarForestWorld,
            KuroganeCastleWorld,
            RealmBetweenWorlds,
        )
        if isinstance(self.world, regional_worlds) and self.world.is_at_return_gate(point):
            option = self._return_travel_option()
            if option is not None:
                gate = self.world.RETURN_GATE
                return InteractionTarget(
                    "travel", "E", "RETURN", (gate.centerx, gate.top + 16), option
                )

        if (
            isinstance(self.world, RealmBetweenWorlds)
            and self.world.wraith.health <= 0
            and "nameless_one" in self.campaign.defeated_guardians
            and self.campaign.ending is None
        ):
            altar = self.world.wraith.interaction_area
            if pygame.Rect(point[0] - 18, point[1] - 18, 36, 36).colliderect(altar):
                return InteractionTarget(
                    "final_choice",
                    "E",
                    "CHOOSE",
                    (altar.centerx, altar.top - 22),
                    "The Five Masks await your final choice.",
                )

        gate = self.world.TRAVEL_GATE
        footprint = self.player.rect.inflate(42, 34)
        route = None
        if type(self.world) is VillageWorld:
            route = (
                "burning_village",
                BurningVillageWorld,
                "The scorched pass remains sealed. Complete the village shrine prayer first.",
                "The Burning Village — Ash falls across the ruined road.",
            )
        elif isinstance(self.world, BurningVillageWorld):
            route = (
                "drowned_temple",
                DrownedTempleWorld,
                "The flooded temple path remains sealed. Defeat the Ashen Oni first.",
                "The Drowned Temple — cold water stirs beneath the stone causeway.",
            )
        elif isinstance(self.world, DrownedTempleWorld):
            route = (
                "cedar_forest",
                CedarForestWorld,
                "The cedar trail remains sealed. Defeat the Weeping Bride first.",
                "The Whispering Cedar Forest — something moves between the ancient trunks.",
            )
        elif isinstance(self.world, CedarForestWorld):
            route = (
                "kurogane_castle",
                KuroganeCastleWorld,
                "The castle bridge is sealed. Defeat the Hollow Stalker first.",
                "Fallen Kurogane Castle — the Shogun waits beyond the broken walls.",
            )
        elif isinstance(self.world, KuroganeCastleWorld):
            route = (
                "realm_between_worlds",
                RealmBetweenWorlds,
                "The final rift remains sealed. Defeat the Fallen Shogun first.",
                "The Realm Between Worlds — the Nameless One awaits.",
            )
        if route is not None and footprint.colliderect(gate):
            region_id, world_type, sealed_message, notice = route
            anchor = (gate.centerx, gate.top + 20)
            if region_id not in self.campaign.unlocked_regions:
                return InteractionTarget(
                    "locked_gate", "E", "INSPECT", anchor, sealed_message
                )
            option = TravelOption(world_type, region_id, world_type.ENTRY_POINT, notice)
            return InteractionTarget("travel", "E", "TRAVEL", anchor, option)

        enemy = self.world.find_enemy(point)
        if enemy is not None:
            return InteractionTarget(
                "enemy", "C", "ENGAGE", (enemy.rect.centerx, enemy.rect.top - 12), enemy
            )
        pickup = self.world.find_weapon_pickup(point)
        if pickup is not None:
            return InteractionTarget(
                "weapon", "E", "PICK UP", (pickup.rect.centerx, pickup.rect.top - 12), pickup
            )
        mask_pickup = self.world.find_mask_pickup(point)
        if mask_pickup is not None:
            label = "TAKE MASK" if self.player.mask_manager.can_acquire(mask_pickup.mask_type) else "INSPECT"
            return InteractionTarget(
                "mask", "E", label, (mask_pickup.rect.centerx, mask_pickup.rect.top - 12), mask_pickup
            )
        villager = self.world.find_villager(point)
        if villager is not None:
            return InteractionTarget(
                "villager",
                "E",
                "TALK",
                (villager.position[0] + 12, villager.position[1] - 24),
                villager,
            )
        interaction = self.world.find_interaction(point)
        if interaction is None:
            return None
        kind, payload, message = interaction
        labels = {"sign": "READ", "shrine": "PRAY", "quest": "INSPECT"}
        if kind == "sign":
            anchor = (self.world.sign_position[0], self.world.sign_position[1] - 14)
        elif kind == "shrine":
            x, y = payload
            anchor = (x, y + 20)
        else:
            _quest_id, site = payload
            anchor = (site[0][0], site[0][1] - 18)
        return InteractionTarget(kind, "E", labels[kind], anchor, payload, message)

    def _return_travel_option(self) -> TravelOption | None:
        # Each landing sits just inside the onward arch of the chapter being returned to,
        # so walking back never drops the player in the middle of nowhere.
        routes = (
            (
                RealmBetweenWorlds,
                KuroganeCastleWorld,
                "kurogane_castle",
                "You returned to Fallen Kurogane Castle.",
                (1640, 580),
            ),
            (
                KuroganeCastleWorld,
                CedarForestWorld,
                "cedar_forest",
                "You returned to the Whispering Cedar Forest.",
                (1640, 580),
            ),
            (
                CedarForestWorld,
                DrownedTempleWorld,
                "drowned_temple",
                "You returned to the Drowned Temple.",
                (1640, 580),
            ),
            (
                DrownedTempleWorld,
                BurningVillageWorld,
                "burning_village",
                "You returned to the Burning Village.",
                (1640, 580),
            ),
            (
                BurningVillageWorld,
                VillageWorld,
                "kagehama_village",
                "You returned to Kagehama Village.",
                (2472, 620),
            ),
        )
        for current_type, world_type, region_id, notice, landing in routes:
            if isinstance(self.world, current_type):
                return TravelOption(world_type, region_id, landing, notice, 3.0)
        return None

    def _travel(self, option: TravelOption) -> None:
        if not self.campaign.travel_to(option.region_id):
            self.notice = "That road is still sealed."
            self.notice_time = 3.0
            return
        outgoing_region = getattr(self.world, "REGION_ID", "kagehama_village")
        outgoing_state = self.world.snapshot() if callable(getattr(self.world, "snapshot", None)) else None
        outgoing_state = outgoing_state or getattr(self, "region_states", {}).get(outgoing_region, {})
        if outgoing_state:
            if not hasattr(self, "region_states"):
                self.region_states = {}
            self.region_states[outgoing_region] = outgoing_state
        self.world = option.world_type()
        incoming_state = getattr(self, "region_states", {}).get(option.region_id, {})
        self.world.restore_snapshot(incoming_state)
        self._sync_active_enemies()
        self._prune_owned_pickups()
        self.player.rect.topleft = option.entry_point
        self.player.position.update(self.player.rect.topleft)
        self.combat = None
        self._combat_checkpoint = None
        self.player.combat_locked = False
        self.encounter_director = EncounterDirector()
        self.camera.update(self._camera_target())
        self.notice = option.notice
        self.notice_time = option.notice_time
        self._refresh_audio_scene()
        self._save_progress()

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.screen = pygame.display.set_mode(self.SCREEN_SIZE, flags)

    def _draw(self) -> None:
        state = self.state_manager.current_state
        if state == GameState.MENU:
            self.menu.draw(self.screen)
        elif state == GameState.SETTINGS:
            self.menu.draw(self.screen)
            self._draw_settings()
        elif state == GameState.EXTRAS:
            self.menu.draw(self.screen)
            self._draw_extras()
        elif state == GameState.FINAL_CHOICE:
            self._draw_final_choice()
        elif state in (
            GameState.EXPLORATION,
            GameState.INVENTORY,
            GameState.DIALOGUE,
            GameState.QUEST_OFFER,
            GameState.QUEST_LOG,
        ):
            self._draw_exploration()
            if state == GameState.INVENTORY:
                self._draw_inventory()
            elif state == GameState.DIALOGUE:
                self.dialogue.draw(
                    self.screen,
                    self.body_font,
                    self.body_font,
                    self.small_font,
                )
            elif state == GameState.QUEST_OFFER:
                self._draw_quest_offer()
            elif state == GameState.QUEST_LOG:
                self._draw_quest_log()

    def _draw_final_choice(self) -> None:
        self.screen.fill((9, 8, 15))
        for index in range(18):
            shade = 12 + index // 3
            pygame.draw.rect(
                self.screen,
                (shade, max(8, shade - 3), shade + 9),
                (0, index * 40, self.SCREEN_SIZE[0], 40),
            )
        pygame.draw.circle(self.screen, (31, 26, 42), (640, 318), 236)
        pygame.draw.circle(self.screen, (44, 34, 57), (640, 318), 228, 2)
        pygame.draw.circle(self.screen, (23, 20, 33), (640, 318), 208)
        for index in range(34):
            x = (index * 173 + 41) % self.SCREEN_SIZE[0]
            y = (index * 97 + int(self.visual_time * (4 + index % 4))) % 610
            pygame.draw.rect(self.screen, (93, 67, 105), (x, y, 2, 2))

        if self.campaign.ending is not None:
            self._draw_ending_result()
            return

        title = self.title_font.render("THE FINAL CHOICE", True, (238, 218, 184))
        self.screen.blit(title, title.get_rect(center=(640, 72)))
        subtitle = self.body_font.render(
            "The Nameless One is gone. What remains is the life you choose.",
            True,
            (181, 161, 177),
        )
        self.screen.blit(subtitle, subtitle.get_rect(center=(640, 124)))
        theme.separator(self.screen, pygame.Rect(170, 152, 940, 12))

        for index, (option, card) in enumerate(zip(ENDING_OPTIONS, self.FINAL_CHOICE_CARDS)):
            selected = index == self.final_choice_index
            border = option.accent if selected else (91, 77, 83)
            theme.button(self.screen, card, "selected" if selected else "normal")
            pygame.draw.rect(self.screen, border, card, 1)
            if selected:
                pygame.draw.rect(self.screen, option.accent, (card.x + 12, card.y + 12, card.width - 24, 4))
            number = pygame.Rect(card.x + 20, card.y + 30, 42, 42)
            theme.button(self.screen, number, "pressed")
            number_text = self.body_font.render(str(index + 1), True, option.accent)
            self.screen.blit(number_text, number_text.get_rect(center=number.center))
            icon = ability_icon(option.ending, 48)
            if icon is None:
                icon = item_icon("mask", 48).copy()
                tint = pygame.Surface(icon.get_size())
                tint.fill(tuple(round(channel * 0.30) for channel in option.accent))
                icon.blit(tint, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            self.screen.blit(icon, (card.right - 74, card.y + 25))
            heading = self.body_font.render(option.title, True, option.accent)
            self.screen.blit(heading, (card.x + 78, card.y + 39))
            theme.separator(self.screen, pygame.Rect(card.x + 20, card.y + 85, card.width - 40, 6))
            self._draw_wrapped_text(
                option.summary,
                self.body_font,
                (card.x + 22, card.y + 108),
                card.width - 44,
                (218, 205, 193),
            )
            status = self.small_font.render(
                "SELECTED" if selected else "PRESS " + str(index + 1) + " TO SELECT",
                True,
                option.accent if selected else (139, 124, 133),
            )
            self.screen.blit(status, status.get_rect(center=(card.centerx, card.bottom - 24)))

        selected_option = ENDING_OPTIONS[self.final_choice_index]
        lore = LORE_FRAGMENTS[f"{selected_option.ending}_ending"]
        detail = pygame.Rect(150, 444, 980, 146)
        theme.panel(self.screen, detail, "main")
        pygame.draw.rect(self.screen, selected_option.accent, detail, 1)
        lore_heading = self.body_font.render(
            theme.fit_text(
                self.body_font, f"{selected_option.title}  /  {lore['title']}", detail.width - 44
            ),
            True,
            selected_option.accent,
        )
        self.screen.blit(lore_heading, (detail.x + 22, detail.y + 17))
        self._draw_wrapped_text(
            lore["text"],
            self.body_font,
            (detail.x + 22, detail.y + 52),
            detail.width - 44,
            (202, 191, 183),
            max_lines=3,
        )

        confirm_hovered = self.FINAL_CHOICE_CONFIRM.collidepoint(pygame.mouse.get_pos())
        theme.button(
            self.screen, self.FINAL_CHOICE_CONFIRM, "hover" if confirm_hovered else "normal"
        )
        pygame.draw.rect(self.screen, selected_option.accent, self.FINAL_CHOICE_CONFIRM, 1)
        confirm_text = self.body_font.render(
            f"CHOOSE {selected_option.title}",
            True,
            (240, 219, 185),
        )
        self.screen.blit(confirm_text, confirm_text.get_rect(center=self.FINAL_CHOICE_CONFIRM.center))
        controls = self.small_font.render(
            "LEFT / RIGHT or A / D  SELECT     1 - 3  SELECT     ENTER / E / SPACE  CONFIRM     ESC  BACK",
            True,
            (173, 155, 163),
        )
        self.screen.blit(controls, controls.get_rect(center=(640, 686)))

    def _draw_ending_result(self) -> None:
        option = next(
            (entry for entry in ENDING_OPTIONS if entry.ending == self.campaign.ending),
            ENDING_OPTIONS[0],
        )
        lore = LORE_FRAGMENTS[f"{option.ending}_ending"]
        eyebrow = self.small_font.render("THE FIVE MASKS  /  ENDING RECORDED", True, option.accent)
        self.screen.blit(eyebrow, eyebrow.get_rect(center=(640, 84)))
        title = self.title_font.render(lore["title"], True, (239, 220, 190))
        self.screen.blit(title, title.get_rect(center=(640, 143)))
        ending_label = self.body_font.render(f"{option.title} ENDING", True, option.accent)
        self.screen.blit(ending_label, ending_label.get_rect(center=(640, 193)))
        panel = pygame.Rect(190, 242, 900, 246)
        theme.panel(self.screen, panel, "main")
        pygame.draw.rect(self.screen, option.accent, panel, 1)
        pygame.draw.rect(self.screen, option.accent, (panel.centerx - 34, panel.y + 26, 68, 4))
        self._draw_wrapped_text(
            lore["text"],
            self.body_font,
            (panel.x + 42, panel.y + 64),
            panel.width - 84,
            (218, 205, 194),
            max_lines=5,
        )
        saved_ok = bool(getattr(self, "final_choice_save_succeeded", False))
        saved = self.small_font.render(
            "YOUR ENDING AND EPILOGUE HAVE BEEN SAVED"
            if saved_ok
            else "SAVE FAILED — YOUR ENDING IS NOT YET ON DISK",
            True,
            (155, 143, 151) if saved_ok else (211, 116, 101),
        )
        saved_rect = saved.get_rect(center=(640, 516))
        self.screen.blit(saved, saved_rect)
        saved_mark = theme.icon("scroll" if saved_ok else "gear", 20)
        if saved_mark is not None:
            self.screen.blit(saved_mark, (saved_rect.left - 28, saved_rect.centery - 10))
        return_hovered = self.FINAL_CHOICE_RETURN.collidepoint(pygame.mouse.get_pos())
        theme.button(
            self.screen, self.FINAL_CHOICE_RETURN, "hover" if return_hovered else "normal"
        )
        pygame.draw.rect(self.screen, option.accent, self.FINAL_CHOICE_RETURN, 1)
        return_text = self.body_font.render("RETURN TO MENU", True, (239, 219, 185))
        self.screen.blit(return_text, return_text.get_rect(center=self.FINAL_CHOICE_RETURN.center))
        controls = self.small_font.render("ENTER / E / ESC  RETURN TO MENU", True, (173, 155, 163))
        self.screen.blit(controls, controls.get_rect(center=(640, 642)))

    def _draw_settings(self) -> None:
        self.menu.draw_settings_panel(self.screen, self.fullscreen, self.audio.settings)

    def _draw_extras(self) -> None:
        self.menu.draw_extras_panel(self.screen)

    def _draw_scrim(self, alpha: int) -> None:
        self.overlay_surface.fill((8, 8, 13, alpha))
        self.screen.blit(self.overlay_surface, (0, 0))

    def _draw_exploration(self) -> None:
        if self.player is None or self.world is None:
            self.screen.fill((12, 16, 18))
            return

        camera = self.camera
        self._refresh_quest_guidance()
        self.world.draw(self.screen, camera, self.player.rect.bottom)
        self.world.draw_mask_pickups(
            self.screen,
            camera,
            self.player.rect.bottom,
            self.player.mask_manager,
            foreground=False,
        )
        self.player.draw(
            self.screen,
            (self.player.rect.x - round(camera.x), self.player.rect.y - round(camera.y)),
        )
        self._draw_slash_effects()
        self.world.draw_foreground(self.screen, camera, self.player.rect.bottom)
        self.world.draw_mask_pickups(
            self.screen,
            camera,
            self.player.rect.bottom,
            self.player.mask_manager,
            foreground=True,
        )
        self._draw_hud()
        self._draw_minimap()
        self._draw_mask_hud()
        self._draw_realtime_combat()
        self._draw_mask_feedback()
        prompt = self._resolve_interaction_target()
        self._draw_enemy_indicators(prompt)
        self._draw_interaction_prompt(prompt)

    def _draw_enemy_indicators(self, prompt: InteractionTarget | None) -> None:
        if self.world is None or (self.combat is not None and not self.combat.finished):
            return
        prompt_enemy = prompt.payload if prompt is not None and prompt.kind == "enemy" else None
        for enemy in self.world.visible_enemies:
            if enemy is not prompt_enemy:
                enemy.draw_indicator(self.screen, self.camera)

    def _draw_interaction_prompt(self, target: InteractionTarget | None = None) -> None:
        if self.state_manager.current_state != GameState.EXPLORATION:
            return
        if target is None:
            target = self._resolve_interaction_target()
        if target is None:
            return
        anchor = (
            round(target.anchor[0] - self.camera.x),
            round(target.anchor[1] - self.camera.y),
        )
        if not self.screen.get_rect().inflate(36, 36).collidepoint(anchor):
            return

        key_text = self.small_font.render(target.key, True, (247, 214, 141))
        chip = pygame.Rect(0, 0, 22, 22)
        label_text = self.small_font.render(target.label, True, (236, 221, 190))
        panel = pygame.Rect(
            0, 0, chip.width + label_text.get_width() + 30, max(chip.height, key_text.get_height()) + 16
        )
        panel.center = (anchor[0], anchor[1] - 24)
        panel.clamp_ip(self.screen.get_rect().inflate(-18, -18))
        theme.panel(self.screen, panel, "hud", alpha=242)
        chip.midleft = (panel.x + 9, panel.centery)
        theme.button(self.screen, chip, "selected")
        self.screen.blit(key_text, key_text.get_rect(center=chip.center))
        self.screen.blit(
            label_text, (chip.right + 9, panel.centery - label_text.get_height() // 2)
        )
        pygame.draw.line(self.screen, (196, 155, 93), panel.midbottom, anchor, 1)
        pygame.draw.circle(self.screen, (226, 184, 105), anchor, 3)
        pygame.draw.circle(self.screen, (55, 43, 31), anchor, 1)

    def _draw_minimap(self) -> None:
        """Draw a cached circular minimap; only moving markers update each frame."""
        if self.player is None or self.world is None:
            return

        world_w, world_h = self.world.WORLD_SIZE
        cols, rows = self.world.COLUMNS, self.world.ROWS
        radius, diameter = 70, 140
        center = (radius + 22, self.SCREEN_SIZE[1] - radius - 22)
        region = getattr(self.world, "REGION_ID", "kagehama")
        cache_key = (region, cols, rows, radius)
        palettes = {
            "burning_village": ((43, 29, 25), (156, 78, 43), (85, 53, 42)),
            "drowned_temple": ((16, 42, 48), (83, 133, 137), (31, 79, 85)),
            "cedar_forest": ((18, 39, 27), (112, 105, 75), (48, 75, 47)),
            "kurogane_castle": ((30, 31, 37), (119, 104, 94), (65, 57, 59)),
            "realm_between_worlds": ((28, 20, 45), (135, 99, 174), (65, 48, 91)),
        }
        ground, road, secondary = palettes.get(region, ((29, 48, 32), (143, 115, 84), (64, 82, 53)))

        if (self._minimap_cache_key != cache_key or self._minimap_base is None
                or getattr(self, "_minimap_world_ref", None) is not self.world):
            inner = diameter - 12
            # Cover the dial rather than fit inside it: a fitted map leaves black
            # bands across the circle, which reads as a broken widget.
            scale = max(inner / cols, inner / rows)
            map_w, map_h = max(1, round(cols * scale)), max(1, round(rows * scale))
            offset_x, offset_y = (diameter - map_w) // 2, (diameter - map_h) // 2
            map_surface = pygame.Surface((cols, rows))
            # PixelArray is substantially faster than thousands of set_at calls.
            pixels = pygame.PixelArray(map_surface)
            for row in range(rows):
                for col in range(cols):
                    color = road if self.world._is_road(col, row) else (secondary if (col * 13 + row * 7) % 29 == 0 else ground)
                    pixels[col, row] = map_surface.map_rgb(color)
            del pixels
            scaled = pygame.transform.scale(map_surface, (map_w, map_h))
            base = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
            base.fill((7, 11, 12, 245))
            base.blit(scaled, (offset_x, offset_y))

            def point(x: float, y: float) -> tuple[int, int]:
                return (round(offset_x + (x / world_w) * map_w), round(offset_y + (y / world_h) * map_h))

            for building in getattr(self.world, "buildings", []):
                mx, my = point(building.centerx, building.centery)
                pygame.draw.rect(base, (216, 206, 183), (mx - 2, my - 2, 4, 4))
            for attr, color in (("shrine_rect", (255, 218, 125)), ("villager", (245, 157, 190))):
                obj = getattr(self.world, attr, None)
                rect = obj if isinstance(obj, pygame.Rect) else getattr(obj, "rect", None)
                if rect is not None:
                    pygame.draw.circle(base, color, point(rect.centerx, rect.centery), 3)

            mask = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (radius, radius), radius - 2)
            self._minimap_cache_key = cache_key
            self._minimap_world_ref = self.world
            self._minimap_base = base
            self._minimap_mask = mask
            self._minimap_scale_data = (offset_x, offset_y, map_w, map_h)

        radar = self._minimap_base.copy()
        offset_x, offset_y, map_w, map_h = self._minimap_scale_data
        def map_point(x: float, y: float) -> tuple[int, int]:
            return (round(offset_x + (x / world_w) * map_w), round(offset_y + (y / world_h) * map_h))

        tracked_quest = self._tracked_quest()
        if tracked_quest is not None:
            for kind, _, x, y, _ in self._objective_targets(tracked_quest):
                qx, qy = map_point(x, y)
                color = (255, 231, 123) if kind == "site" else (244, 171, 108)
                pygame.draw.circle(radar, color, (qx, qy), 5, 1)
                pygame.draw.circle(radar, color, (qx, qy), 2)

        for enemy in self.world.visible_enemies:
            if enemy.health <= 0:
                continue
            ex, ey = map_point(enemy.center.x, enemy.center.y)
            guardian = enemy.is_guardian
            dot = (255, 150, 96) if guardian else (233, 99, 80)
            pygame.draw.circle(radar, (12, 10, 14), (ex, ey), 4 if guardian else 3)
            pygame.draw.circle(radar, dot, (ex, ey), 3 if guardian else 2)

        player_x, player_y = map_point(self.player.rect.centerx, self.player.rect.centery)
        pygame.draw.circle(radar, (255, 248, 210), (player_x, player_y), 4)
        pygame.draw.circle(radar, (30, 24, 17), (player_x, player_y), 4, 1)
        radar.blit(self._minimap_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.screen.blit(radar, (center[0] - radius, center[1] - radius))
        # The bezel is painted after the circular mask: drawn into the cached dial
        # it lands outside the mask and is multiplied away, leaving the map to float
        # on the grass with no frame.
        pygame.draw.circle(self.screen, (9, 10, 13), center, radius + 4, 5)
        pygame.draw.circle(self.screen, theme.PALETTE["gold_dark"], center, radius + 1, 2)
        pygame.draw.circle(self.screen, (214, 181, 118), center, radius - 1, 1)
        for angle in range(45, 405, 90):
            stud = (
                center[0] + round((radius + 2) * math.cos(math.radians(angle))),
                center[1] + round((radius + 2) * math.sin(math.radians(angle))),
            )
            pygame.draw.circle(self.screen, (214, 181, 118), stud, 3)
            pygame.draw.circle(self.screen, (55, 43, 31), stud, 3, 1)
        label = self.small_font.render("MAP", True, (220, 202, 164))
        shadow = self.small_font.render("MAP", True, (8, 9, 12))
        spot = (center[0] - label.get_width() // 2, center[1] - radius - 21)
        self.screen.blit(shadow, (spot[0] + 1, spot[1] + 1))
        self.screen.blit(label, spot)

    def _draw_mask_hud(self) -> None:
        if self.player is None:
            return
        manager = self.player.mask_manager
        mask = manager.mask()
        if mask is None:
            return

        # Compact mask strip: the active mask is emphasized without covering play.
        panel = pygame.Rect(18, 151, 286, 72)
        theme.panel(self.screen, panel, "hud")
        label = self.small_font.render("FIVE MASKS  ·  V SWITCH", True, (174, 148, 108))
        self.screen.blit(label, (panel.x + 12, panel.y + 6))
        if manager.charging:
            status = "CHARGING"
        elif manager.transition_remaining > 0:
            status = "SHIFTING"
        elif manager.switch_cooldown_remaining > 0:
            status = f"V {manager.switch_cooldown_remaining:.1f}s"
        elif manager.cooldowns.get(manager.equipped, 0.0) > 0:
            status = f"Q {manager.cooldowns[manager.equipped]:.1f}s"
        else:
            status = "Q READY"
        status_text = self.small_font.render(status, True, (224, 194, 142))
        self.screen.blit(status_text, (panel.right - 12 - status_text.get_width(), panel.y + 6))
        theme.separator(
            self.screen, pygame.Rect(panel.x + 12, panel.y + 22, panel.width - 24, 4)
        )

        for index, kind in enumerate(list(all_mask_types())[:5]):
            slot = pygame.Rect(panel.x + 10 + index * 51, panel.y + 28, 43, 34)
            selected = kind == manager.equipped
            locked = kind not in manager.owned
            pygame.draw.rect(
                self.screen,
                (49, 35, 31) if selected else (21, 20, 24),
                slot,
            )
            pygame.draw.rect(
                self.screen,
                (218, 177, 108) if selected else (91, 76, 61),
                slot,
                2 if selected else 1,
            )
            icon = mask_slot_icon(kind.value, 27, equipped=selected, locked=locked)
            self.screen.blit(icon, icon.get_rect(center=slot.center))
        energy_ratio = manager.energy / max(1.0, manager.max_energy)
        self._draw_stat_bar(
            panel.x + 12, panel.bottom - 6, panel.width - 24, 4,
            energy_ratio, theme.PALETTE["energy"]
        )

    def _draw_mask_feedback(self) -> None:
        if self.player is None:
            return
        manager = self.player.mask_manager
        mask = manager.mask()
        if mask is None:
            return
        colors = {
            MaskType.WRATH: (229, 117, 69),
            MaskType.GRIEF: (159, 169, 205),
            MaskType.FEAR: (111, 204, 207),
            MaskType.PRIDE: (210, 177, 91),
            MaskType.DECEPTION: (177, 119, 202),
        }
        color = colors[mask.mask_type]
        camera = self.camera
        center = (
            self.player.rect.centerx - round(camera.x),
            self.player.rect.centery - round(camera.y),
        )
        if self.combat is not None and self.combat.dash_trail_remaining > 0:
            origin = self.combat.dash_origin or pygame.Vector2(self.player.rect.center)
            target = self.combat.dash_target or pygame.Vector2(self.player.rect.center)
            pygame.draw.line(
                self.screen,
                (*color, 210),
                (round(origin.x - camera.x), round(origin.y - camera.y)),
                (round(target.x - camera.x), round(target.y - camera.y)),
                7,
            )
        if manager.transition_remaining > 0 or manager.charging:
            pulse = int(36 * abs(math.sin(self.visual_time * 4.2)))
            radius = 30 + pulse
            pygame.draw.ellipse(self.screen, color, pygame.Rect(center[0] - radius, center[1] - radius // 2, radius * 2, radius), 2)
        if self.combat is not None and (
            self.combat.transformation_active
            or self.combat.counter_remaining > 0
            or self.combat.mask_effect_remaining > 0
        ):
            radius = 35 if self.combat.transformation_active else 29
            pygame.draw.ellipse(
                self.screen,
                color,
                pygame.Rect(center[0] - radius, center[1] - radius // 2, radius * 2, radius),
                3,
            )

    def _draw_hud(self) -> None:
        if self.player is None:
            return

        # Character card: compact, quiet, and anchored to the upper-left.
        panel = pygame.Rect(18, 18, 286, 121)
        theme.panel(self.screen, panel, "hud")
        title = self.body_font.render(
            f"AKIHIRO  ·  LV {self.player.level}",
            True,
            theme.PALETTE["text_bright"],
        )
        self.screen.blit(title, (panel.x + 14, panel.y + 9))
        theme.separator(
            self.screen, pygame.Rect(panel.x + 12, panel.y + 35, panel.width - 24, 6)
        )

        self._draw_resource_row(
            "health", panel.x + 13, panel.y + 45, 178, 12,
            self.player.health / max(1, self.player.max_health),
            theme.PALETTE["health"],
        )
        self._draw_resource_row(
            "stamina", panel.x + 13, panel.y + 63, 178, 9,
            self.player.stamina / max(1, self.player.max_stamina),
            theme.PALETTE["stamina"],
        )

        xp_needed = experience_for_level(self.player.level) if self.player.level < 20 else 0
        xp_ratio = self.player.experience / xp_needed if xp_needed else 1.0
        self._draw_resource_row(
            "experience", panel.x + 13, panel.y + 78, 178, 7,
            xp_ratio, theme.PALETTE["experience"],
        )
        # One readout column keeps the meters legible and fills the dead space at
        # the right of the card; an empty XP meter alone reads as a broken widget.
        for label, value, row_y in (
            ("HP", f"{self.player.health}/{self.player.max_health}", panel.y + 44),
            ("STA", f"{round(self.player.stamina)}/{round(self.player.max_stamina)}",
             panel.y + 62),
            ("XP", "MAX" if xp_needed == 0 else f"{self.player.experience}/{xp_needed}",
             panel.y + 76),
        ):
            self._draw_hud_readout(label, value, panel, row_y)

        weapon_slot = WEAPON_ORDER.index(self.player.weapon_inventory.equipped) + 1
        weapon_text = (
            f"{self.player.weapon_inventory.definition.display_name.upper()}  [{weapon_slot}]"
            f"   RATIONS {self.player.rations}"
        )
        weapon_icon = theme.icon("weapon", 18)
        if weapon_icon is not None:
            self.screen.blit(weapon_icon, (panel.x + 13, panel.y + 95))
        weapon_label = self.small_font.render(
            theme.fit_text(self.small_font, weapon_text, panel.width - 49),
            True, (211, 183, 137)
        )
        self.screen.blit(weapon_label, (panel.x + 36, panel.y + 96))

        # Quest objective is deliberately smaller than the character card, and it
        # only takes the height its text actually needs; a fixed card sits half
        # empty through the opening minutes of the game.
        tracked_quest = self._tracked_quest()
        objective_lines = (
            self._wrap_lines(tracked_quest.current_objective, self.small_font, 372)
            if tracked_quest is not None
            else []
        )
        # The card takes the height its objective actually wraps to; a fixed two
        # line card silently dropped the third line of most staged objectives.
        card_height = 70 + 24 * (len(objective_lines) - 1) if objective_lines else 68
        quest_panel = pygame.Rect(self.SCREEN_SIZE[0] - 414, 18, 396, card_height)
        self._quest_card_rect = quest_panel
        theme.panel(self.screen, quest_panel, "quest")
        # A rule under the heading rather than a lone glyph in the corner: the
        # mark had nothing to align to and read as a stray icon.
        theme.separator(
            self.screen,
            pygame.Rect(quest_panel.x + 12, quest_panel.y + 30, quest_panel.width - 24, 6),
        )
        if tracked_quest is None:
            heading = self.small_font.render("CURRENT OBJECTIVE", True, (204, 177, 129))
            guidance = self.small_font.render(
                "Speak with villagers to discover their stories.",
                True, (172, 158, 135)
            )
            self.screen.blit(heading, (quest_panel.x + 12, quest_panel.y + 9))
            self.screen.blit(guidance, (quest_panel.x + 12, quest_panel.y + 41))
        else:
            status = "TURN IN" if tracked_quest.status == QuestStatus.READY_TO_TURN_IN else "TRACKING"
            heading = self.small_font.render(
                theme.fit_text(
                    self.small_font, f"{status}  ·  {tracked_quest.title}", quest_panel.width - 52
                ),
                True, (224, 194, 142)
            )
            self.screen.blit(heading, (quest_panel.x + 12, quest_panel.y + 9))
            self._draw_wrapped_text(
                tracked_quest.current_objective,
                self.small_font,
                (quest_panel.x + 12, quest_panel.y + 41),
                quest_panel.width - 24,
                (213, 204, 184),
                max_lines=len(objective_lines),
                line_step=24,
            )

        # Compact control hint replaces the two oversized permanent strips. The
        # strip panel keeps a whole frame at this height, and the pairs are read
        # apart by a separator rather than by wide spaces the pixel font blurs.
        control_text = ("WASD MOVE  ·  LMB/RMB ATTACK  ·  E INTERACT  ·  V MASK"
                        "  ·  Q SKILL  ·  I INVENTORY  ·  J JOURNAL")
        hint = self.small_font.render(control_text, True, (202, 187, 160))
        hint_panel = pygame.Rect(
            (self.SCREEN_SIZE[0] - hint.get_width() - 40) // 2,
            self.SCREEN_SIZE[1] - 44,
            hint.get_width() + 40,
            34,
        )
        theme.panel(self.screen, hint_panel, "strip", alpha=236)
        self.screen.blit(hint, (hint_panel.x + 20, hint_panel.centery - hint.get_height() // 2))

        if self.notice_time > 0:
            self._draw_notice(self.notice)

    def _draw_hud_readout(self, name: str, value: str, panel: pygame.Rect, y: int) -> None:
        """Two-column meter caption: keys share a left edge, numbers a right edge."""
        numbers = self.small_font.render(
            theme.fit_text(self.small_font, value, 56), True, (196, 186, 160)
        )
        key = self.small_font.render(name, True, (143, 126, 101))
        self.screen.blit(numbers, (panel.right - 14 - numbers.get_width(), y))
        self.screen.blit(key, (panel.right - 92, y))

    def _draw_resource_row(
        self,
        icon_name: str,
        x: int,
        y: int,
        width: int,
        height: int,
        ratio: float,
        color: tuple[int, int, int],
    ) -> None:
        """One meter: its glyph, then the framed bar beside it."""
        glyph = theme.icon(icon_name, 14)
        if glyph is not None:
            self.screen.blit(glyph, (x, y + max(0, (height - 14) // 2)))
            x += 18
            width -= 18
        self._draw_stat_bar(x, y, width, height, ratio, color)

    def _draw_stat_bar(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        ratio: float,
        color: tuple[int, int, int],
    ) -> None:
        theme.bar(self.screen, pygame.Rect(x, y, width, height), ratio, color)

    def _draw_notice(self, message: str) -> None:
        box = pygame.Rect(300, 548, 680, 118)
        theme.panel(self.screen, box, "hud")
        theme.blit_motif(self.screen, box, "sakura", corner="bottomright")
        self._draw_wrapped_text(
            message, self.body_font, (box.x + 17, box.y + 17),
            box.width - 34, (230, 215, 190), max_lines=3, line_step=31,
        )

    def _draw_inventory(self) -> None:
        self._draw_scrim(225)
        panel = pygame.Rect(90, 68, 1100, 584)
        theme.panel(self.screen, panel, "inventory")
        title = self.title_font.render("ARSENAL & CURSED MASKS", True, (232, 214, 178))
        self.screen.blit(title, title.get_rect(center=(640, 122)))
        subtitle = self.small_font.render(
            "WEAPON FORMS  /  SEALED SPIRITS",
            True,
            (153, 135, 108),
        )
        self.screen.blit(subtitle, subtitle.get_rect(center=(640, 157)))
        theme.separator(self.screen, pygame.Rect(128, 170, 1024, 8))
        weapons_panel = pygame.Rect(120, 190, 470, 390)
        masks_panel = pygame.Rect(610, 190, 550, 390)
        draw_frame(self.screen, weapons_panel, (24, 24, 27), (104, 83, 61))
        draw_frame(self.screen, masks_panel, (24, 24, 27), (113, 86, 130))
        inventory = self.player.weapon_inventory
        manager = self.player.mask_manager
        weapon_heading = self.body_font.render("WEAPONS", True, (220, 190, 139))
        self.screen.blit(weapon_heading, (weapons_panel.x + 18, weapons_panel.y + 14))
        mask_heading = self.body_font.render(
            f"MASKS  {len(manager.owned)}/5    UPGRADE SEALS {manager.upgrade_tokens}",
            True,
            (205, 178, 225),
        )
        self.screen.blit(mask_heading, (masks_panel.x + 18, masks_panel.y + 14))

        for slot, weapon_type in enumerate(WEAPON_ORDER, start=1):
            definition = WEAPON_DEFINITIONS[weapon_type]
            status = (
                "EQUIPPED"
                if inventory.equipped == weapon_type
                else "OWNED"
                if weapon_type in inventory.owned
                else "LOCKED"
            )
            description = (
                f"Range {definition.attack_range} · speed {definition.attack_speed:.2f} · "
                f"{len(definition.light_combo)}-hit combo"
            )
            y = weapons_panel.y + 54 + (slot - 1) * 70
            card = pygame.Rect(weapons_panel.x + 12, y, weapons_panel.width - 24, 62)
            theme.button(
                self.screen, card,
                "selected" if status == "EQUIPPED" else "disabled" if status == "LOCKED" else "normal",
            )
            if weapon_type == WeaponType.KATANA:
                self.screen.blit(item_icon("katana", 42), (card.x + 10, card.y + 10))
            else:
                number = pygame.Rect(card.x + 12, card.y + 14, 34, 34)
                theme.button(self.screen, number, "pressed")
                slot_text = self.small_font.render(str(slot), True, (216, 177, 108))
                self.screen.blit(slot_text, slot_text.get_rect(center=number.center))
            name = self.body_font.render(definition.display_name, True, (226, 204, 165))
            self.screen.blit(name, (card.x + 58, card.y + 7))
            detail = self.small_font.render(description, True, (168, 162, 151))
            self.screen.blit(detail, (card.x + 58, card.y + 34))
            badge = pygame.Rect(card.right - 90, card.y + 16, 78, 30)
            draw_frame(self.screen, badge, (34, 30, 27), (135, 102, 62))
            badge_surface = self.small_font.render(status, True, (216, 177, 108))
            self.screen.blit(badge_surface, badge_surface.get_rect(center=badge.center))

        ration_icon = item_icon("ration", 40)
        self.screen.blit(ration_icon, (weapons_panel.x + 20, weapons_panel.bottom - 58))
        ration_text = self.body_font.render(f"Travel Rations  x{self.player.rations}", True, (226, 204, 165))
        self.screen.blit(ration_text, (weapons_panel.x + 72, weapons_panel.bottom - 52))

        for index, mask_type in enumerate(all_mask_types()):
            mask = create_mask(mask_type)
            owned = mask_type in manager.owned
            level = manager.level(mask_type) if owned else 0
            equipped = manager.equipped == mask_type
            y = masks_panel.y + 54 + index * 64
            card = pygame.Rect(masks_panel.x + 12, y, masks_panel.width - 24, 58)
            theme.button(
                self.screen, card,
                "selected" if equipped else "normal" if owned else "disabled",
            )
            icon = mask_slot_icon(
                mask_type.value, 42, equipped=equipped, locked=not owned
            )
            self.screen.blit(icon, (card.x + 8, card.y + 8))
            seal = ability_icon(mask_type.value, 40, locked=not owned)
            if seal is not None:
                self.screen.blit(seal, (card.right - 50, card.y + 9))
            title_color = (
                (232, 199, 143) if equipped
                else (207, 194, 213) if owned
                else (126, 121, 119)
            )
            title_suffix = f"  ·  LV {level}" if owned else "  ·  SEALED"
            mask_name = self.body_font.render(mask.display_name + title_suffix, True, title_color)
            self.screen.blit(mask_name, (card.x + 60, card.y + 5))
            detail_text = (
                f"{mask.ability.name}  /  {mask.region}"
                if owned else f"UNKNOWN SEAL  /  {mask.region}"
            )
            mask_detail = self.small_font.render(
                detail_text, True, (166, 157, 174) if owned else (111, 106, 108)
            )
            self.screen.blit(mask_detail, (card.x + 60, card.y + 31))
            if equipped:
                badge = self.small_font.render("EQUIPPED", True, (232, 194, 132))
                self.screen.blit(badge, (card.right - badge.get_width() - 56, card.y + 5))
            elif not owned:
                badge = self.small_font.render("SEALED", True, (130, 119, 119))
                self.screen.blit(badge, (card.right - badge.get_width() - 56, card.y + 5))
            if owned:
                level_track = pygame.Rect(card.x + 60, card.bottom - 9, 150, 5)
                theme.bar(
                    self.screen, level_track, min(1.0, level / 3),
                    theme.PALETTE["energy"], segments=3,
                )

        hint = self.small_font.render("V switch mask  ·  Q ability  ·  U upgrade  ·  I or ESC to return", True, (181, 169, 147))
        self.screen.blit(hint, hint.get_rect(center=(640, 587)))

    def _draw_quest_offer(self) -> None:
        quest = self.quest_log.get(self.pending_quest_id) if self.pending_quest_id else None
        if quest is None:
            return
        ready = quest.status == QuestStatus.READY_TO_TURN_IN
        self._draw_scrim(215)
        panel = pygame.Rect(190, 135, 900, 450)
        theme.panel(self.screen, panel, "quest", motif="sakura")
        eyebrow = self.small_font.render(
            "VILLAGE CHRONICLE  /  SHRINE RECORD",
            True, (166, 137, 96)
        )
        self.screen.blit(eyebrow, eyebrow.get_rect(center=(640, 163)))
        title = self.title_font.render(
            "REQUEST COMPLETE" if ready else "A NEW REQUEST",
            True, (236, 216, 181)
        )
        self.screen.blit(title, title.get_rect(center=(640, 193)))
        theme.separator(self.screen, pygame.Rect(232, 221, 816, 8))
        quest_icon = item_icon("shrine", 64)
        icon_frame = pygame.Rect(250, 267, 78, 78)
        theme.button(self.screen, icon_frame, "pressed")
        self.screen.blit(quest_icon, quest_icon.get_rect(center=icon_frame.center))
        quest_title = self.body_font.render(quest.title, True, (226, 190, 132))
        self.screen.blit(quest_title, (350, 263))
        description = (
            f"{quest.definition.turn_in} awaits your report."
            if ready and quest.definition is not None else quest.description
        )
        self._draw_wrapped_text(
            description,
            self.small_font,
            (350, 300),
            670,
            (202, 193, 177),
        )
        objective_text = quest.current_objective if ready else "; ".join(
            objective.description or f"{objective.kind.title()} {objective.target.replace('_', ' ')}"
            for objective in quest.definition.stages[0].objectives
        ) if quest.definition is not None else quest.objective
        objective_title = self.small_font.render(
            "TURN IN" if ready else "YOUR TASK",
            True, (196, 158, 101)
        )
        self.screen.blit(objective_title, (350, 371))
        self._draw_wrapped_text(
            objective_text,
            self.body_font,
            (350, 395),
            670,
            (224, 214, 193),
            max_lines=3,
        )
        if quest.definition is not None:
            reward = quest.definition.rewards
            details = []
            if reward.experience:
                details.append(f"{reward.experience} XP")
            if reward.rations:
                details.append(f"{reward.rations} ration" + ("s" if reward.rations != 1 else ""))
            if reward.upgrade_tokens:
                details.append(f"{reward.upgrade_tokens} upgrade seals")
            if reward.weapon:
                details.append(WEAPON_DEFINITIONS[WeaponType(reward.weapon)].display_name)
            reward_text = "REWARD  " + ("  ·  ".join(details) if details else "The village record will remember.")
            self.screen.blit(self.small_font.render(
                theme.fit_text(self.small_font, reward_text, 690), True, (191, 151, 103)
            ), (330, 476))
        theme.separator(self.screen, pygame.Rect(330, 503, 695, 6))
        action = "TURN IN" if ready else "ACCEPT"
        accept = pygame.Rect(0, 0, 190, 34)
        accept.center = (640 - 108, 540)
        decline = pygame.Rect(0, 0, 190, 34)
        decline.center = (640 + 108, 540)
        theme.button(self.screen, accept, "hover")
        theme.button(self.screen, decline, "normal")
        accept_label = self.small_font.render(f"ENTER  {action}", True, (240, 214, 168))
        decline_label = self.small_font.render("ESC  DECLINE", True, (206, 188, 156))
        self.screen.blit(accept_label, accept_label.get_rect(center=accept.center))
        self.screen.blit(decline_label, decline_label.get_rect(center=decline.center))

    def _draw_quest_log(self) -> None:
        self._draw_scrim(225)
        panel = pygame.Rect(150, 95, 980, 574)
        theme.panel(self.screen, panel, "quest")
        title = self.title_font.render("QUEST JOURNAL", True, (232, 214, 178))
        self.screen.blit(title, title.get_rect(center=(640, 149)))
        subtitle = self.small_font.render(
            "DISCOVERED REQUESTS  /  MAIN AND SIDE STORIES",
            True,
            (153, 135, 108),
        )
        self.screen.blit(subtitle, subtitle.get_rect(center=(640, 179)))
        theme.separator(self.screen, pygame.Rect(190, 200, 900, 8))
        list_panel = pygame.Rect(190, 221, 294, 412)
        detail_panel = pygame.Rect(506, 221, 584, 412)
        theme.panel(self.screen, list_panel, "main")
        draw_frame(self.screen, detail_panel, (25, 25, 28), (116, 92, 62))
        section = self.small_font.render("KNOWN REQUESTS", True, (183, 155, 111))
        self.screen.blit(section, (list_panel.x + 18, list_panel.y + 17))

        entries = self._journal_quests()
        if not entries:
            empty = self.body_font.render("No quests discovered.", True, (184, 176, 160))
            self.screen.blit(empty, empty.get_rect(center=detail_panel.center))
            help_text = self.small_font.render("Speak with villagers to learn about their troubles.", True, (153, 135, 108))
            self.screen.blit(help_text, help_text.get_rect(center=(detail_panel.centerx, detail_panel.centery + 40)))
        else:
            self.journal_selection = max(0, min(self.journal_selection, len(entries) - 1))
            max_scroll = max(0, len(entries) - 4)
            self.journal_scroll = max(0, min(self.journal_scroll, max_scroll))
            visible = entries[self.journal_scroll:self.journal_scroll + 4]
            for row, quest in enumerate(visible):
                index = self.journal_scroll + row
                y = list_panel.y + 50 + row * 80
                entry = pygame.Rect(list_panel.x + 12, y, list_panel.width - 24, 68)
                selected = index == self.journal_selection
                theme.button(self.screen, entry, "selected" if selected else "normal")
                if quest.tracked:
                    theme.decoration(self.screen, "crest_mon", (entry.right - 26, entry.y + 18))
                status = quest.status.name.replace("_", " ")
                status_color = (
                    (222, 177, 102)
                    if quest.status == QuestStatus.READY_TO_TURN_IN
                    else (177, 139, 86)
                    if quest.status == QuestStatus.ACTIVE
                    else (133, 153, 118)
                    if quest.status == QuestStatus.COMPLETED
                    else (157, 145, 123)
                )
                marker = "*" if quest.tracked else "+" if quest.quest_id in MAIN_QUEST_IDS else " "
                room = entry.width - (74 if quest.tracked else 20)
                self.screen.blit(self.small_font.render(
                    theme.fit_text(self.small_font, f"{marker} {status}", room), True, status_color
                ), (entry.x + 10, entry.y + 7))
                self.screen.blit(self.small_font.render(
                    theme.fit_text(self.small_font, quest.title, room), True, (226, 204, 165)
                ), (entry.x + 10, entry.y + 33))

            if len(entries) > 4:
                position = self.small_font.render(
                    f"{self.journal_selection + 1}/{len(entries)}  ·  WHEEL/ARROWS",
                    True,
                    (153, 135, 108),
                )
                self.screen.blit(position, (list_panel.x + 18, list_panel.bottom - 27))

            quest = entries[self.journal_selection]
            self.screen.blit(item_icon("shrine"), (detail_panel.x + 20, detail_panel.y + 22))
            quest_title = self.body_font.render(quest.title, True, (220, 184, 124))
            self.screen.blit(quest_title, (detail_panel.x + 88, detail_panel.y + 31))
            status = quest.status.name.replace("_", " ")
            status_surface = self.small_font.render(status, True, (183, 155, 111))
            self.screen.blit(status_surface, (detail_panel.x + 88, detail_panel.y + 62))
            if quest.tracked:
                tracked = self.small_font.render("TRACKED", True, (231, 198, 121))
                self.screen.blit(tracked, (detail_panel.right - tracked.get_width() - 22, detail_panel.y + 34))
            theme.separator(
                self.screen,
                pygame.Rect(detail_panel.x + 22, detail_panel.y + 91, detail_panel.width - 44, 6),
            )
            # The detail column flows from the text's real line counts: a fixed
            # slot layout let a three-line description paint over the objective
            # label and a four-line objective paint over the giver row.
            text_width = detail_panel.width - 48
            desc_lines = len(self._wrap_lines(quest.description, self.small_font, text_width)[:3])
            objective_lines = len(self._wrap_lines(quest.current_objective, self.body_font, text_width)[:4])
            self._draw_wrapped_text(
                quest.description,
                self.small_font,
                (detail_panel.x + 24, detail_panel.y + 112),
                text_width,
                (194, 187, 172),
                max_lines=3,
                line_step=24,
            )
            label_y = detail_panel.y + 112 + 24 * (desc_lines - 1) + 27
            objective_title = self.small_font.render("CURRENT OBJECTIVE", True, (183, 155, 111))
            self.screen.blit(objective_title, (detail_panel.x + 24, label_y))
            objective_y = label_y + 27
            self._draw_wrapped_text(
                quest.current_objective,
                self.body_font,
                (detail_panel.x + 24, objective_y),
                text_width,
                (220, 211, 190),
                max_lines=4,
            )
            giver_y = objective_y + 28 * (objective_lines - 1) + 35
            giver = self.small_font.render(
                f"{quest.definition.region.upper() if quest.definition else 'KAGEHAMA VILLAGE'}  ·  {quest.giver}",
                True,
                (166, 149, 120),
            )
            self.screen.blit(giver, (detail_panel.x + 24, giver_y))
            if quest.definition is not None:
                reward = quest.definition.rewards
                reward_parts = []
                if reward.experience:
                    reward_parts.append(f"{reward.experience} XP")
                if reward.rations:
                    reward_parts.append(f"{reward.rations} ration" + ("s" if reward.rations != 1 else ""))
                if reward.upgrade_tokens:
                    reward_parts.append(f"{reward.upgrade_tokens} seals")
                if reward.weapon:
                    reward_parts.append(WEAPON_DEFINITIONS[WeaponType(reward.weapon)].display_name)
                reward_text = "REWARD  " + ("  ·  ".join(reward_parts) if reward_parts else "None")
                self.screen.blit(self.small_font.render(reward_text, True, (191, 151, 103)), (detail_panel.x + 24, giver_y + 24))
            lore_key = (
                quest.definition.rewards.lore
                if quest.definition is not None and quest.definition.rewards.lore in self.campaign.lore_unlocked
                else self.campaign.lore_unlocked[-1] if self.campaign.lore_unlocked else None
            )
            if lore_key:
                lore = LORE_FRAGMENTS[lore_key]
                lore_label = self.small_font.render(
                    f"CHRONICLE  /  {lore['region'].upper()}",
                    True,
                    (191, 151, 103),
                )
                self.screen.blit(lore_label, (detail_panel.x + 24, giver_y + 48))
            else:
                lore_label = self.small_font.render("CHRONICLE  /  No fragments discovered yet", True, (130, 119, 103))
                self.screen.blit(lore_label, (detail_panel.x + 24, giver_y + 48))
        hint = self.small_font.render(
            "ARROWS/WHEEL SELECT   ·   T TRACK ACTIVE QUEST   ·   J or ESC RETURN",
            True,
            (181, 169, 147),
        )
        self.screen.blit(hint, hint.get_rect(center=(640, 651)))

    def _draw_slash_effects(self) -> None:
        """Render short, mask-themed slash trails when a player hit becomes active."""
        if self.player is None:
            return
        age = self.visual_time - self._slash_effect_started
        duration = 0.24 if self._slash_effect_heavy else 0.18
        if age < 0 or age >= duration:
            return

        palettes = {
            MaskType.WRATH: ((255, 111, 45), (255, 205, 91)),
            MaskType.GRIEF: ((91, 211, 220), (210, 250, 245)),
            MaskType.FEAR: ((105, 204, 119), (195, 244, 153)),
            MaskType.PRIDE: ((226, 183, 83), (255, 239, 174)),
            MaskType.DECEPTION: ((174, 111, 238), (235, 194, 255)),
            None: ((205, 220, 225), (255, 255, 255)),
        }
        primary, highlight = palettes.get(self._slash_effect_mask, palettes[None])
        progress = age / duration
        alpha_width = max(1, int(6 * (1.0 - progress)))
        origin = pygame.Vector2(
            self.player.rect.centerx - round(self.camera.x),
            self.player.rect.centery - round(self.camera.y) - 5,
        )
        vectors = {
            "up": pygame.Vector2(0, -1), "down": pygame.Vector2(0, 1),
            "left": pygame.Vector2(-1, 0), "right": pygame.Vector2(1, 0),
        }
        forward = vectors.get(self._slash_effect_direction, pygame.Vector2(0, 1))
        side = pygame.Vector2(-forward.y, forward.x)
        reach = 43 if not self._slash_effect_heavy else 59
        sweep = 29 + 12 * math.sin(progress * math.pi)
        center = origin + forward * 17
        start = center - side * sweep - forward * 5
        end = center + side * sweep + forward * 5

        def glow_line(a, b, color, width):
            pygame.draw.line(self.screen, color, a, b, width)
            pygame.draw.circle(self.screen, color, a, max(1, width // 2))
            pygame.draw.circle(self.screen, color, b, max(1, width // 2))

        # Each mask has its own visual language, not just a different color.
        mask = self._slash_effect_mask
        if mask == MaskType.WRATH:
            # Jagged flame cleave with ember sparks.
            points = [start, center - side * 12 + forward * 12,
                      center + side * 2 - forward * 8, end]
            pygame.draw.lines(self.screen, primary, False, points, alpha_width + 2)
            glow_line(start + forward * 4, end + forward * 4, highlight, 2)
            for i in range(4):
                t = (i + 1) / 5
                point = start.lerp(end, t) + forward * math.sin(self.visual_time * 28 + i) * 8
                pygame.draw.circle(self.screen, highlight, (int(point.x), int(point.y)), 2)
        elif mask == MaskType.GRIEF:
            # Flowing water crescent with a trailing second ripple.
            rect = pygame.Rect(0, 0, int(sweep * 2 + 12), int(reach * 1.25))
            rect.center = (int(center.x), int(center.y))
            pygame.draw.arc(self.screen, primary, rect, math.pi * 0.12, math.pi * 0.88, alpha_width + 2)
            pygame.draw.arc(self.screen, highlight, rect.inflate(-12, -10), math.pi * 0.16, math.pi * 0.84, 2)
            glow_line(start + forward * 7, end + forward * 7, (119, 225, 229), 2)
        elif mask == MaskType.FEAR:
            # Broken shadow streaks that snap across the target.
            for offset in (-13, 0, 13):
                a = origin + forward * 5 + side * offset
                b = a + forward * reach + side * (offset * -0.65)
                glow_line(a, b, primary if offset else highlight, 2)
        elif mask == MaskType.PRIDE:
            # Precise golden cross-cut, with a sharp central glint.
            glow_line(start, end, primary, alpha_width + 2)
            glow_line(center - forward * 12, center + forward * 24, highlight, 2)
            pygame.draw.circle(self.screen, highlight, (int(center.x), int(center.y)), 4, 1)
        elif mask == MaskType.DECEPTION:
            # Twin offset violet cuts that cross and leave an afterimage.
            glow_line(start + forward * 7, end - forward * 7, primary, alpha_width + 1)
            glow_line(start - forward * 5, end + forward * 5, highlight, 2)
            glow_line(start + side * 7, end + side * 7, (124, 83, 184), 1)
        else:
            # Unmasked katana: clean steel arc.
            glow_line(start, end, primary, alpha_width + 1)
            glow_line(start + forward * 5, end + forward * 5, highlight, 1)

        # The delivered painted slash art rides the katana and Wrath swings: the
        # red crescent over the procedural language, and the burst ring on Wrath
        # finishers. Other masks keep their own procedural language; a missing
        # or unreadable asset leaves this layer out entirely.
        if mask in (None, MaskType.WRATH):
            arc = _fx_rotated(
                "slash_arc", _SLASH_ARC_ANGLES.get(self._slash_effect_direction, 0.0)
            )
            if arc is not None:
                scale = 1.15 if self._slash_effect_heavy else 1.0
                if scale != 1.0:
                    arc = pygame.transform.smoothscale(
                        arc,
                        (round(arc.get_width() * scale), round(arc.get_height() * scale)),
                    )
                arc = arc.copy()
                arc.set_alpha(int(235 * (1.0 - progress)))
                anchor = center + forward * 3
                self.screen.blit(
                    arc, arc.get_rect(center=(round(anchor.x), round(anchor.y)))
                )
                if mask == MaskType.WRATH and self._slash_effect_heavy:
                    ring = _fx_art("burst_ring")
                    if ring is not None:
                        grow = 0.75 + 0.55 * math.sin(progress * math.pi)
                        size = (
                            max(1, round(ring.get_width() * grow)),
                            max(1, round(ring.get_height() * grow)),
                        )
                        ring = pygame.transform.smoothscale(ring, size).copy()
                        ring.set_alpha(int(210 * (1.0 - progress)))
                        self.screen.blit(
                            ring,
                            ring.get_rect(center=(round(center.x), round(center.y))),
                        )

    def _draw_realtime_combat(self) -> None:
        if self.combat is None or self.player is None:
            return
        camera = self.camera
        hitbox = self.combat.visible_hitbox
        if hitbox is not None:
            visible = hitbox.move(-round(camera.x), -round(camera.y))
            pygame.draw.line(
                self.screen,
                (205, 230, 219),
                (self.player.rect.centerx - round(camera.x), self.player.rect.bottom - round(camera.y) - 5),
                visible.center,
                3,
            )
            pygame.draw.rect(self.screen, (175, 220, 206), visible, 2, border_radius=5)

        enemy = self.combat.enemy
        decoy = self.combat.phantom_decoy
        if decoy is not None:
            decoy_rect = decoy.rect.move(-round(camera.x), -round(camera.y))
            pulse = int(28 * abs(math.sin(self.visual_time * 7.0)))
            pygame.draw.ellipse(self.screen, (177, 137, 220), decoy_rect.inflate(12 + pulse, 10 + pulse), 2)
            pygame.draw.ellipse(self.screen, (112, 91, 151), decoy_rect, 1)
        quest_rect = getattr(self, "_quest_card_rect", None)
        top = quest_rect.bottom + 12 if quest_rect is not None else 104
        panel = pygame.Rect(self.SCREEN_SIZE[0] - 333, top, 315, 108)
        theme.panel(self.screen, panel, "combat")
        label = self.small_font.render(
            theme.fit_text(
                self.small_font, "HOSTILE PRESENCE  /  " + enemy.name.upper(), panel.width - 26
            ),
            True, (231, 205, 171)
        )
        self.screen.blit(label, (panel.x + 13, panel.y + 9))
        theme.separator(self.screen, pygame.Rect(panel.x + 13, panel.y + 27, panel.width - 26, 6))
        theme.bar(
            self.screen,
            pygame.Rect(panel.x + 13, panel.y + 36, panel.width - 26, 13),
            enemy.health / max(1, enemy.max_health),
            theme.PALETTE["crimson"],
        )
        phase = "READY"
        if self.combat.player_attack is not None:
            phase = self.combat.player_attack.state.name
        detail = self.small_font.render(
            theme.fit_text(
                self.small_font,
                f"{enemy.health}/{enemy.max_health} HP    COMBO {self.combat.combo.step}/3    {phase}",
                panel.width - 26,
            ),
            True,
            (197, 184, 162),
        )
        self.screen.blit(detail, (panel.x + 13, panel.y + 58))
        message = self.small_font.render(
            theme.fit_text(self.small_font, self.combat.message, panel.width - 26),
            True,
            (224, 202, 164),
        )
        self.screen.blit(message, (panel.x + 13, panel.y + 82))

        enemy_rect = enemy.rect.move(-round(camera.x), -round(camera.y))
        if self.combat.enemy_state.hit_reaction_remaining > 0:
            pygame.draw.ellipse(
                self.screen,
                (226, 107, 84),
                enemy_rect.inflate(12, 10),
                2,
            )
        elif self.combat.enemy_attack is not None:
            attack_state = self.combat.enemy_attack.state
            telegraph_color = (212, 151, 83) if attack_state.name == "STARTUP" else (225, 96, 78)
            pygame.draw.ellipse(self.screen, telegraph_color, enemy_rect.inflate(15, 13), 2)
            if attack_state.name == "ACTIVE":
                pygame.draw.line(
                    self.screen,
                    (234, 133, 95),
                    enemy_rect.center,
                    (
                        (self.combat.phantom_decoy.rect.centerx if self.combat.phantom_decoy else self.player.rect.centerx) - round(camera.x),
                        (self.combat.phantom_decoy.rect.centery if self.combat.phantom_decoy else self.player.rect.centery) - round(camera.y),
                    ),
                    4,
                )

        if self.combat.player_state.hit_reaction_remaining > 0:
            player_rect = self.player.rect.move(-round(camera.x), -round(camera.y))
            pygame.draw.ellipse(
                self.screen,
                (226, 107, 84),
                player_rect.inflate(10, 8),
                2,
            )

    @staticmethod
    def _wrap_lines(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
        lines: list[str] = []
        current = ""
        for word in text.split():
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] > max_width and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines

    def _draw_wrapped_text(
        self,
        text: str,
        font: pygame.font.Font,
        position: tuple[int, int],
        max_width: int,
        color: tuple[int, int, int],
        max_lines: int = 2,
        line_step: int = 28,
    ) -> int:
        lines = self._wrap_lines(text, font, max_width)[:max_lines]
        for index, line in enumerate(lines):
            rendered = font.render(line, True, color)
            self.screen.blit(rendered, (position[0], position[1] + index * line_step))
        return len(lines)
