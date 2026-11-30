"""In-game playtest overlay (pygame).

Shows live audit data on top of the game and lets the tester flag problems
without leaving the game:

    F3  show / hide the overlay
    F4  flag "something felt wrong here" (logged as a minor issue with the
        current region; add detail to the log or report afterwards)
    F6  switch time counting between MAIN and SIDE content

None of these keys are used by the existing controls (WASD, E, C, I, J, F11,
Escape). Change the key arguments if you want others.

Wiring (in the game loop):

    overlay = PlaytestOverlay(tracker, font=ui_font)
    ...
    for event in pygame.event.get():
        if overlay.handle_event(event):
            continue                      # key was an overlay key
        ...existing event handling...
    ...
    overlay.draw(screen)                  # last thing drawn each frame
"""

from __future__ import annotations

from typing import Optional

import pygame

from onikage.playtest import CATEGORIES, MAIN, PlaytestTracker

PANEL_BG = (12, 14, 20, 200)
TEXT = (230, 230, 235)
DIM = (150, 155, 165)
WARN = (255, 190, 90)
BAD = (255, 110, 110)
GOOD = (130, 220, 150)


def _hms(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


class PlaytestOverlay:
    def __init__(
        self,
        tracker: PlaytestTracker,
        font: Optional[pygame.font.Font] = None,
        toggle_key: int = pygame.K_F3,
        flag_key: int = pygame.K_F4,
        category_key: int = pygame.K_F6,
        visible: bool = True,
        margin: int = 8,
        guardian_total: Optional[int] = None,
    ) -> None:
        self.tracker = tracker
        self._font = font
        self.toggle_key = toggle_key
        self.flag_key = flag_key
        self.category_key = category_key
        self.visible = visible
        self.margin = margin
        self.guardian_total = guardian_total
        self.flags_this_session = 0
        self._toast: Optional[tuple[str, float]] = None
        self._toast_until = 0.0

    # ----------------------------------------------------------------- input

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Return True when the event was an overlay key (and was consumed)."""
        if event.type != pygame.KEYDOWN:
            return False
        if event.key == self.toggle_key:
            self.visible = not self.visible
            return True
        if event.key == self.flag_key:
            self.tracker.add_issue("minor", "Flagged by tester (F4) - needs a closer look")
            self.flags_this_session += 1
            self._show_toast("Flagged for review")
            return True
        if event.key == self.category_key:
            current = self.tracker.category
            nxt = CATEGORIES[(CATEGORIES.index(current) + 1) % len(CATEGORIES)]
            self.tracker.set_category(nxt)
            self._show_toast(f"Counting time as {nxt.upper()}")
            return True
        return False

    def _show_toast(self, text: str, seconds: float = 2.0) -> None:
        self._toast = (text, seconds)
        self._toast_until = pygame.time.get_ticks() + seconds * 1000

    # ------------------------------------------------------------------ draw

    def _get_font(self) -> pygame.font.Font:
        if self._font is None:
            self._font = pygame.font.Font(None, 22)
        return self._font

    def lines(self) -> list[tuple[str, tuple[int, int, int]]]:
        """The overlay text; separate from drawing so it can be tested."""
        data = self.tracker.data
        main_s = data["seconds"][MAIN]
        side_s = data["seconds"]["side"]
        total_s = main_s + side_s
        target = data["targets"].get("total_hours")
        category = self.tracker.category
        region = self.tracker.region or "-"
        deaths = len(data["deaths"])
        saves = [s for s in data["saves"] if s["action"] == "save"]
        loads = [s for s in data["saves"] if s["action"] == "load"]
        failed = sum(1 for s in data["saves"] if not s["ok"])
        defeated = sum(1 for g in data["guardians"].values() if g["defeats"])
        out: list[tuple[str, tuple[int, int, int]]] = [
            (f"PLAYTEST  region: {region}", TEXT),
            (f"counting: {category.upper()}   main {_hms(main_s)}   side {_hms(side_s)}", TEXT),
        ]
        if target:
            ratio = total_s / (target * 3600)
            colour = GOOD if ratio >= 1 else DIM
            out.append((f"total {_hms(total_s)} / target {target:g}h ({ratio * 100:.0f}%)", colour))
        else:
            out.append((f"total {_hms(total_s)}", TEXT))
        out.append((f"guardians beaten: {defeated}"
             + (f"/{self.guardian_total}" if self.guardian_total else ""), TEXT))
        out.append((f"deaths: {deaths}   issues: {len(data['issues'])}", WARN if deaths else DIM))
        out.append(
            (f"saves ok: {sum(1 for s in saves if s['ok'])}   loads ok: "
             f"{sum(1 for s in loads if s['ok'])}   failed: {failed}",
             BAD if failed else DIM)
        )
        out.append((f"endings: {len(data['endings'])}", DIM))
        out.append(("F3 hide   F4 flag   F6 main/side", DIM))
        return out

    def draw(self, surface: pygame.Surface) -> None:
        if not self.visible and not self._toast:
            return
        font = self._get_font()
        if self.visible:
            lines = self.lines()
            rendered = [font.render(text, True, colour) for text, colour in lines]
            width = max(r.get_width() for r in rendered) + self.margin * 2
            line_h = font.get_linesize()
            height = line_h * len(rendered) + self.margin * 2
            panel = pygame.Surface((width, height), pygame.SRCALPHA)
            panel.fill(PANEL_BG)
            y = self.margin
            for r in rendered:
                panel.blit(r, (self.margin, y))
                y += line_h
            surface.blit(panel, (self.margin, self.margin))
        if self._toast:
            if pygame.time.get_ticks() > self._toast_until:
                self._toast = None
            else:
                text = font.render(self._toast[0], True, WARN)
                x = (surface.get_width() - text.get_width()) // 2
                surface.blit(text, (x, surface.get_height() - text.get_height() - 24))