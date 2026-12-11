# ONIKAGE: The Curse of Five Masks

A traditional top-down 2D pixel-art samurai adventure built with **Python 3.13** and **Pygame 2.6**.

Play as Akihiro, a wandering samurai crossing six haunted regions of a cursed Japan. Defeat each
region's guardian to claim one of five cursed masks, master their abilities, uncover 90 authored
quests, and choose how the story ends.

![Kagehama Village](Onikage/evidence/region_kagehama_village.png)

> The game source, assets, tests and detailed documentation live in the [`Onikage/`](Onikage/)
> folder. This page is the project overview; see [`Onikage/README.md`](Onikage/README.md) for the
> full controls, build and verification notes.

## Quick start

```powershell
cd Onikage
py -3.13 -m pip install pygame==2.6.1
py -3.13 main.py
```

Pygame is the only runtime dependency. Saves are written to `%USERPROFILE%\.onikage\save.json`.

## Controls

| Key | Action |
| --- | --- |
| **WASD** / **Arrows** | Move |
| **Shift** | Sprint |
| **Left mouse** | Light attack (three-hit combo) |
| **Right mouse** | Heavy attack |
| **E** | Interact (`[E] TALK`, `READ`, `PRAY`, `PICK UP`, `TRAVEL`, `CHOOSE`) |
| **C** | Engage a nearby enemy |
| **1–4** / **wheel** | Select / cycle weapons |
| **V** | Switch masks |
| **Q** | Use mask ability (hold/release for Wrath) |
| **U** | Upgrade the equipped mask |
| **R** | Eat a travel ration (heal 35%, outside combat) |
| **I** / **J** | Inventory / Quest journal |
| **F11** | Toggle fullscreen |

## Features

- **Six regions** — Kagehama Village, the Burning Village, the Drowned Temple, the Whispering
  Cedar Forest, Fallen Kurogane Castle, and the Realm Between Worlds, each with its own pack-cut
  terrain, props, music and ambience.
- **Five cursed masks** — Wrath (Ashen Oni), Grief (Weeping Bride), Fear (Hollow Stalker),
  Pride (Fallen Shogun) and Deception (Nameless One), each with a unique ability, passive and
  three upgrade levels.
- **Four weapons** — Katana at start; the Yari through exploration, Dual Blades from the shrine
  quest, and the Odachi from the wraith encounter.
- **Real-time one-versus-one combat** with light/heavy combos, counters, mask abilities, and
  enemy awareness (sight cones, hearing, investigation, shouts, dormant guardians).
- **90 quests** across 489 stages, experience and levels (cap 20), rations, upgrade seals and lore.
- **Safe respawn & checkpoints** — death returns you to a validated safe spot; shrines set a
  persistent checkpoint per region.
- **Three endings** — Humanity, Curse, and Exile, chosen at the Final Choice screen.
- **Persisted progress** — weapons, masks, upgrades, quest state, regional checkpoints and
  campaign unlocks all save automatically.

## Testing

```powershell
cd Onikage
py -3.13 -m compileall -q onikage tests
py -3.13 -m unittest discover -s tests -q
```

The regression suite covers respawn safety, checkpoint persistence, the HUD, the minimap, combat,
quests, saves, audio and rendering (509 `unittest` tests). See
[`Onikage/EXECUTION_REPORT.md`](Onikage/EXECUTION_REPORT.md) for the per-test-case results and
[`Onikage/PROGRESS_REPORT.md`](Onikage/PROGRESS_REPORT.md) for the development history.

## Building a Windows executable

Players do not need Python once the game is frozen with PyInstaller (a build-time tool only).
See [`Onikage/README.md`](Onikage/README.md#building-a-windows-executable) for the full command and
packaging notes.

## Credits & licenses

- Bundled **DotGothic16** font — SIL Open Font License ([`Onikage/onikage/assets/fonts/OFL.txt`](Onikage/onikage/assets/fonts/OFL.txt)).
- Music, ambience and effects from supplied free packs; the music requires the credit
  **"Free Music : MOMIZizm MUSiC"** (shown on the in-game Extras screen). Details in
  [`Onikage/onikage/art/audio/LICENSES.md`](Onikage/onikage/art/audio/LICENSES.md).
- All character, enemy, tile and UI art is composed from the supplied asset packs.

## Visual direction

ONIKAGE uses a traditional 2D top-down perspective — procedural pixel art combined with supplied
directional sprite sheets, guardian illustrations and regional terrain atlases. Buildings keep
full-width foundations, ground-Y depth sorting and foreground occlusion; no isometric projection.