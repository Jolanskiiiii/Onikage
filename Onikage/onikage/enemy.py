import math
from functools import lru_cache
from pathlib import Path

import pygame

from onikage.art.enemies.common_enemy_sprites import ENEMY_IDS, common_enemy_frame
from onikage.art.enemies.pack_enemy_sprites import PACK_ENEMY_IDS, pack_enemy_frame
from onikage.art.enemies.wraith_sprite import wraith_animation_frame
from onikage.art.effects.ground_shadows import draw_ground_shadow
from onikage.combat import ENEMY_ATTACK, AttackDefinition, Health
from onikage.encounters import ARCHETYPES, BossPhase, archetype, attack_for_phase


_BOSS_SPRITES = {
    "ashen_oni": "ashen_oni.png",
    "weeping_bride": "weeping_bride.png",
    "hollow_stalker": "hollow_stalker.png",
    "fallen_shogun": "fallen_shogun.png",
    "nameless_one": "nameless_one.png",
}


@lru_cache(maxsize=16)
def _boss_sprite(filename: str, scale: float) -> pygame.Surface:
    path = Path(__file__).resolve().parent / "art" / "enemies" / filename
    image = pygame.image.load(str(path)).convert_alpha()
    size = (round(image.get_width() * scale), round(image.get_height() * scale))
    return pygame.transform.scale(image, size)


class Enemy:
    """A hostile world character with patrol, pursuit, combat, and persistent state."""

    ANIMATION_SECONDS = {"idle": 0.42, "walk": 0.16, "attack": 0.105, "hurt": 0.12, "death": 0.22}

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
        self.ai_state = "PATROL"
        self.patrol_time = float(abs(x * 13 + y * 7) % 100)
        self.reward_granted = False
        self.phase_index = 0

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
        )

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
    ) -> None:
        dt = max(0.0, dt)
        self.animation_time += dt
        if self.animation == "death" and self.animation_time >= self.ANIMATION_SECONDS["death"] * 4:
            self.death_animation_finished = True
        if self.health <= 0 or player_rect is None or self.speed <= 0:
            return
        self.patrol_time += dt
        target = self.spawn_anchor + pygame.Vector2(math.sin(self.patrol_time * 0.55) * 28, 0)
        distance_to_player = pygame.Vector2(self.rect.center).distance_to(player_rect.center)
        if distance_to_player <= self.aggro_range:
            self.ai_state = "CHASE"
        elif self.ai_state == "CHASE" and (
            distance_to_player > self.leash_range
            or pygame.Vector2(self.rect.center).distance_to(self.spawn_anchor) > self.leash_range
        ):
            self.ai_state = "RETURN"
        if self.ai_state == "CHASE":
            target = pygame.Vector2(player_rect.center)
            distance = pygame.Vector2(self.rect.center).distance_to(target)
            if distance <= self.preferred_range:
                self.set_animation("idle")
                return
        elif self.ai_state == "RETURN":
            if pygame.Vector2(self.rect.center).distance_to(self.spawn_anchor) < 5:
                self.ai_state = "PATROL"
                self.set_animation("idle")
                return
        delta = target - pygame.Vector2(self.rect.center)
        if delta.length_squared() < 4:
            self.set_animation("idle")
            return
        delta = delta.normalize()
        self.direction = (
            "right" if delta.x > 0.45 else "left" if delta.x < -0.45
            else "down" if delta.y > 0 else "up"
        )
        self._move_axis(delta.x * self.speed * dt, 0, obstacles or [])
        self._move_axis(delta.y * self.speed * dt, 1, obstacles or [])
        self.set_animation("walk", self.direction)
        self.interaction_area.center = (self.rect.centerx, self.rect.centery - 13)

    def _move_axis(self, amount: float, axis: int, obstacles: list[pygame.Rect]) -> None:
        if not amount:
            return
        self.rect[axis] += round(amount)
        for obstacle in obstacles:
            if obstacle is self.rect or not self.rect.colliderect(obstacle):
                continue
            if axis == 0:
                self.rect.right = obstacle.left if amount > 0 else obstacle.right
            elif amount > 0:
                self.rect.bottom = obstacle.top
            else:
                self.rect.top = obstacle.bottom
        self.sprite_position = (self.rect.x - 4, self.rect.y - 23)

    def place_at(self, x: int, y: int) -> None:
        self.rect.topleft = (x + 4, y + 23)
        self.sprite_position = (x, y)
        self.interaction_area = pygame.Rect(x - 26, y - 10, 84, 66)
        self.ai_state = "PATROL"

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
        frame = min(3, int(self.animation_time / frame_duration))
        if self.animation not in ("hurt", "death"):
            frame = int(self.animation_time / frame_duration) % 4
        filename = _BOSS_SPRITES.get(self.sprite_key)
        if filename is not None:
            sprite = _boss_sprite(filename, self.sprite_scale)
            hover = round(math.sin(self.animation_time * 1.7))
        elif self.sprite_key in ENEMY_IDS:
            sprite = common_enemy_frame(self.sprite_key, self.direction, frame)
            if self.sprite_scale != 1.0:
                sprite = pygame.transform.scale(sprite, (
                    round(sprite.get_width() * self.sprite_scale),
                    round(sprite.get_height() * self.sprite_scale),
                ))
            hover = round(1.5 * math.sin(self.animation_time * 2.2))
        elif self.sprite_key in PACK_ENEMY_IDS:
            sprite = pack_enemy_frame(self.sprite_key, self.animation, self.direction, frame)
            if self.sprite_scale != 1.0:
                sprite = pygame.transform.scale(sprite, (
                    round(sprite.get_width() * self.sprite_scale),
                    round(sprite.get_height() * self.sprite_scale),
                ))
            hover = round(1.5 * math.sin(self.animation_time * 2.2))
        else:
            sprite = wraith_animation_frame(self.animation, self.direction, frame)
            if self.sprite_scale != 1.0:
                sprite = pygame.transform.scale(sprite, (
                    round(sprite.get_width() * self.sprite_scale),
                    round(sprite.get_height() * self.sprite_scale),
                ))
            hover = round(1.5 * math.sin(self.animation_time * 2.2))
        if self.animation == "hurt" and int(self.animation_time * 12) % 2 == 0:
            sprite = sprite.copy()
            sprite.fill((255, 150, 130, 80), special_flags=pygame.BLEND_RGBA_ADD)
        elif self.animation == "death":
            sprite = pygame.transform.rotate(sprite, min(85, self.animation_time * 45))
            sprite.set_alpha(max(0, 255 - int(self.animation_time * 180)))
        surface.blit(sprite, (x + 24 - sprite.get_width() // 2, y + 36 - sprite.get_height() - hover))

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
