"""Reusable enemy awareness and behaviour shared by every archetype.

Exploration enemies run one state machine:

    IDLE <-> PATROL -> INVESTIGATE -> ALERT -> HOSTILE -> RETURN -> IDLE
                                       ^           |
                                       +-- loses --+

Detection is driven by sight (range + facing cone + line of sight), a
detection delay, hearing, and an optional curse sense. Enemies only ever
move toward a *last known* player position, never the live one, unless
they currently have line of sight. Behaviour differences between the
bandit, cursed samurai, forest spirit, oni brute, temple shade, wraith,
and guardian families are data (``BehaviorProfile``), not separate AI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math

import pygame


class EnemyState(str, Enum):
    IDLE = "IDLE"
    PATROL = "PATROL"
    INVESTIGATE = "INVESTIGATE"
    ALERT = "ALERT"
    HOSTILE = "HOSTILE"
    RETURN = "RETURN"
    DEFEATED = "DEFEATED"


FULL_CIRCLE = math.pi
# Scenery smaller than this (tree trunks, lanterns, signs, bodies) is
# transparent to sight; only buildings, walls and large debris block it.
SIGHT_BLOCKER_MIN_SIZE = 40
GUARDIAN_ARENA_SIZE = (360, 240)
GUARDIAN_AWAKENING_SECONDS = 1.4

ALERT_SOUND_SUSPICION = "suspicion"
ALERT_SOUND_HOSTILE = "hostile"
ALERT_SOUND_AWAKENING = "awakening"
ALERT_SOUND_WARNING = "warning"


@dataclass(frozen=True)
class BehaviorProfile:
    """Perception and temperament for one enemy family."""

    personality: str
    sight_range: float = 150.0
    vision_half_angle: float = math.radians(70.0)
    close_sense_range: float = 40.0
    hearing_range: float = 110.0
    detection_delay: float = 0.9
    lose_sight_time: float = 2.5
    memory_time: float = 3.0
    detection_cooldown: float = 2.5
    patrol_radius: float = 0.0
    patrol_pause: float = 1.6
    chase_range: float = 260.0
    engage_delay: float = 0.8
    alert_radius: float = 0.0
    cursed_sense: float = 0.0
    dormant_range: float = 0.0
    guardian: bool = False
    warning: str | None = None


BEHAVIOR_PROFILES: dict[str, BehaviorProfile] = {
    "bandit": BehaviorProfile(
        "bandit", sight_range=150, vision_half_angle=math.radians(45),
        hearing_range=120, detection_delay=1.1, patrol_radius=48,
        chase_range=220, engage_delay=1.0, alert_radius=160,
        warning="Halt! Turn back, stranger, or be cut down.",
    ),
    "cursed_samurai": BehaviorProfile(
        "cursed_samurai", sight_range=170, vision_half_angle=math.radians(50),
        hearing_range=90, detection_delay=0.6, patrol_radius=0,
        chase_range=200, cursed_sense=0.15,
    ),
    "forest_spirit": BehaviorProfile(
        "forest_spirit", sight_range=180, vision_half_angle=math.radians(60),
        hearing_range=150, detection_delay=1.6, patrol_radius=60,
        chase_range=240, lose_sight_time=3.0, memory_time=5.0,
        detection_cooldown=4.0, cursed_sense=0.3,
    ),
    "oni_brute": BehaviorProfile(
        "oni_brute", sight_range=165, vision_half_angle=math.radians(40),
        hearing_range=130, detection_delay=0.35, patrol_radius=36,
        chase_range=190, lose_sight_time=1.5, engage_delay=0.5,
    ),
    "temple_shade": BehaviorProfile(
        "temple_shade", sight_range=175, vision_half_angle=math.radians(55),
        hearing_range=100, detection_delay=1.0, patrol_radius=0,
        dormant_range=120, chase_range=210, memory_time=4.0,
        cursed_sense=0.4,
    ),
    "wraith": BehaviorProfile(
        "wraith", sight_range=160, vision_half_angle=FULL_CIRCLE,
        hearing_range=170, detection_delay=1.2, patrol_radius=40,
        chase_range=230, memory_time=4.0, cursed_sense=0.5,
    ),
    "guardian": BehaviorProfile(
        "guardian", sight_range=360, vision_half_angle=FULL_CIRCLE,
        hearing_range=400, detection_delay=0.5, chase_range=0,
        engage_delay=1.0, guardian=True,
    ),
}


# Explicit family assignment so every archetype's temperament is visible
# in one place rather than inferred from display names.
ARCHETYPE_PERSONALITIES: dict[str, str] = {
    "bandit": "bandit",
    "ember_raider": "bandit",
    "oath_deserter": "bandit",
    "cursed_samurai": "cursed_samurai",
    "cinder_captain": "cursed_samurai",
    "gate_captain": "cursed_samurai",
    "drowned_retainer": "cursed_samurai",
    "edict_lancer": "cursed_samurai",
    "silent_general": "cursed_samurai",
    "throne_breaker": "cursed_samurai",
    "throne_echo": "cursed_samurai",
    "crimson_standard_bearer": "cursed_samurai",
    "forest_spirit": "forest_spirit",
    "briar_lurker": "forest_spirit",
    "thorn_mother": "forest_spirit",
    "rootbound_mother": "forest_spirit",
    "widow_of_thorns": "forest_spirit",
    "mossbound_warden": "forest_spirit",
    "oni_brute": "oni_brute",
    "ash_foreman": "oni_brute",
    "siege_lord": "oni_brute",
    "furnace_oni": "oni_brute",
    "identity_devourer": "oni_brute",
    "ash_procession_leader": "oni_brute",
    "ash_burner": "oni_brute",
    "temple_shade": "temple_shade",
    "rite_keeper": "temple_shade",
    "tide_warden": "temple_shade",
    "tide_acolyte": "temple_shade",
    "bell_warden": "temple_shade",
    "memory_jailer": "temple_shade",
    "abandoned_prior": "temple_shade",
    "hollow_bell_keeper": "temple_shade",
    "cinder_judge": "temple_shade",
    "flood_confessor": "temple_shade",
    "undertide_matron": "temple_shade",
    "mirror_without_face": "temple_shade",
    "wraith": "wraith",
    "shade_stalker": "wraith",
    "grave_acolyte": "wraith",
    "hollow_watcher": "wraith",
    "faceless_twin": "wraith",
    "pale_hunter": "wraith",
    "last_witness": "wraith",
    "antler_shade": "wraith",
    "salt_oracle": "wraith",
    "nameless_wraith": "wraith",
    "memory_shade": "wraith",
    "ashen_oni": "guardian",
    "weeping_bride": "guardian",
    "hollow_stalker": "guardian",
    "fallen_shogun": "guardian",
    "nameless_one": "guardian",
}


def personality_for(archetype_id: str | None) -> str:
    if archetype_id is None:
        return "wraith"
    try:
        return ARCHETYPE_PERSONALITIES[archetype_id]
    except KeyError as error:
        raise ValueError(f"No behaviour profile for archetype '{archetype_id}'.") from error


@dataclass
class PerceptionContext:
    """What the world knows about Akihiro this frame."""

    player_rect: pygame.Rect
    blockers: list[pygame.Rect] = field(default_factory=list)
    sprinting: bool = False
    cursed_mask: bool = False


def sight_blockers(obstacles: list[pygame.Rect]) -> list[pygame.Rect]:
    return [
        obstacle for obstacle in obstacles
        if obstacle.width >= SIGHT_BLOCKER_MIN_SIZE and obstacle.height >= SIGHT_BLOCKER_MIN_SIZE
    ]


def line_of_sight(
    start: pygame.Vector2,
    end: pygame.Vector2,
    blockers: list[pygame.Rect],
) -> bool:
    """Sample the segment between two points against solid scenery."""
    if not blockers:
        return True
    delta = end - start
    length = delta.length()
    if length < 1.0:
        return True
    step = 8.0
    direction = delta / length
    samples = max(1, int(length / step))
    for index in range(1, samples + 1):
        point = start + direction * min(length, index * step)
        x, y = round(point.x), round(point.y)
        if any(blocker.collidepoint(x, y) for blocker in blockers):
            return False
    return True


def in_field_of_vision(
    origin: pygame.Vector2,
    facing: str,
    target: pygame.Vector2,
    half_angle: float,
) -> bool:
    if half_angle >= FULL_CIRCLE:
        return True
    delta = target - origin
    if delta.length_squared() < 1.0:
        return True
    facing_vectors = {
        "down": pygame.Vector2(0, 1),
        "up": pygame.Vector2(0, -1),
        "left": pygame.Vector2(-1, 0),
        "right": pygame.Vector2(1, 0),
    }
    forward = facing_vectors.get(facing, pygame.Vector2(0, 1))
    cosine = max(-1.0, min(1.0, forward.dot(delta) / delta.length()))
    return math.acos(cosine) <= half_angle


def direction_towards(delta: pygame.Vector2) -> str:
    if abs(delta.x) > abs(delta.y) * 0.9:
        return "right" if delta.x > 0 else "left"
    return "down" if delta.y > 0 else "up"
