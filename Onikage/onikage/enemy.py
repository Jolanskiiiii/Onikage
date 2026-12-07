import math
from functools import lru_cache
from pathlib import Path

import pygame

from onikage.art.enemies.common_enemy_sprites import (
    ENEMY_IDS,
    ILLUSTRATED_IDS as COMMON_ILLUSTRATED_IDS,
    common_enemy_frame,
)
from onikage.art.enemies.illustrated_frames import strip_frames
from onikage.art.enemies.pack_enemy_sprites import (
    PACK_ENEMY_IDS,
    ILLUSTRATED_IDS as PACK_ILLUSTRATED_IDS,
    pack_enemy_frame,
)
from onikage.art.enemies.wraith_sprite import wraith_animation_frame
from onikage.art.effects.ground_shadows import draw_ground_shadow
from onikage.art.fonts.ui import load_pixel_font
from onikage.combat import ENEMY_ATTACK, AttackDefinition, Health
from onikage.encounters import ARCHETYPES, BossPhase, archetype, attack_for_phase
from onikage.enemy_ai import (
    ALERT_SOUND_AWAKENING,
    ALERT_SOUND_HOSTILE,
    ALERT_SOUND_SUSPICION,
    ALERT_SOUND_WARNING,
    GUARDIAN_ARENA_SIZE,
    GUARDIAN_AWAKENING_SECONDS,
    BehaviorProfile,
    EnemyState,
    PerceptionContext,
    BEHAVIOR_PROFILES,
    direction_towards,
    in_field_of_vision,
    line_of_sight,
    personality_for,
)


_ENEMY_ART = Path(__file__).resolve().parent / "art" / "enemies"

_BOSS_SPRITES = {
    "ashen_oni": "ashen_oni.png",
    "weeping_bride": "weeping_bride.png",
    "hollow_stalker": "hollow_stalker.png",
    "fallen_shogun": "fallen_shogun.png",
    "nameless_one": "nameless_one.png",
    # The Matron's painted ghost replaces the shared wraith pose; that pose
    # stays on disk as her fallback.
    "undertide_matron": "shadow_assassin.png",
}

# The supplied boss masters are 64x80; the delivered guardian illustrations are
# painted at about twice that scale and come back down to it, so a guardian
# never towers over the pixel-art bosses that share its roster.
_BOSS_MASTER_HEIGHT = 80

# Sprite keys whose animation runs on delivered three-pose strips.
_ILLUSTRATED_SPRITE_KEYS = frozenset(COMMON_ILLUSTRATED_IDS) | frozenset(PACK_ILLUSTRATED_IDS)

# Guardians wake, strike, flinch and fall on their own four-pose strips, so the
# engine's combat states pick a pose outright instead of cycling walk frames.
# Walking reuses the standing pose because guardians never leave their arena.
_COMBAT_POSES = ("idle", "attack", "hurt", "death")
_COMBAT_POSE_FRAMES = {"idle": 0, "walk": 0, "attack": 1, "hurt": 2, "death": 3}


@lru_cache(maxsize=8)
def _boss_combat_frames(sprite_key: str, scale: float) -> tuple[pygame.Surface, ...]:
    """Slice a guardian's combat strip into poses that share one ground line.

    Every cell is scaled by the factor that brings the *standing* pose to the
    boss master height, so a flinch or a collapse keeps its real proportions
    rather than being stretched back up to the height of the idle figure.
    """
    path = _ENEMY_ART / f"{sprite_key}_combat.png"
    if not path.is_file():
        return ()
    sheet = pygame.image.load(str(path)).convert_alpha()
    cells = strip_frames(sheet, len(_COMBAT_POSES))
    if not cells:
        return ()
    fit = min(1.0, _BOSS_MASTER_HEIGHT / cells[0].get_bounding_rect().height)
    frames = []
    for cell in cells:
        size = (
            max(1, round(cell.get_width() * scale * fit)),
            max(1, round(cell.get_height() * scale * fit)),
        )
        if fit < 1.0:
            frames.append(pygame.transform.smoothscale(cell, size))
        else:
            frames.append(pygame.transform.scale(cell, size))
    return tuple(frames)


@lru_cache(maxsize=16)
def _boss_sprite(sprite_key: str, scale: float) -> pygame.Surface:
    filename = f"{sprite_key}_v2.png"
    path = _ENEMY_ART / filename
    if not path.is_file():
        path = _ENEMY_ART / _BOSS_SPRITES[sprite_key]
    image = pygame.image.load(str(path)).convert_alpha()
    fit = min(1.0, _BOSS_MASTER_HEIGHT / image.get_height())
    size = (
        max(1, round(image.get_width() * scale * fit)),
        max(1, round(image.get_height() * scale * fit)),
    )
    if fit < 1.0:
        return pygame.transform.smoothscale(image, size)
    return pygame.transform.scale(image, size)


@lru_cache(maxsize=16)
def _indicator_glyph(symbol: str, color: tuple[int, int, int]) -> pygame.Surface:
    if not pygame.font.get_init():
        pygame.font.init()
    return load_pixel_font(16).render(symbol, False, color)


class Enemy:
    """A world character driven by the shared awareness state machine.

    ``rect``/``interaction_area`` are gameplay bodies and never change with
    sprite size; only the blit position in ``draw`` depends on the art.
    """

    ANIMATION_SECONDS = {"idle": 0.42, "walk": 0.16, "attack": 0.105, "hurt": 0.12, "death": 0.22}
    # A corpse is culled after this many death frames, and the fade is derived
    # from the same span, so a delivered collapse pose dissolves instead of
    # disappearing still half-visible.
    DEATH_HOLD_FRAMES = 7
    DEATH_FADE_PER_SECOND = 255 / (ANIMATION_SECONDS["death"] * DEATH_HOLD_FRAMES)
    LOOK_AROUND_SECONDS = 0.7
    STUCK_GIVE_UP_SECONDS = 1.5

    def __init__(
        self,
        x: int,
        y: int,
        name: str = "Cedar-Wood Wraith",
        max_health: int = 72,
        attack_power: int = 12,
        *,
        archetype_id: str | None = None,
        spawn_id: str = "",
        experience_reward: int = 30,
        speed: float = 0.0,
        aggro_range: float = 0.0,
        leash_range: float = 0.0,
        preferred_range: float = 0.0,
        attack_definition: AttackDefinition | None = None,
        phases: tuple[BossPhase, ...] = (),
        sprite_key: str = "wraith",
        sprite_scale: float = 1.0,
        personality: str = "wraith",
    ) -> None:
        self.name = name
        self.vitality = Health(max_health)
        self.attack_power = attack_power
        self.experience_reward = experience_reward
        self.archetype_id = archetype_id
        self.spawn_id = spawn_id
        self.speed = speed
        self.aggro_range = aggro_range
        self.leash_range = leash_range
        self.preferred_range = preferred_range
        self.attack_definition = attack_definition or ENEMY_ATTACK
        self.phases = phases
        self.sprite_key = sprite_key
        self.sprite_scale = sprite_scale
        self.rect = pygame.Rect(x + 4, y + 23, 24, 13)
        self.interaction_area = pygame.Rect(x - 26, y - 10, 84, 66)
        self.sprite_position = (x, y)
        self.spawn_anchor = pygame.Vector2(self.rect.center)
        self.animation = "idle"
        self.direction = "down"
        self.animation_time = 0.0
        self.death_animation_finished = False
        self.patrol_time = float(abs(x * 13 + y * 7) % 100)
        self.reward_granted = False
        self.phase_index = 0
        self.profile: BehaviorProfile = BEHAVIOR_PROFILES[personality]
        self.state = EnemyState.IDLE
        self.state_time = 0.0
        self.sight_time = 0.0
        self.lost_time = 0.0
        self.search_time = 0.0
        self.cooldown = 0.0
        self.last_known_position: pygame.Vector2 | None = None
        self.investigate_position: pygame.Vector2 | None = None
        self.has_line_of_sight = False
        self.engage_time = 0.0
        self.awakening = 0.0
        self.awakened = not self.profile.guardian
        self.alert_sound: str | None = None
        self.shout_pending = False
        self._sprite_height = 72
        self._move_remainder = [0.0, 0.0]
        self._stuck_time = 0.0
        self._detour: pygame.Vector2 | None = None
        self._detour_time = 0.0
        self._detour_sign = 1.0
        self._patrol_waypoints = self._build_patrol_waypoints()
        self._patrol_index = 0
        self._patrol_wait = 0.0
        self.arena = pygame.Rect(0, 0, *GUARDIAN_ARENA_SIZE)
        self.arena.center = (round(self.spawn_anchor.x), round(self.spawn_anchor.y))
        if self.profile.patrol_radius > 0 and not self.profile.guardian:
            self.state = EnemyState.PATROL

    def _build_patrol_waypoints(self) -> list[pygame.Vector2]:
        radius = self.profile.patrol_radius
        if radius <= 0:
            return []
        anchor = self.spawn_anchor
        return [
            anchor + pygame.Vector2(-radius, 0),
            anchor + pygame.Vector2(0, -radius / 2),
            anchor + pygame.Vector2(radius, 0),
            anchor + pygame.Vector2(0, radius / 2),
        ]

    @classmethod
    def from_spawn(cls, spawn) -> "Enemy":
        spec = archetype(spawn)
        return cls(
            spawn.x, spawn.y, spec.display_name, spec.max_health, spec.attack_power,
            archetype_id=spec.archetype_id, spawn_id=spawn.encounter_id,
            experience_reward=spec.experience_reward, speed=spec.speed,
            aggro_range=spec.aggro_range, leash_range=spec.leash_range,
            preferred_range=spec.preferred_range, attack_definition=spec.attack,
            phases=spawn.phases, sprite_key=spec.sprite_key, sprite_scale=spec.scale,
            personality=personality_for(spec.archetype_id),
        )

    @property
    def ai_state(self) -> str:
        return self.state.value

    @property
    def is_guardian(self) -> bool:
        return self.profile.guardian

    @property
    def is_boss(self) -> bool:
        return self.is_guardian or bool(self.phases)

    @property
    def center(self) -> pygame.Vector2:
        return pygame.Vector2(self.rect.center)

    def _enter(self, state: EnemyState, sound: str | None = None) -> None:
        if sound is not None:
            self.alert_sound = sound
        if state is self.state:
            return
        self.state = state
        self.state_time = 0.0
        self.search_time = 0.0
        self._stuck_time = 0.0
        self._detour = None
        self._detour_time = 0.0
        if state in (EnemyState.ALERT, EnemyState.HOSTILE):
            self.sight_time = 0.0
            self.lost_time = 0.0
        if state is EnemyState.HOSTILE:
            self.engage_time = 0.0
            if self.profile.alert_radius > 0:
                self.shout_pending = True
        if state is EnemyState.IDLE and self.profile.guardian:
            self.awakened = False
            self.awakening = 0.0

    def activate(self) -> bool:
        """Wake a dormant guardian for its arena encounter."""
        if not self.profile.guardian or self.health <= 0 or self.awakened:
            return False
        self.awakened = True
        self.awakening = GUARDIAN_AWAKENING_SECONDS
        self.last_known_position = None
        self._enter(EnemyState.HOSTILE, ALERT_SOUND_AWAKENING)
        return True

    def hear(self, position: pygame.Vector2, radius: float, cursed_only: bool = False) -> bool:
        """React to a noise event; hostile enemies are already committed."""
        if self.health <= 0 or self.speed <= 0:
            return False
        if self.state in (EnemyState.HOSTILE, EnemyState.ALERT, EnemyState.DEFEATED):
            return False
        reach = self.profile.hearing_range
        if cursed_only:
            if self.profile.cursed_sense <= 0:
                return False
            reach *= 1.0 + self.profile.cursed_sense
        if self.center.distance_to(position) > min(radius, reach) or self.cooldown > 0:
            return False
        self._investigate(position, sound=ALERT_SOUND_SUSPICION)
        return True

    def receive_alert(self, position: pygame.Vector2) -> None:
        """A neighbour shouted: grow suspicious toward its last known player spot."""
        if self.health <= 0 or self.state in (EnemyState.HOSTILE, EnemyState.ALERT, EnemyState.DEFEATED):
            return
        self._enter(EnemyState.ALERT, ALERT_SOUND_SUSPICION)
        self.last_known_position = position.copy()
        self.sight_time = self.profile.detection_delay * 0.5
        self.direction = direction_towards(position - self.center)

    def _investigate(self, position: pygame.Vector2 | None = None, sound: str | None = None) -> None:
        target = position if position is not None else self.last_known_position
        self.investigate_position = pygame.Vector2(target if target is not None else self.spawn_anchor)
        self.cooldown = max(self.cooldown, self.profile.detection_cooldown)
        self._enter(EnemyState.INVESTIGATE, sound)

    def _return_home(self) -> None:
        self.cooldown = max(self.cooldown, self.profile.detection_cooldown)
        self._enter(EnemyState.RETURN)

    def set_animation(self, animation: str, direction: str | None = None) -> None:
        if animation not in self.ANIMATION_SECONDS:
            animation = "idle"
        if direction in ("down", "left", "up", "right"):
            self.direction = direction
        if animation != self.animation:
            self.animation = animation
            self.animation_time = 0.0

    def update(
        self,
        dt: float,
        player_rect: pygame.Rect | None = None,
        obstacles: list[pygame.Rect] | None = None,
        context: PerceptionContext | None = None,
    ) -> None:
        dt = max(0.0, dt)
        self.animation_time += dt
        if self.animation == "death" and self.animation_time >= (
            self.ANIMATION_SECONDS["death"] * self.DEATH_HOLD_FRAMES
        ):
            self.death_animation_finished = True
        if self.health <= 0:
            self._enter(EnemyState.DEFEATED)
            return
        if player_rect is None or self.speed <= 0:
            return
        self.patrol_time += dt
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.awakening > 0:
            self.awakening = max(0.0, self.awakening - dt)
        else:
            self._perceive(dt, player_rect, context)
        target = self._behave(dt, player_rect)
        self.interaction_area.center = (self.rect.centerx, self.rect.centery - 13)
        if target is None:
            self.set_animation("idle")
            self._stuck_time = 0.0
            return
        delta = target - self.center
        if delta.length_squared() < 9:
            self.set_animation("idle")
            self._stuck_time = 0.0
            return
        delta = delta.normalize()
        self.direction = (
            "right" if delta.x > 0.45 else "left" if delta.x < -0.45
            else "down" if delta.y > 0 else "up"
        )
        before = self.center
        self._move_axis(delta.x * self.speed * dt, 0, obstacles or [])
        self._move_axis(delta.y * self.speed * dt, 1, obstacles or [])
        if self.profile.guardian and not self.arena.contains(self.rect):
            self.rect.clamp_ip(self.arena)
            self.sprite_position = (self.rect.x - 4, self.rect.y - 23)
        if self.center.distance_to(before) < 0.5:
            self._stuck_time += dt
        else:
            self._stuck_time = 0.0
        self.set_animation("walk", self.direction)

    def _perceive(self, dt: float, player_rect: pygame.Rect, context: PerceptionContext | None) -> None:
        profile = self.profile
        player_center = pygame.Vector2(player_rect.center)
        distance = self.center.distance_to(player_center)
        if profile.guardian and not self.awakened:
            self.has_line_of_sight = False
            return
        if profile.dormant_range > 0 and self.state is EnemyState.IDLE and distance > profile.dormant_range:
            self.has_line_of_sight = False
            return
        if profile.guardian and not self.arena.colliderect(player_rect):
            self.has_line_of_sight = False
            self.lost_time += dt
            if self.state is EnemyState.HOSTILE and self.lost_time >= profile.lose_sight_time:
                self._return_home()
            return
        cursed = context is not None and context.cursed_mask
        sight = profile.sight_range * (1.0 + profile.cursed_sense) if cursed else profile.sight_range
        visible = False
        if distance <= sight:
            in_cone = distance <= profile.close_sense_range or in_field_of_vision(
                self.center, self.direction, player_center, profile.vision_half_angle
            )
            if in_cone:
                visible = context is None or line_of_sight(
                    self.center, player_center, context.blockers
                )
        self.has_line_of_sight = visible
        if visible:
            self.lost_time = 0.0
            self.last_known_position = player_center
            if self.state is EnemyState.HOSTILE:
                return
            self.sight_time += dt
            if self.state is not EnemyState.ALERT and (
                self.state is EnemyState.INVESTIGATE or self.cooldown <= 0
            ):
                sound = ALERT_SOUND_WARNING if profile.warning else ALERT_SOUND_SUSPICION
                self._enter(EnemyState.ALERT, sound)
            if self.state is EnemyState.ALERT and self.sight_time >= profile.detection_delay:
                self._enter(EnemyState.HOSTILE, ALERT_SOUND_HOSTILE)
            return
        self.sight_time = max(0.0, self.sight_time - dt * 1.5)
        self.lost_time += dt
        if self.state is EnemyState.ALERT and self.lost_time >= profile.lose_sight_time * 0.5:
            self._investigate()
        elif self.state is EnemyState.HOSTILE and self.lost_time >= profile.lose_sight_time:
            self._investigate()
        elif (
            context is not None and context.sprinting
            and self.state in (EnemyState.IDLE, EnemyState.PATROL, EnemyState.RETURN)
            and self.cooldown <= 0
        ):
            self.hear(player_center, profile.hearing_range * (2.0 if cursed and profile.cursed_sense else 1.0))

    def _behave(self, dt: float, player_rect: pygame.Rect) -> pygame.Vector2 | None:
        self.state_time += dt
        profile = self.profile
        state = self.state
        if self.awakening > 0:
            self.direction = direction_towards(pygame.Vector2(player_rect.center) - self.center)
            return None
        if state is EnemyState.IDLE or state is EnemyState.DEFEATED:
            return None
        if state is EnemyState.PATROL:
            return self._patrol(dt)
        if self._stuck_time >= self.STUCK_GIVE_UP_SECONDS:
            self._stuck_time = 0.0
            if state is EnemyState.HOSTILE:
                self._investigate()
                return None
            if state is EnemyState.INVESTIGATE:
                self._return_home()
                return None
            if state is EnemyState.RETURN:
                delta = self.spawn_anchor - self.center
                sideways = pygame.Vector2(-delta.y, delta.x)
                sideways = sideways.normalize() * 56 if sideways.length() else pygame.Vector2(56, 0)
                self._detour_sign = -self._detour_sign if self._detour is not None else 1.0
                self._detour = self.center + sideways * self._detour_sign
                self._detour_time = 1.0
        if state is EnemyState.INVESTIGATE:
            target = self.investigate_position or self.spawn_anchor
            if self.center.distance_to(target) < 8:
                self.search_time += dt
                self.direction = ("down", "left", "up", "right")[
                    int(self.search_time / self.LOOK_AROUND_SECONDS) % 4
                ]
                if self.search_time >= profile.memory_time:
                    self._return_home()
                return None
            return target
        if state is EnemyState.ALERT:
            self.direction = direction_towards(pygame.Vector2(player_rect.center) - self.center)
            return None
        if state is EnemyState.HOSTILE:
            target = self.last_known_position
            if target is None:
                return None
            if profile.chase_range > 0 and self.center.distance_to(self.spawn_anchor) > profile.chase_range:
                self._return_home()
                return None
            if self.has_line_of_sight:
                if self.center.distance_to(player_rect.center) <= self.preferred_range:
                    self.engage_time += dt
                    self.direction = direction_towards(pygame.Vector2(player_rect.center) - self.center)
                    return None
                self.engage_time = 0.0
                return pygame.Vector2(player_rect.center)
            self.engage_time = 0.0
            if self.center.distance_to(target) < 8:
                self.search_time += dt
                if self.search_time >= profile.memory_time:
                    self._return_home()
                return None
            return target
        if state is EnemyState.RETURN:
            if self._detour_time > 0:
                self._detour_time -= dt
                return self._detour
            if self.center.distance_to(self.spawn_anchor) < 6:
                self._enter(EnemyState.PATROL if profile.patrol_radius > 0 and not profile.guardian else EnemyState.IDLE)
                return None
            return self.spawn_anchor
        return None

    def _patrol(self, dt: float) -> pygame.Vector2 | None:
        if not self._patrol_waypoints:
            return None
        if self._patrol_wait > 0:
            self._patrol_wait -= dt
            return None
        waypoint = self._patrol_waypoints[self._patrol_index]
        if self.center.distance_to(waypoint) < 6 or self._stuck_time > 4.0:
            self._patrol_index = (self._patrol_index + 1) % len(self._patrol_waypoints)
            self._patrol_wait = self.profile.patrol_pause
            self._stuck_time = 0.0
            return None
        return waypoint

    def _move_axis(self, amount: float, axis: int, obstacles: list[pygame.Rect]) -> None:
        if not amount:
            return
        exact = amount + self._move_remainder[axis]
        whole = round(exact)
        self._move_remainder[axis] = exact - whole
        if not whole:
            return
        self.rect[axis] += whole
        for obstacle in obstacles:
            if obstacle is self.rect or not self.rect.colliderect(obstacle):
                continue
            if axis == 0:
                self.rect.right = obstacle.left if whole > 0 else obstacle.right
            elif whole > 0:
                self.rect.bottom = obstacle.top
            else:
                self.rect.top = obstacle.bottom
        self.sprite_position = (self.rect.x - 4, self.rect.y - 23)

    def place_at(self, x: int, y: int) -> None:
        self.rect.topleft = (x + 4, y + 23)
        self.sprite_position = (x, y)
        self.interaction_area = pygame.Rect(x - 26, y - 10, 84, 66)
        self._move_remainder = [0.0, 0.0]
        self.state = EnemyState.IDLE
        if self.profile.patrol_radius > 0 and not self.profile.guardian:
            self.state = EnemyState.PATROL
        self.state_time = 0.0
        self.sight_time = 0.0
        self.lost_time = 0.0
        self.search_time = 0.0
        self.cooldown = 0.0
        self.last_known_position = None
        self.investigate_position = None
        self.has_line_of_sight = False
        self.engage_time = 0.0
        self.awakening = 0.0
        self.awakened = not self.profile.guardian
        self.alert_sound = None
        self.shout_pending = False
        self._detour = None
        self._detour_time = 0.0
        self._detour_sign = 1.0
        self._patrol_index = 0
        self._patrol_wait = 0.0
        self._stuck_time = 0.0

    def current_phase(self) -> BossPhase | None:
        if self.archetype_id is None:
            return None
        return attack_for_phase(ARCHETYPES[self.archetype_id], self.phases, self.health)

    def current_attack(self) -> AttackDefinition:
        phase = self.current_phase()
        if phase is not None:
            return phase.attack
        if self.archetype_id is not None:
            return ARCHETYPES[self.archetype_id].attack
        return self.attack_definition

    def to_dict(self) -> dict:
        return {
            "health": self.health,
            "x": self.sprite_position[0],
            "y": self.sprite_position[1],
            "reward_granted": self.reward_granted,
            "defeated": self.health <= 0,
        }

    def restore(self, data: dict) -> None:
        self.health = max(0, int(data.get("health", self.max_health)))
        self.place_at(int(data.get("x", self.sprite_position[0])), int(data.get("y", self.sprite_position[1])))
        self.reward_granted = bool(data.get("reward_granted", False))
        self.death_animation_finished = self.health <= 0
        if self.health <= 0:
            self.set_animation("death")

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        x = self.sprite_position[0] - round(camera.x)
        y = self.sprite_position[1] - round(camera.y)
        draw_ground_shadow(surface, (x + 1, y + 39, 28, 7), opacity=54)
        frame_duration = self.ANIMATION_SECONDS[self.animation]
        frame_count = 3 if self.sprite_key in _ILLUSTRATED_SPRITE_KEYS else 4
        frame = min(frame_count - 1, int(self.animation_time / frame_duration))
        if self.animation not in ("hurt", "death"):
            frame = int(self.animation_time / frame_duration) % frame_count
        poses = ()
        if self.sprite_key in _BOSS_SPRITES:
            # Guardians remain imposing, but share the same grounded pixel scale
            # as Akihiro instead of rendering at the raw illustration dimensions.
            poses = _boss_combat_frames(self.sprite_key, self.sprite_scale * 0.84)
            sprite = (
                poses[_COMBAT_POSE_FRAMES.get(self.animation, 0)]
                if poses else _boss_sprite(self.sprite_key, self.sprite_scale * 0.84)
            )
            hover = 0 if self.animation == "death" else round(math.sin(self.animation_time * 1.7))
        elif self.sprite_key in ENEMY_IDS:
            sprite = common_enemy_frame(self.sprite_key, self.direction, frame)
            sprite = pygame.transform.scale(sprite, (
                max(1, round(sprite.get_width() * self.sprite_scale * 0.76)),
                max(1, round(sprite.get_height() * self.sprite_scale * 0.76)),
            ))
            hover = round(1.5 * math.sin(self.animation_time * 2.2))
        elif self.sprite_key in PACK_ENEMY_IDS:
            sprite = pack_enemy_frame(self.sprite_key, self.animation, self.direction, frame)
            sprite = pygame.transform.scale(sprite, (
                max(1, round(sprite.get_width() * self.sprite_scale * 0.92)),
                max(1, round(sprite.get_height() * self.sprite_scale * 0.92)),
            ))
            hover = round(1.5 * math.sin(self.animation_time * 2.2))
        else:
            sprite = wraith_animation_frame(self.animation, self.direction, frame)
            sprite = pygame.transform.scale(sprite, (
                max(1, round(sprite.get_width() * self.sprite_scale * 0.76)),
                max(1, round(sprite.get_height() * self.sprite_scale * 0.76)),
            ))
            hover = round(1.5 * math.sin(self.animation_time * 2.2))
        if self.animation == "hurt" and int(self.animation_time * 12) % 2 == 0:
            sprite = sprite.copy()
            sprite.fill((255, 150, 130, 80), special_flags=pygame.BLEND_RGBA_ADD)
        elif self.animation == "death":
            if not poses:
                # A guardian standing on its own collapse pose stays upright as
                # it fades; the single illustration still has to tumble over.
                sprite = pygame.transform.rotate(sprite, min(85, self.animation_time * 45))
            else:
                sprite = sprite.copy()
            sprite.set_alpha(max(0, 255 - int(self.animation_time * self.DEATH_FADE_PER_SECOND)))
        if self.profile.guardian and self.health > 0:
            self._draw_guardian_aura(surface, x, y)
        self._sprite_height = sprite.get_height()
        surface.blit(sprite, (x + 24 - sprite.get_width() // 2, y + 36 - sprite.get_height() - hover))

    def _draw_guardian_aura(self, surface: pygame.Surface, x: int, y: int) -> None:
        """Dormant seal ring and the expanding wake-up flash for guardians."""
        if self.awakening > 0:
            progress = 1.0 - self.awakening / GUARDIAN_AWAKENING_SECONDS
            radius = round(12 + progress * 72)
            shade = round(255 - progress * 120)
            color = (min(255, shade), round(shade * 0.72), 255)
            pygame.draw.circle(surface, color, (x + 24, y + 36), radius, 2)
            pygame.draw.circle(surface, (70, 40, 92), (x + 24, y + 36), max(1, radius - 4), 1)
        elif not self.awakened:
            pulse = 0.5 + 0.5 * math.sin(self.animation_time * 1.3)
            ring = pygame.Rect(x + 24 - 26, y + 36 - 8, 52, 16)
            pygame.draw.ellipse(surface, (38, 30, 48), ring, 2)
            pygame.draw.ellipse(
                surface,
                (round(62 + 30 * pulse), round(50 + 18 * pulse), round(78 + 34 * pulse)),
                ring.inflate(-10, -4),
                1,
            )

    @property
    def indicator(self) -> tuple[str, float] | None:
        """State glyph and 0-1 progress shown above the enemy, if any."""
        if self.health <= 0 or self.speed <= 0 or self.awakening > 0:
            return None
        if self.state is EnemyState.ALERT:
            return "?", min(1.0, self.sight_time / max(0.01, self.profile.detection_delay))
        if self.state is EnemyState.INVESTIGATE:
            return "?", 0.0
        if self.state is EnemyState.HOSTILE:
            return "!", 1.0
        return None

    def draw_indicator(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        shown = self.indicator
        if shown is None or not pygame.font.get_init():
            return
        glyph, progress = shown
        hostile = glyph == "!"
        investigating = self.state is EnemyState.INVESTIGATE
        x = self.sprite_position[0] - round(camera.x) + 24
        top = self.sprite_position[1] - round(camera.y) + 36 - self._sprite_height
        y = top - 22 + round(math.sin(self.animation_time * 4.0) * 2)
        size = 18 if not investigating else 14
        panel = pygame.Rect(x - size // 2, y - size // 2, size, size)
        fill = (26, 10, 13) if hostile else (16, 15, 20)
        border = (204, 78, 68) if hostile else (148, 120, 78)
        pygame.draw.rect(surface, fill, panel, border_radius=3)
        pygame.draw.rect(surface, border, panel, 1, border_radius=3)
        color = (232, 96, 82) if hostile else (226, 178, 96) if progress else (178, 150, 104)
        if hostile:
            flash = self.engage_time > 0 and int(self.animation_time * 8) % 2 == 0
            color = (255, 176, 150) if flash else color
        image = _indicator_glyph(glyph, color)
        surface.blit(image, (panel.centerx - image.get_width() // 2, panel.centery - image.get_height() // 2))
        if self.state is EnemyState.ALERT and progress > 0:
            pygame.draw.arc(surface, (240, 200, 120), panel.inflate(8, 8), math.pi / 2, math.pi / 2 - math.tau * progress, 2)

    @property
    def health(self) -> int:
        return self.vitality.current

    @health.setter
    def health(self, value: int) -> None:
        self.vitality.current = max(0, min(self.vitality.maximum, value))

    @property
    def max_health(self) -> int:
        return self.vitality.maximum

    @max_health.setter
    def max_health(self, value: int) -> None:
        self.vitality.maximum = value
        self.vitality.current = min(self.vitality.current, value)
