# ONIKAGE: The Curse of the Fallen Samurai

A traditional top-down 2D pixel-art samurai adventure built with Python 3.13 and Pygame 2.6.

## Run

Install Pygame, then start the game from this folder:

```powershell
py -3.13 -m pip install pygame==2.6.1
py -3.13 main.py
```

## Controls

- **WASD** or **Arrow keys**: Move
- **Shift**: Sprint
- **E**: Interact; nearby targets show prompts such as `[E] TALK`, `[E] READ`, `[E] PRAY`, `[E] PICK UP`, `[E] TRAVEL`, and `[E] CHOOSE`
- **Left mouse button**: Light attack (three-hit combo)
- **Right mouse button**: Heavy attack (committed strike)
- **1–4** or **mouse wheel**: Select/cycle owned weapons
- **V**: Switch between acquired masks
- **Q**: Use the equipped mask ability (hold/release for Wrath)
- **U**: Upgrade the equipped mask when an upgrade seal is available
- **C**: Engage a nearby enemy in exploration; this key is ignored on the Final Choice screen
- **Left/Right or A/D** and **1–3**: Select an ending on the Final Choice screen
- **Enter**, **E**, or **Space**: Confirm the selected ending
- **Escape**: Back out before confirming, or return to the menu after viewing an ending
- **I**: Inventory
- **J**: Quest journal
- **F11**: Toggle fullscreen

Akihiro starts with the Katana. The Yari is found through village exploration, Dual Blades are earned by completing the existing shrine quest, and the Odachi is awarded for defeating the existing wraith encounter. Weapon unlocks and the equipped weapon are saved automatically.

Cursed Masks are awarded by defeating their regional guardians: Wrath from the Ashen Oni, Grief from the Weeping Bride, Fear from the Hollow Stalker, Pride from the Fallen Shogun, and Deception from the Nameless One. Mask energy, upgrades, ownership, equipment, and campaign progression are saved automatically.

See [PROGRESS_REPORT.md](PROGRESS_REPORT.md) for gameplay details and project status.

## Asset licenses

The bundled DotGothic16 font is licensed under the SIL Open Font License; see
[`onikage/assets/fonts/OFL.txt`](onikage/assets/fonts/OFL.txt).
The selected Kenney RPG Audio effects are CC0; see
[`onikage/assets/audio/LICENSE.txt`](onikage/assets/audio/LICENSE.txt).


## Visual direction

ONIKAGE uses a traditional 2D top-down perspective. The current presentation combines procedural pixel art with bundled directional and guardian sprite sheets plus regional terrain atlases. External sprite sheets can still be integrated after their tile size, palette, and license are checked.


## Campaign overview

All five guardian regions are connected to the campaign. Completing the Kagehama shrine quest opens the eastern scorched-pass gate to the Burning Village; successive guardian victories unlock the Drowned Temple, Whispering Cedar Forest, Fallen Kurogane Castle, and Realm Between Worlds. Each region has a return route and persistent guardian-defeat state.

The final guardian opens a dedicated Final Choice screen for the Humanity, Curse, and Exile endings. Selecting a card only previews the choice; use the confirmation button or Enter/E/Space to commit it. The victory is saved before this screen opens, so Continue restores an unfinished final decision. You can also back out and reopen the choice at the Nameless One's altar with `[E] CHOOSE`. A confirmed ending and its epilogue are saved, and the result screen reports whether the save succeeded.

The Ashen Oni has a dedicated sprite and a two-phase encounter. Automated regression checks pass, while full end-to-end runtime playtesting remains ongoing.
