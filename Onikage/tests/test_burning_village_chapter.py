import os
import pygame
import pytest

from onikage.burning_village import BurningVillageWorld
from onikage.village import VillageWorld


@pytest.fixture(scope="module", autouse=True)
def init_pygame():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()


def test_burning_village_inherits_from_village_world():
    world = BurningVillageWorld()
    assert isinstance(world, VillageWorld)
    assert world.REGION_ID == "burning_village"
    assert world.ENTRY_POINT == (150, 580)
    assert world.PASS_GATE_ANCHOR == (1696, 700)
    assert len(world.HOUSE_SPRITES) == 4


def test_burning_village_wraith_and_obstacles():
    world = BurningVillageWorld()
    assert world.wraith.name == "Ashen Oni"
    assert world.wraith.vitality.maximum == 190
    assert world.wraith.health == 190
    assert world.wraith.attack_power == 19
    assert world.wraith.experience_reward == 120
    assert len(world.fire_pits) == 3
    assert len(world.trees) == 0
    assert len(world._embers) == 42
    for pit in world.fire_pits:
        assert any(obs == pit for obs in world.obstacles)


def test_burning_village_road_and_return_gate():
    world = BurningVillageWorld()
    assert world._is_road(10, 19) is True
    assert world._is_road(0, 0) is False
    assert world.is_at_return_gate(world.RETURN_GATE.center) is True
    assert world.is_at_return_gate((1000, 1000)) is False


def test_burning_village_update_and_draw():
    world = BurningVillageWorld()
    world.update(0.016)
    surface = pygame.Surface((640, 360))
    camera = pygame.Vector2(0, 0)
    world.draw(surface, camera)
    assert surface.get_size() == (640, 360)