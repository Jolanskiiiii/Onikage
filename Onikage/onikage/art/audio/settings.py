"""Audio options that persist next to the game save."""

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AudioSettings:
    music: float = 0.6
    ambience: float = 0.45
    sfx: float = 0.7
    muted: bool = False

    @classmethod
    def normalized(
        cls,
        music: float = 0.6,
        ambience: float = 0.45,
        sfx: float = 0.7,
        muted: bool = False,
    ) -> "AudioSettings":
        def level(value: object, fallback: float) -> float:
            try:
                number = float(value)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                number = fallback
            if number != number:
                number = fallback
            return max(0.0, min(1.0, number))

        return cls(
            music=level(music, cls.music),
            ambience=level(ambience, cls.ambience),
            sfx=level(sfx, cls.sfx),
            muted=bool(muted),
        )

    def replaced(self, **changes: float | bool) -> "AudioSettings":
        """Return a copy with only the named fields changed.

        The settings menu edits one row at a time, so an update to one channel
        must not quietly restore the others to their class defaults.
        """
        merged: dict[str, float | bool] = {
            "music": self.music,
            "ambience": self.ambience,
            "sfx": self.sfx,
            "muted": self.muted,
        }
        merged.update(changes)
        return AudioSettings.normalized(**merged)

    @classmethod
    def from_dict(cls, data: object) -> "AudioSettings":
        if not isinstance(data, dict):
            return cls()
        return cls.normalized(
            music=data.get("music", cls.music),
            ambience=data.get("ambience", cls.ambience),
            sfx=data.get("sfx", cls.sfx),
            muted=data.get("muted", cls.muted),
        )

    def to_dict(self) -> dict[str, float | bool]:
        return {
            "music": round(self.music, 3),
            "ambience": round(self.ambience, 3),
            "sfx": round(self.sfx, 3),
            "muted": self.muted,
        }


DEFAULT_AUDIO_SETTINGS = AudioSettings()


class AudioSettingsStore:
    """Reads and writes the audio options JSON; bad files fall back to defaults."""

    VERSION = 1

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else Path.home() / ".onikage" / "audio.json"

    def load(self) -> AudioSettings:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return AudioSettings()
        except (OSError, ValueError) as error:
            logger.warning("Audio settings unreadable; using defaults: %s", error)
            return AudioSettings()
        if not isinstance(raw, dict) or raw.get("version") != self.VERSION:
            return AudioSettings()
        return AudioSettings.from_dict(raw.get("settings"))

    def save(self, settings: AudioSettings) -> bool:
        payload = json.dumps({"version": self.VERSION, "settings": settings.to_dict()}, indent=2)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(payload, encoding="utf-8")
            os.replace(temporary, self.path)
            return True
        except OSError as error:
            logger.warning("Audio settings could not be saved: %s", error)
            try:
                temporary.unlink()
            except OSError:
                pass
            return False
