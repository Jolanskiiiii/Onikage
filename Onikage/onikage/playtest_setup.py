"""Onikage-specific playtest preset.

Region, guardian and ending names are taken straight from onikage/campaign.py
so the tracker can never drift from the game's own ids. Use the same strings
in tracker.enter_region(...), guardian_start(...) and record_ending(...).

    kagehama_village, burning_village, drowned_temple, cedar_forest,
    kurogane_castle, realm_between_worlds
    ashen_oni, weeping_bride, hollow_stalker, fallen_shogun, nameless_one
    humanity, curse, exile
"""

from __future__ import annotations

from typing import Iterable, Optional

from onikage.campaign import GUARDIAN_BY_REGION, REGION_ORDER, VALID_ENDINGS
from onikage.playtest import MAIN, SIDE, PlaytestTracker

# Region order is the campaign order: each guardian unlocks the next region.
REGIONS = list(REGION_ORDER)

# guardian id -> region it guards
GUARDIANS = {guardian: region for region, guardian in GUARDIAN_BY_REGION.items()}

# guardian id -> lore / mask key that CampaignProgress.record_guardian_victory
# unlocks. campaign.py holds this mapping inline, so it is mirrored here and
# checked against the real CampaignProgress in tests/test_playtest.py.
GUARDIAN_MASKS = {
    "ashen_oni": "wrath",
    "weeping_bride": "grief",
    "hollow_stalker": "fear",
    "fallen_shogun": "pride",
    "nameless_one": "deception",
}

# The Ashen Oni is the only guardian whose phase split is fixed in combat.py
# (second phase at 50% health). Other guardians carry BossPhase data from
# encounters.py, so their phases are recorded as seen rather than expected.
ASHEN_ONI_PHASES = (1, 2)

# Display order for reports; must contain exactly the game's valid endings.
ENDINGS = ["humanity", "curse", "exile"]

# Modeled main-plus-side target from the progress report: over three hours.
TARGET_TOTAL_HOURS = 3.0


def make_tracker(path: Optional[str] = "playtest_log.json", clock=None) -> PlaytestTracker:
    kwargs = {"clock": clock} if clock is not None else {}
    tracker = PlaytestTracker(path, **kwargs)
    tracker.set_targets(total_hours=TARGET_TOTAL_HOURS)
    tracker.set_expected(regions=REGIONS, endings=ENDINGS)
    return tracker


def sync_region(tracker: PlaytestTracker, campaign) -> bool:
    """Record a region change from a CampaignProgress; safe to call every frame.

    Returns True when a new region was entered. This is the one call that keeps
    region tracking correct wherever travel, loading or respawning happens.
    """
    region = campaign.current_region
    if region != tracker.region:
        tracker.enter_region(region)
        return True
    return False


class PlaytestHooks:
    """Everything game.py needs, in four calls. Pure Python: no pygame import.

        self.playtest = PlaytestHooks()                          # in Game.__init__
        self.playtest.frame(dt, exploring, self.campaign, self.combat, ...)  # each loop
        self.playtest.saved(ok) / .loaded(ok) / .ending(name)    # at those events

    frame() keeps time in step with the game's own play_seconds (counted only in
    the exploration state), follows campaign travel, and watches RealtimeCombat
    objects: it remembers each fight so it can read the result after the game
    clears self.combat.
    """

    def __init__(self, tracker: Optional[PlaytestTracker] = None,
                 path: Optional[str] = "playtest_log.json", clock=None) -> None:
        self.tracker = tracker if tracker is not None else make_tracker(path, clock=clock)
        self._active: Optional[dict] = None

    # ------------------------------------------------------------- per frame

    def frame(
        self,
        dt: float,
        exploring: bool,
        campaign,
        combat=None,
        tracked_quest_id: Optional[str] = None,
        main_quest_ids: Iterable[str] = (),
    ) -> None:
        tracker = self.tracker
        if not exploring:
            if not tracker.paused:
                tracker.pause()
            return
        if tracker.paused:
            tracker.resume()
        sync_region(tracker, campaign)
        if tracked_quest_id is not None:
            category = MAIN if tracked_quest_id in set(main_quest_ids) else SIDE
            if category != tracker.category:
                tracker.set_category(category)
        self._track_combat(dt, combat)

    # ------------------------------------------------------------- events

    def saved(self, ok: bool, note: str = "") -> None:
        self.tracker.record_save(ok=ok, note=note)

    def loaded(self, ok: bool, note: str = "") -> None:
        """note can carry SaveManager.last_load_source ("primary" or "backup")."""
        self.tracker.record_load(ok=ok, note=note)

    def ending(self, ending: str) -> None:
        self.tracker.record_ending(ending)

    def flush(self) -> None:
        """Write the log now (call when the window closes)."""
        self.tracker.save()

    # ------------------------------------------------------------- combat

    @staticmethod
    def _guardian_id(enemy) -> Optional[str]:
        spawn_id = getattr(enemy, "spawn_id", "") or ""
        if spawn_id.startswith("guardian_"):
            candidate = spawn_id[len("guardian_"):]
            if candidate in GUARDIANS:
                return candidate
        candidate = str(getattr(enemy, "name", "")).lower().replace(" ", "_")
        return candidate if candidate in GUARDIANS else None

    def _track_combat(self, dt: float, combat) -> None:
        active = self._active
        if combat is not None and (active is None or active["combat"] is not combat):
            if active is not None:
                self._finish(active)
            active = self._active = self._begin(combat)
        if active is None:
            return
        if combat is None:
            self._finish(active)
            self._active = None
            return
        self._observe(active, dt, combat)

    def _begin(self, combat) -> dict:
        enemy, player = combat.enemy, combat.player
        guardian = self._guardian_id(enemy)
        health = getattr(player, "health", 0)
        rations = getattr(player, "rations", 0)
        state = {
            "combat": combat,
            "guardian": guardian,
            "name": getattr(enemy, "archetype_id", None) or getattr(enemy, "name", "enemy"),
            "seconds": 0.0,
            "start_health": health,
            "min_health": health,
            "start_rations": rations,
            "min_rations": rations,
            "phase": None,
        }
        if guardian:
            self.tracker.guardian_start(guardian, region=GUARDIANS[guardian])
            state["phase"] = getattr(combat, "enemy_phase", 1)
            self.tracker.guardian_phase(guardian, state["phase"])
        return state

    def _observe(self, state: dict, dt: float, combat) -> None:
        player = combat.player
        if not getattr(combat, "finished", False):
            state["seconds"] += max(0.0, dt)
        state["min_health"] = min(state["min_health"], getattr(player, "health", state["min_health"]))
        state["min_rations"] = min(state["min_rations"], getattr(player, "rations", state["min_rations"]))
        guardian = state["guardian"]
        if guardian:
            phase = getattr(combat, "enemy_phase", state["phase"])
            if phase != state["phase"]:
                state["phase"] = phase
                self.tracker.guardian_phase(guardian, phase)

    def _finish(self, state: dict) -> None:
        combat = state["combat"]
        result = getattr(combat, "result", None)  # "victory", "defeat" or None (abandoned)
        guardian = state["guardian"]
        if guardian:
            self.tracker.guardian_end(
                guardian, defeated=result == "victory", died=result == "defeat"
            )
            return
        if result is None:
            return  # abandoned (travel / load): no trustworthy numbers
        if result == "defeat":
            # The game resolves a lost fight and restores health from its
            # checkpoint in the same frame, so the lethal hit is never observed.
            state["min_health"] = 0
        self.tracker.record_encounter(
            state["name"],
            seconds=state["seconds"],
            damage_taken=max(0, state["start_health"] - state["min_health"]),
            healing_used=max(0, state["start_rations"] - state["min_rations"]),
            died=result == "defeat",
            player_max_hp=getattr(combat.player, "max_health", None),
        )