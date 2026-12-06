import pygame

from onikage.art.characters.player_sprite import player_animation_frame
from onikage.combat import Health
from onikage.masks import MaskManager
from onikage.directions import (
    direction_name,
    interaction_point,
    normalized_direction,
    sprite_direction,
)
from onikage.weapons import WeaponInventory


class Player:
    """The wandering samurai and the player's current RPG statistics."""

    SIZE = (24, 36)
    WALK_SPEED = 170.0
    SPRINT_SPEED = 240.0

    def __init__(self, x: float, y: float) -> None:
        self.position = pygame.Vector2(x, y)
        self.rect = pygame.Rect(round(x), round(y), *self.SIZE)
        self.vitality = Health(100)
        self.mask_manager = MaskManager()
        self.weapon_inventory = WeaponInventory()
        self.stamina = 100.0
        self.max_stamina = 100.0
        self.sprinting = False
        self.level = 1
        self.experience = 0
        self.rations = 3
        self.direction = "down"
        self.walk_time = 0.0
        self.moving = False
        # Set by RealtimeCombat: the swing is held while an attack instance lives,
        # and a landed hit owns the pose for a moment so feedback is not lost when
        # the player is knocked out of the attack on the same frame.
        self.attack_pose = False
        self.hurt_time = 0.0

    def gain_experience(self, amount: int) -> list[dict[str, int]]:
        if amount < 0:
            raise ValueError("Experience cannot be negative.")
        self.experience += amount
        level_ups: list[dict[str, int]] = []
        while self.level < 20:
            threshold = 50 + 25 * (self.level - 1) + 5 * (self.level - 1) ** 2
            if self.experience < threshold:
                break
            self.experience -= threshold
            self.level += 1
            self.vitality.maximum += 10
            self.max_stamina += 5
            self.vitality.heal(max(1, self.vitality.maximum // 4))
            self.stamina = min(self.max_stamina, self.stamina + self.max_stamina // 4)
            level_ups.append({"level": self.level, "health": self.vitality.maximum, "stamina": self.max_stamina})
        if self.level >= 20:
            self.experience = 0
        return level_ups

    def apply_progression(self, level: int, experience: int) -> None:
        level = max(1, min(20, level))
        self.level = 1
        self.experience = 0
        self.vitality.maximum = 100
        self.max_stamina = 100.0
        self.gain_experience(0)
        for _ in range(level - 1):
            self.level += 1
            self.vitality.maximum += 10
            self.max_stamina += 5
        self.experience = max(0, experience)

    def use_ration(self) -> int:
        if self.combat_locked or self.rations <= 0 or self.health >= self.max_health:
            return 0
        self.rations -= 1
        return self.vitality.heal(max(1, round(self.max_health * 0.35)))

    combat_locked = False

    @property
    def outgoing_damage_multiplier(self) -> float:
        return 1.0 + 0.04 * (self.level - 1)

    @property
    def damage_reduction(self) -> float:
        return min(0.40, 0.02 * (self.level - 1))

    @property
    def experience_to_next_level(self) -> int:
        if self.level >= 20:
            return 0
        threshold = 50 + 25 * (self.level - 1) + 5 * (self.level - 1) ** 2
        return max(0, threshold - self.experience)

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        obstacles: list[pygame.Rect],
        movement_locked: bool = False,
    ) -> None:
        move_x = 0 if movement_locked else int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(
            keys[pygame.K_a] or keys[pygame.K_LEFT]
        )
        move_y = 0 if movement_locked else int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(
            keys[pygame.K_w] or keys[pygame.K_UP]
        )
        movement = normalized_direction(float(move_x), float(move_y))
        self.moving = movement.length_squared() > 0
        if movement.length_squared():
            self.direction = direction_name(float(move_x), float(move_y))

        sprinting = (
            keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        ) and self.stamina > 0 and movement.length_squared() > 0
        self.sprinting = sprinting
        if sprinting:
            speed = self.SPRINT_SPEED
            self.stamina = max(0.0, self.stamina - 32.0 * dt)
        else:
            speed = self.WALK_SPEED
            self.stamina = min(self.max_stamina, self.stamina + 19.0 * dt)

        mask = self.mask_manager.mask()
        if mask is not None:
            speed *= mask.passive_effect(self.mask_manager.level()).move_speed_multiplier

        distance = movement * speed * dt
        self._move_axis(distance.x, 0, obstacles)
        self._move_axis(distance.y, 1, obstacles)
        if self.moving:
            self.walk_time += dt
        else:
            self.walk_time = 0.0
        self.hurt_time = max(0.0, self.hurt_time - dt)

    def animation(self) -> str:
        """The atlas row the world renderer should show, worst state first."""
        if self.health <= 0:
            return "death"
        if self.hurt_time > 0:
            return "hurt"
        if self.attack_pose:
            return "attack"
        return "walk" if self.moving else "idle"

    def _move_axis(
        self,
        amount: float,
        axis: int,
        obstacles: list[pygame.Rect],
    ) -> None:
        if amount == 0:
            return

        self.position[axis] += amount
        self.rect.topleft = (round(self.position.x), round(self.position.y))
        for obstacle in obstacles:
            if self.rect.colliderect(obstacle):
                if axis == 0:
                    if amount > 0:
                        self.rect.right = obstacle.left
                    else:
                        self.rect.left = obstacle.right
                    self.position.x = self.rect.x
                else:
                    if amount > 0:
                        self.rect.bottom = obstacle.top
                    else:
                        self.rect.top = obstacle.bottom
                    self.position.y = self.rect.y

    def draw(self, surface: pygame.Surface, screen_position: tuple[int, int]) -> None:
        x, y = screen_position
        # The sprite is larger than the collision body. Keep its feet anchored
        # to the same ground position so collision and depth sorting stay stable.
        animation = self.animation()
        if animation == "walk" and int(self.walk_time * 7) % 2:
            animation = "idle"
        pygame.draw.ellipse(surface, (13, 16, 17), (x - 1, y + 29, 26, 7))
        surface.blit(
            player_animation_frame(animation, sprite_direction(self.direction)),
            (x - 12, y - 28),
        )

    @property
    def ground_position(self) -> pygame.Vector2:
        """The player's collision and interaction point on the ground plane."""
        return pygame.Vector2(self.rect.centerx, self.rect.bottom)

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

    def interaction_point(self) -> tuple[int, int]:
        point = interaction_point(self.ground_position, self.direction, 32.0)
        return round(point.x), round(point.y)
