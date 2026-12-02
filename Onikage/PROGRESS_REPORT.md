# ONIKAGE: The Curse of the Fallen Samurai

## Project progress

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
