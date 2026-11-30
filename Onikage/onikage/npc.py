import pygame

from onikage.art.characters.npc_sprites import NPC_IDS, npc_frame


class NPC:
    """A village character with a name, dialogue, supplied sprite, and collision body."""

    SIZE = (24, 36)

    def __init__(self, x: int, y: int, name: str, lines: tuple[str, ...]) -> None:
        self.position = (x, y)
        self.name = name
        self.lines = lines
        identity = name.split(",", 1)[0].split("'", 1)[0].strip().lower()
        self.sprite_id = identity if identity in NPC_IDS else "hana"
        self.direction = "down"
        self.rect = pygame.Rect(x + 4, y + 22, 16, 14)
        self.interaction_area = pygame.Rect(x - 24, y - 10, 72, 64)

    def draw(self, surface: pygame.Surface, camera: pygame.Vector2) -> None:
        x = self.position[0] - round(camera.x)
        y = self.position[1] - round(camera.y)
        sprite = npc_frame(self.sprite_id, self.direction, 0)
        pygame.draw.ellipse(surface, (17, 20, 20), (x + 2, y + 29, 21, 7))
        surface.blit(sprite, (x + 12 - sprite.get_width() // 2, y + 36 - sprite.get_height()))
        marker_y = y - 20
        pygame.draw.circle(surface, (18, 19, 20), (x + 12, marker_y), 7)
        pygame.draw.circle(surface, (213, 173, 101), (x + 12, marker_y), 5)
        pygame.draw.rect(surface, (46, 35, 29), (x + 11, marker_y - 3, 2, 5))
        pygame.draw.rect(surface, (46, 35, 29), (x + 11, marker_y + 3, 2, 1))
