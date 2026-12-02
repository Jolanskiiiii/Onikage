# ONIKAGE Main Menu Update

## What changed
- Added `onikage/art/ui/main_menu_background.png`, a standalone title-screen illustration based on the approved menu reference.
- Updated `onikage/main_menu.py` to use the illustration as the main-menu background.
- Kept menu text and controls as live Pygame UI (not baked into the image): New Game, Continue, Settings, Extras, Exit.
- Added a subtle left-side readability scrim, animated drifting petals/embers, and cached lantern glow pulses.
- Updated the window caption to `ONIKAGE: The Curse of the Five Masks`.

## Controls
- Up / Down or W / S: select menu item
- Enter / Space: confirm
- Mouse: hover and click
- Escape: exit from the title menu (or resume if a session is active)

## Run
From this folder:
```powershell
py -3.13 main.py
```

## Notes
- The main-menu illustration is a background asset. The buttons, title, Japanese labels, selection state, settings and extras remain rendered by the game.
- The original procedural menu scene remains available as a fallback if the background image cannot be loaded.
- Fixed covered text (2026-11-30): the subtitle now sits on one line and the button stack starts below it (y=288) in both the five-entry and six-entry (resume) layouts, so no title or subtitle text is obscured.
- The project has not been packaged into an EXE in this update.
