# ONIKAGE: The Curse of the Fallen Samurai

## Project progress

**Latest status:** the dated sections below are append-only, so the milestone line that follows describes the pass it was written during. As of 2026-12-06 the suite is 390 tests, and the newest work re-cuts the Kagehama homes from the reference scene and finishes the interface pass on a fresh LV1 frame.

**Current milestone:** All five guardian regions, gated campaign travel, persistent guardian defeats, a dedicated Final Choice screen with three saved endings, expanded maps, radar/minimap support, supplied NPC/enemy sprite integration, 90 authored quests, and 609 fixed encounters are implemented. Automated compilation, 231 regression tests, save migration, all 785 target reachability checks, full-settlement spawn-clearance checks, fixed quest-stage enemy activation with a small always-visible Kagehama ambience set, and headless regional/UI rendering pass. A collider-aware main-plus-side pacing model exceeds three hours; a complete manual human first-playthrough remains outstanding.

**Weapon system:** Akihiro starts with a Katana. Dual Blades are the existing shrine quest reward, a Yari can be found through village exploration, and the Odachi is earned from the existing wraith encounter. Weapon profiles define separate combo, heavy attack, timing, range, stamina, speed, and hitbox data; ownership and equipment are saved.

**Cursed masks:** Pass 9 aligns the system with the five story masks: Wrath, Grief, Fear, Pride, and Deception. New acquisition is tied to each mask's own guardian-defeated progression flag. Existing legacy ownership and upgrade progress are migrated and preserved.

**Development environment:** Python 3.13.17 and Pygame 2.6.1.

**Visual pass 1:** The samurai and starting village now use a consistent, cached pixel-art style. Existing gameplay and the main menu remain unchanged.

**Visual pass 2:** Dialogue, quest, inventory, and battle screens now share a framed pixel-art UI; the wraith and battle samurai reuse cached sprites.

**Visual pass 3:** Procedural assets are organized by category under `onikage/art/`; village effects, village props, battle environments, and font setup now have dedicated modules. The game retains a traditional top-down camera and rectangular world layout.

**Visual pass 4:** Refined the existing top-down pixel art without changing world geometry or gameplay: added small armor/cloth details to Akihiro, expanded the wraith idle animation to four subtle frames, and added deterministic grass/path accents plus roof, cedar-branch, and bark highlights. Sprite output sizes and existing rendering entry points remain compatible.

**Visual pass 5 — Akihiro sprite upgrade:** Replaced Akihiro's procedural placeholder with a bundled transparent 4-direction sprite sheet (down, up, left, right), including idle and walking poses. The sprite is larger than the collision body but its feet remain anchored to the existing ground position; movement speed, collision rectangles, camera, combat, and top-down perspective are unchanged.

**Licensed asset pass:** The game UI now bundles DotGothic16, a Japanese-capable pixel font under the SIL Open Font License. Kenney's CC0 RPG Audio pack supplies footsteps, interface sounds, and battle effects. The pack's generic medieval tiles were reviewed but not used because they conflict with the Japanese village's visual style.

## Perspective correction

The project is intentionally a traditional 2D top-down RPG. Player WASD/arrow movement follows the screen axes directly, diagonal movement is normalized, mouse attacks use direct screen-space aim, target assistance compares screen-space directions, and Shadow Step movement follows the same top-down direction vectors. Existing rectangular world coordinates, camera, collision rectangles, and Y-based foreground occlusion are retained. The unused isometric projection module and isometric-only tests were removed in Pass 8; no production code imported them.

## What works

- The existing main menu is preserved. New Game enters the village; Settings, Exit, and F11 fullscreen remain available.
- Akihiro uses a bundled 4-direction transparent sprite sheet with cached idle and two-step walking frames; the sprite's feet remain aligned to the existing collision ground point.
- The player can walk in four directions, sprint, and collide with village scenery.
- Movement, inventory/journal panels, and successful battle actions have sound effects.
- A camera follows the player through a tile-based village with houses, roads, trees, a shrine, lanterns, mist, and a notice sign.
- Village terrain uses deterministic, cached grass and road tiles; buildings and cedar trees have layered pixel details, shadows, and depth-aware occlusion.
- Lanterns cast cached warm light, ambient fireflies drift through the village, and the mist overlay is reused instead of allocated every frame.
- Nearby targets show contextual action prompts, including `[E] TALK`, `[E] READ`, `[E] PRAY`, `[E] PICK UP`, `[E] TRAVEL`, and `[C] ENGAGE`; prompt display and interaction execution share the same target resolver.
- Press **E** near the sign to read it. Talk to Hana to hear dialogue and accept or decline her shrine request.
- Complete “A Prayer for the Village” by interacting with the shrine. Press **J** to open the quest journal.
- Press **I** to see the travel pack.
- A wraith encounter can be started by facing it and pressing **E** or **C**, or by attacking it with the mouse while nearby.
- **Left mouse** performs a directional light attack with a three-hit combo; **right mouse** performs a stamina-costing heavy strike. Both aim directly in screen-space top-down directions and include startup, active, and recovery timing.
- Combat updates in the village loop. Light attacks allow movement; heavy attacks lock movement during their active strike. Hits use per-attack hitboxes, enemy hurtboxes, knockback, hit reactions, and brief hit-stop.
- Victory grants experience. Defeat returns the player to the village with some health restored.
- The five canonical mask definitions now match the story document's regions, guardians, and named abilities.
- Inferno Slash uses the charged heavy-attack system; Spirit Veil grants temporary protection; Shadow Step performs a collision-aware dash; Heavenly Judgment performs a timed counter; Phantom Double creates a temporary decoy target for enemy attacks.
- New masks are awarded only through the matching guardian progression API. All five regional guardian chapters are implemented; the starting village shrine and Wraith milestones do not award regional masks.

## Run the game

In the VS Code terminal, run:

```powershell
& 'C:\Users\olmoj\AppData\Local\Python\pythoncore-3.13-64\python.exe' 'C:\Users\olmoj\OneDrive\Desktop\Onikage\main.py'
```

## Code layout

- `main.py` starts the game.
- `onikage/game.py` runs the main loop, handles input, and draws screens.
- `onikage/game_state.py` manages screen transitions.
- `onikage/main_menu.py` contains the existing main menu; it has not been redesigned.
- `onikage/player.py` defines the player and movement.
- `onikage/directions.py` provides normalized top-down movement, eight-way facing, and interaction directions.
- `onikage/village.py` defines the starting village and its interactable objects.
- `onikage/art/characters/player_sprite.py` loads and caches Akihiro's directional frames from `onikage/art/characters/akihiro_sheet.png`.
- `onikage/art/enemies/wraith_sprite.py` builds the animated wraith frames.
- `onikage/art/environments/battlefield.py` draws the layered combat backdrop.
- `onikage/art/environments/village.py` draws houses and cedar trees.
- `onikage/art/objects/village.py` draws village props and cached lantern lighting.
- `onikage/art/effects/village_atmosphere.py` draws reusable mist and firefly effects.
- `onikage/art/tiles/village.py` builds the cached village ground tiles.
- `onikage/art/ui/panels.py` contains reusable interface frames, portraits, and item icons.
- `onikage/art/fonts/ui.py` loads the bundled DotGothic16 font for the game interface.
- `onikage/art/audio/sfx.py` loads and plays the bundled sound effects.
- `onikage/assets/fonts/` contains DotGothic16 and its SIL Open Font License.
- `onikage/assets/audio/` contains selected Kenney RPG Audio effects and its CC0 license.
- `onikage/npc.py` defines village characters.
- `onikage/dialogue.py` presents NPC conversations.
- `onikage/quests.py` tracks quest status.
- `onikage/enemy.py` defines the village wraith.
- `onikage/combat.py` contains health, damage, hitbox/hurtbox, attack timing, combo, target assist, and real-time encounter components.
- `onikage/weapons.py` defines the weapon catalog and player weapon inventory.
- `onikage/save_data.py` persists versioned player progress, weapon state, quest progress, wraith health, and mask ownership/upgrades to the local JSON save; it validates data, retains a previous-save backup, and can recover from a corrupted primary save.
- `onikage/masks.py` defines the five story masks, guardian-gated acquisition, abilities, energy, switching, upgrades, and legacy save migration.

## Pass 8 — Save reliability and top-down project cleanup

- New journeys write an initial save immediately.
- Active exploration autosaves every 30 seconds when no encounter is active.
- The game saves before pausing to the menu, before menu exit, and on the window-close event.
- Saves remain JSON and use atomic temporary-file replacement.
- A valid previous save is retained as `save.json.bak`; a corrupt or invalid primary save can recover from that backup.
- Save data uses schema version 2 and continues to load existing version 1 saves.
- Player position, direction, statistics, and progression values are validated before a save is accepted.
- Save failures are reported in-game rather than terminating the game loop.
- Removed `onikage/isometric.py` and `tests/test_isometric.py`; the production source had no imports of the isometric module.
- Added `tests/test_save_data.py` and `tests/test_game_saving.py` for save validation, migration, backup recovery, autosave timing, and snapshot persistence.

## Verification

The project source is syntax-compiled after Pass 8. All 16 new Pass 8 unit tests passed in isolated runners using a lightweight Pygame import stub (the tests exercise save logic and autosave integration without rendering). Pygame 2.6.1 is not installed in the patch-generation environment and package installation is unavailable, so the game-integration tests, full existing test suite, and actual game launch could not be executed here. Run the full test suite in the user's Python 3.13.17/Pygame 2.6.1 environment before treating runtime verification as complete.

Existing automated tests cover damage, duplicate hit prevention, attack frame timing, combo windows, top-down mouse attack direction, movement during light/heavy attacks, weapon profiles/switching/persistence, and mask progression, switching, energy, cooldowns, effects, upgrades, and persistence. Pass 8 adds save validation, version migration, backup recovery, autosave timing, and snapshot persistence coverage. Pass 9 adds story identity, guardian gating, legacy mask-ID migration, and combat ability tests for the five canonical masks.

## Asset sources and licenses

- [DotGothic16](https://fonts.google.com/specimen/DotGothic16) by the DotGothic16 Project Authors, bundled under SIL Open Font License 1.1. The license is in `onikage/assets/fonts/OFL.txt`.
- [RPG Audio](https://kenney.nl/assets/rpg-audio) by Kenney, selected sound effects bundled under CC0. The license is in `onikage/assets/audio/LICENSE.txt`.
- `onikage/art/characters/akihiro_sheet.png` is a custom-generated sprite sheet created for this project; no third-party character sprite pack was imported.

## Remaining work

- Complete a manual first-playthrough audit of every region, guardian phase, transition, save/load path, and ending on the target Windows/Pygame setup, including confirmation of the main-plus-side playtime target.
- Continue combat and reward tuning based on observed pacing rather than inflating enemy health or adding mandatory backtracking.
- A deeper equipment/inventory system and additional UI icon art.
- More environment variations, background music, and ambient sound variations.
- Optional integration of the packaged prop-reference atlas; the current scenery uses procedural drawing and fallback behavior.


## Pass 9 — Five Mask Story Alignment

- Canonical mask identities are Wrath, Grief, Fear, Pride, and Deception. Each definition includes its story region, guardian, and ability name.
- Active abilities: Inferno Slash (charged flame-infused heavy strike), Spirit Veil (temporary protection), Shadow Step (collision-aware directional dash), Heavenly Judgment (timed counter), and Phantom Double (temporary combat decoy that attracts enemy attacks and can be destroyed or expire).
- Mask acquisition now requires the matching `guardian_defeated:<mask-id>` progression flag. Village shrine and Wraith milestones no longer award regional masks, and the starting village no longer contains mask pickups.
- Legacy identifiers (`shadows`, `tengu`, `suffering`, and `onikage`) migrate to `grief`, `fear`, `pride`, and `deception`. Existing ownership, equipped mask, upgrade levels, energy, and upgrade tokens are retained. Previously owned masks are grandfathered so migration does not remove progress; new acquisitions remain guardian-gated.
- The regional maps and five guardian encounters are not part of Pass 9. This pass provides the canonical definitions and guardian-award API for those future chapters.

**Pass 9 verification:** All project Python files pass syntax compilation. Four Pygame-independent story/migration tests pass. Pygame 2.6.1 is unavailable in the patch-generation environment, so Pygame-dependent combat tests, the full suite, and a game launch could not be executed here. Run `python -m unittest discover -s tests -v` in the local Python 3.13.17/Pygame 2.6.1 environment.


## Pass 11 — Village visual refinement (focused polish)

- Corrected the broad lantern ground-glow placement so its center aligns with the lantern's lower plinth/contact row. The small flame halo remains unchanged.
- Increased the number and slight depth variation of deterministic grass/road boundary flecks. The road tile footprint, road collision assumptions, map layout, and tile coordinates are unchanged.
- Added restrained timber pegs and grain marks to the notice board without changing its position, collision rectangle, or ground anchor.
- Preserved the existing shrine, barrel, cedar-tree, and accepted ground-shadow treatments. No scenery positions or gameplay interactions were changed.

**Pass 11 verification:** Updated source files pass Python syntax compilation. Pygame is not installed in the patch-generation environment, so visual rendering and the Pygame-dependent unit suite could not be run here. Run the full local test suite and inspect the village in-game before accepting the visual changes.


## Pass 11.1 — Village Visual Polish Fixes

- Replaced the Wraith's hard, oversized oval with a compact feathered ground shadow.
- Added a restrained two-pixel hover motion while keeping the shadow fixed to the ground anchor.
- Increased lantern flame and ground illumination slightly, with a smaller ground-light footprint aligned to the lantern base.
- Tightened the signboard contact shadow and added separate support-foot contact marks.
- Increased deterministic road-edge fleck depth by a few pixels without changing road dimensions or collision.
- Updated visual tests for the revised lantern ground-glow footprint.

Validation: Python source compilation passed. Pygame is not installed in the build environment, so runtime rendering and Pygame-dependent unit tests require local verification.


## Pass 13 — Burning Village Guardian Progression (2026-11-27)

- Fixed the Burning Village boss reward path: defeating the Ashen Oni now records the correct guardian victory and awards the Mask of Wrath / Inferno Slash rather than incorrectly granting the ordinary Wraith rewards.
- The campaign progression record unlocks the Drowned Temple after the Ashen Oni victory.
- A save loaded in the Burning Village preserves the Ashen Oni's defeated state.
- Ordinary Kagehama Wraith rewards remain unchanged.

**Validation:** All source files pass `compileall`. Pygame-dependent tests and live rendering could not be run in this environment because Pygame is unavailable and package installation is blocked. **Important:** the Drowned Temple and remaining guardian chapters are not yet playable; this is a progression fix, not completion of the five-mask campaign.

## Pass 14 — Ashen Oni boss encounter

- Replaced the ordinary Wraith attack with guardian-specific **Cinder Cleave**, with wider reach and heavier knockback.
- Added an announced enraged phase at 50% health using **Infernal Sweep**, with faster startup, a wider hit area, higher damage, stronger knockback, and a shorter cooldown.
- Increased the guardian's engagement range while leaving ordinary Wraith combat unchanged.
- Added regression tests for the first-phase attack and half-health phase transition.

## Pass 15 — Drowned Temple playable chapter foundation (2026-11-28)

- Added `onikage/drowned_temple.py` with a distinct flooded temple palette, animated water channels, drifting mist, and the Weeping Bride guardian encounter.
- Added travel from the Burning Village to the Drowned Temple after the Ashen Oni victory; the return route leads back to the Burning Village.
- Added save/continue world restoration for the Drowned Temple and persistent guardian defeat handling.
- Added Weeping Bride victory progression: Grief Mask / Spirit Veil reward and Cedar Forest unlock.
- Preserved the existing top-down camera, tile size, player collision pipeline, and realtime combat implementation.
- Validation: Python syntax compilation passed. Full Pygame runtime and test suite could not be run in this build environment because Pygame is not installed. Run `py -3.13 -m unittest discover -s tests -v` on the Windows development machine.

**Pass 15 historical scope:** Cedar Forest, Kurogane Castle, Realm Between Worlds, the final guardian/ending sequence, and full playtesting were still outstanding at this pass.

## Passes 16–19 — Remaining regions and campaign integration

- Added the Whispering Cedar Forest with thicket collision, fog/motes, the Hollow Stalker guardian, Fear Mask progression, and gated travel.
- Added the Fallen Kurogane Castle with bailey/keep routes, rubble collision, the Fallen Shogun guardian, Pride Mask progression, and return travel.
- Added the Realm Between Worlds with a distinct void palette, floating fragments, the Nameless One guardian, Deception Mask progression, and the final route.
- Integrated persistent guardian-defeat restoration, region unlock order, campaign chronicle progression, and the Humanity, Curse, and Exile ending choices.
- Added standalone campaign tests for the five-guardian chain, ending eligibility, and idempotent victory recording. Full runtime playtesting was still outstanding at this stage.
- Shrine completion opens Kagehama's eastern scorched-pass gate; the Burning Village return route remains available, and a defeated Ashen Oni no longer blocks departure.

## Passes 20–24 — Map redesign and regional presentation

- Replaced the shared road grid with distinct village lanes, a Burning Village evacuation route, temple causeways/bridges, a forest trail, a castle bailey/keep approach, and a realm altar ring.
- Added regional terrain atlases and spatial-hash terrain handling, and removed generic village buildings from later regions.
- Added 14 biome-specific decorative regional props while preserving the existing visual-only collision scope.
- Expanded every world to 84×60 tiles (2688×1920), updated save bounds and woodland handling, and added radar colors, markers, destinations, and quest HUD integration.

## Terrain, atlas, and lantern corrections

- Integrated Kagehama's original 14 grass and 14 road/cobblestone ground variants at the existing 32px tile scale.
- Kept the packaged prop-reference atlas unwired; sprites load with `convert_alpha()` after display initialization and retain procedural fallback behavior.
- Removed pale atlas borders and extruded opaque interior edges to prevent terrain seams, with perimeter regression tests.
- Moved eight village lanterns to road verges and rebuilt village/Burning Village terrain around the corrected contacts.

## Pass 32 — Guardian visuals and Kagehama side quests

- Added cached 64×80 RGBA guardian sprites for Ashen Oni, Weeping Bride, Hollow Stalker, Fallen Shogun, and Nameless One while preserving ordinary Wraith animation, hit reactions, and death presentation.
- Added Hana's post-shrine quest chain: first the eastern memorial tablet for “The Names on the Stone,” then the southern market cart for “The Merchant's Lost Ledger.”
- Added gold destination markers, saved quest completion, and active-quest focus in the journal.

## Latest reliability and map-placement repairs (2026-11-29)

- Made regional road predicates static to remove render-time crashes in Cedar Forest, Kurogane Castle, and the Realm Between Worlds.
- Removed an incorrect global enemy-health maximum that rejected valid later-region guardian saves; added guardian-health save round-trip coverage.
- Corrected scenery grounding, transparent-sprite anchors, ground-Y depth sorting, culling, fence placement, shrine interaction, and visible-object colliders.
- Rerouted roads around buildings, moved trees/fences/lanterns/shrines off walking lanes, removed inherited village-only content from later regions, and restored terrain colliders after scenery refreshes.
- Fixed blocked regional approaches, water/bridge placement, sanctuary/keep wall collision, and guardian animation updates.
- Extended each starting-village house's full-width foundation across its transparent sprite gap before the baked contact shadow, removing visible grass strips for all three variants.
- Added contextual interaction prompts driven by one shared resolver for drawing and execution, centralized chapter travel descriptors, combat-time prompt suppression, off-screen hiding, and screen-edge clamping. Removed the gate's duplicate static `[E]` hint.
- Added map-placement, navigation, and contextual-interaction regression tests. `compileall`, all 135 unit tests, and headless render/runtime checks for all six worlds and eight representative prompt targets pass.

## Dedicated Final Choice screen (2026-11-30)

- Replaced the hidden H/C/X ending hotkeys with a dedicated Final Choice state and screen after the Nameless One's first defeat. **C** remains reserved for nearby-combat engagement in exploration and is ignored on the choice screen.
- Added framed Humanity, Curse, and Exile cards with summaries and epilogue previews. Keyboard and mouse selection are separate from confirmation, preventing accidental ending commits.
- Saves the final victory before opening the screen. Continue restores post-victory/pre-ending saves to the screen; Escape returns to exploration, where the altar offers `[E] CHOOSE` to reopen it.
- Confirmation unlocks and saves the selected ending and lore. The result screen shows the epilogue, reports save success or failure, and returns to the menu.
- Moved the quest-journal hint into the gameplay HUD, fixing a wrapped-text helper bug that leaked HUD text onto ending screens.
- Added 26 focused Final Choice tests covering eligibility, transitions, input, altar recovery, continue behavior, all ending save round-trips, save failure, rendering, and the HUD regression. No dependencies were added.

**Final Choice verification:** `compileall` passed; all 161 unit tests passed. Seven headless runtime renders—three card selections, three ending results, and the save-failure state—were generated and visually inspected.

## Campaign expansion and supplied-asset integration (2026-11-30)

### Authored content

- Expanded the quest registry from 24 to **90 quests**: six main-story quests and 84 side stories, with **489 stages** and **852 objectives**.
- Added **30 regional investigations**, five in each of the six worlds. Each investigation has its own clue/recovery objectives, three dedicated defeat objectives, and an NPC turn-in; 18 also include an optional multi-phase miniboss.
- Added a second arc of **36 regional casefiles**, six per world. Each casefile has twelve dedicated standard enemies, two local evidence sites, six two-enemy combat stages, and an NPC turn-in; no repeat-grind or cross-map fetch objectives were added.
- Expanded quest sites from 12 to **176**: 60 first-arc investigation sites and 72 second-arc casefile sites distributed across the full 2688×1920 worlds rather than the original central spawn line.
- Expanded fixed encounters from 87 to **609**: 574 standard enemies, 30 minibosses, and five guardians.
- Added **30 enemy archetypes**: 12 elite standard enemies and 18 optional minibosses. The first arc adds 72 standard placements and 18 boss placements; the second arc adds 432 dedicated standard placements, for **53 total archetypes**.
- Preserved all existing quest IDs, giver names, main-story order, enemy statistics, weapon rewards, mask rewards, endings, and save schema. Old saves retain their progress while new content begins in its normal unclaimed state.
- Kept combat strictly one-versus-one, kept rewards one-time, and avoided mandatory backtracking, enemy-health inflation, and repeat-grind objectives.

### Supplied visuals

- Extracted and integrated transparent directional sheets for Hana, Jin, Masanori, and Yurei, plus 64×64 dialogue portraits for those characters and Akihiro.
- Integrated the five supplied common-enemy sprites: Cursed Samurai, Bandit, Oni Brute, Forest Spirit, and Temple Shade. Their transparent borders, native 72×80 dimensions, distinct silhouettes, and directional flips are regression-tested.
- Existing Hana art remains in use; supplied sheets preserve three walk frames per direction. Loaders are cached and retain procedural fallbacks.
- New archetypes reuse the approved sprite families with scale variations rather than introducing external art dependencies. All 30 new archetype renders were inspected in a headless gallery.
- Retained the traditional top-down camera, screen-space movement/attacks, ground-Y sorting, rectangular collision, full-width house foundations, and foreground occlusion. No isometric graphics were introduced.

### Progression and UI repairs

- Fixed boss phase-speed selection so phase one uses base attack speed and legacy enemies without phase data cannot raise an index error.
- Added retroactive quest-defeat credit. Encounters killed before accepting a quest or before reaching their stage now count when that objective becomes active, including after loading a save.
- Shared enemy-target matching across combat events, saved-defeat synchronization, and objective guidance.
- Expanded journal objective space to three lines. All 90 quests' current objectives fit that limit at the actual UI font and panel width; quest-offer objectives, journal/offer titles, descriptions, giver lines, and reward lines also pass explicit width and wrapping regressions.
- Casefile investigation objectives use concise world labels while the full clue prose remains available at the quest site, preventing journal overflow without removing lore.
- Corrected singular ration labels in quest offers and journal rewards.

### Verification at expansion commit

- `python -m compileall -q onikage tests`: passed.
- Full `unittest` suite: **221 tests passed**.
- All 29 phase transitions across the 18 multi-phase optional minibosses were exercised in live combat simulation, including each phase's attack-speed selection.
- All 90 quests were accepted and completed in prerequisite order in a deterministic reward simulation. The run reached level 20 with 290 maximum health, 194 rations including the three starting rations, 167 upgrade seals, and all four weapons. Rewards remain one-time; surplus healing/upgrade currency is not required to finish content and does not extend the playtime estimate.
- Grid-based breadth-first reachability audit covered all **785 quest-site/enemy targets**. Every target was reachable. A separate collider audit found no enemy spawn inside terrain, a quest-site point, an NPC interaction area, or another enemy spawn.

| Region | Targets | Unreachable | Thorough route pixels | Walking minutes at 170 px/s |
|---|---:|---:|---:|---:|
| Kagehama Village | 125 | 0 | 192,656 | 18.9 |
| Burning Village | 129 | 0 | 188,864 | 18.5 |
| Drowned Temple | 132 | 0 | 246,800 | 24.2 |
| Cedar Forest | 134 | 0 | 199,968 | 19.6 |
| Kurogane Castle | 135 | 0 | 225,888 | 22.1 |
| Realm Between Worlds | 130 | 0 | 186,720 | 18.3 |
| **Total** | **785** | **0** | **1,240,896** | **121.7** |

- Headless runtime captures were generated and visually inspected for all six expanded regions, all 30 new enemy archetypes, four supplied NPC portraits/dialogue panels, a second-arc quest offer, second-arc combat and investigation journal stages, and the first and final pages of the 90-entry journal.
- A real legacy version-1 save was loaded through Continue with the expanded registries: old active/completed quest state and 1,250 seconds of play time were retained, all 90 quests loaded, new investigations remained available, new village enemies spawned, and the subsequent version-4 resave reloaded successfully.
- A new elite enemy defeat and its active quest counter were serialized together, validated, and restored with the enemy still dead and the objective credit intact.
- No dependencies were added. Pillow and NumPy were not required.

**Pacing audit:** The thorough main-plus-side route was measured on the same 16-pixel collision grid used by the reachability audit. It totals **1,240,896 pixels** of collider-aware travel in quest/prerequisite order. Ideal automated combat across all 609 encounters takes **46.3 minutes** with the thorough regional loadouts; this excludes travel, dialogue, reading, menus, retries, and human reaction delay. The model also counts 176 evidence-site interactions and 180 NPC dialogue/offer sequences for 90 acceptances and 90 turn-ins.

| Pacing scenario | Average travel speed | Combat multiplier | Site reading | Dialogue/offer | Menus/recovery | Modeled total |
|---|---:|---:|---:|---:|---:|---:|
| Efficient | 210 px/s | 1.15× | 5 sec/site | 8 sec/conversation | 8 min | **3 h 18 min** |
| Typical | 190 px/s | 1.50× | 8 sec/site | 12 sec/conversation | 15 min | **4 h 13 min** |
| Cautious | 170 px/s | 1.80× | 12 sec/site | 16 sec/conversation | 25 min | **5 h 14 min** |

These are transparent planning estimates, not a claimed completed human playthrough. Even the efficient scenario exceeds the three-hour main-plus-side target without health inflation, repeat-grind objectives, or mandatory cross-map backtracking; NPC turn-ins remain the only required returns. A manual first-playthrough is still required to validate real-world pacing.

**Commit/push status:** Committed as `1696bb919394e3566508c19bc09cfb2acf9d89db` and pushed to `onikage/main`; GitHub `main` was verified at the same hash. The follow-up documentation commit is `5b7173e13b62b6421a2e2e4bd596584081a338dc`.

## Starting-village encounter layout correction (2026-11-30)

- Relocated **32 Kagehama encounters** out of the initial 1280×720 camera view and into northern, southern, eastern, and western outer districts. The starting market, shrine, and NPC approaches are clear without deleting or weakening content.
- Preserved all **96 Kagehama encounters**, all **609 campaign encounters**, stable encounter IDs, archetypes, health, rewards, phases, and one-versus-one combat.
- Marked new world snapshots with an enemy-layout version. Legacy unmarked snapshots relocate only living affected enemies whose saved visual still overlaps the starting camera; defeated enemies, unrelated enemies, already-safe positions, and current-version positions retain their saved state.
- Added regressions for the clear starting view, selective legacy-save migration, defeated-state preservation, and current-save position preservation.
- `compileall` passed and all **224 regression tests passed**. The collider-aware audit still finds all **785 quest-site/enemy targets reachable**, with no spawn inside terrain, quest-site points, NPC interaction areas, or another enemy spawn.
- Recomputed the thorough route after relocation: Kagehama is **184,176 pixels** and the full campaign is **1,232,416 pixels**, down from 1,240,896. Current modeled durations are **3 h 18 min efficient**, **4 h 12 min typical**, and **5 h 12 min cautious**; these remain planning estimates, not a completed human playthrough.
- Headless renders of both a fresh village and a synthetic pre-fix save restored through the migration path were visually inspected. Neither shows an enemy in the starting camera. Four outer-district views were also rendered and inspected to confirm the relocated encounters remain visible in their new areas.

**Follow-up commit/push status:** This verified starting-village correction is included in the authorized push to `onikage/main`.

## Full-settlement encounter clearance follow-up (2026-11-30)

- The first correction cleared only the opening camera. The reported crowd occurred farther south at player position `(499, 1045)`, where the camera looked into the next district.
- Relocated all **96 Kagehama encounters** rather than deleting content or moving one crowd into an adjacent district. Their conservative 120×100 visual bounds now stay outside the full settlement rectangle from world `(0, 238)` to `(1792, 1472)`, and every pair of village spawns is at least **144 pixels** apart.
- Raised `ENEMY_LAYOUT_VERSION` to **2**. Loading an older snapshot relocates every living Kagehama encounter to the canonical outskirts layout, regardless of its old position. Defeated enemies retain their saved coordinates, health, reward state, and death animation; version-2 snapshots continue to preserve current positions.
- Added full-settlement visual-clearance and minimum-spacing regressions and expanded the legacy migration regression to cover a living enemy from the previous outskirts layout.
- `compileall` passed and all **225 regression tests passed**. The collider-aware audit still finds all **785 quest-site/enemy targets reachable**, with no spawn inside terrain, quest-site points, NPC interaction areas, or another enemy spawn.
- Recomputed the thorough route: Kagehama is now **261,232 pixels** and the full campaign is **1,309,472 pixels**. Current modeled durations are **3 h 24 min efficient**, **4 h 19 min typical**, and **5 h 20 min cautious**; these remain planning estimates, not a completed human playthrough.
- Loaded the actual version-1 save at `(499, 1045)`, migrated it through the world restore path, simulated five seconds of enemy AI, and visually inspected the resulting camera view. It is clear of enemy visuals. A fresh start and four outer-district views were also rendered and inspected; the relocated encounters remain present outside the settlement.

**Follow-up commit/push status:** This verified full-settlement correction is included in the authorized push to `onikage/main`.

## Enemy-density follow-up (2026-11-30)

- Reduced simultaneous enemy presentation without removing campaign content. Each world now presents at most **four** of the nearest living encounters within a 768-pixel activation radius.
- The active combat encounter always keeps its presentation slot. Dormant enemies do not render, move, block movement, or accept mouse/interaction targeting; they activate normally when the player approaches.
- Preserved all **96 Kagehama encounters**, all **609 campaign encounters**, stable IDs, quest credit, saves, combat order, spawn positions, and thorough-route pacing.
- Added four regressions covering the presentation cap in dense areas, active-combat priority, activation of every village encounter, and dormant-enemy freezing/non-blocking/non-interactive behavior.
- `compileall` passed and all **229 regression tests passed**. The map suite still finds all **785 quest-site/enemy targets reachable**.
- Rendered the northern, eastern, southern, and western Kagehama outskirts with the density limiter active; each view presented four enemies rather than a crowd. The actual saved position was also rendered and inspected after migration and five seconds of AI simulation.

**Follow-up commit/push status:** This verified enemy-density correction is included in the authorized push to `onikage/main`.

## Enemy-density correction after rejected proximity streaming (2026-11-30)

- User testing rejected the previous four-enemy/768-pixel presentation limiter because enemies vanished and reappeared during movement. That proximity system has been removed completely; there is no distance-based enemy rendering, AI, collision, or targeting filter.
- Enemy activation is now quest-state-driven. Each world shows its ambient encounters plus only the defeat targets for the current stage of each active quest. A combat stage contains at most three quest enemies, so a normal single-quest Kagehama combat view has at most five enemies including the two ambient Wraiths. Accepting multiple simultaneous quests unions their current stages.
- Active enemies remain rendered, simulated, colliding, and targetable at fixed world positions regardless of player distance. No living encounter disappears because the player moves. The next fixed group activates only after the current stage objectives are complete.
- Preserved all **609 campaign encounters**, including all **96 Kagehama encounters** and the **94 village quest-required enemies**. Stable IDs, quest credit, rewards, combat order, spawn layout, and thorough-route pacing are unchanged.
- Fixed a related save/load issue found during runtime verification: restored defeated enemies now keep their death animation marked finished instead of replaying it and flashing back into the scene.
- Replaced the four rejected streaming tests with regressions for distance-independent activation, visible-enemy collision/targeting, fixed next-stage activation, complete encounter coverage, and the three-enemy maximum quest-stage group.
- `compileall` passed and all **229 regression tests passed**. A scripted runtime check exercised quest acceptance, investigation-to-combat transition, casefile stage advancement, collision, interaction targeting, world/quest snapshot restoration, and defeated-state persistence. Headless village and Bell Warden stage renders were generated and visually inspected.

**Correction status:** This verified quest-stage activation correction is included in the authorized push to `onikage/main`; the rejected proximity-streaming implementation remains preserved in history.

## Starter ambience rebalance (2026-11-30)

- User testing found the corrected village too sparse: with no quest active, Kagehama showed only its two ambient Wraiths at the far north fence, so the settlement surroundings looked deserted from a new game.
- Added a small fixed `ALWAYS_VISIBLE_ENEMY_IDS` set: `kagehama_wraith_05`, `kagehama_wraith_07`, `kagehama_grave_acolyte_29`, and `kagehama_shade_stalker_30`. These four existing encounters are visible, simulated, colliding, and targetable from a new game, in addition to the two ambient Wraiths; they never phase in or out with player distance.
- A fresh Kagehama game now shows **six** enemies in total: four Wraiths spaced along the north fence (max four per viewport) and two southern-approach enemies. The playable settlement rectangle remains clear of enemy visuals, and every quest-stage combat group still activates on top of this fixed baseline.
- Tightened the `visible_enemies` contract: a defeated enemy leaves the set (and the obstacle list) once its death animation finishes, so killed ambience and ambient encounters never linger invisibly after a re-sync.
- Added regressions covering ambience visibility/blocking/targeting, settlement clearness, and finished-death removal. `compileall` passed and all **231 regression tests passed**. Headless spawn, north-road, and southern-home views were rendered and visually inspected: the starting town core is calm with NPCs, the north road shows a spaced row of four enemies, and the southern pair stands below the residential quarter.

## Pack-style main menu and NPC directional animation (2026-11-30)

- Restyled the title screen to match the pack reference entirely with procedural pixel art: enlarged red moon, distant castle with lit windows, animated waterfall, cherry-blossom branches with falling petals, stone lanterns, red banner poles with crests, a katana-carrying samurai silhouette before the torii, and the five menu buttons now carrying per-action icons (torii / scroll / gear / power), kanji labels, and woven wave-pattern borders.
- `compileall` passed; headless full-frame and close-up menu renders were generated and visually inspected against the reference (moon, castle, waterfall streaks, torii with hanging lanterns, samurai silhouette, lantern glows, banners, buttons, and footer all present).
- Completed NPC directional animation. Jin, Masanori, and Yurei now face the player entering their interaction range (``down, left, right, up``) and cycle a three-frame idle animation when idle; ``VillageWorld.update_ai`` drives all regional NPCs each frame.
- Corrected the supplied NPC sheet row order: the sheets' four direction rows are actually ``down, left, right, up`` (verified by per-row head-region inspection of all three sheets), not the previously assumed ordering. Left- and right-facing profiles now render from the correct rows and the up-facing row shows the true back view.
- Added six regressions (facing, range behavior, frame cycling, distinct drawn frames, world-driven animation, and sheet row semantics). `compileall` passed and all **237 regression tests passed**; headless village renders were visually inspected (Masanori's left profile, Jin's back view).

## Pack-style enemy sprite sets with per-region remaps (2026-11-30)

- Extracted the six common-enemy poses from the pack contact sheet (row 2 ENEMIES panel): `wraith_pack`, `cursed_villager`, `ronin_spirit`, `oni_minion`, `bandit_pack`, and `shadow_assassin` as 39-43 x 59 PNGs with flood-filled transparency; each was visually verified against a checkerboard.
- Added `onikage/art/enemies/pack_enemy_sprites.py` with a cached loader that derives a four-frame per-kind motion profile (float bob, stomp, sway) from each pose, flips for left facing, and keeps a procedural fallback. `Enemy.draw` renders any `sprite_key` in `PACK_ENEMY_IDS` through it with the archetype's scale.
- Remapped 24 archetypes in `onikage/encounters.py` so every region's roster mixes pack sprites with the existing families instead of repeating shared poses: burning (bandit/ember_raider, cursed_villager/ash_burner, ronin_spirit/cursed_samurai, temple_shade/cinder_judge), kagehama (wraith_pack/grave_acolyte, shadow_assassin/shade_stalker, cursed_villager/bell_warden), drowned (cursed_samurai/drowned_retainer, cursed_villager/tide_acolyte, wraith_pack/salt_oracle, shadow_assassin/undertide_matron), castle (bandit/oath_deserter, cursed_villager/crimson_standard_bearer, oni_minion/oni_brute), and realm (cursed_villager/memory_shade, wraith_pack/nameless_wraith, shadow_assassin/faceless_twin).
- Added four regressions (pack PNG existence/sizes/full-transparency borders, loader contract with unique walk frames and left-right flip identity, procedural fallback, and an archetype-key guard asserting every `ARCHETYPES` sprite key resolves to a loader family). `compileall` passed and all **241 regression tests passed**; headless lineup plus burning-village, kagehama, and drowned-temple views were rendered and visually inspected.

## Menu corrected to the pack reference (2026-11-30)

- User testing rejected the previous menu: the reference design five-entry layout with EXTRAS had drifted (four entries, dashed-looking wave borders, center hint text, and a different subtitle/footer treatment).
- Reworked the title screen to the reference: subtitle "THE CURSE OF - THE FIVE MASKS -" under the gold rule, two vertical red kanji to the right of the logo with a vermilion brush mark behind it, five solid gold-border buttons (NEW GAME / CONTINUE / SETTINGS / EXTRAS / EXIT) with per-action icons, the selected entry shown with an orange-red glow border and a left-pointing arrow cursor, stone steps leading up to the torii, the samurai now a back view with a billowing red cape on a rock ledge, and a footer of key-cap prompts (select / enter / esc) with "v1.0.0 | ONIKAGE PROJECT" on the right.
- Added a working Extras screen behind the new menu entry: a `GameState.EXTRAS` state accepted only from the menu, with a Credits column and an Endings gallery (HUMANITY / CURSE / EXILE) plus a BACK button; ESC or ENTER also return to the menu.
- Added five menu regressions (reference entry list, resume prepend, panel rendering, back-button click, and menu/extras state transitions). `compileall` passed and all **247 regression tests passed**; headless full-frame, title/buttons/footer/samurai close-ups, and the extras panel were rendered and visually inspected.

## Illustrated menu background text-clearance fix (2026-11-30)

- The project added a standalone illustrated title screen (`onikage/art/ui/main_menu_background.png`) with the live Pygame UI kept on top. User testing found covered text: the two-line subtitle ran under the first button, and with a session present the six-button stack started at y=220, covering the title bottom and the gold rule.
- Restored the reference one-line subtitle ("THE CURSE OF - THE FIVE MASKS -", ends y≈271), moved the five-button stack down (top y=288, bottom y=570), and clamped the stack top to y=288 so the six-button resume layout clears the title/subtitle block.
- Added a menu regression asserting the subtitle bottom and gold rule stay above the first button in both layouts. `compileall` passed and all **248 regression tests passed**; headless full-frame, title, resume, settings, and extras renders were visually inspected, and a booted `Game` cycled MENU → SETTINGS → EXTRAS without errors.
- Follow-up from live testing: the footer keycaps were fixed at 40px (ENTER overflowed into CONFIRM) and the action labels sat 5px below the keycap center line. Keycaps now size to their label, every footer element (key text, arrows, action words, version) is centered on one line by measured ink bounds, and a faint dark strip behind the row keeps the version text readable over the lit stone steps in the illustration. Pixel measurement confirmed keycaps (683–706) and labels (689–701) share a center; suite still 248 passing.

## Pack enemy ink-halo removal (2026-11-30)

- Live testing showed the `shadow_assassin` and `wraith_pack` enemies beside the village drawn with a black plaque behind them. Rendering all 46 archetype (sprite key, scale) combinations through `Enemy.draw` on a grass background showed the cause: every one of the six pack PNGs cut from the contact sheet's ENEMIES panel still carried the panel's dark ink-splash halo, which was invisible on the panel's near-black background and had survived the earlier pure-black border flood-fill.
- A brightness map showed a clean separation: the halo is dim (max channel ≤ 30) while every body colour is ≥ 31. A one-off cleanup (kept in `%TEMP%`, not the repo) floods from the border through transparent and dim pixels, drops dim specks that no longer touch the body, repaints a uniform 1px outline, and trims empty borders; each PNG grew by 2px (e.g. `shadow_assassin` 43x59 → 45x61). Backups of the originals were kept in `%TEMP%/onikage-pack-backup`.
- Verified on a checkerboard at 8x (clean silhouettes), in a second all-archetype render (no plaques), and in a real in-game frame with the player standing between the always-visible `grave_acolyte` and `shadow_assassin` at the village's south edge. The NPC sheets (Hana, Jin, Masanori, Yurei × 4 directions × 3 frames) and the player sheet were also inspected and are clean.
- Updated `PACK_SPRITE_SIZES` and added a regression asserting dim opaque pixels stay under 45% of each sprite (previously 53–69%, now 25–37%). All **249 regression tests passed**.

## Enemy awareness and behaviour overhaul (2026-11-30)

- Root cause of the old "every enemy charges on sight" behaviour: `Enemy.update` compared raw distance to an aggro radius with no facing, walls, delay, or memory. Distance aggro is removed. Perception, state, and rules now live in the new `onikage/enemy_ai.py`; `Enemy`, `VillageWorld.update_ai`, and `Game` only call into it.
- States: IDLE → PATROL → ALERT (filling `?` plaque during the detection delay) → HOSTILE (`!` plaque), then INVESTIGATE at the last known position, RETURN home, and DEFEATED. Patrol routes, waypoints, pauses, chase limits, and anti-flap detection cooldowns come from one frozen `BehaviorProfile` per personality.
- Perception: sight range, a facing vision cone (full circle for wraiths and guardians), a close-range sense that ignores the cone, an 8px-sampled line-of-sight test against solid blockers of 40px or more, sprint hearing, cursed-mask sight bonuses, and hearing of cursed-mask pulses. A hostile neighbour alerts nobody else unless its profile has a shout radius (bandits only), and the shout needs line of sight to the listener.
- Personalities: bandit, cursed samurai, forest spirit, oni brute, temple shade, wraith, guardian. All 46 archetypes are assigned explicitly in `ARCHETYPE_PERSONALITIES`; an unassigned archetype raises an error instead of silently using a default.
- Guardians stay dormant until Akihiro enters the 360x240 arena or engages them, show a seal ring while dormant and an expanding flash while waking (1.4s), and are clamped to the arena. Ordinary enemies never teleport: they walk with the same axis-separated collision as before, give up after 1.5s of being stuck, and try a perpendicular detour on the way home.
- Enemy-initiated combat: a hostile enemy with line of sight that stays within its preferred range for its engage delay starts the existing one-versus-one `RealtimeCombat` through the existing encounter checkpoint path, with the notice "<Name> attacks!". Combat, quests, progression, and save formats are unchanged; `Enemy.to_dict`/`restore` keep their format and reset the AI state.
- Feedback: `?`/`!` plaques with a detection-progress arc above enemies, bandit warning lines and the guardian wake-up as notices, and alert sounds (existing bundled foley reused through `GameAudio.play_alert`) that only play when the enemy is within 460px of Akihiro.
- Fixes found while testing: dormant guardians briefly perceived the player before activation (gated), slow enemies starved on diagonal movement because per-frame rounding dropped sub-pixel steps (fractional remainder is now accumulated), and the guardian wake-up notice claimed the arena was sealed when only the guardian is confined (text corrected).
- Verification: `compileall` passed and all **282 regression tests passed** (249 existing plus 33 new in `tests/test_enemy_ai.py` covering the ten requested scenarios, wall/line-of-sight variants, hearing rules, cooldown, restore, defeat, profile coverage, and `Game` integration). Headless runtime runs through the real `Game` loop confirmed: an always-visible wraith went ALERT at frame 0, HOSTILE at frame 72, and started combat at frame 153 with "Cedar-Wood Wraith attacks!"; the same enemy went ALERT then INVESTIGATE with no combat when Akihiro left before detection; the Ashen Oni stayed IDLE outside its arena, woke with the expanding ring on entry, walked to Akihiro, and engaged at frame 231; `?`/`!` plaques and the wake-up ring were inspected in zoomed captures; a 600-frame update-and-render loop ran without errors. Not verified: a live interactive play session by a person; all checks were headless with the dummy video and audio drivers.

## Audio system integration (2026-11-30)

- Sources inspected before any wiring: `Japanese Music Pack.zip` (7 music tracks) and `JHorror_Night_Sounds_FREE_v1.0.2.zip` (1 seamless ambience loop plus 2 one-shots), alongside the Kenney RPG Audio effects already bundled. The packs contain no per-region ambience for five regions, no enemy or boss voices, and no per-mask recordings, so none were invented. Every bundled file is a byte-for-byte copy; nothing was re-encoded. `onikage/art/audio/manifest.json` lists all 19 files with path, use, original name, license, size, duration, and SHA-256 (34.4 MB total).
- New `onikage/art/audio/manager.py` (`AudioManager`) replaces the old `GameAudio`/`sfx.py` (the previous entry's `GameAudio.play_alert` is now `AudioManager.play_alert`). Music streams through `pygame.mixer.music` with a manual crossfade (fade-out, load, fade-in, driven by `AudioManager.update(dt)`); one track per menu, region, and boss. Ambience owns reserved mixer channel 0 (`set_reserved(1)`), so only one regional loop can ever play and effects cannot take its channel. Effects play through 16 channels with a per-clip cooldown (0.08s default) instead of stacking copies. Music, ambience, and effects are separate buses multiplied by a master mute. Missing files log a warning and are skipped.
- Scene changes drive audio through `GameManager.on_change` → `Game._refresh_audio_scene()`: menu/settings/extras play the menu track; exploration plays the current region's track and ambience; any boss fight (the five guardians and all 31 regional minibosses, through the new `Enemy.is_boss`) plays the boss track and fades ambience out. Combat sounds come only from `RealtimeCombat.events` (`enemy_attack`, `player_hit`, `player_hurt`, `counter`, `boss_phase`, `mask_ability`), drained once per update in `Game._update` — nothing is played from render code or per-frame without an event. Footsteps alternate two clips every 0.38s of actual movement.
- Honest mapping: Spirit Realm ambience loop (`railroad_crossing_distant_loop.wav`); Kagehama Village gets a shishi-odoshi accent every 9–22s on the ambience bus; the other four regions have music only. All five masks share one real wind-chime equip sound (the pack has no per-mask recordings); this is stated in the manifest notes rather than presented as mask-specific.
- Settings: new `onikage/art/audio/settings.py` (`AudioSettings`, `AudioSettingsStore`; defaults music 0.6 / ambience 0.45 / sfx 0.7, not muted; saved atomically to `%USERPROFILE%\.onikage\audio.json`, versioned, corrupt or missing files fall back to defaults). The Settings panel has Music/AMBIENT/SFX sliders, MUTE, RESTORE DEFAULTS, FULLSCREEN, and a Back button; arrow keys move and adjust, sliders drag with the mouse. The Extras credits add the required music credit ("Free Music : MOMIZizm MUSiC", music.storyinvention.com), the J-Horror free-pack credit, and Kenney CC0.
- Licenses: `onikage/art/audio/LICENSES.md` quotes the music pack terms (commercial use allowed, credit required) and summarises the J-Horror free-sample terms (use in games allowed, no redistribution as a sound pack); the original documents stay in `onikage/art/audio/licenses/`.
- Bugs found and fixed by the new tests: `pygame.mixer.reserve` does not exist in Pygame 2.6.1 (crash on startup; now `set_reserved`); the ambience loop was never loaded so regional ambience silently never played; a clip that failed to load was still listed as loaded; music started at full volume for one frame before its fade-in applied; boss music only covered guardians, not minibosses; muted playback still started silent sounds (now skipped).
- Verification: `compileall` passed and all **311 regression tests passed** (282 existing plus 29 new in `tests/test_audio_system.py`: manifest completeness, preload, missing files, music per menu/region/boss, crossfade, no-op repeats, no full-volume blip, reserved channel surviving 40 effect plays, village accent timing and bus, cooldown de-duplication, combat-event mapping, `Game._update` forwarding, mask sound, footsteps, independent buses, mute/unmute, persistence, corrupt-file fallback, restore defaults, shutdown, slider geometry, click/drag/keyboard through the real `_handle_events`). A headless runtime run through the real `Game().run()` loop (dummy video and audio drivers, temp save and settings paths) confirmed with no errors: menu music from boot; settings open, slider dragged 0.25 → 0.75, mute, restore, back, with the settings file written; new game → village track; walking produced alternating footsteps; travel to the Spirit Realm started the ambience loop on channel 0; engaging the Ashen Oni switched to the boss track and faded ambience out; combat produced `enemy_attack`, `player_hit` → `hit_landed`, `player_hurt`, and `boss_phase` sounds (peak 4 of 16 channels busy, channel 0 untouched by effects); victory returned region music and ambience; the menu faded ambience out; shutdown left no busy music or channels. Not verified: how anything sounds on real speakers (all checks used the dummy audio driver), and no live interactive play session by a person.

## Kagehama ground tiles cut from the 32px reference pack (2026-12-02)

- Measured `reference_art/kagehama_reference_atlas.png` (1536x1024, opaque RGB, background (12,16,19)) by byte-reading it in pygame instead of trusting the image viewer. Content bands: (9,94) grass, (100,188) packed earth + paving, (194,278) and (286,365) one continuous road illustration, (373,975) props and buildings. Bands 0-1 hold 15 cells each with non-uniform widths (88-100px), so cells were found by background-run detection rather than an assumed grid.
- Bands 2-3 cannot be sliced into edge tiles: they are a painted scene, not a tile set, and their stone scale does not match band 1. Per the pack brief, transitions were recreated instead of pretending the crops were usable.
- New `onikage/art/tiles/kagehama_ground_atlas_v2.png` (480x64, 15x2 cells, fully opaque): each cell trimmed to its content box, inset 10px to drop the painted ~2px frame and the vignette that faded over the next 8px (border/interior luminance ratio moves from 0.39-0.90 to 0.77-1.26), then scaled to 32x32. Row 0 = 15 grass cells, row 1 = 6 packed earth + 9 paving cells.
- `onikage/art/tiles/village.py` now returns a `VillageTerrain` (plain grass, accent grass, earth, paving) instead of one grass/road pair. Plain grass is the tone-matched set (0, 3, 8, 10 with plain 0 weighted 3:6); the 11 flower/leaf/stone cells are accents drawn on 1 tile in 29. Paving keeps only the six grey-dominant cells (saturation 26-33) and drops the three mossy ones (44+) that made the main street patchy. The old `kagehama_ground_atlas.png` is removed; `onikage/art/tiles/manifest.json` documents the atlas, the rejected bands, and the crop parameters.
- `VillageWorld._draw_tiles` picks variants with a 2D integer hash (`_tile_variant`) because the old `column*7 + row*11 + column*row` formula repeated along diagonals and read as a quilt. Road edges are now real texture: `_road_edge_surface(mask, paved, variant)` blits 1px strips of the neighbour's road cell into the grass tile along each flagged side with a 3-5px jagged depth, plus a 7px wedge where contact is diagonal only. The main street (rows 17-23) paves, the side lanes stay packed earth. The old procedural `_road_transition_surface` pixel-sprinkler and `_draw_road_transition` are gone.
- Performance: the first version cleared 1024 pixels per edge tile with `set_at`, giving a 237ms first frame and p95 30.9ms. Strip blits plus pre-building the 192 straight-edge combinations during `VillageWorld.__init__` (21ms of load) brought the walk to median 5.0ms and p95 8.1ms; only the very first draw of the session (145ms, all sprites converting for the display) is above 20ms in a 60-frame pan.
- Verification: 319 tests pass (8 new in `tests/test_village_terrain.py` for atlas size/opacity, no painted frame, terrain composition, missing-atlas fallback, variant scatter, edge clipping, cache determinism, and drawn tiles matching the expected cells; `test_terrain_atlas_clean.py` and `test_environment_atlas.py` repointed to v2, with the pale-outline rule now failing only when an outline covers a border quarter rather than flagging legitimate flower highlights). Runtime: headless real-`Game` walk over five village viewpoints with screenshots (`%TEMP%/onikage-32px-out/runtime_*.png`) and a timing report, no errors. Not verified: how the ground reads on a real monitor at 1x, and the other five regions (still on their old atlases).

## Five chapter tile sets cut from the 32px reference pack (2026-12-02)

- Measured each `reference_art/<region>_reference_atlas.png` (all 1536x1024) the same way as Kagehama: background-run detection, not an assumed grid. Cedar Forest 5 bands (11/11/11/16/14 cells), Burning Village 3 (11/11/6), Drowned Temple 5 (11/11/13/15/4), Kurogane Castle 3 (11/11/11), Realm Between Worlds 4 (11/11/13/11). Bands 0-1 are the tile bands; later bands are props, stairs and buildings.
- Every candidate cell was scored on two things: wrap seam (left/right column plus top/bottom row luminance difference) and a painted-frame ratio (2px border luminance over interior luminance). The reference sheets paint a light outline inside each cell, so the inset search runs 0-28px and the objective is `seam + 400 * max(0, 0.90 - frame_ratio)`; without that weight the crop keeps a visible grid line in-game.
- Numbers alone picked wrong art. Rendering all 22 tile-band cells per region as a labelled contact sheet and reading it by eye removed grey pebble blobs from Cedar Forest, lily pads and a submerged arch from Drowned Temple, red maple carpets and the Kurogane crest medallion, and double swirls from the Realm.
- New `onikage/art/tiles/regions/<region>_tiles_v2.png` (256x32, 4 ground + 4 path, fully opaque) for all five regions. Shipped worst values across the 40 tiles: seam 16.2, painted-frame ratio 0.923-1.176 (the village rule is 0.90-1.15; the two outliers are lit paving, not outlines). The older `<region>_tiles.png` sheets stay in place as fallback, per the pack rule not to delete until replacements pass.
- Realm Between Worlds is documented honestly: every other dark void cell keeps a painted vignette (one measured 0.485), so ground tiles 1 and 3 are horizontally mirrored copies of ground 0 and 2 rather than separate reference crops. No pixels were invented.
- `onikage/art/tiles/edges.py` now owns the shared helpers (`tile_variant`, `neighbour_mask`, `road_edge_overlay`, `EDGE_VARIANTS`) that Kagehama used privately, and `region_tiles.py` uses them, so all six regions get the same jagged ground-to-path transition from one implementation. `VillageWorld` keeps its method names and delegates. `atlas_path()` prefers `_tiles_v2.png` and falls back to the legacy sheet.
- Verification: 330 tests pass (11 new in `tests/test_region_terrain.py`: v2 atlas present/size/opacity, legacy fallback, no painted frame on any tile, tonal families and path-over-ground readability, variant scatter without stripes, neighbour bit order, edge blended only on the touching side, regions and village byte-identical from one builder, cache determinism, every region map resolving an atlas, shared variant budget). Runtime: a real `Game` in each of the five regions, auto-picked road/edge/open viewpoints, 8-step camera pans with timing and screenshots (`%TEMP%/onikage-region-runtime/`), no errors; median frame cost 8.3ms (Burning Village) to 12.6ms (Cedar Forest), p95 9.9-13.5ms, and the only frame above 20ms is the 34.7ms first draw of the session. Not verified: how the ground reads on a real monitor at 1x, and the prop/building bands (task 49).

## Reference buildings, trees and props cut and wired in (2026-12-02)

- Extracted 126 transparent sprites into the new `onikage/art/assets/region_props/v2/` directory plus `manifest.json`. Method: 8-connected component labelling against each `reference_art/<region>_props.png` sheet's corner colour, exterior flood fill so interior shadow stays opaque, tight crop, no rescaling and no invented pixels. Every entry records its source sheet, source index, source box, measured size, role and anchor.
- Composite rule, applied to seven groups (Kagehama `#103/#104`, Cedar `#23`, Drowned `#34/#53`, Kurogane `#66/#67`, Realm `#57/#59`): their silhouettes overlap, so no full-height transparent column exists anywhere inside them. Slicing would clip roofs, so they ship whole and are labelled `composite`. Nothing wired into a slot is a composite.
- Legacy sheets are untouched and still load as fallback: `prop_surface()` prefers `v2/<name>` and falls back to the sheet beside `ASSET_DIR`, and `prop_name()` degrades to the legacy name whenever a variant file is missing. `VillageWorld` keeps its old house/tree paths for the same reason.
- Wiring: `PROP_VARIANTS` gives every region its own house, tree, fence and lantern variant lists (one to four homes, three to five trees, two fences, one or two lanterns) chosen by slot index; `region_depth_entries` and `draw_region_prop` resolve through it. Kagehama uses `kagehama_house_v2.png` for all eight lots (mirrored on alternating lots) and a five-name tree cycle. Fences stopped being region-mirrored because the reference fences are asymmetric.
- The reference sprites are much wider than the old procedural sheets, so footprint-only clearance was no longer proof. Three placement bugs surfaced and were fixed: `cedar_forest` and `kurogane_castle` fence slot 0 painted over the road (moved to (520, 730) and (400, 740)); the western village lot at (210, 840) sat where a 322px home could not clear the road on either side (re-sited to (300, 840)); and village tree planting ignored canopy width (now the trunk spot plus the 8px ground band must both miss roads and every village quest site, including the two in `VillageWorld.quest_sites`, which is why that dict is now built before `_make_trees`, itself now an instance method).
- Homes that still overhang a road are nudged instead of rescaled: `VillageWorld._house_dx` searches the smallest horizontal offset whose painted band is road-free, bounded by the lot's own slack. Applied offsets are 0, -25 and +42px against slack of 66, 58 and 56px, so no home leaves its footprint.
- Verification: `compileall` passed and all **335 regression tests pass** (330 existing plus 5 new). `tests/test_unique_map_layouts.py` was repointed at the wired names, so `test_regional_props_avoid_road_tiles` and `test_regional_prop_pixels_meet_their_declared_ground_anchor` now fail if a v2 variant paints a road or misses its anchor; fences gained their own bottom-edge assertion; a new `ReferencePropLibraryTests` checks the manifest lists exactly the PNGs on disk, that each recorded size matches the file, that legacy sheets were not overwritten or duplicated into `v2/`, and that every wired variant resolves to a non-composite library entry. Village homes and canopies are now audited as painted pixels, not footprints.
- Runtime: a real `Game` was stepped 45 frames per world with a panning camera in the dummy driver. Update cost is 0.18-0.28ms and draw cost 9.9-13.7ms per frame (village 10.2ms, Drowned Temple 12.7ms, Cedar Forest 14.0ms), with 6 homes and 7.6 trees per frame in Kagehama and 7.4-12.6 reference props per frame in the regions. Screenshots: `%TEMP%/onikage-props/runtime/<region>.png`. A separate overlap audit reports zero prop/road overlaps and no quest site blocked by scenery.
- Not verified: how the new props read on a real monitor at 1x, and no live interactive play session by a person. Still flat procedural rectangles that the pack has not replaced: Kurogane Castle's `rubble`/keep shells and Realm Between Worlds' `fragments` panels read as dark slabs with a single pale line, and Drowned Temple shows the same panels. That is task 36 work, and the reference `composite` groups are the likely source for them.

## Village props moved off the walkable paths (2026-12-02)

- Reported from play: "looks good but random carts are in the pathway". Landmarks and lanterns are paint-only (they add no collider), so anything drawn onto a path reads as a blocked road. Audited every entry in `VillageWorld.decorations` against the painted pixels rather than the anchor point: the 8px ground strip for lanterns, shrines and barrels, and the whole sprite for the stalls, well, cart and garden. Eight offenders: the southern market stall at (1080, 1370) covered 24 road tiles (its ground band alone sat on six tiles of the east-west path), the north-west barrel covered two, and four of the eight reference lanterns planted their 33px plinth on the street.
- The old lantern layout was measured against the 24px procedural lantern, whose centre point the existing test checked. `kagehama_lantern.png` paints 33px wide, so a verge-safe centre no longer implies a verge-safe base.
- Re-sited by hand against the road grid, keeping each prop in the district it was authored for: market (1080, 1370) → (976, 1500) on the south-west corner of the southern crossroads, barrel (490, 540) → (490, 505) on the north verge, and the southern lantern row (260, 703) (500, 639) (1110, 607) (1370, 639) → (260, 715) (500, 655) (1110, 620) (1370, 690). The stall was also moved 72px west after a screenshot showed the cherry tree at (1160, 1516) hiding its awning.
- Verification: `compileall` passed and all **337 regression tests pass** (335 existing plus 2 new in `tests/test_unique_map_layouts.py`): `test_village_landmark_paint_stays_off_roads` tests the full sprite of every stall, well, cart and garden, and `test_village_prop_bases_stay_off_roads` tests the plinth strip of every lantern, shrine and barrel while still allowing tall props to overhang a path. The overlap audit now reports zero road tiles for all 18 village decorations and zero for the regional props, and 31 village trees are unchanged. Screenshots of the new positions: `%TEMP%/onikage-props/landmarks/verge_market_south.png`, `verge_barrel_north.png`, `verge_lanterns_west.png`, `verge_lanterns_east.png`.
- Not verified: how the verges read on a real monitor at 1x; the checks are headless pixel audits plus rendered screenshots, and no live interactive play session by a person.

## Burning Village houses rebuilt from its own scorched art (2026-12-02)

- Reported from play: "in scorched fix broken houses". Two separate defects were behind the screenshot. The chapter inherits the Kagehama settlement plan, and only the Burning Village keeps those eight lots (the other four regions set `buildings = []`), so every one of them was painted with the intact `kagehama_house_v2.png`: warm lit shoji, potted plants, healthy roof tiles, in the middle of a burned-out chapter. On top of that, `BurningVillageWorld._draw_charred_building_marks` drew a flat black jagged polygon plus three strokes over each lot rect. That overlay was written for the old procedural shells; the reference homes are 132-233px tall and stand above their lot rect, so the polygon landed across the roof tiles and read as a collapsed hole.
- Each chapter now supplies its own homes through `VillageWorld.HOUSE_SPRITES`, read by `house_sprite(index)` and passed down to `draw_village_building`, `house_bounds` and `house_band`. The Burning Village cycles its four pack variants over the eight lots: `v2c` (burnt-out frame in rubble), `v2` (roof alight), `v2d` (torn roof, banner) and `v2b` (collapsed roof, fire inside), so no two neighbours share a silhouette. `_draw_charred_building_marks` is deleted; the pack sprites already carry the fire, ash and rubble.
- Second bug found while wiring this: `_house_dx` called `VillageWorld._is_road`, which bypasses the subclass override, so every chapter nudged its homes against Kagehama's routes. It is now a classmethod against `cls._is_road`, which is why the Burning Village lot nudges changed from [0, -25, 0, 0, 0, 0, 0, 42] to [-4, 27, 0, 0, 0, 0, 0, 0].
- Third: the same audit over all six chapters found five barrels painting over their own chapter's roads (Burning Village (490, 540), (1370, 735), (1210, 500); Kurogane Castle (930, 470); Realm Between Worlds (950, 470)). Re-sited to the nearest road-free verge: (522, 508), (1346, 735), (1210, 476), (802, 446) and (950, 414).
- Verification: `compileall` passed and all **339 regression tests pass** (337 existing plus 2 new in `tests/test_unique_map_layouts.py`): `test_chapter_house_paint_stays_off_its_own_roads` measures every lot's painted band with the sprite that chapter actually draws and against that chapter's own routes, and `test_each_chapter_homes_its_lots_with_its_own_art` fails if a region lot is roofed with art outside its `PROP_VARIANTS` house list. The three earlier village-only placement tests are now chapter-wide (`test_chapter_landmark_paint_stays_off_roads`, `test_chapter_prop_bases_stay_off_roads`, plus `test_village_canopy_paint_stays_off_roads` for Kagehama's trunks). Audits report zero road tiles for all 47 decorations and all 16 chapter lots, and a headless real-`Game` pass over the six maps still draws every frame (Burning Village 5.9 homes and 9.0 region props per frame, 11.1ms draw). Screenshots: `%TEMP%/onikage-props/scorched/`.
- Not verified: how the ruined roofs read on a real monitor at 1x, and no live interactive play session by a person. The flat dark slabs still drawn procedurally in Kurogane Castle, Drowned Temple and Realm Between Worlds are task 36 work and were not touched here.

## Settings sliders no longer reset each other (2026-12-02)

- Reported from play: "fix the settings because if i lower the music volume then the sfx volume the music volume resets". Reproduced headlessly before touching anything: `AudioSettings.normalized()` declares its defaults in its own signature (`music=0.6, ambience=0.45, sfx=0.7, muted=False`), and all three Settings mutators called it with a single keyword, so every unmentioned channel was rebuilt from those literals. Dragging MUSIC to 24% then SFX to 30% produced `music=0.6, ambience=0.45, sfx=0.3`. The same reset happened on the keyboard step and, less visibly, on MUTE ALL, which silently pushed all three levels back to defaults.
- Fix: `AudioSettings.replaced(**changes)` merges the named fields over the current instance before normalising, so changing one row leaves the other channels alone. `onikage/game.py` now uses it at all three sites (`_set_audio_level`, the mute toggle and `_step_audio_setting`). `normalized()` is unchanged and still the entry point that clamps and coerces a complete set of levels; `replaced()` feeds it the current values for the rows the player did not touch.
- Verification: `compileall` passed and all **341 regression tests pass** (339 existing plus 2 new in `tests/test_audio_system.py`). `test_replaced_changes_only_the_named_fields` pins the dataclass contract including clamping and the no-change case; `test_each_audio_row_keeps_the_other_channels` drives the real `_handle_events` path for a slider drag, an arrow-key step, the mute toggle and RESTORE DEFAULTS, and checks the persisted JSON matches. The old `test_click_drag_and_keyboard_change_and_save_levels` still passes — it had asserted `sfx == default` after only touching music, which is why the bug survived it.
- Runtime: a headless replay of the exact reported sequence through the real event loop (`%TEMP%/onikage-props/onikage_settings_fix.py`, screenshots in `%TEMP%/onikage-props/settings/{old,fixed}/`) shows the before/after side by side. Before: music 0.24 → 0.6 when SFX moved, ambience 0.8 → 0.45 when the music arrow stepped, everything → defaults on mute. After: music 0.24 → 0.34, ambience 0.8, sfx 0.3 all hold through the mute toggle, and the saved file reads back the same three levels. The rendered panel at the reported moment shows MUSIC 24%, AMBIENT 45%, SFX 30%.
- Not verified: actual audible volume on real hardware. Every check here is headless (dummy audio driver), so it proves the stored and rendered levels, not what the mixer does to a speaker. No live interactive play session by a person.

## Burning Village homes cleared off the roads (2026-12-02)

- Reported from play: "see those houses its in the way fix it please", with a live screenshot of a large burning home standing in the walkable path.
- Two defects were behind it. `VillageWorld._house_dx` only tested each home's bottom 8px band (`house_band`) against the chapter's roads, so a lot could pass while its walls still painted over the route; and `_refresh_scenery_obstacles` built every building collider from the untouched lot rect (`rect.x - 12`), ignoring the nudge `_house_dx` had just chosen. The sprite moved and its blocker did not, so the player was stopped by an invisible wall on the old footprint while walking straight through the painted house.
- Fix: `_house_dx` now clears two regions against `cls._is_road` — the walls (the painted sprite bounds clipped from `rect.top` downward) and the collider — and returns the smallest |dx| ≤ 64 that clears both. A roof eave may still overhang a path, which is paint above head height; walls and blockers may not. Colliders are now built with `rect.x - 12 + dx` so the blocker follows the sprite it guards.
- Chosen nudges: Burning Village `[-10, 27, 0, 0, 0, -17, 0, 0]` and Kagehama `[0, -25, 0, 0, 0, 0, -12, 42]`. Burning Village lot 0 steps 10px west and lot 1 27px east, both off the north escape; lot 5 steps 17px west, off the south ally. The other lots were already clear.
- One opponent had to give ground: `burning_village_ash_burner_12` spawned at (752, 164), inside lot 1's rebuilt footprint, so it now relocates to (832, 164) through `VILLAGE_SPAWN_RELOCATIONS` (the same mechanism that already rewrites fresh spawns and migrates legacy saves).
- Verification: `compileall` passed and all **342 regression tests pass** (341 existing plus 1 new). `test_chapter_house_paint_stays_off_its_own_roads` was rewritten to assert both the wall rect and the collider miss every road tile of the chapter being built, and `test_chapter_house_colliders_follow_their_nudge` fails if a collider is still built from the un-nudged rect.
- Runtime: a real `Player` (24x36, `WALK_SPEED` 170) was stepped along three routes in all six chapters — west→east along the main road, road→north escape, road→south ally — against home colliders only, and reached every destination in all six. Against the full obstacle list the only remaining blockers on the Burning Village road are ambient opponents and the Ashen Oni guardian, which block by design; no home, prop or lantern is among them. Annotated 1:4 overlay maps (roads green, painted home art blue, colliders red) and per-lot views rendered through both depth layers: `%TEMP%/onikage-props/scorched/overlay/` and `%TEMP%/onikage-props/scorched/after2/`.
- Not verified: how the new verges read on a real monitor at 1x, and no live interactive play session by a person. Ambient opponents still stand in the road bands by design, and several spawn positions in the Burning Village ring sit in front of home art; neither was changed here because both are placement-style choices, not blockers.

## Regional props actually reach the screen, gates cut from the pack (2026-12-03)

- Reported from play: "the gate has a new asset but why not implemented and the house is still in the way when entering also the map in the burning village is large but there is nothing in the right side and the bottom please add some to make the map look good AND REMEMBER USE THE ASSETS I GAVE YOU".
- **The root cause was a rendering bug, not missing content.** `region_props.region_depth_entries` unpacked `SLOT_KINDS.items()` as `for kind, slot`, but that dict maps the renderer's slot name (`region_house`) to the layout's kind (`houses`). It therefore looked up `data["region_house"]`, found nothing, and returned an empty list for every chapter. All 63 Burning Village props and every other region's pack scenery had been placed, validated and cached — and never drawn once. This is why the east half and the south quarter were bare turf even after the earlier placement pass, and why the entry home looked "still in the way" in one spot while the rest of the map looked empty.
- Fix: the loop now reads `for slot, kind in SLOT_KINDS.items()`. `test_every_layout_slot_reaches_the_depth_renderer` was added because every existing placement test read `REGION_LAYOUTS` directly, so a layout could be perfectly road-clean and still paint nothing; it now compares the full set of `(slot, name, x, y)` the renderer emits against the layout tables for all five regional chapters.
- Burning Village route network extended from five corridors to eleven so the new dressing sits on ground the player actually walks: `bazaar` (cols 56-79, rows 17-21, carrying the evacuation route through the merchant quarter past the eastern gate), `ladder_west` (cols 28-32) and `ladder_east` (cols 51-55) dropping to the canal, `avenue` (cols 66-70) as the firebreak, `canal` (rows 52-55) across the south, and `kiln_lane` (cols 12-16, rows 43-55) as a dead end to the salvage camp. One barrel decoration moved (990, 760) → (1090, 760) because the new `ladder_west` ran through its plinth.
- The entry blocker is gone for good: the old `REGION_LAYOUTS["burning_village"]["houses"][0]` painted a 295x233 home across 55 road tiles beside `ENTRY_POINT`. Layout slots now name their own sprite instead of relying on the variant cycle, so a route redesign cannot silently repaint a different silhouette over a cleared path, and `test_regional_props_avoid_road_tiles` measures the whole painted rect for `houses`, `fences`, `props` and `landmarks` (plinth band only for `trees` and `lanterns`, whose canopies may overhang). Offenders re-sited: Burning Village houses 0 and 1, `cedar_forest` house 1 → (1740, 888), `kurogane_castle` house 2 → (1100, 1024), `realm_between_worlds` house 1 → (832, 768).
- Travel gate is now the pack art. `_draw_scorched_pass_gate` no longer builds a torii out of flat vermilion rectangles; it grounds `kagehama_torii_v2.png` (190x134) at (1696, 700), which lands entirely inside the existing interaction footprint `Rect(1600, 505, 192, 240)` and straddles 12 road tiles, so the player walks through it. The ground shadow and the SCORCHED PASS panel are kept.
- Each chapter now has a visible return arch, which none of them had before: `RETURN_GATE_PROP` per region (`burning_village_torii_v2`, `drowned_temple_arch_v2`, `cedar_forest_torii_v2`, `kurogane_castle_bell_torii_v2`, `realm_between_worlds_torii_v2`), grounded through the new `VillageWorld.return_gate_anchor()` at `max(RETURN_GATE.centerx, width // 2 + 10)`, `RETURN_GATE.bottom + 26` so no arch clips off the west edge. `test_chapter_exits_are_painted_from_the_reference_pack` checks the file exists in the v2 pack, the paint is in world bounds, and it overlaps the walkable gate rect.
- Performance: enabling props initially cost 9.3 ms/frame in the Burning Village (10.8 → 20.1 ms). A profile showed `layout_entry` calling `Path.exists()` twice per slot per frame — 130 disk stats per frame. Name availability is now resolved once through `_resolved_name` (lru_cache), and props cost **0.67 ms/frame** (10.39 → 11.06 ms). Kagehama is unchanged at 7.6 ms.
- Verification: `compileall` passed and all **345 regression tests pass** (343 existing plus 2 new). Runtime: 90 stepped frames through a real `Game` (`_start_new_game`, real `Player`, both depth layers plus `pygame.display.flip`) in all six chapters with no error, each regional chapter reporting its return prop. Headless renders at `%TEMP%/onikage-props/`: `rt_kagehama_gate.png`, `r_burning_village_{entry,east,south,canal}.png`, `r_{drowned_temple,cedar_forest,kurogane_castle,realm_between_worlds}_wide.png`. The east view now shows 18 props and the south/canal views 26 and 22; the entry view shows the road clear with the burning torii on the west.
- Not verified: no live interactive play session by a person, and how the dressed east/south quarters read on a real monitor at 1x. The dark grey rectangles in the Kurogane Castle floor are tile-layer art, confirmed present with props disabled, and belong to task 36. Ambient opponents still stand in the Burning Village entry band by design.

## Quest dialogue now follows journal state (2026-12-03)

- Reported from play: "fix hana's task because after the shrine thing its still the same dialogue and check all quests if its good review all". Scope was agreed as **system + Hana authored**: build the state-aware dialogue layer, write every beat for Hana's eight quests, and give the remaining givers a small authored template set. Not the ~270 lines that full authoring of all 90 quests would need.
- **Root cause:** `NPC.lines` is assigned once in the constructor (`onikage/npc.py:16`) and `game.py:1357` passed that tuple straight to `DialogueSystem.start()`. Nothing in the repo ever rewrote it, so every giver was a recorded message. The journal advanced correctly (`Quest.current_objective` reads `stage_index`), which is why the quest tracker moved while the conversation did not.
- New `onikage/npc_dialogue.py` resolves the conversation from the journal at the moment of talking, with priority **ready-to-turn-in > open quest > new request > idle**, and hands in the quest the same way `QuestLog.ready_for` / `available_for` pick it, so the lines cannot promise a request the panel will not offer.
  - `QuestBeats(offer, progress, turn_in)` per quest. All eight of Hana's quests are authored: `village_shrine_prayer`, `names_on_stone`, `bell_without_a_ringer`, `unburied_warning`, `bellmakers_debt`, `well_of_counted_names`, `bridge_of_borrowed_voices`, `road_before_the_gate`. Progress is indexed by stage and clamps on the long filler quests.
  - A quest whose current stage contains only `talk` objectives aimed at this giver speaks the hand-in lines. Every generated quest ends with a synthetic talk-to-giver stage, so the hand-in *is* the conversation; without this the giver would still be reminding you to come back while you were standing there.
  - An empty `offer` means the NPC's own introduction stays authoritative — Hana's shrine request is still the three lines that were written for it, unchanged.
  - `GiverVoice(offer, progress, turn_in, idle)` templates keyed by giver cover the other six givers with the quest title substituted. Jin's seventeen jobs and the Castle Warden's fifteen no longer open with identical words: the introduction is kept and the request is named.
- Second defect fixed, found while reviewing the quests: **ESC abandoned the turn-in.** `GameState.DIALOGUE` handled K_ESCAPE by clearing `dialogue.active` and returning to exploration without calling `_record_quest_event("talk", speaker)`. A player who skipped the rest of a conversation left the quest sitting on its final stage with `ready_for(giver)` empty. The closing logic is now `_finish_conversation()` and both the last line and ESC run through it.
- Quest review, all 90 definitions: structure is sound — every quest has a giver, a turn-in target, at least one stage, rewards, and a reachable `talk` finale; all seven turn-in givers are walkable NPCs returned by `VillageWorld.find_villager`, so no quest strands on an unreachable character; every quest completes both in isolation and in one continuous run.
- Review findings still open, deliberately not changed here:
  - **50 of 90 quests carry auto-generated objective text.** The six eight-stage Kagehama fillers (`well_of_counted_names`, `millers_final_measure`, `bridge_of_borrowed_voices`, `field_that_refused_rain`, `watchmans_extra_bell`, `road_before_the_gate`) have 14 such objectives each, and they reuse the same six sentences across quests — "Defeat Shade Stalker at the first approach" appears in all six. Content work, not a bug.
  - Masanori, Village Elder has no offerable quest at all on a fresh save; all fourteen are gated behind other quests, the first behind Hana's `names_on_stone`.
- Verification: `compileall` passed and all **356 regression tests pass** (345 existing plus 11 new in `tests/test_npc_dialogue.py`, and `test_villager_prompt_starts_the_target_dialogue` rebuilt against a real journal). New coverage: the request is never repeated after the objective is done, priority matches the panel, the tracked quest drives the conversation, every giver has a voice, no giver is ever left with an empty tuple (`DialogueSystem.start()` raises on one), conversations stay within the three page dots the panel draws, and each line fits the three wrapped rows `DialogueSystem.draw()` renders at the real 18px DotGothic16 body font.
- Runtime, through a real `Game` and its event queue: Hana opens with the shrine request, gives the stage reminder after accepting, says "You went. I heard the bell from the well house" after the prayer, completes on the talk, and then offers `names_on_stone` with three further quests unlocked. ESC on the first page of that hand-in now leaves the quest `READY_TO_TURN_IN` and opens the offer panel. 144 dialogue pages across all seven givers and three states each rendered through `DialogueSystem.draw()` on a real surface with no error. Scratch harnesses: `%TEMP%/onikage-props/onikage_dialogue_flow.py`, `onikage_esc_check.py`, `onikage_beat_sweep.py`, `onikage_render_beats.py`.
- Not verified: no live interactive play session by a person. The six other givers speak authored *templates* with the quest title substituted, not per-quest lines, and the later-stage reminders on the eight-stage quests repeat one authored line across stages 4-6.

## Kagehama's travel arch moved to its own eastern road exit (2026-12-03)

- Reported from play, with a live Kagehama screenshot showing the SCORCHED PASS torii standing in the middle of the map with the "[E] INSPECT" prompt on it: "can you put it to the right instead of there?". The user then asked for the whole pass to be pushed once finished.
- **Root cause:** every chapter inherited Kagehama's `TRAVEL_GATE = Rect(1600, 505, 192, 240)` and `PASS_GATE_ANCHOR = (1696, 700)`. Kagehama's road actually runs east to the map edge, so the arch sat mid-settlement while the real exit was elsewhere; the other five chapters end their road near column 53, where that same rect *is* the exit.
- `VillageWorld.TRAVEL_GATE` → `Rect(2432, 544, 192, 160)` and `PASS_GATE_ANCHOR` → `(2528, 640)`, which puts the torii on the eastern road at tile (79, 20) — 24 road tiles inside the new footprint, the painted 190x134 arch fully inside the rect, and the one blocker inside the rect is a 24x13 ground decoration, not the arch.
- The five regional chapters keep `Rect(1600, 505, 192, 240)` explicitly so they no longer inherit Kagehama's move. Their anchors are (1696, 700) for Burning Village / Cedar Forest / Realm Between Worlds and (1696, 640) for Drowned Temple / Kurogane Castle, because tile (53, 21) is not road in those two chapters; both anchors sit on road and the paint still fits the rect.
- `game.py` now reads `gate = self.world.TRAVEL_GATE` instead of the hardcoded village rect, and `_return_travel_option` carries a per-chapter landing so returning to a chapter drops the player inside that chapter's own arch (Kagehama (2472, 620); the others keep (1640, 580), which is already inside their rect).
- Tests: `test_contextual_interactions.py` no longer parks the player at the literal `(1640, 580)` for the three village-gate cases — it uses `game.world.TRAVEL_GATE.center`, and the return-gate case asserts the landing is inside `VillageWorld.TRAVEL_GATE` rather than a fixed point. The stub world in `test_enemy_has_priority_and_exposes_engage_key` gained a `TRAVEL_GATE` so the shared lookup does not raise. `test_unique_map_layouts.py` gained `test_travel_gates_sit_on_their_own_chapter_road` (≥12 road tiles inside every chapter's `TRAVEL_GATE`, plus the anchor tile itself walkable).
- Verification: `compileall` passed and all **357 regression tests pass**. A geometry sweep over all six chapters confirms each `TRAVEL_GATE` anchor is a road tile and each rect carries 24-46 road tiles. A prompt sweep through a real `Game` resolves `travel / E / TRAVEL` to the correct next chapter in all five onward gates, `locked_gate / INSPECT` before the shrine prayer, and `travel / RETURN` at the Burning Village arch landing inside Kagehama's rect. Headless render of the relocated arch: `%TEMP%/onikage-props/gate_kagehama_village.png`.
- Not verified: no live interactive play session by a person, and how the arch reads at 1x on a real monitor; the black band on the right of the render is the camera reaching the 2688px world edge, not a hole in the map.

## Every supplied pack asset is now painted, plus four save and quest defects (2026-12-06)

Requested as "find bugs and finalize everything implement every asset on to everything".

### Asset coverage

- Measured before this pass: 62 of the 126 sprites in `onikage/art/assets/region_props/v2/` were never drawn by any chapter.
- Kagehama's two home rows were too large to use as supplied, so they were sliced into five new transparent sprites rather than redrawn: `kagehama_house_merchant_v2.png` (292x226), `kagehama_house_shop_v2.png` (142x227), `kagehama_street_house_v2.png` (248x201), `kagehama_street_teahouse_v2.png` (252x206), `kagehama_street_shrine_v2.png` (161x219). Cell bounds were read from the composite's own pixel data (`%TEMP%/onikage-props/do_slice.py`), and each cut box is recorded as provenance on its manifest entry.
- `v2/manifest.json` went 126 -> **131** entries. `composite_rule` now records that these two Kagehama rows are the exception that was cut into pieces, so the pack contract still explains itself.
- Roughly a hundred new layout slots across the six chapters (`REGION_LAYOUTS`): Kagehama gained its fences, lanterns, bamboo, stele, signpost, jizo, barrel, crate, flowers, watchtower and well; Drowned Temple its bell, buddha, foxes, splash, pagoda, pillars, range, shrine gate and well; Cedar Forest its grove, rocks, jizo, logs, gravestone, banner, stump, berry and bridge; Kurogane Castle its wall, warrior, lions, banner, barrels, spears, brazier, keep, roofline, gatehouse, gate and watchtower; the Realm Between Worlds its house, rubble, brazier, flowers, pillar, temple, nightfall, portal, torii, bridge and arch. Total authored slots: **166**.
- Kagehama finally got what the other chapters already had: `VillageWorld.REGION_ID = "kagehama_village"`, `HOUSE_SPRITES` cycling the six homes the pack supplies for it over its eight collider lots, and its fences moved out of the old `VILLAGE_FENCE_LAYOUT` constant into `REGION_LAYOUTS`. The constant and the now-dead `"fence"` draw branch are gone.
- Result: **129 of 131** pack sprites are drawn by some chapter. The two that are not are `kagehama_houses_v2.png` and `kagehama_street_v2.png`, the composites that were cut apart to make the five slices above, and `tests/test_unique_map_layouts.py` names them explicitly in `CUT_APART_ROWS`.
- New regression coverage: `test_every_pack_prop_is_painted_by_some_chapter` fails if any manifest asset besides those two rows stops being painted, and `test_regional_props_avoid_road_tiles` / `test_every_layout_slot_reaches_the_depth_renderer` now loop over all six chapters instead of the five later ones.
- Deliberately not replaced: Kagehama's procedural market stall, well, cart, tea stall, garden, shrine and barrel. They carry colliders and quest interactions and the pack has no equivalent sprite, so swapping them would be a content change rather than an asset wire-up.
- Verified by measurement, not by eye alone: full-world headless renders of all six chapters reviewed (`%TEMP%/onikage-props/final/full_*.png`, `wide_*.png`, `crop_*.png`), a plinth-clash audit showing zero new collisions from the new placements (15 hits, every one a pre-existing entry or a reused legacy fence lot), and a hazard-overlap audit whose remaining hits are the accepted standard that props may sit beside a hazard rect.

### Four defects found and fixed

1. **A giver could hand in another chapter's quest.** `QuestLog.available_for` / `ready_for` matched on display name alone, and Jin and Masanori each keep the same name in three chapters. On a full journal, 16 later-chapter quests were offerable, and turn-in-able, while still standing in Kagehama. Both methods now take an optional `region`, `conversation_for` threads it through, and `Game` resolves it from `world.REGION_ID` in the new `_region_id()`. Audited before shipping: every chapter hosts all of its own givers, so the scoping strands nothing, and unscoped callers keep the old behaviour.
2. **Taken loot reappeared in the next chapter.** Every chapter inherits `VillageWorld.__init__`, so all six re-declare the same Yari at (1354, 682). Loading a save filtered ground loot against the owned inventory but travelling did not, so picking the Yari up in Kagehama and walking east put it back on the ground as a "You already own Yari" dead interaction. The filter is now `Game._prune_owned_pickups()` and both paths call it.
3. **The enemy layout stamp never reached the disk.** `save_data._region_states` rebuilt each region record and dropped `enemy_layout_version`, so `restore_snapshot` saw a legacy save on *every* load and snapped living enemies back to their authored spots mid-fight. The stamp now round-trips when it is a sane integer and is omitted when it is not, so genuinely old saves still migrate once.
4. **One ration path could poison the save file.** Quest rewards added `reward.rations` unclamped at `onikage/progression.py:179`, while `SaveData.from_dict` rejects `rations > 999` and `SaveManager.save` validates its own input by round-trip before writing. One overflow past the ceiling makes every later autosave fail with "Unable to save your journey". The reward now clamps like the three other ration sites.
- Checked and left alone: `claimed_loot` is written and restored but read nowhere, and `safe_position` is only consumed by `snapshot`/`restore_snapshot` — the retreat actually reads `_combat_checkpoint`. Both are inert save fields rather than player-visible faults, and removing them would churn the save schema for nothing.
- Verification: `py -3.13 -m compileall -q onikage tests` clean and **365 regression tests pass** (358 plus 7 new: three region-scoping tests in `tests/test_npc_dialogue.py`, two of them at the journal and one through a real `Game`; two layout-stamp tests in `tests/test_save_data.py`; a loot-pruning test and a ration-ceiling test in `tests/test_content_progression.py`).
- Runtime, through a real `Game`: no owned loot survives any of the five travels, the stamp keeps a fought enemy at (136, 174) where the old code snapped it to (36, 87), a save still writes at 999 rations and correctly refuses at 1002, no chapter offers or collects another chapter's quests, and all six chapters update and draw. Scratch harnesses: `%TEMP%/onikage-props/smoke_bugs.py`, `giver_audit.py`, `final_ledger.py`, `clash_audit.py`, `hazard_audit.py`.
- Not verified: no live interactive play session by a person.

## The game now builds as a Windows executable (2026-12-06)

- Asked as "how to make this executable so other players can play already", then approved as option B: a real .exe rather than a source folder that needs Python.
- One build-time tool was added, PyInstaller 6.22.3 (`py -3.13 -m pip install pyinstaller`). Nothing was added to the game itself: the runtime dependency list is still Pygame alone, and `main.py` is unchanged.
- Command, run from `Onikage/`: `py -3.13 -m PyInstaller --noconfirm --clean --windowed --name ONIKAGE --add-data "onikage;onikage" main.py`. It produces `dist/ONIKAGE/ONIKAGE.exe` plus `_internal` (80 MB, of which 49 MB is the bundled art and audio), and `dist/ONIKAGE_windows.zip` (59.6 MB) is the form to hand to players. `--onedir` was chosen over `--onefile` deliberately: an unsigned single-file exe unpacks to temp on every launch and is flagged by antivirus far more often.
- No code changes were needed for the freeze. Every asset path in the package already resolves from `__file__` (`art/objects/region_props.py`, `art/tiles/village.py`, `art/tiles/region_tiles.py`, `art/audio/manager.py`, `art/fonts/ui.py`, `art/characters/*`, `art/enemies/*`, `enemy.py`, `main_menu.py`), which is exactly what PyInstaller's `_MEIPASS` tree expects, and saves were already going to `Path.home()/.onikage/save.json` rather than anywhere relative to the launch directory.
- `build/`, `dist/` and `*.spec` were added to `.gitignore` so a build cannot leak into the repository. The git root is the Desktop folder, so the Desktop `Onikage.zip`, `CapCut.lnk` and `Qoder.lnk` were left untouched and remain untracked.
- Verification, in three layers:
  1. The shipped exe launched from an unrelated working directory (`Start-Process` with `WorkingDirectory` set to `%TEMP%`, dummy SDL drivers) stayed alive for the full 12-second observation window.
  2. Bundle completeness counted rather than assumed: 191 of 191 PNGs and 19 of 19 audio files present under `dist/ONIKAGE/_internal/onikage`.
  3. A frozen probe (`%TEMP%/onikage-props/freeze_probe.py`, built into `%TEMP%` so the repository stays clean) was run twice, once from source and once as a frozen exe from an unrelated directory, and produced identical results: fonts loaded, all six chapters constructed, updated and drawn, prop counts 16 / 64 / 20 / 22 / 23 / 21 totalling the 166 authored layout slots, and the menu background loaded from inside the bundle. The captured title screen is byte-comparable between the two runs (992,572 vs 992,665 PNG bytes; the difference is animated frame content, not missing art).
- One probe result worth recording as a lesson: the first menu capture was a black rectangle because `MainMenu` is a fade-in cinematic and the probe drew it at `elapsed = 0.0`. That was the harness, not the build; driving `menu.update(dt)` for 2.5 seconds produced the full pack title screen.
- Not verified: no human has double-clicked `ONIKAGE.exe` on a real desktop, and nothing has been tested on a machine without Python, so SmartScreen behaviour and first-run audio on other hardware are still unknown.

## Houses block with the art you actually see (2026-12-06)

- Reported: "houses are broken in the game". Reproduced headlessly, and the cause is not the artwork or the culling — it is the collider.
- Root cause: the reference homes are front-facing elevations between 197 and 233 px tall, but the blocker village.py installed only covered `rect.y + 48` down to `rect.bottom + 6`, roughly the lower 40 percent of the painting. Every one of the sixteen lots in Kagehama and the Burning Village therefore had 53 to 136 walkable rows inside opaque roof and wall pixels. Because a building's depth anchor is its own `bottom`, depth sorting always puts a home in front of a player whose feet are above that line, so Akihiro stepped into an upper storey and disappeared behind the art. Measured before the fix with `%TEMP%/onikage-props/house_block.py`; the worst lot left a 136-row hole.
- Fix: `house_blocker()` in `onikage/art/environments/village.py` returns the area a painted home really covers — the sprite's own bounding rect when the v2 pack art is used, a proportional silhouette otherwise. `onikage/village.py` now installs that silhouette as the obstacle and uses the same rect for the draw cull, so what stops the player, what gets skipped when it is off screen, and what reaches the screen are one shape.
- Consequence handled: a full-height silhouette overhangs its lot, so homes that used to clear the road by their footprint alone now cover it. `_resolve_house_shift()` slides each lot the smallest eight-pixel-quantised offset, in any direction, that parks the silhouette off the chapter's own routes, in two stages — it first tries to also avoid the quest markers and enemy footprints in the neighbourhood, and only falls back to routes alone when the authored block cannot hold the home. `_region_house_keepouts()` sizes those avoidances from real data: 48x48 around a quest site, and the enemy's own footprint, derived from the renderer's `rect.topleft = sprite_position + (4, 23)` rather than guessed. Search runs per class, because each chapter owns its road network.
- Offsets actually applied: Kagehama `(0,24) (0,48) (0,72) (0,0) (0,0) (0,0) (-16,56) (8,0)`; Burning `(-8,0) (32,-8) (0,0) (0,0) (0,0) (-24,0) (8,104) (0,0)`. The two largest nudges are homes whose authored lot sat on top of a lantern stand and a burnt shell; both still stand on their own ground in the north-face frames.
- Content moved, only where an authored target literally sat inside building artwork: the dusk lantern stand and the whispering ash pile both moved from `(1240, 896)` to `(1240, 776)`, and the borrowed-voice reed from `(560, 1412)` to `(512, 1412)`. Their sibling markers were left where they were.
- Verified: `py -3.13 -m compileall -q onikage tests` clean; `py -3.13 -m unittest discover -s tests -q` reports 367 tests OK in 6.2 s (two placement tests rewritten against the silhouette, two added — one that renders every home and asserts the painted rect equals the blocker, one that asserts no home paints over a quest marker or a standing enemy). `house_block.py` now reports `walkable_while_over_sprite = 0` for all sixteen lots. Construction stays cheap: 0.119 s Kagehama, 0.057 s Burning, 0.002 s on a cached rebuild, after a fine-grained first attempt had pushed it to 4.2 s.
- Two harness traps worth recording, both of which produced a wrong finding before the right one: `world.draw()` paints only the non-foreground depth layer, and a building is always foreground relative to its own lot centre, so a probe that calls only `world.draw()` sees empty grass where a house stands. And a fresh world has `active_enemy_ids = None`, so `visible_enemies` returns the entire authored roster; probe frames showing twenty-five enemies in one viewport are the harness, not the runtime density cap.
- Not verified: no live playtest of walking into a roof since the change, and the frozen `dist/ONIKAGE` build predates it.

## Phase 1 interface redesign and supporting asset pack (2026-12-06)

- Authorized scope was Phase 1 only: a complete Japanese dark-fantasy UI pass plus the panels, five cursed mask icons, HUD and inventory glyphs, button states, decorations, textures and typography that support it. No Phase 2 content, no new mechanics, weapons, quests, regions or bosses, no architecture rewrite, and the traditional top-down camera and 32x32 tile grid are untouched.
- The supplied contact sheet was measured before anything was cut, and it cannot be sliced: its cells sit on one painted lacquer backdrop with vignetting, so a straight crop carries neighbouring artwork into every frame. Following the pack rule that an uncuttable reference becomes a new consistent asset, the whole interface pack was rebuilt to the measured geometry instead, as separate files. Nothing that was already passing was overwritten.
- Pack as delivered, all under `onikage/art/ui/` and listed in `manifest.json`: seven 96x96 nine-slice panels (main, hud, dialogue, inventory, quest, combat, parchment) with a 32px margin; five 48x48 button states (normal, hover, pressed, selected, disabled) with a 16px margin; twenty-two 48x48 glyphs; five 128x128 mask icons; eight gold ornaments and motifs; four seamless 64x64 material textures. The five masks are the exception - they were generated with the image tool from the approved style brief, then chroma-keyed and trimmed, because a hand-drawn mask could not match the painted weight the rest of the pack already had.
- One shared component module, `art/ui/theme.py`, is now the only place that knows how a frame is assembled: `panel`, `button`, `bar`, `separator`, `corners`, `decoration`, `texture_fill`, `blit_motif`, `icon`, `mask_icon`, `mask_locked`, `mask_equipped` and `fit_text`. `art/ui/panels.py` keeps its procedural painters as the fallback they always were, and `art/ui/chapter_banner.py` builds the region title plates from the same theme so no chapter renders interface in the default pygame font any more.
- Nine-slice was stretched at first and the screenshots said so: the 800x560 settings sheet showed soft blocky blotches wherever a centre patch had been pulled several times its authored size. Measuring the seam - the difference between the two edges of a repeatable band came out at 0.5 to 2.3 per channel - proved the authored patches tile almost seamlessly, so `sliced()` now repeats the centre and both edge bands instead of scaling them. A regression test asserts every panel's centre band stays within 24 levels of range, which is what keeps that guarantee from quietly breaking.
- Cached surfaces are a real hazard here because the HUD dims rows with `set_alpha`, and `lru_cache` hands the same object to every caller. Every public entry point that can be dimmed now copies at the boundary. The test for this is deliberately blunt: dim one health icon, ask for it again, and assert the second copy is still fully opaque.
- Missing assets must degrade, not crash. `artwork()` returns None when a file is absent, and each component has a plan for that: panels fall back to a procedural lacquer rectangle, buttons to a drawn plate, glyphs and motifs to nothing, `texture_fill` reports False so the wash is skipped. The screen tests run the HUD, mask bar, minimap, interaction prompt, notice, inventory and journal with `artwork` patched to None to prove it.
- Integrated surfaces, all redrawn through the theme: the player card (title, three labelled resource rows, XP, weapon and rations), the five-mask bar with equipped and sealed states, the radar minimap ring with its four gold studs, the interaction prompt (key inside a 22px selected chip, tether and dot kept), the notice card with a sakura corner, the dialogue box with a themed nameplate, the arsenal screen, quest offer, journal, the hostile-presence readout, the final choice cards, the ending result, and the main menu's buttons, sliders, toggles and both overlay sheets.
- Gameplay text was preserved rather than restyled. The HUD keeps the `AKIHIRO  -  LV n` heading, the `XP 10/50` readout and the `J JOURNAL` control token; the mask bar keeps `V SWITCH` and `Q ABILITY`; the journal keeps its status colours. Where the redesign genuinely changed a string, the test moved with it and the reason is recorded in the test.
- Six layout defects were found by looking at the rendered frames, not by tests: the inventory title and its subtitle were painted on top of each other (36px title centred at y=137 against a 14px subtitle at y=150); the quest tracker clipped the second wrapped objective line, so the panel grew from 76 to 94 tall; the journal's `CHRONICLE` line drove its descenders through the panel's own bottom border; the Extras sheet overflowed its 800px panel because the credits need 416px and the ending notes need 344px in two columns, so the panel is now 960 wide and both columns pass through `fit_text`; the ending save marker was an unreadable 16px blob, now 20; and the final-choice mask icons each sat on a grey square.
- That last one is worth keeping as a lesson. The tint was applied with `Surface.blit(tint, pos, special_flags=pygame.BLEND_PREMULTIPLIED)`, which in pygame 2.6.1 writes the tint's alpha into the destination as well - a fully transparent pixel came back at alpha 70, so the icon's empty corners became a visible plate. `BLEND_RGB_ADD` blends the colour channels and leaves the alpha channel alone, which is what a silhouette tint needs; verified by reading the alpha row before and after.
- Verification: `py -3.13 -m compileall -q onikage tests` clean; `py -3.13 -m unittest discover -s tests -q` reports 389 tests OK in about 6.2s, up from 367 - twenty-two new cases in `tests/test_ui_pack.py` covering asset presence at authored size, nine-slice output geometry, corner fidelity, the missing-asset fallback path, cache isolation, bar and separator behaviour, `fit_text` truncation, chapter banner placement, and every screen drawing a full frame at 1280x720. On top of the suite, a headless harness drives the real `Game` object through eleven states and writes PNGs, and those frames were inspected and cropped at 2x-4x zoom across six capture rounds; the screenshots are what found all six layout defects above.
- Not verified: nobody has played this build. Menu navigation, hover feedback and the feel of the new panels at a real framerate, on real hardware, with audio enabled, are all still unconfirmed, and the frozen `dist/ONIKAGE` executable predates this pass, so it does not contain the new pack.
## Houses still bleed, and the HUD still reads empty (2026-12-06)

- Reported from a live playtest screenshot: "houses are still broken and UI still not good". Both halves reproduce in a fresh LV1 Kagehama new game - a state no earlier harness had ever rendered. The previous captures were an LV12 mid-game save, so these defects sat outside the sampled state, not outside the build.
- The homes are wrong in the artwork files themselves, not in their placement. The reference pack paints its buildings inside one continuous night scene where neighbouring houses touch through shared ground, fences and foliage, so the v2 cut lines (x=292, 434, 684, 936), which had been read off a gridded preview rather than measured, all land mid-object. Every v2 home therefore carried a strip of its neighbour plus floating leaf and timber fragments.
- Two direct approaches to the sheet were tried and abandoned. Colour-distance flood fill cannot separate a building from that scene: the background is about (12,16,19) and the buildings' own outlines are about (6,10,14), so the fill flows along the silhouette and dissolves the timber framing at any usable threshold. Connected-component area filtering is equally unusable because those same dark outlines split one building into many 100-1000px parts, so an area floor that removes debris also punches holes in every roof and wall.
- What worked was to recombine the already-shipped v2 sprites back into sheet coordinates using their own manifest `source_box` origins, then crop at measured structural gaps. This keeps the original pipeline's alpha rule, where an interior shadow stays opaque instead of turning translucent. Measured row structure: buildings at x 14..246, 246..415, 440..618, 618..850, 850..1093, 1093..1407, watchtower 1407..1533; roofline y756; ground plinth y974.
- Six new files replace six v2 homes, each verified on a grass mat and again inside a rendered frame: `kagehama_house_v3.png` (232x223), `kagehama_house_shop_v3.png` (169x227), `kagehama_house_merchant_v3.png` (178x201), `kagehama_street_house_v3.png` (232x193), `kagehama_street_shrine_v3.png` (243x219), `kagehama_street_teahouse_v3.png` (314x205). The retired v2 files were git-tracked, so they stay recoverable.
- The other chapters' wired homes were audited the same way. Only `kurogane_castle_gatehouse_v2` bled; `kurogane_castle_gatehouse_v3.png` (337x265) drops a detached 1103px gate eave and the sub-60px leaf specks around it.
- Wiring: `art/environments/village.py` `VILLAGE_HOUSE`, the `houses` tuple and the Kurogane landmark row in `art/objects/region_props.py`, `HOUSE_SPRITES` in `onikage/village.py`, and `region_props/v2/manifest.json` - six v2 entries removed, seven v3 entries added, `asset_count` unchanged at 131, and `method`/`sliced_from_composite` rewritten to record the measured-boundary re-cut and why the v2 cuts bled.
- The interface defects came from zoomed crops of the same fresh frame, not from tests. The minimap's gold ring and four studs were drawn into the cached dial and then multiplied away by the circular mask, so the map floated on the grass with no bezel at all. The control hint used a 32px-margin panel at 30px tall, and `sliced()` caps a corner at `height // 2`, so its brackets were chopped in half and the crimson corner seals became stray red dots. The XP meter had no number beside it, which reads as a broken widget. The objective card kept a fixed height that sat half empty through the opening minutes and carried one lone glyph with nothing to align to. The weapon slot's 15px glyph read as a stray slash.
- Fixes: the bezel, studs and `MAP` caption are now drawn on the screen after the mask, with a one-pixel shadow so the caption stays legible over tiles; `panel_strip.png` (48x48 on a 16px margin, derived from `panel_hud` by repeating a bracket-free 16px window found on the source edge) plus a `PANEL_SLICES` override, and the hint bar raised to 34px so `height // 2` reaches the margin; a two-column readout where `HP`/`STA`/`XP` share a left edge at `panel.right - 92` and their numbers share a right edge at `panel.right - 14`; `round()` on `max_stamina`, which is a float and was printing `100/100.0` and getting ellipsised; objective-card height follows its content and a gold separator replaces the floating icon; the weapon glyph is 18px.
- Verification: `py -3.13 -m compileall -q onikage tests` clean; `py -3.13 -m unittest discover -s tests -q` reports 390 tests OK, up from 389 - one new case asserts the strip's four corners survive a 640x34 bar pixel for pixel, and the HUD assertion moved from the old single `XP 10/50` string to the split key and value. A headless harness then drove a real fresh LV1 new game through field, inventory, journal and dialogue, with `_save_progress` patched out so the player's own save was never touched, and the HUD card, objective card, control strip and minimap were cropped at 2.5x-3x and read.
- Still open, and it needs a decision first: the village landmarks are not pack art. `village.py::_landmark_surface` paints procedural ellipse wells, carts and gardens, and loads two legacy flat boards - `market_stall.png` and `tea_stall.png`, 176x132 with thick outlines, a gradient roof and a grey shadow ellipse - that sit in front of the new homes and read as a different game. The reference pack does ship a real well (`kagehama_well_v2.png`, 87x77), barrels, crates, a signpost, lanterns and flowers, so those landmarks can be wired to supplied art; there is no cart anywhere in the pack, so a cart would have to be recreated for consistency.
- Not verified: nobody has walked through the village since the re-cut, and the frozen `dist/ONIKAGE` build predates both this pass and the Phase 1 pack.

## Akihiro finally has a combat animation set (2026-12-06)

- The delivered sheet is exactly the requested geometry: 192x320, four facing columns (down, left, up, right) by five state rows (idle, walk, attack, hurt, death), 48x64 cells, real per-pixel alpha. Gutters measured at x 48/96/144 and y 64/128/192/256, so nothing needed re-gridding.
- Two defects were measurable rather than cosmetic. The lowest opaque row of each cell's body: idle 62, walk 62-63, attack 58, hurt 55, death 47-48. Because the cell is drawn two times the collision body, that means the swing lifted him four pixels off the ground, a flinch seven, and the corpse floated fourteen. Two cells also carried pixels detached from the silhouette: eleven pixels at (44,39)-(47,42) beside attack/down, and three at (47,40)-(47,42) beside death/up.
- The repair is arithmetic on the delivered pixels, not a redraw. Every cell is translated as a block until its body reaches the idle baseline of 62, never lifted once it is at or below it (the two stride frames that plant at 63 are left alone), and any connected component that neither touches nor sits inside the body's box is erased. Opaque pixel count went 19,782 to 19,768, exactly the fourteen fleck pixels. Nothing was recoloured, rescaled or interpolated.
- New file `onikage/art/characters/akihiro_sheet_v2.png` (62,391 bytes). The superseded `akihiro_sheet.png` stays on disk, unreferenced, as the record of the earlier pack.
- `art/characters/player_sprite.py` is rewritten around the transposed contract, facings as columns and states as rows, and exposes `player_animation_frame(animation, direction)` while keeping `player_frame(direction, frame)` so the battle portrait still works. The atlas cell is cached as a master and copied at the public boundary: the first version cached the copy, so one veil tint dimmed every later frame of that pose - the same hazard the interface pack already hit.
- `Player` gains `attack_pose` and `hurt_time` plus an `animation()` that resolves worst state first (death, hurt, attack, then walk or idle). `Player.draw()` picks the pose and leaves the collision body alone: the cell blits at `(x-12, y-28)`, so its feet land on `y-28+64`, which is exactly `rect.bottom`, and the shadow ellipse did not move.
- `RealtimeCombat` drives the two new states. `update()` mirrors the pose from the attack instance itself rather than a timer, so hit-stop cannot freeze him mid-slash, and `_try_attack_hit()` gives the player a 0.3 second flinch when a hit lands on him.
- Writing the tests surfaced two real bugs in the new code. A victory landed mid-swing returned from `update()` before the pose was cleared, leaving Akihiro frozen in the attack pose after the fight; the mirror now also requires `not self.finished`. The other is the shared-cache dimming above, which the copy test caught.
- Verification: `py -3.13 -m compileall -q onikage tests` clean; `py -3.13 -m unittest discover -s tests -q` reports 402 tests OK, up from 390. Twelve new cases in `tests/test_player_animation.py` cover the atlas contract, all twenty poses being present and non-empty, the grounding line, the detached-fleck rule, name fallback, stride alternation, cache isolation, pose priority, flinch expiry, draw not moving the rect, and the combat mirror. The two art assertions were also run against the raw delivered sheet: they fail there, three rows off the line and exactly two flecks, and pass on the repaired file, so they are guards rather than tautologies. A headless harness then drove a real fresh LV1 game through the live camera and `Player.draw`, and the idle, walk, attack, hurt and death crops confirm the feet sit on the ground in the world and not only in the atlas.
- `README.md`'s claims line moved with the work: 402 tests, the eighth nine-slice panel, the animation atlas, and the v3 home re-cut are now stated there.
- Not verified: nobody has watched the swing or the flinch land during an actual fight, and the frozen `dist/ONIKAGE` build predates this sheet.

## Kagehama's stall and wrecked cart arrived as sprites (2026-12-06)

- What the chapter asks for: two lines of quest text name these props ("the register is
  still beneath the market awning", "abandoned southern market cart"), so they could not be
  stood in for with crate piles. They were agreed as two separate sprites rather than one
  combined scene, so each can be placed and reused on its own.
- What arrived: four style variants, each a 1774x887 transparent PNG holding a market stall
  left of centre and an abandoned hand cart right of it, drawn about 790px tall for a village
  that paints landmarks near house scale. All four were checked for genuine per-pixel alpha
  (corners `(0,0,0,0)`) and measured with `pygame.mask` connected components before choosing.
- Chosen: variant 4 for both objects, because one generation keeps the line weight and palette
  consistent between them. Its stall has a lit interior with the strongest lantern glow, which
  is the read that matters in a night village, and its cart unambiguously reads as wrecked
  (tilted, tattered canvas, spilled sack, broken planks), which is what the quest says it is.
  It also carried the fewest semi-transparent fringe samples of the four: 1114 against
  1588, 1825 and 1800.
- Measured before cutting: stall `477503 px` at `<rect(80, 76, 789, 732)>`, cart `276095 px`
  at `<rect(900, 193, 826, 611)>`, plus one intentional 529 px island at
  `<rect(1432, 742, 31, 20)>` — the spilled grain, which stays — and one 1x26 sliver. The
  other 130 components hold 285 px between them and are anti-aliasing debris, so anything
  under 20 px is dropped.
- The first cut was wrong and the numbers said so. Trimming with `Surface.get_bounding_rect()`
  reported the stall region as 871x854 and the cart as 878x858, because that method counts any
  pixel with alpha above zero and the sheet carries a wide halo under the threshold. The
  scaled files came out 151x148 with their lowest opaque pixel at row 134: the object was
  floating inside its own canvas and about 14% smaller than authored. The fix is to knock the sheet
  out with the thresholded mask itself — `from_surface(sheet, threshold=8)`,
  `connected_components()`, the survivors re-composed into an alpha surface, then
  `BLEND_RGBA_MULT` — and trim by the mask box. Final sizes 148x137 and 112x83, with the base
  row equal to the file height in both, verified after downscaling because a rescale can round
  a soft edge away and re-open the box.
- Wiring: `VillageWorld.LANDMARK_PROPS` now maps the five chapter landmark kinds to pack
  files, and `_landmark_surface` is a lookup plus a mirror instead of a paint routine. The tea
  stall is the market stall flipped horizontally so the village's two awnings never read as one
  sprite; it sits 900px from the nearest market. The procedural well and garden were the last
  landmark paint left in the village and are replaced by `kagehama_well_v2.png` and
  `kagehama_flowers_v2b.png` from the prop library, so no landmark is drawn from ellipses any
  more. The legacy `market_stall.png` and `tea_stall.png` stay on disk as the art they were
  cut from, unreferenced.
- Grounding: `LANDMARK_LIFT = 8` is now both the row the blit puts under the anchor and the
  depth-sort key, which is only honest while a pack landmark's base is its last row. The old
  hand-tuned offsets (`market: 7`) were correct for the legacy files, whose opaque base sat one
  row above the canvas edge; the new sprites have no footer, so the key moves to the full lift.
  A new test draws each of the five kinds into an empty canvas and asserts the painted base row
  equals the row the sorter uses, so a future sprite with a transparent footer fails there
  instead of silently sorting a stall behind the player standing in front of it.
- Re-sited: the southern market moved from `y=1500` to `y=1508`. The stall is 15px narrower
  than the legacy art but 5px taller, and its rect reached road tiles `(31, 42)` and `(32, 42)`.
  `test_chapter_landmark_paint_stays_off_roads` tests the whole sprite rect, not the silhouette,
  so it caught this on the first run; the other six landmark slots were already clear.
- Manifest: `region_props/v2/manifest.json` went 131 to 133 entries. A new `delivered_sheets`
  block names the delivered file (`42044d04-a399-46ef-9ae4-69c4807298c5.png`), records that
  these two are rescaled — unlike the reference cuts, which are "no pixels invented and no
  rescaling" — and gives the split line, so `source_box` values are read in the delivered sheet.
- Tests changed on purpose: the library test's anchor assertion accepts the landmark grounding
  string as well as the prop one, its source-sheet rule accepts a name listed in
  `delivered_sheets`, and `test_every_pack_prop_is_painted_by_some_chapter` now counts the
  `LANDMARK_PROPS` values as painted, because chapter landmarks reach the screen through
  `_landmark_surface` rather than a region layout slot.
- Verification: `py -3.13 -m compileall -q onikage tests` clean; `py -3.13 -m unittest
  discover -s tests -q` reports 403 tests OK, up from 402. All seven landmark sites were
  photographed through the real `Game`, camera and `VillageWorld.draw`/`draw_foreground`, three
  of them with Akihiro placed at the base for scale, and then stepped through 30 frames of
  `_update`/`_draw` at each site without an exception.
- Not verified: nobody has walked past the stall and the cart in a running game to judge the
  scale by eye, and the frozen `dist/ONIKAGE` build predates both sprites.

## The five cursed masks came out of the atlas (2026-12-07)

- Why this was next: the master prompt names extracting the five masks as the immediate
  priority, and the icons in the game were a stand-in. They had been generated with the image
  tool from a style brief, which is why two of them disagreed with the canon the regions
  already encode - Grief, the Drowned Temple mask, was a pale serene face, and Deception, the
  Realm Between Worlds mask, was a purple fox.
- Source: `character_world_combat_atlas_reference.png` from the delivered Complete Art
  Workpack, under `art/production_reference`. It is 1536x1024 and completely opaque, so the
  masks had to be keyed out rather than sliced. Their row was located by column-occupancy
  gutters, not by an assumed cell pitch: the five sit at sheet y 338..430 across x 470..858,
  left to right deception, wrath, grief, fear, pride.
- Method: a border-seeded flood that compares each pixel to the border pixel it was reached
  from, run inside a tight per-mask crop, then the largest connected component, then a trim to
  its bounding box. Tolerances were swept 16 to 64 on all five; the bounding boxes are stable
  from 32 upward, so 56 was taken for the four oni and 64 for the fox, which sits closest to
  the maroon backdrop.
- The hard part was an enclosed island. Between the fox's ears is a grey band of vignette that
  no border flood can reach - a darker strip shields it from the crop edge and both ears shield
  it from the sides. Raising the tolerance did not help (3744 px at 64, 3517 at 96, band still
  there), and the chain-flood variants that step from pixel to predecessor were rejected: they
  creep through the artwork's own soft shading and ate 3200 to 4900 px of mask. What works is a
  second flood seeded only from the top 18 rows and only from the flat warm mid-grey the island
  is made of (min channel at least 95, max at most 195, channel spread at most 45), growing
  within 40 of its seed.
- That second flood has to test a neighbour before marking it. The first version marked on
  enqueue and tested on pop, which quietly deleted the fox's ear tips: the bounding box top
  moved from row 3 to row 7. The corrected walk leaves the ears alone.
- The island pass is a near no-op on the other four, which is the check that the rule is not
  eating artwork: wrath 0 px, grief 21, fear 2, pride 0, deception 193.
- Files added, none overwritten: `onikage/art/ui/masks/mask_wrath_v2.png` 60x90,
  `mask_grief_v2.png` 60x90, `mask_fear_v2.png` 59x90, `mask_pride_v2.png` 59x90,
  `mask_deception_v2.png` 59x91. Each one's masked extent equals its own rect, so nothing is
  floating inside a padded canvas. The five legacy 128x128 files stay on disk as the fallback.
- Renderer: `theme._mask_master` now prefers `mask_<kind>_v2.png` and falls back to
  `mask_<kind>.png`, so deleting a cut costs polish and not a crash. `theme.mask_icon` was
  calling `smoothscale(source, (size, size))`, which squashed a 2:3 portrait into a square and
  flattened the horn spread every mask is recognised by; it now scales on the shorter axis and
  centres the result. The returned surface is still exactly `size` square because the HUD, the
  inventory card and the village pickup all place it by that number.
- Canon now reads right on screen: red oni for Wrath/Inferno Slash/Burning Village, blue for
  Grief/Spirit Veil/Drowned Temple, purple for Fear/Shadow Step/Whispering Cedar Forest, gold
  for Pride/Heavenly Judgment/Fallen Kurogane Castle, white kitsune for Deception/Phantom
  Double/Realm Between Worlds.
- Manifest: the `masks` section in `onikage/art/ui/manifest.json` was rewritten around the two
  generations - `master_rule` and `fit_rule` describe the loader, `v2` records the source
  sheet, the method, both tolerances, the five source boxes, the five cut sizes and the island
  pixel counts, and `legacy` keeps the image-tool note plus the colour drift that motivated the
  replacement. `provenance` gained `keyed_from_character_atlas`.
- Tests changed on purpose: two added to `test_ui_pack.py`.
  `test_v2_mask_masters_replace_the_generated_set_as_the_preferred_art` requires each v2 file
  to exist, be portrait, be trimmed to its own pixels and be what `_mask_master` actually
  returns. `test_mask_icon_fits_a_portrait_master_instead_of_squashing_it` requires a 48 slot
  to stay 48 tall, narrower than tall, keep the master's aspect within 0.06 and keep all four
  corners transparent. The older roster test still checks the legacy 128x128 set, because the
  fallback has to stay loadable.
- Verification: `py -3.13 -m compileall -q onikage tests` clean; `py -3.13 -m unittest discover
  -s tests -q` reports 405 tests OK, up from 403. The exploration mask strip and the inventory
  mask cards were captured through the real `Game._draw()`, and all 60 slot combinations - four
  sizes, five masks, plain/equipped/locked - were asserted square with a filled silhouette.
- Not verified: nobody has looked at these on a real display mid-play, and the frozen
  `dist/ONIKAGE` build predates the cuts.


## The delivered spirits and guardians took over their enemies (2026-12-07)

- Asked for: the Water Spirit three frames, the Shadow Wraith three frames and the
  Ashen Oni / Weeping Bride / Fallen Shogun guardian illustrations, all from the
  character atlas that had already supplied the five masks. The atlas is still
  labelled `concept_reference_not_sliced` in the workpack manifest, because it is one
  opaque painted sheet and nothing about it is a grid.
- Finding the frames, not assuming them: the artwork in a band was located by flooding
  its backdrop and reading the connected components. The Shadow Wraith row split into
  three clean components at x 869..931, 937..991 and 998..1051. The Water Spirit row
  came back as one 178x73 blob because the three figures' hair touches, so the row was
  measured by column occupancy and split at the gaps that occupancy showed at x=933 and
  x=994 - not at a pitch guessed from the first frame.
- The tolerance is not one number. The wraith is dark on a dark vignette: the backdrop
  at the corners of its crop is (71,74,85) and (81,66,71) while its torso centre is
  (61,55,64), only 50 summed-RGB from a corner, so the tolerance of 64 that worked for
  the masks walked straight through the body and left a floating head, two hands and a
  skirt of purple flame. A sweep at 16/24/32/40/52 was rendered for every frame: 16
  leaves a grey plaque, 24 is clean and complete, 40 starts eating outer hair, 52 eats
  the silhouette. The wraith was cut at 24, the pale Water Spirit at 40, and the three
  guardians at 64 where the backdrop is warm and far from the art.
- The enclosed-grey pass stayed honest: it removed 17, 21 and 11 pixels from the three
  water frames, 0 from all three wraith frames, and 1, 0 and 21 from the guardians. On
  artwork that is not grey it is a near-no-op, which is the check that it is not chewing.
- Ink flecks are dropped below 40 connected pixels, measured rather than guessed. After
  the filter all six spirit frames are a single connected piece with only 1 to 4 pixel
  specks removed, so nothing that reads as silhouette was lost. On the guardians the
  threshold keeps the detached but real parts - the oni's 32x60 club and a 51 pixel
  ember at its shoulder, the bride's two ribbon tips at 85 and 58 pixels, the shogun's
  15x19 flame - and removes only splatter of 22 pixels and under.
- Nothing was added to the roster. There is no Water Spirit or Shadow Wraith archetype
  in `encounters.py`, and inventing one would be Phase 2 content, so the delivered art
  replaced the sprite keys that were already standing in for them: `temple_shade` - one
  supplied static pose shared by ten archetypes including Tide Warden, Flood Confessor,
  Memory Jailer and Mirror Without a Face - and `shadow_assassin` - one pack pose shared
  by Shade Stalker, Hollow Watcher, Faceless Twin and Undertide Matron. Both were
  single-pose placeholders shifted by a motion offset; both now animate for real.
- The frames are fitted into the footprint each kind already occupied rather than
  resized into the world. `illustrated_frames.fitted` slices the strip, trims a cell to
  its own content, scales it into the kind's existing box preserving aspect and stands
  it on the box's bottom edge. Drawn heights are unchanged through the real `Enemy.draw`
  path: Temple Shade 61, Shade Stalker 89 next to Cursed Samurai 89, and all four bosses
  71. No caller's positioning math moved.
- Animation timing follows the art. `enemy.draw` now takes three phases for an
  illustrated sprite key and four everywhere else, so the fourth beat wraps to frame 0
  instead of repeating a pose back to itself.
- The guardians stay what they are: static illustrations with the existing hover
  (`round(sin(animation_time * 1.7))`), not an animated sheet and not presented as one.
  `_boss_sprite` prefers `<key>_v2.png` when it exists and pulls any taller source down
  to the 80px master height, so the painted Ashen Oni (136x119), Weeping Bride (102x122)
  and Fallen Shogun (196x152) draw at the same height as the pixel Hollow Stalker.
  Hollow Stalker and Nameless One have no delivered illustration and are untouched.
- Two further delivered figures in that atlas column - an armoured horned warrior at
  (1301,10,110,136) and a full-body water spirit at (1423,10,106,129) - were measured,
  recorded in the manifest and left in the sheet. Nothing in the brief owns them, and
  giving them a home would have meant inventing an enemy.
- Files added: `onikage/art/enemies/water_spirit_v2.png` (165x70, three 55x70 cells),
  `shadow_wraith_v2.png` (180x78, three 60x78 cells), `ashen_oni_v2.png`,
  `weeping_bride_v2.png`, `fallen_shogun_v2.png`, `illustrated_frames.py` and a new
  `onikage/art/enemies/manifest.json` in the style of the tiles and UI manifests,
  recording the source sheet, the method, the per-asset tolerances and boxes, the cut
  sizes, the island pixel counts and the fallback rule. Every pose that was replaced is
  still on disk and is used unchanged if its strip is missing.
- Files changed: `common_enemy_sprites.py` and `pack_enemy_sprites.py` each gained an
  `ILLUSTRATED_IDS` list, a strip loader and one line in their frame function;
  `enemy.py` gained `_ENEMY_ART`, `_BOSS_MASTER_HEIGHT`, `_ILLUSTRATED_SPRITE_KEYS`, a
  sprite-key-based `_boss_sprite` and the three-phase frame count.
- Tests changed on purpose: six added as `DeliveredIllustrationTests` in
  `test_supplied_assets.py` - the strips slice into three distinct poses, the loaders
  cycle on three and wrap on the fourth, the illustrated keys are exactly the two that
  exist, the replaced poses stay on disk, both loaders fall back when their strip is
  missing, and each guardian illustration is taller than the master height while the
  sprite that reaches the screen is exactly it. No existing test was edited.
- Verification: `py -3.13 -m compileall -q onikage tests` clean;
  `py -3.13 -m unittest discover -s tests -q` reports 411 tests OK, up from 405, with
  all 405 previous tests passing unchanged. A headless probe drove the real
  `Enemy.draw` for both spirits across their three walk phases and for all four bosses,
  and the capture was inspected: no backdrop plaque, no vignette halo, no ink fleck,
  every cycle visibly moving between the delivered poses.
- Not verified: nobody has looked at these on a real display mid-play. The painted
  figures sit beside flat pixel-art enemies and the difference is visible in the probe -
  it is the delivered art doing what it was asked to do, but it is the owner's call, not
  a decision to lock in silently. The frozen `dist/ONIKAGE` build predates all of it.


### Character consistency check (2026-12-07)

- Section 5 also asks the named characters to be checked against each other. They were
  rendered through their real loaders at native size on one background: Akihiro's four
  facings idle and walking, the four NPCs' four facings, and the five portraits. The
  capture was inspected; nothing was changed as a result of it.
- Finding, verified byte-for-byte: Hana has no back or side view. Her `up` frame is
  identical to her `down` frame and her `right` to her `down`, while Jin, Masanori and
  Yurei all carry four genuinely different facings. Her delivered sheet is also a
  different shape from theirs (121x162 against 105x216), so her loader has less to work
  with than the others do. Left alone - it is delivered art, and giving her a real back
  view means finding a sheet to cut it from, which is a decision about what to redraw,
  not a bug in a loader.
- Finding: the five 64x64 portrait crops carry near-white keying residue, most visible
  as speckling in the top-left corner of Akihiro's and Hana's. Not touched, for the same
  reason: re-cutting a portrait changes a delivered asset that currently passes, and the
  residue is faint at dialogue size.
- What is consistent: Akihiro's twenty poses read as one character across all four
  facings at 48x64, the three male NPCs' sheets all carry the same four-facings-at-35x54
  grid, and every portrait is a 64x64 slot. The village NPC standing poses are drawn
  from the same pack art as the roster, so nothing clashes there.


## The Nameless One took his delivered warlord (2026-12-07)

- Asked for: the two remaining atlas figures cut and given to the two bosses still
  standing on pixel art, closing the "three painted guardians, two pixel guardians"
  inconsistency.
- The atlas was inventoried end to end first, every unviewed region rendered at 2x and
  read: Akihiro action rows and FX slashes on the left, five mask figures and the NPC
  front figures in the middle band, item icons, red FX bursts, a 3x4 grid of framed
  ability icons and cherry trees lower right, terrain tiles and village buildings in the
  left tail, shrine, torii, bridge, trees, rocks, cave mouths and water tiles in the
  right tail, and pixel villagers in the middle lower strip. The verdict: the atlas holds
  no painted forest or shadow hunter, so the Hollow Stalker - the Cedar Forest guardian
  whose phases say "the forest closes around its hunter" - has no fitting illustration in
  the delivered art and keeps its supplied pixel master.
- The horned oni warlord (red oni mask, gold-trimmed armour, twin swords, purple flame
  aura) is the one genuine fit, and it went to the Nameless One: the Realm Between Worlds
  guardian whose phases say "the last mask opens" and whose region palette is exactly
  that purple. The pale water ghost at (1423, 10) still has no home - it does not fit the
  forest stalker, and giving it to the water-themed Undertide Matron would need a
  sprite-key split, so that stays an owner decision rather than something done silently.
- The re-measure caught a stale number. The warlord had been inventoried as
  (1301, 10, 110, 136) back when it was listed as unused atlas art, and that box is
  wrong twice: its bottom edge ran into the Ashen Oni row below, and its width was
  clipped by the region the original survey used. Flooding the full top-right column
  measures the true component at (1287, 10, 124, 128) with 9,589 pixels, and the cut was
  made from that.
- The cut used the same two-pass keyer, tolerance 64, island pass and sub-40-pixel speck
  filter as the other guardians. The island pass removed 0 pixels. The figure survives
  as 119x125 with its two detached purple embers kept at 69 and 56 pixels - the same
  treatment as the oni's shoulder ember - and only 139 pixels of splatter in 29 flecks
  dropped, the largest 31 pixels.
- No code changed. `enemy.py`'s `_boss_sprite` has preferred `<key>_v2.png` since the
  first three guardians were wired, so the new file on disk is the whole integration; the
  80px master-height normalization applies to it like the others (119x125 draws at
  69x73 at the boss's 1.08 sprite scale).
- Verification, modeled and live: the suite went from 411 passing before to 411 passing
  after, with the existing guardian tests extended to cover the fourth illustration
  (source taller than the 80px master height, rendered at exactly that height, supplied
  `nameless_one.png` still on disk as the fallback) and compilation clean. A live probe
  drew the boss through the real Realm Between Worlds path - `world.draw`, `enemy.draw`,
  `world.draw_foreground` - at three animation times: the warlord composites over the
  purple tiles and lantern foreground with no backdrop plaque or halo, horns, mask and
  flames legible at boss size. `manifest.json` now records the true box, the two kept
  embers in the speck rule, and why the water ghost and the Hollow Stalker stay where
  they are.


### The delivered red slash art took over the katana and Wrath trails (2026-12-07)

- Asked for: section 6 - the atlas's combat FX extracted and wired into
  `_draw_slash_effects`, which until now drew only procedural lines and arcs.
- Inventory first: a flood over the atlas's two lower bands listed every component of
  250 pixels and up, rendered as a labelled contact sheet. The findings: Akihiro's
  attack poses carry painted red slash crescents merged with the figures, three
  standalone red burst pieces sit near the bottom right (a spiked ring, a starburst,
  a narrow vertical spark), a sakura petal puff sits under them, and the 3x4 grid of
  framed ability icons is UI art for the inventory pass rather than world FX.
- Cut three pieces, each by the method its art demanded. The crescent came out of
  Akihiro's attack pose with a saturated-red colour filter - R minus max(G, B) of at
  least 80 - because the pose's radial haze is pink and every backdrop flood either
  kept that haze as a hard-edged wash or, at the loose red-family rule first tried,
  glued the whole wash to the crescent. The margin was swept at 70/80/90/100 and
  judged on renders: 70 keeps the wash, 90 and 100 erode the stroke body, 80 keeps the
  full crescent as one 973-pixel piece. The ring and the starburst keyed with the
  standard backdrop flood at tolerance 64 plus the sub-40-pixel speck filter; the
  starburst's detached 77-pixel ember below it is kept as real silhouette, the same
  call the guardians made.
- Every piece is saved with a 2px transparent margin around its tight content box,
  because the crescent's tip legitimately touches its own bounding-box corner and a
  padded sprite rotates without clipping.
- The wiring is additive and hybrid: the painted crescent layers over the existing
  procedural language for the unmasked katana and Wrath swings, rotated per direction,
  scaled up 15% on heavy hits and faded with the effect's progress; the spiked ring
  pops under it on heavy Wrath hits. The first direction mapping was wrong - the
  up and down crescents bulged into the swing instead of trailing it - caught by
  rendering all four directions and fixed by swapping their rotation angles. The other
  masks keep their procedural language untouched, because the delivered sheet holds no
  blue, green, gold or violet slash shapes outside the framed icon grid; tinting the
  red art would be inventing, not extracting.
- No asset was invented: the vertical spark and the petal puff stay inventoried in
  `onikage/art/fx/manifest.json` as unassigned, the icon grid is recorded as reserved
  for the inventory pass.
- Verification, modeled and live: compilation clean, the suite went from 411 to 415
  tests with four new ones (each piece exists with clean corners and predominantly
  red content; the loader returns None for a missing file; the katana and Wrath slash
  frames change when the painted layer is patched off; the GRIEF frame is bit-identical
  with the layer on or off, proving the other masks are untouched). The live probe
  rendered the effect for all four katana directions plus Wrath normal and heavy in a
  real Game instance: the crescent trails the swing in every direction, the ring burst
  reads on finishers, and the procedural accents survive underneath. First cut note:
  the test's own first two failures were harness bugs, not asset bugs - a tight crop
  legitimately touches its bounding-box corners, and the probe's player stood outside
  the 320x240 capture surface with the camera unzeroed.


### The arsenal's mask cards show their delivered ability seals (2026-12-07)

- Asked for: the inventory/equipment/mask UI pass, fed by the atlas's 3x4 framed
  ability-icon grid that the FX pass had reserved for exactly this.
- Mapping by meaning, not by colour alone. The sheet has no green icon, so Fear does
  not get a colour match - it gets the leaping figure, which reads as Shadow Step's
  dash. Wrath's Inferno Slash takes the red flame slash, Grief's Spirit Veil the blue
  spirit swirl, Pride's Heavenly Judgment the gold oni bust standing in heavenly rays,
  and Deception's Phantom Double the purple shadow swirl. The other seven framed icons
  (three more fire swirls, the lotus, the burning figure, the standing figure and the
  second red slash) stay inventoried in the sheet, unassigned.
- The cut is the standard recipe: border-seeded backdrop flood at summed-RGB tolerance
  64 plus the sub-40-pixel speck filter, trimmed to the bounding box. Each framed icon
  came out as one connected piece of 2,640 pixels and up, frame intact; the first grief
  cut carried a one-pixel speck because this harness had skipped the filter, and the
  filter run removed it. Unlike the slash FX, no padding was added - these are framed
  squares whose corners are legitimately content, and nothing rotates them.
- The wiring follows the mask-master pattern exactly: `theme.ability_icon` loads
  `abilities/ability_<kind>.png` and fits the near-square master into the square slot
  rather than stretching it, and `panels.ability_icon` dims a sealed mask's seal to
  alpha 84 (the same level `mask_locked` uses) and returns None when the art is
  missing, which leaves the card text-only instead of raising. `_draw_inventory` draws
  each card's seal at the card's right edge and shifts the EQUIPPED/SEALED badge left
  so badge and seal never overlap.
- Two test contracts were corrected by measurement before they shipped, the same two
  lessons the FX pass taught: a framed square legitimately carries content at its
  corners, so the corner-transparency assertion was dropped in favour of the opaque
  count; and `set_alpha` is surface-level modulation that `get_at` does not reflect,
  so the dimming check reads `get_alpha()` instead of pixels.
- Verification, modeled and live: compilation clean, the suite went from 415 to 419
  tests (each seal exists and fits a square slot; a sealed mask's seal reports alpha
  84; a missing seal returns None; the inventory renders differently with the seals
  patched off, proving the cards consume them). The arsenal screen was rendered
  headless in both states: on a fresh save every seal shows dimmed beside its SEALED
  badge, and with all five masks owned the seals show vivid with the level bars, and
  the equipped mask's gold-ringed icon and shifted EQUIPPED badge sit clear of its
  seal.

### The four chapter grounds lost their procedural patches (2026-12-07)

- Asked for: #36, the visual audit of all six chapter maps, promised after the region-pack wiring.
- Method first: full-map mosaics (3x3 chunk stitches at 0.45 scale) instead of single-viewport
  entry renders - an entry render only shows the southern slice of a map, which had made the
  illustrated hall and keep look "missing" when they were simply blitting above the camera.
  Kagehama and the Burning Village passed clean; the four bespoke regions carried procedural
  patches the illustrated pack should own: cedar ellipse thickets, temple flat pools plus a drawn
  hall, castle flat rubble plus a drawn keep, realm flat shards with a diagonal stripe.
- Fixes, all gameplay-preserving (footprints, obstacles and routes untouched):
  - Cedar: `_draw_thickets` now composes the pack bush sprite doubled once (scale2x), mirrored
    alternately and bottom-anchored per thicket rect; the narrow 86px thicket takes the native bush.
  - Temple: pools fill with a cut of the atlas's deep-water cell (10px inset so mirror tiling stays
    seamless), keeping the animated ripples and the dark rim; the drawn hall is gone - the
    illustrated flooded hall (`drowned_temple_range_v2`) moved from its old skyline anchor onto the
    hall's ground line (940, 305), covering the obstacle zone it always guarded, and the fluted
    pillar moved out from under it to (1160, 300).
  - Castle: `_draw_ruins` builds each rubble rect from the pack's four roofed wall segments,
    smoothscaled to the footprint and stacked where the ruin is tall; the drawn keep is gone - the
    illustrated keep (`kurogane_castle_keep_v2`) moved onto the keep's ground line (975, 290), the
    roofline wall became a northwest backdrop at (220, 160), the spare wall segment moved to
    (595, 288), and the lion statue now flanks the keep's right side (1255, 310).
  - Realm: `_draw_fragments` composes floating-rock clusters cut from the reference atlas's island
    row (138x95, 136x83, 113x85), spread across each shard rect and hung 6px below its bottom edge;
    the tall fragment stacks two clusters. Three more clusters float as scenery slots at (890,150),
    (1660,190) and (400,930).
- Two road predicates were shortened where they only ever painted path under blocked buildings:
  the temple's north bridge and the castle's north gate now start at row 10 - rows 7-9 sat inside
  obstacle footprints, unwalkable since they shipped.
- New pack files (four, versioned, manifest now 137 assets with both reference atlases registered
  as delivered sheets): the three island clusters and the water tile. The island cuts come from
  fixed boxes starting below the sea-texture band above the island row; an earlier attempt that
  trusted the atlas vignette glow for automatic bbox measurement produced boxes that clipped
  artwork, so landmark cuts now start from a manually read cell band.
- Verification: compile clean, 419 tests green (the layout road-clearance and depth-renderer
  contracts validated every moved anchor and every new slot), and full-map mosaics re-rendered for
  all six chapters - the castle now reads as a castle around its illustrated keep, the temple's
  hall stands on its own ground line, thickets and shard fields are foliage and rock instead of
  flat rectangles, and the pools show current-driven water texture.

### #51 final verify, document, package (2026-12-07)

- Asked for: the closing item of the art+UI mandate - verify the finished tree, complete the
  documentation, and produce the distributable.
- Verification, all green on the finished tree: compilation clean; the full suite at 419 tests OK;
  a boot harness driving the real `Game` loop (menu.update / audio.update / _update / _draw per
  frame) through the main menu and all six chapters in EXPLORATION state without an exception;
  asset manifests consistent (region_props manifest 137 assets, exactly the PNGs on disk, sizes
  measured); no shipped code references temp or absolute harness paths; `git status` shows only the
  expected ten modified files plus the four new region-prop PNGs.
- Documentation: README's verification paragraph now counts 419 tests and carries the chapter-ground
  audit clause; PROGRESS_REPORT holds the per-pass sections through this one. The per-pass reports
  remain the detailed record; this section only closes the mandate.
- Packaging: rebuilt the distributable from `ONIKAGE.spec` (PyInstaller 6.22.3, one-dir COLLECT).
  Build completed clean in about 12 seconds of tool time; all four new region-prop PNGs are bundled
  under `dist/ONIKAGE/`; the packaged `ONIKAGE.exe` was smoke-tested headless - it launched, ran
  twelve seconds past boot without crashing, and was then terminated. That is a boot smoke test,
  not a played session: the exe has not been exercised beyond reaching and holding the menu under
  the dummy video driver.
- Deliberately not done here: the distributable was built from the working tree, which still waits
  on your commit decision; `Onikage.zip` on the Desktop was left untouched - when you want to ship,
  zip `dist/ONIKAGE/` yourself or ask for a commit first. The live playtest of the re-dressed
  chapters remains yours; everything above is modeled or headless verification, labelled as such.
### The parked items: ghost home, ending seals, portrait scrub (2026-12-07)

- Asked for: the four parked items approved after the checkpoint commits - the pale water ghost's
  home, the unused framed atlas icons, the portrait keying residue, and Hana's missing back view.
- The pale water ghost now has a home: cut from the atlas at tolerance 24 (one connected 10519-pixel
  piece, no detached flecks, true sheet box 1421,10,109,129) and saved as
  `onikage/art/enemies/undertide_matron_v2.png`. The Undertide Matron was split onto her own
  `undertide_matron` sprite key - the shared `shadow_assassin` key stays with the Hollow Watcher,
  Faceless Twin and Shade Stalker - and she renders the ghost on the boss path at 1.5 scale, which
  lands the same ~100px on-screen height the wraith strip held; the wraith pose stays on disk as her
  fallback via `_BOSS_SPRITES`. Two new tests cover the key and the fallback.
- Three of the seven unused framed icons became the Final Choice ending seals: the gold lotus
  (Humanity), the red burning figure (Curse) and the gold standing figure (Exile), each flood-measured
  in its gutter-safe cell and kept with its painted frame as `ability_humanity.png`,
  `ability_curse.png` and `ability_exile.png` beside the five ability seals. `_draw_final_choice`
  draws the ending's seal where the tinted mask icon sat, falling back to that icon when the file is
  missing. The three red fire swirls and the second red slash stay documented spares, as do the
  vertical spark and the canopy-top petal puff - no loader consumes them.
- The five delivered portraits were scrubbed in place: 317 pixels removed in total, all detached
  paper islands (1-40px each, alpha 247-250, neutral near-white) plus the grey sheet-border strip
  that rode Jin's right edge and was 8-connected to his hair. A pixel diff against the committed
  originals shows removals only - every figure pixel is byte-identical, and the portraits render as
  single components now.
- Hana's missing back view cannot be fixed from any supplied pack: her sheet is one front-facing
  illustration while Jin, Masanori and Yurei run 35x54-cell 3x4 directional grids. The exact-spec
  request (105x216, rows down/left/right/up, three walk frames each) went to you in chat; the loader
  will be extended when the art lands.
- Verification: compile clean; the full suite at 421 tests OK (two new Matron tests); headless
  renders of the rewired Matron beside the wraith pose she replaced (same height, ghost silhouette),
  the Final Choice screen with all three seals, and the cleaned portraits at 4x; a boot harness
  driving the real Game loop through the menu and all six chapters. Not verified: no packaged rebuild
  was made this pass - dist/ still holds the previous build - and nothing has been played.


### Hana walks her own sheet (2026-12-07)

The delivered 105x216 directional sheet landed the same day it was requested, so Hana no longer
mirrors a single front pose. Two fixes were applied to the delivery before it was saved as
`onikage/art/characters/hana_sheet.png` (the single-pose `hana_sprite.png` stays on disk as the
loader's first fallback):

- The wide sub-8 alpha halo the export carried (1,283 pixels at alpha 1-7) was keyed off with the
  established threshold-8 rule. The sheet's genuine anti-aliasing gradient (alpha 8-254) is
  untouched - only the invisible tail was dropped, verified by alpha histogram and a byte-exact
  shift diff.
- Her feet sat 2px lower in the cell than Jin's ground line (bottom y=50 vs 47-49), which would
  have floated every other villager relative to her. All twelve cells were re-anchored up 2px so
  the content bottoms land at 48-49, matching the sheet spread the other villagers use.

`npc_sprites.py` now lists Hana among the grid-sheet NPCs: the loader prefers the 35x54 directional
sheet, falls back to the downscaled single pose, then to the procedural frame. The direction-row
regression contract now covers her too (skin target 238/195/169 measured off the delivered art:
left-face centre x=11.5 vs right 23.2, up row shows zero face pixels), and the old single-pose
downscale test became a fallback test instead.

Verification: compile clean; the full suite at 422 tests OK (grid, distinct-frames, row-order and
caching contracts all extended to Hana, plus the new preference and fallback tests); a 3x render of
all twelve frames; and an in-world probe drawing a real NPC instance through the game's own draw
path (marker, shadow and up-facing pose all correct). Not verified: no packaged rebuild this pass
(dist/ still holds the 5d36a2e build) and nothing has been played.


### Guardians fight on their own poses (2026-12-07)

The five combat strips landed on spec (800x200, four equal 200x200 cells in the order idle, attack,
hurt, death), so a guardian no longer reuses one standing illustration through an entire fight.
Three changes went into the delivery before it was saved as `onikage/art/enemies/<key>_combat.png`:

- The sub-8 alpha halo was keyed off on four of the five strips (1,920 / 2,972 / 4,128 / 3,304
  pixels for the oni, the bride, the nameless one and the shogun; the Hollow Stalker arrived
  clean). Every pixel at alpha 8 and above is untouched.
- Nine thin dashes floating above the Weeping Bride's cells were dropped - disconnected from her
  body, 1-4px tall and up to 74px wide. Compact detached details were measured and kept: her
  sleeve shards, the oni's club and chain, the stalker's scattered leaves, the shogun's and the
  nameless one's embers.
- Each strip was cropped to its own content band so the file's last row is the shared ground line
  the delivery already used (800x138 / 170 / 157 / 132 / 148). Cropping the empty band above the
  tallest pose also stops the health plaque from drifting up off the art.

`enemy.py` now picks a pose instead of ignoring the combat state. `_boss_combat_frames` slices the
strip and scales every cell by the factor that brings the *standing* pose to the 80px master
height, so a flinch or a collapse stays shorter than the figure that threw it rather than being
stretched back up to full height. The state map is idle and walk -> the standing pose (guardians
never leave their arena, so they need no direction rows), attack -> the strike, hurt -> the flinch
with the shared 12Hz flash, death -> the collapse, which now fades upright instead of tumbling over
and stops bobbing. Any boss without a strip - the Undertide Matron among them - still draws its
single illustration exactly as before, and the `<key>_v2.png` masters stay on disk as that
fallback. The Hollow Stalker's delivered set is painted like the other four, so it now reads as a
painted guardian in every state; its supplied pixel master stays on disk behind the strip.

Verification: compile clean; the full suite at 429 tests OK (seven new contracts - cell count and
shared ground line, halo-free alpha, the standing pose landing at master height, the state-to-pose
map, the Matron's strip-less fallback, the chosen pose actually reaching the blit, cached poses
surviving the hurt flash and the death fade, and the upright collapse against the tumbling
fallback); a five-guardian by five-state render probe; and an in-world probe drawing the Ashen Oni
inside the Burning Village through the world's own depth-sorted draw path, foreground pass
included. Not verified: no packaged rebuild this pass (dist/ still holds the 7c20689 build) and
nothing has been played.

A duration audit after that pass counted how long each state actually stays on screen in a real
duel. Attack and flinch hold long enough to read and the idle bob is fine, but the new art exposed
a timing bug in the collapse: the corpse was culled after four death frames (0.883s) while the fade
that dissolves it needed 1.42s, so a guardian vanished still 38% opaque. The hold and the fade now
come from the same constant - `DEATH_HOLD_FRAMES = 7`, with the fade rate derived from that span -
so both are 1.54s and a delivered collapse pose always dissolves to nothing before it is removed.
A five-sample timeline of the Ashen Oni's death (t = 0.0, 0.4, 0.8, 1.2, 1.54) reads as a smooth
fade rather than a pop. The two wraith tests that encoded the old four-frame timing were rewritten:
one asserts the extended hold, the other draws the corpse halfway through and at the cull frame and
counts pixels above the ground anchor - the contact shadow is opaque by design and is excluded - to
prove nothing visible survives the cull. Suite at 430 tests OK; still no packaged rebuild (dist/
holds the 7c20689 build) and nothing has been played.

The last open art question - whether the Hollow Stalker should keep its supplied pixel master as its
standing pose now that its delivered strip is painted like the other four guardians - was settled by
rendering all three options through the engine's own loaders. Both paths normalize to the same 67px
height at the boss scale, so the difference is medium and silhouette, not size: the painted standing
pose carries 78px of content against the pixel master's 45px. A mixed look (pixel at rest, painted
the moment it strikes) reads as a defect, and the pixel-only option has no strike, flinch or
collapse at all, which is exactly what the strips were delivered to fix. The painted strip therefore
stays in every state and `hollow_stalker.png` remains on disk as the strip-less fallback. No engine
change; the enemies manifest and README now record that choice instead of claiming the stalker keeps
its pixel pose.

### The guardian pass is packaged (2026-12-07)

Committed as 7989ccb, "Put the five guardians on their own combat poses" - eleven files: the five
delivered strips, `enemy.py`, the two test files, the enemies manifest, this report and the README.
Only `Onikage/` paths were staged; the loose desktop shortcuts, `Onikage.zip`, `Web/` and the newly
appearing `ONIKAGE-Roblox.rbxl` were left alone. Nothing was pushed.

`dist/ONIKAGE/` was rebuilt with the documented PyInstaller command and `dist/ONIKAGE_windows.zip`
was written beside it: 61.3 MB, 547 entries under one `ONIKAGE/` folder, every member CRC-verified,
412 art files, and all five `<key>_combat.png` strips present at their exact source sizes.

The boot smoke needed a correction. The frozen exe quit twice on its own within seconds with exit
code 0, which reads like a broken build but is not: the game's only stop paths are a window-close
QUIT or the menu's Exit action, and both call `_save_progress()` first, so a window closed from
outside looks exactly like a clean exit. Re-run against a scratch `USERPROFILE`/`HOME`/`APPDATA` and
polled every quarter second, it stayed up the full 20s and the real save's mtime never moved.
Honest caveat: the first two smokes ran before that isolation, so they rewrote
`%USERPROFILE%\.onikage\save.json` at 22:46. Diffed against its own `.bak`, only `play_seconds`
(0.0 -> 3.55) and a `region_states` touch differ, and `.bak` still holds the earlier state.

Still not done: nothing has been played.
### The window and the executable get a mark (2026-12-07)

The ask was a logo for the .exe and for the taskbar button. The mark is composed only from supplied
art: `textures/lacquer.png` as the plate, `masks/mask_wrath_v2.png` as the figure, a gold edge, a
dark vignette that rounds the square, and a rounded alpha cut. It ships as `app_icon.png` (256
master) and `app_icon.ico`, packed by hand with `struct` because this environment has no PIL: a PNG
payload for the 256 entry, which is the form Windows prefers at that size, and 32-bit BMP DIBs at
128, 64, 48, 32, 24 and 16, each with the doubled header height and an all-zero AND mask so the
alpha channel alone carries the shape. The bare mask was rejected as the whole mark - the delivered
masters are 59x90, so at 16 pixels the horns and the hanging cords collapse into a wisp; the square
plate is what keeps it readable at taskbar size.

Two wirings, both silent on failure: `ONIKAGE.spec` and the README build command pass
`--icon onikage\art\ui\app_icon.ico` so Explorer shows it, and `game.py` loads
`onikage/art/ui/app_icon.png` through a cached `_window_icon()` and hands it to
`pygame.display.set_icon` right after the mode is set, so a source run gets the title bar and taskbar
mark too. A missing file returns None and the window keeps the default icon rather than failing to
start.

Verification went down to what Windows itself renders. `ExtractIconExW` on the built exe returns two
icons; read back through `GetIconInfo` and `GetDIBits` they are 32x32 and 16x16 with 1018 and 255
visible pixels - the same counts as the master's own downscales, and a max channel difference of 0
against them. On the live window `WM_GETICON` answers big, small and small2 with one 32x32 32bpp
handle: SDL builds that icon from the 256 master itself, so it is not byte-identical to a pygame
smoothscale (82% of channels within 16, and the differences sit on the alpha edge), while the class
icon at 16x16 matches the master exactly. The visual check is the one that matters: `PrintWindow`
with `PW_RENDERFULLCONTENT` on the running game puts the mark in the caption beside the title text,
and a `BitBlt` of `Shell_TrayWnd` shows the game's taskbar button carrying it. `BitBlt` of the game
window itself returns a black caption because DWM draws that band, which is why `PrintWindow` is the
probe to use.

Two probe traps worth recording. The first verification run launched the exe with the harness's own
environment, which had `SDL_VIDEODRIVER=dummy`, so the game ran headless and no window existed to
look at - the child env has to drop `SDL_VIDEODRIVER` and `SDL_AUDIODRIVER`. And `FindWindowW` with
the exact caption found nothing while `EnumWindows` filtered on the owning pid found the window in
under eight seconds; matching by pid also surfaces the two hidden IME windows the process owns, which
is the confirmation that the right process was being looked at.

Suite is at 435 tests OK, five of them new: the master is 256 square with transparent corners, the
container carries exactly 256/128/64/48/32/24/16, every entry decodes back to the master, and
`Game()` calls `set_icon` once with those bytes or not at all when the file is absent.

Build state: `dist/ONIKAGE/ONIKAGE.exe` was rebuilt at 23:02 with the icon embedded (the build log
says *Copying icon to EXE*), and no source file is newer than that build, so the folder was current
and only the archive needed redoing. `dist/ONIKAGE_windows.zip` was rewritten from it: 61,416,715
bytes (58.6 MB), 549 entries under one `ONIKAGE/` folder, every member CRC-verified, 414 art
entries, both `app_icon.png` (45,785 B) and `app_icon.ico` (147,935 B) at their exact source sizes,
and all five `<key>_combat.png` guardian strips still present. The exe member is 2,437,744 B. One thing to decide rather than fix: `ONIKAGE.spec` is ignored by
`.gitignore` line 8 (`*.spec`), so the icon flag lives in the local spec and the README command, not
in the repo.

The re-packaged build was boot-smoked against a scratch `USERPROFILE`/`HOME`/`APPDATA` and polled
every quarter second: alive through 20.02s, then terminated by the harness, and the real save's
mtime and size were identical either side (the scratch save stays absent because a forced kill
skips the exit-save path). Compilation and the suite were re-run before committing: 435 tests OK.
This pass is committed with the icon files, `game.py`, the README, the UI manifest and the new
tests; nothing was pushed. Nothing has been played.

### Every casefile owns its words, and the Elder opens with a request (2026-12-08)

Measured before editing: the 36 casefile quests built their twelve defeat objectives from one
shared twelve-phrase tuple, so 432 objectives read alike; 73 objective sentences were shared by
two or more quests; and all fourteen of Masanori's requests waited on another quest being
finished, so a fresh save heard only idle lines from him.

`quest_content.py` now carries `_CASEFILE_ROLE_SETS`, thirty-six authored twelve-phrase sets, one
per casefile. `_casefile_quest` indexes the table by quest id, so a missing set raises instead of
quietly borrowing shared words. The sentence shape is unchanged: "Defeat <enemy> <role>."
`orchard_covenant` dropped its `names_on_stone` prerequisite and gained a closing description
line; it is the Elder's one fresh-save request. The inspect line of `names_in_the_soot` no longer
duplicates the one in `ashes_of_home`.

After the change the journal holds 851 distinct objective sentences and none is shared between
quests. On a fresh save every Kagehama giver has something to offer, and the Elder offers exactly
`orchard_covenant`: his own two introduction lines plus the named request, acceptable on the spot.

Three contracts guard this: `test_every_objective_sentence_belongs_to_one_quest` and
`test_starting_region_givers_have_a_request_on_a_fresh_save` in the progression suite, and
`test_the_village_elder_has_something_to_ask_on_a_fresh_save` in the dialogue suite. Both content
contracts were also run against the reconstructed HEAD content and fail there (72 shared
sentences; the Elder offers nothing), so they pin the fix rather than the status quo. Suite: 438
tests OK, compileall clean.

Rendered headlessly and viewed: the journal list and detail for a village casefile and a realm
casefile, the HUD tracking card, and the Elder's fresh-save dialogue panel. The new sentences
render complete wherever a panel draws them in full.

Found while rendering and deliberately NOT fixed in this pass, because it predates it: the journal
detail panel's vertical budget is too small for its own text. A three-line description runs into
the CURRENT OBJECTIVE label (42 quests; description ink ends at +189, label starts at +181). A
three-line objective runs into the giver row (92 quest stages before this pass, 97 after; ink ends
at +288, giver starts at +279), and a four-line objective is truncated at three (6 stages, same
before and after). The HUD tracking card draws two lines and silently drops the rest (110 stages
before this pass, 130 after). The existing fit test only checks stage zero at journal width, which
is why none of this was caught. The proposed next pass is to let the panels size to their text
(journal objective in the small font with a tighter line step, HUD card height taken from the
wrapped line count) instead of shortening the stories to fit.

This pass is not committed. Nothing was pushed. Nothing has been played. `dist/` and the zip still
carry the icon build and predate this content change.

### The journal and the HUD card size to their text (2026-12-08)

The previous pass measured a pre-existing panel-budget defect and left it open; this pass closes
it. The journal detail column no longer pins its rows to fixed slots: the description wraps at a
24px step, the CURRENT OBJECTIVE label sits six pixels below the description's real last line, the
objective follows six pixels below the label, and the giver, reward and chronicle rows flow six to
eight pixels below the objective's real last line. The objective may now use four lines instead of
three, which ends the silent truncation of the six four-line stages. Both inner panels grew from
350 to 412 tall and the outer frame from 550 to 574, so the tallest real quest (three-line
description plus four-line objective, ink bottom +402) fits with ten pixels to spare; the hint row
moved from y608 to y651 to stay below the taller columns. The request list keeps its four visible
rows but at an 80px pitch with 68px buttons, and the click handler shares the new pitch and panel
height so mouse selection still lands on the row under the cursor.

The HUD tracking card takes its height from the wrapped objective: 70 + 24 per extra line, so a
four-line objective draws a 142px card instead of dropping lines three and four into a fixed 94px
box. `_draw_wrapped_text` gained a `line_step` argument and returns the number of lines drawn, and
its wrapping loop moved into a shared `_wrap_lines` helper that the journal, the HUD and the tests
all use, so the measured budget and the painted budget cannot drift apart.

Contract: `test_every_quest_stage_fits_the_journal_and_hud_flow` replaces the old stage-zero-only
three-line test. It walks every quest at every stage, asserts the objective wraps to at most four
journal lines, replays the detail flow arithmetic and asserts the chronicle row's ink ends inside
the 412px panel, and asserts the HUD card's bottom stays 40px above the screen edge. Suite: 438
tests OK, compileall clean.

Rendered headlessly and viewed at 2x: the worst case (The Foreman's Ledger, stage 2), the common
case (The Well That Counted Names, stage 2), a short-description case (The Merchant's Lost Ledger),
the empty journal, and the HUD card at four, two and three lines. The two descriptions that used to
paint over the CURRENT OBJECTIVE label now sit clear of it, the four-line objective is complete,
and no row touches another in any case.

This pass is not committed. Nothing was pushed. Nothing has been played. `dist/` and the zip still
carry the icon build and predate both the content pass and this layout pass.

### Safe respawn, checkpoints, HUD and minimap regression (2026-12-11)

This pass executes the attached respawn/HUD/map fix-and-test prompt in one continuous run: the
eleven listed defects, the SPAWN-001..016, HUD-001..020 and MAP-001..018 cases, and five new
regression modules. BUG-001 was the root cause — `_engage_enemy` overwrote `world.safe_position`
with the player's pre-fight standing spot, so a death returned Akihiro to the enemy that killed
him. That write is gone. Respawn now revalidates the stored checkpoint through
`_respawn_candidate_is_safe` (bounds, scenery, NPC interaction areas, living-enemy clearance of
320px — beyond the widest 260px chase range — and guardian arenas) and falls back entry point →
rings → coarse scan when the stored spot is no longer safe (BUG-002/003). Shrines store a
validated standing spot beside themselves and a `checkpoint_id` that round-trips through the save
(BUG-004); travel no longer overwrites checkpoints, so each region keeps its own and legacy saves
migrate to the region entry (BUG-005). The encounter director only advances to the next fight on
victory, so a defeat no longer leaves a stale `active_id` with no combat (SPAWN-016).

On the interface, the readouts track live state rather than a cache (BUG-006), the combat panel
sits twelve pixels below the quest card and every HUD element fits the 1280x720 logical canvas
(BUG-008), long objectives wrap inside the card (BUG-010), and the notice box wraps to three lines
instead of silently dropping the third. The mask rail gained a right-aligned ability status
(CHARGING / SHIFTING / V cooldown / Q cooldown / Q READY). The minimap cache invalidates on world
object identity rather than region name alone, so returning to a region rebuilds it (BUG-007);
living enemies draw per-frame markers that disappear on defeat, and the player and enemy markers
carry dark contrast outlines (BUG-009). BUG-011 (a full-screen exploration map) is reported NOT
IMPLEMENTED: no `GameState.MAP` or full-map draw exists, only the circular minimap, and building one
is a new feature outside this defect pass.

Five modules were added — `test_respawn_system.py` (16), `test_checkpoint_persistence.py` (8),
`test_hud_regression.py` (21), `test_minimap_regression.py` (19), `test_death_quest_regression.py`
(7) — sharing `tests/respawn_fixtures.py`, which builds a real Game shell with mocked audio/save so
the draw and combat paths are the product code. One existing test was updated, not deleted:
`test_travel_saves_the_actual_outgoing_position` became `test_travel_preserves_the_regional_checkpoint`
because BUG-005 changes the required travel behavior; its assertions were strengthened. No
assertion was relaxed and no result is hardcoded. Suite: 509 tests OK (438 prior + 71 new),
compileall clean; the five new modules verbose: 71 ok, 0 failures.

Evidence was rendered headlessly through the real draw code and viewed: full HUD plus minimap dial
for all six regions, the combat panel below the quest card, the three-line notice, and a
post-defeat safe-respawn frame (`evidence/`). An isolated boot smoke constructed the real `Game()`
and ran its real loop (30 menu + 90 exploration frames) against a scratch home; the autosave landed
in the scratch directory only and the real player save's mtime and SHA-256 were verified unchanged.
A respawn probe confirmed the Burning Village entry is rejected when an enemy stands 120px away and
the coarse-scan fallback selects a spot at 583px clearance. The per-ID execution table, fixed-bug
list, unresolved items and launch instructions are in `EXECUTION_REPORT.md`.

This pass is not committed. Nothing was pushed. Nothing has been played by a human; the boot smoke
and headless renders are machine evidence, not a manual playthrough. `dist/` and the zip predate
this pass.
