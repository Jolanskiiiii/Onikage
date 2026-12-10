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
- **R**: Use one travel ration outside combat to restore 35% of maximum health
- **C**: Engage a nearby enemy in exploration; this key is ignored on the Final Choice screen
- **Left/Right or A/D** and **1–3**: Select an ending on the Final Choice screen
- **Enter**, **E**, or **Space**: Confirm the selected ending
- **Escape**: Back out before confirming, or return to the menu after viewing an ending
- **I**: Inventory
- **J**: Quest journal
- **F11**: Toggle fullscreen

Akihiro starts with the Katana. The Yari is found through village exploration, Dual Blades are earned by completing the existing shrine quest, and the Odachi is awarded for defeating the existing wraith encounter. Weapon unlocks and the equipped weapon are saved automatically.

Cursed Masks are awarded by defeating their regional guardians: Wrath from the Ashen Oni, Grief from the Weeping Bride, Fear from the Hollow Stalker, Pride from the Fallen Shogun, and Deception from the Nameless One. Mask energy, upgrades, ownership, equipment, and campaign progression are saved automatically.

Combat victories and quest turn-ins grant experience. Each level raises maximum health, stamina, and outgoing damage while improving mitigation, up to level 20. Quest rewards also include one-time rations, upgrade seals, lore, and weapon unlocks.

See [PROGRESS_REPORT.md](PROGRESS_REPORT.md) for gameplay details and project status.

## Building a Windows executable

Players do not need Python once the game is frozen. From this folder:

```powershell
py -3.13 -m pip install pyinstaller
py -3.13 -m PyInstaller --noconfirm --clean --windowed --name ONIKAGE --icon "onikage\art\ui\app_icon.ico" --add-data "onikage;onikage" main.py
```

That writes `dist\ONIKAGE\ONIKAGE.exe` beside its `_internal` data folder (about 80 MB total, 49 MB of which is the bundled art and audio). Ship the whole `ONIKAGE` folder rather than the .exe alone; `dist\ONIKAGE_windows.zip` is the shareable form. Every asset path in the package resolves from `__file__`, so the frozen build finds its tiles, props, fonts and music with no code change, and saves still go to `%USERPROFILE%\.onikage\save.json`.

The mark on the window and the executable is the same artwork: `--icon` bakes `onikage\art\ui\app_icon.ico` into the .exe, and `game.py` hands `app_icon.png` to `pygame.display.set_icon` at startup, so the title bar and the taskbar button carry the oni seal even when the game runs from source. If either file is missing, the window keeps the default icon instead of failing to start.

PyInstaller is a build-time tool only — the game itself still needs nothing but Pygame. The build has to run on Windows to produce a Windows executable. An unsigned .exe can trip SmartScreen on first run (*More info* then *Run anyway*), and antivirus tools are usually louder about `--onefile` builds, which is why this stays a folder build.

## Verification

Run the automated suite from this folder:

```powershell
py -3.13 -m compileall -q onikage tests
py -3.13 -m unittest discover -s tests -q
```

The expanded campaign currently passes compilation and all 435 regression tests. Headless checks also cover regional rendering, supplied sprites, quest UI, save migration, a clear full village settlement after legacy-save relocation, fixed quest-stage enemy activation with a small always-visible Kagehama ambience set, all 785 quest-site/enemy targets, spawn clearance, optional-boss phase transitions, pack-style main menu rendering (five reference entries plus an Extras panel, on either the illustrated or procedural background, with title/subtitle clearance verified), NPC directional animation with corrected sheet row order, and Hana walking on her own delivered 35x54 directional sheet like the other villagers (sub-8 alpha halo keyed off and every row re-anchored to the shared ground line, the loader preferring the grid sheet with her single-pose asset and then the procedural frame as fallbacks), Akihiro's own animation atlas (20 poses: four facings as columns, idle/walk/attack/hurt/death as rows, every row re-anchored to the same ground line and stripped of the flecks that floated beside two poses, with the swing held by the live attack instance and a landed hit owning the flinch pose for a moment), six pack-style enemy sprite sets with halo-free transparency and per-archetype remaps verified across all six regions, the delivered Water Spirit and Shadow Wraith three-pose sets keyed out of the character atlas and driving the Drowned Temple shades and the shadow enemies (each frame fitted into the footprint its kind already occupied, so no on-screen size moved, and cycled on three phases instead of four), with the atlas's pale water ghost standing as the Undertide Matron on her own undertide_matron sprite key (normalized to the 80px boss height like the guardian illustrations and rendered at the height the shared wraith pose held, with that pose kept on disk as her fallback), and the Ashen Oni, Weeping Bride, Fallen Shogun and Nameless One standing as their delivered painted illustrations normalized to the same 80px boss height as the pixel masters, while the Hollow Stalker's supplied pixel art now stands only behind its own delivered strip, and all five guardians working a fight through on their own delivered four-pose combat strips (`onikage/art/enemies/<key>_combat.png`: idle, attack, hurt and death side by side on one shared ground line, the sub-8 alpha halo keyed off, the nine stray dashes floated above the Weeping Bride's cells dropped, the empty band above the tallest pose cropped away, every cell scaled by the one factor that brings the standing pose to the 80px boss height so a flinch or a collapse keeps its real proportions instead of being stretched back up, walk reusing the standing pose because guardians never leave their arena, and a guardian's death pose fading upright rather than tumbling over, with the corpse held for exactly as long as that fade needs so a collapse dissolves to nothing instead of disappearing half-transparent), with any boss that has no strip still drawing its single illustration the way it did before, and the atlas's painted red slash art riding the katana and Wrath slash trails (the crescent cut out of Akihiro's attack pose by a saturated-red filter that drops the pose's pink haze, plus the spiked ring burst on Wrath finishers, each piece saved with a 2px transparent margin so rotation never clips, every other mask keeping its procedural language and every piece falling back to it when the file is missing), and the five mask-ability seals cut from the atlas's framed icon grid standing in the arsenal screen (each mask card shows the seal that matches what its ability does - Inferno Slash's flame slash, Spirit Veil's blue swirl, Shadow Step's leaping figure, Heavenly Judgment's gold oni bust, Phantom Double's purple swirl - dimmed while the mask is sealed and falling back to text-only when the art is missing), and the Final Choice's three ending cards wearing their own painted seals from the same grid (the gold lotus for Humanity, the burning figure for Curse, the standing figure for Exile, each falling back to the tinted mask icon when the art is missing), and the five delivered portraits scrubbed of the 317 detached paper islands their keying left behind plus the grey sheet-border strip that rode Jin's right edge, with every figure pixel byte-identical (verified against the committed originals) — every replaced pose kept on disk as the fallback, and the enemy awareness system (sight cones, line of sight, hearing, detection delays, investigation, shouts, dormant guardians, and enemy-initiated engagements), and the audio system (music per scene, region, and boss; ambience; event-driven effects; the settings menu; and persisted volumes that keep each channel's own level when another slider moves), and the Kagehama ground atlas cut from the 32px reference pack (opaque 32px cells with no painted frame, scattered variants, and jagged road edges composed from the real grass and road cells), and the five other chapter tile sets cut from the same pack (`regions/<id>_tiles_v2.png`, four ground plus four path tiles each, with the older procedural sheet kept as fallback and the same jagged ground-to-path transition as Kagehama), and the 133 reference buildings, trees and props cut into transparent sprites (`region_props/v2/` with its manifest, wired through `prop_surface`/`prop_name` with the legacy sheets kept as fallback, every one of them now painted by some chapter except the two Kagehama rows that were cut apart into sprites, and the seven homes among them re-cut from the reference scene by measured cell boundaries (`region_props/v2/*_v3.png`) after the v2 cuts kept bleeding the neighbouring art they were sliced from, and audited so no painted home, canopy or fence covers a road or blocks a quest site), and the four bespoke chapter grounds re-dressed from the prop library after the full-map audit (cedar thickets composed from the pack bush sprite doubled and mirrored per thicket, temple pools mirror-tiled from the atlas's deep-water cell with the drawn hall retired in favour of the illustrated flooded hall standing on its own ground line, castle rubble built from the pack's four roofed wall segments with the drawn keep retired in favour of the illustrated keep standing where its obstacles stand, realm shard fields composed from three floating-rock clusters cut from the reference atlas, and two road predicates shortened where they only ever painted path under blocked buildings), and the village landmarks and lanterns re-sited so no stall, well, cart, barrel or plinth paints over a walkable path, with Kagehama's five chapter landmarks now painted from delivered art instead of procedural shapes (the market stall and the wrecked hand cart knocked out of the supplied sheet with a thresholded mask — which also drops the wide sub-8 alpha halo that made a plain bounding box overstate the stall by 82px and the cart by 52px, and float the art inside its own canvas — split on the gap between them and downscaled once so the base row is the file's last row, the tea stall the same stall mirrored, and the well and flower patch taken from the prop library, all five depth-sorted on the row they are actually painted at rather than a hand-tuned offset), and each chapter now roofing its own lots from its own prop set (the Burning Village cycles its four scorched shells over the eight inherited settlement plans, nudged against its own route network, with walls and blockers — not just the ground strip — kept off the paths so no home stands in a road), and the regional prop renderer now emitting every layout slot (the draw loop and the layout tables speak different vocabularies, and a swapped unpack had been silently painting zero scenery in all five later chapters), with prop name resolution cached so the dressing costs well under a millisecond per frame, the eleven-corridor Burning Village route network that the new eastern and southern props line, and the chapter exits cut from the pack rather than drawn as interface (the travel torii from `kagehama_torii_v2.png` inside its existing interaction footprint, and a visible return arch per chapter), and conversations that follow the journal (a giver whose request you already finished stops repeating it, hand-in lines arrive with the objective, and closing a conversation early still credits the talk), and Kagehama's travel arch standing at the eastern exit of its own road rather than mid-settlement (each chapter's onward and return arches sit on tiles that are actually that chapter's road, and returning to a chapter lands you inside its own gate), a journal that only speaks for the chapter you are standing in (Jin and Masanori keep the same face in three regions each, so offers and hand-ins are now region-scoped), ground loot that stays taken after travelling, an enemy layout stamp that survives a save so a fought enemy is not snapped back to its spawn, and a ration ceiling that cannot poison the save file, and houses that block with the artwork you actually see (the reference homes are far taller than the lots they stand on, so the old collider stopped short of the ridge and left walkable rows inside opaque roofs — Akihiro stepped into an upper storey and vanished behind art sorted in front of him; every lot now carries its full painted silhouette as its blocker and slides the smallest eight-pixel offset that keeps that silhouette off its own roads and, where the neighbourhood allows, off the quest markers and enemy footprints standing on it), and the Phase 1 interface pack (eight nine-slice lacquer panels (the eighth a 48px strip whose corners survive a bar shorter than a panel, which is what the control hint and mask rail need), five button states, twenty-two 48px glyphs, the five canonical mask icons cut from the delivered character atlas (a border-seeded flood plus a top-row grey-island pass, kept portrait and fitted into the square slot instead of stretched to it, with the earlier image-tool set left in place as the fallback), eight gold ornaments and four material tiles, all listed in `onikage/art/ui/manifest.json`; every panel is sliced from its own file rather than one flattened screenshot, the centre and edge bands repeat their authored patch instead of stretching it, a missing or unreadable asset falls back to procedural paint instead of crashing, dimming one cached glyph cannot dim the rest, and every screen — HUD, mask bar, minimap, interaction prompt, notice, dialogue, inventory, quest offer, journal, combat readout, final choice, ending, main menu, settings and extras — was rendered headless at 1280x720 and inspected frame by frame for text that overruns its panel)

## Enemy awareness

Enemies are no longer drawn to Akihiro by raw distance. Each one follows one of seven behaviour profiles (bandit, cursed samurai, forest spirit, oni brute, temple shade, wraith, guardian) through the states IDLE → PATROL → ALERT → HOSTILE, then INVESTIGATE and RETURN after losing sight. Sight uses a facing cone (full circle for wraiths and guardians), a line-of-sight check against walls, and a detection delay shown as a filling `?` plaque; `!` marks a hostile enemy. Sprinting, cursed-mask pulses, and bandit shouts are heard or propagated only through the same rules, so a hostile neighbour never drags others in unless it actually calls out. Guardians stay dormant until Akihiro steps into their arena or engages them, wake with an expanding ring, and never leave the arena. Hostile enemies that reach Akihiro start the one-versus-one fight themselves.

## Audio

Music, ambience, and effects are played by `onikage/art/audio/manager.py` from the files under `onikage/art/audio/`. The menu, each of the six regions, and boss fights each have their own music track, crossfaded rather than cut. The Spirit Realm has a looping ambience bed on its own reserved mixer channel, and Kagehama Village plays a shishi-odoshi accent at random intervals. Effects are triggered only by gameplay events (menu open/close, footsteps while moving, light and heavy attacks, hits, player injury, counters, boss phase changes, mask switching, and enemy alerts); nothing is played from the render or update loops directly. Missing files are skipped with a logged warning, so the game still runs if a clip is deleted.

**Settings** (main menu → Settings) has Music, Ambient, and SFX sliders, a master MUTE toggle, RESTORE DEFAULTS, and the fullscreen toggle. Arrow keys move between rows and adjust values; the sliders can also be dragged with the mouse. Settings save to `%USERPROFILE%\.onikage\audio.json` and load again on the next start.

Only real recordings from the supplied packs are used, and the packs are small: there is one shared mask-equip sound (not one per mask), one regional ambience loop, and no enemy or boss voice recordings. `onikage/art/audio/manifest.json` lists every bundled file, its use, its original name, its license, and its SHA-256 hash.

## Asset licenses

The bundled DotGothic16 font is licensed under the SIL Open Font License; see
[`onikage/assets/fonts/OFL.txt`](onikage/assets/fonts/OFL.txt).
Music, ambience, and effect licenses are summarised in
[`onikage/art/audio/LICENSES.md`](onikage/art/audio/LICENSES.md), with the original license
documents kept in [`onikage/art/audio/licenses/`](onikage/art/audio/licenses).
The music requires the credit "Free Music : MOMIZizm MUSiC", which appears on the Extras screen.

## Visual direction

ONIKAGE uses a traditional 2D top-down perspective. The presentation combines procedural pixel art with bundled directional and guardian sprite sheets, supplied NPC/enemy sprite sheets, scaled enemy variants, and regional terrain atlases. Buildings retain full-width foundations, ground-Y depth sorting, and foreground occlusion; no isometric projection is used.


## Campaign overview

All five guardian regions are connected to the campaign. Completing the Kagehama shrine quest opens the eastern scorched-pass gate to the Burning Village; successive guardian victories unlock the Drowned Temple, Whispering Cedar Forest, Fallen Kurogane Castle, and Realm Between Worlds. Each region has a return route and persistent guardian-defeat state. The Burning Village keeps Kagehama's settlement plan but rebuilds it with its own scorched architecture: burnt-out frames, collapsed roofs and houses still alight, so no intact home survives into chapter two.

The final guardian opens a dedicated Final Choice screen for the Humanity, Curse, and Exile endings. Selecting a card only previews the choice; use the confirmation button or Enter/E/Space to commit it. The victory is saved before this screen opens, so Continue restores an unfinished final decision. You can also back out and reopen the choice at the Nameless One's altar with `[E] CHOOSE`. A confirmed ending and its epilogue are saved, and the result screen reports whether the save succeeded.

The campaign contains 90 authored quests: six main-story quests and 84 side stories across 489 stages and 852 objectives. The expansion adds 30 regional investigations and 36 second-arc casefiles, 30 enemy archetypes, 504 dedicated standard enemies, 18 optional multi-phase minibosses, and 176 quest sites. There are 609 fixed encounters in total: 574 standard enemies, 30 minibosses, and five guardians.

Investigations and casefiles combine reading or recovering clues with dedicated enemy encounters and an NPC turn-in. Each casefile adds twelve unique standard enemies and two local evidence sites. Encounters remain one-time and persistent, combat stays strictly one-versus-one, and already-defeated quest enemies supply retroactive credit when their objective stage becomes active.

The Ashen Oni has a dedicated sprite and a two-phase encounter. Optional minibosses use distinct phase attacks, and the full guardian campaign remains available. A collider-aware thorough-route model estimates approximately 3 hours 24 minutes for efficient play, 4 hours 19 minutes typically, and 5 hours 20 minutes for cautious play; these are modeled estimates rather than a completed manual human playthrough.

## Respawn, checkpoints, HUD and minimap

Death returns Akihiro to a validated safe checkpoint, never into the enemy that killed him.
Engaging an enemy no longer overwrites the region checkpoint; on defeat the stored checkpoint is
revalidated against bounds, scenery, NPC interaction areas, living-enemy clearance (320px) and
guardian arenas, with a fallback to the region entry point, then rings, then a coarse scan. Shrines
store a validated standing spot beside themselves and a `checkpoint_id` that persists through
save/load, and each region keeps its own checkpoint across travel (legacy saves migrate to the
region entry). Quest progress, completed quests, permanent items and campaign unlocks survive
death; victory rewards are not duplicated and a defeat does not auto-start the next encounter.

The HUD readouts (HP, stamina, XP/level, weapon, rations, mask ability cooldown/energy) track live
state. The combat panel sits below the quest card, long quest objectives wrap inside the card, the
notice box wraps to three lines, and every element fits the 1280x720 logical canvas (fullscreen
scales it). The circular minimap rebuilds when the world object changes, draws per-frame living
enemy markers that vanish on defeat, and gives the player and enemy markers dark contrast outlines.
A full-screen exploration map is not implemented; the circular minimap is the only map surface.

Regression coverage: `tests/test_respawn_system.py`, `test_checkpoint_persistence.py`,
`test_hud_regression.py`, `test_minimap_regression.py`, `test_death_quest_regression.py` (71 tests,
sharing `tests/respawn_fixtures.py`). The full suite is 509 tests. See `EXECUTION_REPORT.md` for the
per-ID results (SPAWN-001..016, HUD-001..020, MAP-001..018, BUG-001..011), the fixed-bug list,
unresolved items, visual/smoke evidence in `evidence/`, and exact launch instructions.
