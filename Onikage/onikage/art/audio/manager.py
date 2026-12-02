"""Music, ambience, and sound-effect playback with fades and persistent options.

Music streams through ``pygame.mixer.music`` with a manual crossfade so a new
track never cuts the previous one. Ambience owns one reserved mixer channel so
at most a single regional loop plays. Effects are triggered by gameplay events
through :meth:`AudioManager.play_sfx`, which drops repeats inside a short
per-sound cooldown instead of stacking copies of the same clip.
"""

import logging
import random
from pathlib import Path

import pygame

from onikage.art.audio.settings import DEFAULT_AUDIO_SETTINGS, AudioSettings, AudioSettingsStore


logger = logging.getLogger(__name__)

AUDIO_ROOT = Path(__file__).resolve().parent

MUSIC_FILES = {
    "menu": "music/menu_dream_sakura_loop.ogg",
    "kagehama_village": "music/village_honobono_teahouse_loop.ogg",
    "burning_village": "music/burning_village_mysterious_kyoto.mp3",
    "drowned_temple": "music/drowned_temple_moonlight_harp.mp3",
    "cedar_forest": "music/cedar_forest_voice_of_evening_calm.mp3",
    "kurogane_castle": "music/castle_dream_sakura_remix.mp3",
    "realm_between_worlds": "music/spirit_realm_mountain_gods_shrine_loop.ogg",
    "boss": "music/boss_shamisen_samurai_rock_loop.ogg",
}

AMBIENCE_LOOPS = {
    "realm_between_worlds": "ambience/spirit_realm/railroad_crossing_distant_loop.wav",
}

AMBIENCE_ACCENTS = {
    "kagehama_village": ("village_shishi_odoshi", 9.0, 22.0),
}

SOUND_FILES = {
    "ui_open": "ui/bookOpen.ogg",
    "ui_close": "ui/bookClose.ogg",
    "footstep_a": "footsteps/footstep00.ogg",
    "footstep_b": "footsteps/footstep05.ogg",
    "attack_light": "combat/knifeSlice.ogg",
    "attack_heavy": "combat/knifeSlice2.ogg",
    "hit_landed": "combat/handleSmallLeather.ogg",
    "alert_rustle": "enemies/cloth1.ogg",
    "mask_equip": "masks/mask_equip_wind_chime.wav",
    "village_shishi_odoshi": "ambience/village/shishi_odoshi.wav",
}

SOUND_GAIN = {
    "ui_open": 0.3,
    "ui_close": 0.3,
    "footstep_a": 0.22,
    "footstep_b": 0.22,
    "attack_light": 0.45,
    "attack_heavy": 0.5,
    "hit_landed": 0.35,
    "alert_rustle": 0.4,
    "mask_equip": 0.45,
    "village_shishi_odoshi": 0.5,
}

AMBIENCE_BUSES = frozenset({"village_shishi_odoshi"})


class AudioManager:
    STEP_INTERVAL = 0.38
    NUM_CHANNELS = 16
    MUSIC_FADE = 1.2
    AMBIENCE_FADE = 1.5
    SFX_COOLDOWN = 0.08
    SFX_COOLDOWNS = {
        "hit_landed": 0.12,
        "alert_rustle": 0.25,
        "mask_equip": 0.3,
        "village_shishi_odoshi": 5.0,
    }
    AMBIENCE_LOOP_GAIN = 0.55

    def __init__(
        self,
        settings: AudioSettings | None = None,
        store: AudioSettingsStore | None = None,
        root: Path = AUDIO_ROOT,
    ) -> None:
        self.store = store
        if settings is None:
            settings = store.load() if store is not None else DEFAULT_AUDIO_SETTINGS
        self.settings = settings
        self.root = Path(root)
        self.available = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._loops: dict[str, pygame.mixer.Sound] = {}
        self._live: list[tuple[pygame.mixer.Channel, str]] = []
        self._last_played: dict[str, float] = {}
        self._clock = 0.0
        self._music_key: str | None = None
        self._music_pending: str | None = None
        self._music_level = 0.0
        self._music_direction = 0
        self._music_fade = self.MUSIC_FADE
        self._ambience_channel: pygame.mixer.Channel | None = None
        self._ambience_key: str | None = None
        self._ambience_pending: str | None = None
        self._ambience_level = 0.0
        self._ambience_direction = 0
        self._ambience_fade = self.AMBIENCE_FADE
        self._accent_key: str | None = None
        self._accent_next = 0.0
        self._footstep_index = 0
        self._footstep_elapsed = 0.0
        self._missing_music: set[str] = set()

        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init()
            except pygame.error as error:
                logger.warning("Audio output unavailable; sound is disabled: %s", error)
                return
        self.available = True
        pygame.mixer.set_num_channels(self.NUM_CHANNELS)
        pygame.mixer.set_reserved(1)
        self._ambience_channel = pygame.mixer.Channel(0)
        for key, relative in SOUND_FILES.items():
            sound = self._load(relative)
            if sound is not None:
                self._sounds[key] = sound
        for region, relative in AMBIENCE_LOOPS.items():
            sound = self._load(relative)
            if sound is not None:
                self._loops[relative] = sound

    def _load(self, relative: str) -> pygame.mixer.Sound | None:
        try:
            return pygame.mixer.Sound(str(self.root / relative))
        except (pygame.error, OSError) as error:
            logger.warning("Audio file missing or unreadable (%s): %s", relative, error)
            return None

    # ------------------------------------------------------------- lifecycle
    @property
    def master(self) -> float:
        return 0.0 if self.settings.muted else 1.0

    def apply_settings(self, settings: AudioSettings) -> AudioSettings:
        self.settings = settings
        if self.store is not None:
            self.store.save(settings)
        self._refresh_volumes()
        return settings

    def reset_settings(self) -> AudioSettings:
        return self.apply_settings(DEFAULT_AUDIO_SETTINGS)

    def update(self, dt: float) -> None:
        self._clock += max(0.0, dt)
        self._advance_music(dt)
        self._advance_ambience(dt)
        self._prune_live()
        if self._accent_key is not None and self._clock >= self._accent_next:
            self.play_sfx(self._accent_key)
            self._accent_next = self._clock + self._accent_gap()

    def shutdown(self) -> None:
        if not self.available:
            return
        try:
            pygame.mixer.music.stop()
            pygame.mixer.stop()
        except pygame.error:
            pass
        self._music_key = self._music_pending = None
        self._music_level = 0.0
        self._ambience_key = self._ambience_pending = None
        self._ambience_level = 0.0
        self._live.clear()

    # ----------------------------------------------------------------- music
    @property
    def music_key(self) -> str | None:
        return self._music_key

    def play_music(self, key: str | None, fade: float = MUSIC_FADE) -> bool:
        """Crossfade to ``key`` (``None`` fades out); repeated calls are no-ops."""
        if not self.available:
            return False
        if key is not None and key not in MUSIC_FILES:
            logger.warning("Unknown music key: %s", key)
            return False
        if key == self._music_key and self._music_pending is None:
            return False
        self._music_pending = key
        self._music_fade = max(0.01, fade)
        if self._music_key is None:
            self._start_music(key)
        else:
            self._music_direction = -1
        return True

    def _start_music(self, key: str | None) -> None:
        self._music_key = key
        self._music_pending = None
        self._music_level = 0.0
        if key is None:
            pygame.mixer.music.stop()
            self._music_direction = 0
            return
        if key in self._missing_music:
            self._music_direction = 0
            return
        try:
            pygame.mixer.music.load(str(self.root / MUSIC_FILES[key]))
        except (pygame.error, OSError) as error:
            logger.warning("Music track missing or unreadable (%s): %s", MUSIC_FILES[key], error)
            self._missing_music.add(key)
            self._music_key = None
            self._music_direction = 0
            return
        self._refresh_music_volume()  # play() starts at full volume; apply the fade level first
        pygame.mixer.music.play(loops=-1)
        self._music_direction = 1

    def _advance_music(self, dt: float) -> None:
        if self._music_direction == 0:
            return
        self._music_level = max(0.0, min(1.0, self._music_level + self._music_direction * dt / self._music_fade))
        if self._music_direction < 0 and self._music_level <= 0.0:
            self._start_music(self._music_pending)
        elif self._music_direction > 0 and self._music_level >= 1.0:
            self._music_direction = 0
        self._refresh_music_volume()

    def _refresh_music_volume(self) -> None:
        try:
            pygame.mixer.music.set_volume(self._music_level * self.settings.music * self.master)
        except pygame.error:
            pass

    # -------------------------------------------------------------- ambience
    @property
    def ambience_key(self) -> str | None:
        return self._ambience_key

    def set_ambience(self, region_id: str | None, fade: float = AMBIENCE_FADE) -> bool:
        """Fade to the region's ambience loop (``None`` or a region without one fades out)."""
        if not self.available:
            return False
        loop_key = AMBIENCE_LOOPS.get(region_id or "")
        accent = AMBIENCE_ACCENTS.get(region_id or "")
        self._accent_key = accent[0] if accent else None
        self._accent_next = self._clock + (accent[1] if accent else 0.0)
        if loop_key == self._ambience_key and self._ambience_pending is None:
            return False
        self._ambience_pending = loop_key
        self._ambience_fade = max(0.01, fade)
        if self._ambience_key is None:
            self._start_ambience(loop_key)
        else:
            self._ambience_direction = -1
        return True

    def _start_ambience(self, key: str | None) -> None:
        self._ambience_key = key
        self._ambience_pending = None
        self._ambience_level = 0.0
        channel = self._ambience_channel
        channel.stop()
        if key is None:
            self._ambience_direction = 0
            return
        sound = self._loops.get(key)
        if sound is None:
            self._ambience_key = None
            self._ambience_direction = 0
            return
        channel.set_volume(0.0)
        channel.play(sound, loops=-1)
        self._ambience_direction = 1

    def _advance_ambience(self, dt: float) -> None:
        if self._ambience_direction == 0:
            return
        self._ambience_level = max(
            0.0, min(1.0, self._ambience_level + self._ambience_direction * dt / self._ambience_fade)
        )
        if self._ambience_direction < 0 and self._ambience_level <= 0.0:
            self._start_ambience(self._ambience_pending)
        elif self._ambience_direction > 0 and self._ambience_level >= 1.0:
            self._ambience_direction = 0
        self._refresh_ambience_volume()

    def _refresh_ambience_volume(self) -> None:
        if self._ambience_key is not None:
            self._ambience_channel.set_volume(
                self._ambience_level * self.AMBIENCE_LOOP_GAIN * self.settings.ambience * self.master
            )

    def _accent_gap(self) -> float:
        accent = next((value for value in AMBIENCE_ACCENTS.values() if value[0] == self._accent_key), None)
        if accent is None:
            return 10.0
        return random.uniform(accent[1], accent[2])

    # ------------------------------------------------------------------- sfx
    @property
    def loaded_sounds(self) -> tuple[str, ...]:
        return tuple(sorted(self._sounds.keys() | self._loops.keys()))

    @staticmethod
    def _sfx_now() -> float:
        return pygame.time.get_ticks() / 1000.0

    def play_sfx(self, key: str) -> bool:
        """Play a loaded clip once; repeats inside the cooldown window are dropped."""
        if not self.available or self.settings.muted:
            return False
        sound = self._sounds.get(key)
        if sound is None:
            return False
        now = self._sfx_now()
        cooldown = self.SFX_COOLDOWNS.get(key, self.SFX_COOLDOWN)
        if now - self._last_played.get(key, now - cooldown) < cooldown:
            return False
        self._prune_live()
        channel = sound.play()
        if channel is None:
            return False
        bus = self.settings.ambience if key in AMBIENCE_BUSES else self.settings.sfx
        channel.set_volume(SOUND_GAIN.get(key, 1.0) * bus * self.master)
        self._last_played[key] = now
        self._live.append((channel, key))
        return True

    def _prune_live(self) -> None:
        self._live = [
            (channel, key) for channel, key in self._live
            if channel.get_busy() and channel.get_sound() is self._sounds.get(key)
        ]

    def _refresh_volumes(self) -> None:
        self._refresh_music_volume()
        self._refresh_ambience_volume()
        self._prune_live()
        for channel, key in self._live:
            bus = self.settings.ambience if key in AMBIENCE_BUSES else self.settings.sfx
            channel.set_volume(SOUND_GAIN.get(key, 1.0) * bus * self.master)

    # ------------------------------------------------------ gameplay facade
    def update_footsteps(self, dt: float, moved: bool) -> None:
        if not moved:
            self._footstep_elapsed = 0.0
            return
        self._footstep_elapsed += dt
        if self._footstep_elapsed >= self.STEP_INTERVAL:
            name = ("footstep_a", "footstep_b")[self._footstep_index]
            if self.play_sfx(name):
                self._footstep_index = (self._footstep_index + 1) % 2
            self._footstep_elapsed = 0.0

    def play_ui(self, opening: bool) -> None:
        self.play_sfx("ui_open" if opening else "ui_close")

    def play_combat_attack(self, heavy: bool = False) -> None:
        self.play_sfx("attack_heavy" if heavy else "attack_light")

    def play_alert(self, kind: str) -> None:
        key = {
            "suspicion": "alert_rustle",
            "warning": "alert_rustle",
            "hostile": "hit_landed",
            "awakening": "ui_open",
        }.get(kind)
        if key is not None:
            self.play_sfx(key)

    def play_combat_event(self, event: str) -> None:
        key = {
            "enemy_attack": "attack_light",
            "player_hit": "hit_landed",
            "player_hurt": "alert_rustle",
            "counter": "attack_heavy",
            "mask_ability": "mask_equip",
            "boss_phase": "attack_heavy",
        }.get(event)
        if key is not None:
            self.play_sfx(key)

    def play_mask_equip(self) -> None:
        self.play_sfx("mask_equip")
