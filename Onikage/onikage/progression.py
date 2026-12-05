"""Pygame-independent character levels and quest reward application."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from onikage.campaign import LORE_FRAGMENTS
from onikage.quests import QuestReward


# Keep this module independent of weapons.py, whose combat definitions import
# Pygame.  These are the stable values accepted by WeaponType/WeaponInventory.
_WEAPON_IDS = frozenset({"katana", "dual_blades", "yari", "odachi"})


def _positive_integer(value: int, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive integer.")
    return value


def _nonnegative_integer(value: int, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer.")
    return value


def experience_for_level(level: int) -> int:
    """Return the experience needed to advance *from* this level."""
    _positive_integer(level, "Level")
    return 50 + 25 * (level - 1) + 5 * (level - 1) ** 2


def max_health_for_level(level: int) -> int:
    _positive_integer(level, "Level")
    return 100 + 10 * (level - 1)


def max_stamina_for_level(level: int) -> int:
    _positive_integer(level, "Level")
    return 100 + 5 * (level - 1)


def outgoing_damage_multiplier(level: int) -> float:
    _positive_integer(level, "Level")
    return 1 + 0.04 * (level - 1)


def damage_reduction(level: int) -> float:
    _positive_integer(level, "Level")
    return min(0.40, 0.02 * (level - 1))


def experience_to_next_level(level: int, experience: int) -> int:
    """Return remaining level-local XP, or zero at the level cap."""
    _positive_integer(level, "Level")
    _nonnegative_integer(experience, "Experience")
    if level >= PlayerProgression.LEVEL_CAP:
        return 0
    return max(0, experience_for_level(level) - experience)


@dataclass
class PlayerProgression:
    """Level-local experience and derived combat statistics.

    Experience is residual progress toward the next level, not a lifetime
    total.  Reaching level 20 discards surplus XP because no further threshold
    exists.
    """

    LEVEL_CAP = 20

    level: int = 1
    experience: int = 0
    rations: int = 0

    def __post_init__(self) -> None:
        _positive_integer(self.level, "Level")
        if self.level > self.LEVEL_CAP:
            raise ValueError(f"Level cannot exceed {self.LEVEL_CAP}.")
        _nonnegative_integer(self.experience, "Experience")
        _nonnegative_integer(self.rations, "Rations")

    @property
    def max_health(self) -> int:
        return max_health_for_level(self.level)

    @property
    def max_stamina(self) -> int:
        return max_stamina_for_level(self.level)

    @property
    def outgoing_damage_multiplier(self) -> float:
        return outgoing_damage_multiplier(self.level)

    @property
    def damage_reduction(self) -> float:
        return damage_reduction(self.level)

    @property
    def experience_to_next_level(self) -> int:
        return experience_to_next_level(self.level, self.experience)

    def gain_experience(self, amount: int) -> list[dict[str, int]]:
        """Add XP and return one summary dictionary for every level gained."""
        _nonnegative_integer(amount, "Experience")
        level_ups: list[dict[str, int]] = []
        if self.level >= self.LEVEL_CAP:
            self.experience = 0
            return level_ups

        self.experience += amount
        while self.level < self.LEVEL_CAP and self.experience >= experience_for_level(self.level):
            self.experience -= experience_for_level(self.level)
            self.level += 1
            level_ups.append({
                "level": self.level,
                "max_health": self.max_health,
                "max_stamina": self.max_stamina,
            })
        if self.level >= self.LEVEL_CAP:
            self.experience = 0
        return level_ups


def _progression_for(player: Any) -> PlayerProgression:
    if isinstance(player, PlayerProgression):
        return player
    if not hasattr(player, "level") or not hasattr(player, "experience"):
        raise ValueError("Player must provide level and experience.")
    return PlayerProgression(player.level, player.experience)


def apply_reward(
    player: Any,
    reward: QuestReward,
    campaign: Any,
    weapon_inventory: Any,
    mask_manager: Any,
) -> list[dict[str, int]]:
    """Apply one turn-in reward and return its level-up summaries.

    This function deliberately has no awarded-quest registry: the caller owns
    one-time turn-in enforcement.  Inventory and campaign APIs remain
    idempotent for weapons and lore, while repeatable rewards are granted on
    every call.
    """
    if reward.weapon is not None:
        if not isinstance(reward.weapon, str) or reward.weapon not in _WEAPON_IDS:
            raise ValueError(f"Unknown weapon '{reward.weapon}'.")
    if reward.lore is not None:
        if not isinstance(reward.lore, str) or reward.lore not in LORE_FRAGMENTS:
            raise ValueError(f"Unknown lore fragment '{reward.lore}'.")

    progression = _progression_for(player)
    if progression is player:
        level_ups = progression.gain_experience(reward.experience)
    else:
        level_ups = progression.gain_experience(reward.experience)
        player.level = progression.level
        player.experience = progression.experience
        if level_ups:
            player.max_health = progression.max_health
            player.max_stamina = progression.max_stamina
            if hasattr(player, "vitality"):
                player.vitality.heal(max(1, progression.max_health // 4))
            else:
                player.health = min(
                    progression.max_health,
                    getattr(player, "health", progression.max_health) + max(1, progression.max_health // 4),
                )
            if hasattr(player, "stamina"):
                player.stamina = min(
                    progression.max_stamina,
                    getattr(player, "stamina", progression.max_stamina) + progression.max_stamina // 4,
                )

    player.rations = min(999, getattr(player, "rations", 0) + reward.rations)
    mask_manager.grant_upgrade_tokens(reward.upgrade_tokens)
    if reward.weapon is not None:
        weapon_inventory.acquire(reward.weapon)
    if reward.lore is not None:
        campaign.unlock_lore(reward.lore)
    return level_ups
