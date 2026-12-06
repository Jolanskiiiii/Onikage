import pygame

from onikage.art.characters.npc_sprites import PORTRAIT_IDS, portrait_frame
from onikage.art.ui import theme
from onikage.art.ui.panels import hana_portrait


class DialogueSystem:
    """Tracks a conversation one line at a time."""

    def __init__(self) -> None:
        self.speaker = ""
        self.lines: tuple[str, ...] = ()
        self.index = 0
        self.active = False

    def start(self, speaker: str, lines: tuple[str, ...]) -> None:
        if not lines:
            raise ValueError("A conversation must contain at least one line.")
        self.speaker = speaker
        self.lines = lines
        self.index = 0
        self.active = True

    def advance(self) -> bool:
        if not self.active:
            return False
        self.index += 1
        if self.index >= len(self.lines):
            self.active = False
        return self.active

    @property
    def current_line(self) -> str:
        if not self.active:
            return ""
        return self.lines[self.index]

    def draw(
        self,
        surface: pygame.Surface,
        name_font: pygame.font.Font,
        text_font: pygame.font.Font,
        hint_font: pygame.font.Font,
    ) -> None:
        if not self.active:
            return

        # A restrained lacquered dialogue frame leaves the world visible above it.
        box = pygame.Rect(54, 492, 1172, 196)
        theme.panel(surface, box, "dialogue")
        inner = box.inflate(-12, -12)
        pygame.draw.line(
            surface, (74, 59, 43),
            (inner.x + 102, inner.y + 2),
            (inner.x + 102, inner.bottom - 2), 1
        )

        nameplate = pygame.Rect(box.x + 24, box.y - 20, 330, 40)
        theme.panel(surface, nameplate, "main")
        speaker_id = self.speaker.split(",", 1)[0].split("'", 1)[0].strip().lower()
        speaker_label = theme.fit_text(name_font, self.speaker.upper(), nameplate.width - 28)
        name = name_font.render(speaker_label, True, (235, 205, 153))
        surface.blit(name, (nameplate.x + 14, nameplate.y + 7))

        portrait_rect = pygame.Rect(box.x + 22, box.y + 43, 82, 82)
        pygame.draw.rect(surface, (7, 9, 12), portrait_rect)
        pygame.draw.rect(surface, (175, 132, 76), portrait_rect, 1)
        portrait = portrait_frame(speaker_id) if speaker_id in PORTRAIT_IDS else hana_portrait()
        portrait = pygame.transform.scale(portrait, (72, 72))
        surface.blit(portrait, (portrait_rect.x + 5, portrait_rect.y + 5))

        text_left = portrait_rect.right + 24
        text_width = box.right - text_left - 36
        lines = self._wrap(self.current_line, text_font, text_width)
        for index, line in enumerate(lines[:3]):
            if index == 2 and len(lines) > 3:
                line = theme.fit_text(text_font, line, text_width)
            rendered = text_font.render(line, True, (231, 225, 211))
            surface.blit(rendered, (text_left, box.y + 48 + index * 31))

        # Progress marks are informational only; dialogue progression is unchanged.
        progress_y = box.bottom - 31
        pygame.draw.line(
            surface, (70, 59, 48),
            (text_left, progress_y + 2),
            (text_left + max(1, len(self.lines)) * 17, progress_y + 2), 1
        )
        for index in range(len(self.lines)):
            color = (218, 174, 104) if index == self.index else (85, 75, 65)
            pygame.draw.rect(surface, color, (text_left + index * 17, progress_y, 10, 4))

        hint = hint_font.render("E / ENTER  CONTINUE     ESC  CLOSE", True, (177, 157, 126))
        surface.blit(hint, (box.right - hint.get_width() - 24, box.bottom - 29))

    @staticmethod
    def _wrap(
        text: str,
        font: pygame.font.Font,
        max_width: int,
    ) -> list[str]:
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
