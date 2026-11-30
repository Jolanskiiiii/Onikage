"""Playtest tracker for the first-playthrough audit.

Records, while you play: time per region (main vs side content), region
transitions, guardian attempts and phases, combat encounters, deaths,
save/load results, endings reached and issues. It writes everything to a JSON
log and turns it into a Markdown report with automatic pacing flags.

Standard library only. Nothing here touches pygame.

Wiring it into the game (one line each, wherever the event happens):

    from onikage.playtest import PlaytestTracker

    tracker = PlaytestTracker("playtest_log.json")
    tracker.set_targets(total_hours=3)                         # or main_hours / side_hours
    tracker.set_expected(regions=[...], endings=[...])         # for coverage

    tracker.enter_region("cedar_forest")                       # on every map change
    tracker.set_category("side")                               # when a side quest is active
    tracker.set_category("main")                               # ...and when it ends
    tracker.pause() / tracker.resume()                         # pause menu, main menu

    tracker.guardian_start("fallen_shogun")                    # boss fight begins
    tracker.guardian_phase("fallen_shogun", 2)                 # each phase change
    tracker.guardian_end("fallen_shogun", defeated=True)       # win or death

    tracker.record_encounter("oni_brute", seconds=22.5,
                             damage_taken=18, player_max_hp=100, healing_used=1)
    tracker.record_save(ok=True)                               # after saving
    tracker.record_load(ok=True)                               # after loading
    tracker.record_ending("Ending A")                          # on reaching an ending
    tracker.add_issue("minor", "Hana portrait is cropped")     # anything odd

Print a report at any time:

    python -m onikage.playtest playtest_log.json --out PLAYTEST_REPORT.md

Pacing advice produced by the report only ever suggests changing damage,
rewards, attack timing, enemy counts or healing. It never suggests raising
enemy health or adding mandatory backtracking.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Callable, Iterable, Optional

MAIN = "main"
SIDE = "side"
CATEGORIES = (MAIN, SIDE)

SEVERITIES = ("crash", "blocker", "major", "minor")

# Thresholds used by the automatic pacing flags. Adjust to taste.
SLOW_ENCOUNTER_SECONDS = 90.0
QUICK_ENCOUNTER_SECONDS = 4.0
HEAVY_DAMAGE_FRACTION = 0.6
GUARDIAN_ATTEMPT_LIMIT = 4
TARGET_TOLERANCE = 0.10

LOG_VERSION = 1


def _blank_log() -> dict:
    return {
        "version": LOG_VERSION,
        "targets": {"main_hours": None, "side_hours": None, "total_hours": None},
        "expected": {"regions": [], "endings": []},
        "seconds": {MAIN: 0.0, SIDE: 0.0},
        "regions": {},
        "transitions": [],
        "guardians": {},
        "encounters": [],
        "deaths": [],
        "saves": [],
        "endings": [],
        "issues": [],
    }


class PlaytestTracker:
    """Collects playtest data and writes it to a JSON log."""

    def __init__(
        self,
        path: Optional[str] = None,
        clock: Callable[[], float] = time.monotonic,
        resume_existing: bool = True,
    ) -> None:
        self.path = Path(path) if path else None
        self._clock = clock
        self.data = _blank_log()
        if self.path and resume_existing and self.path.exists():
            self._load_into(self.data, self.path)
        self._region: Optional[str] = None
        self._category = MAIN
        self._paused = False
        self._last: Optional[float] = None
        self._fight_start: dict[str, float] = {}

    @property
    def region(self) -> Optional[str]:
        """The region currently being played, or None before the first one."""
        return self._region

    @property
    def category(self) -> str:
        """'main' or 'side': what current playtime is being counted as."""
        return self._category

    @property
    def paused(self) -> bool:
        return self._paused

    # ------------------------------------------------------------------ time

    def _tick(self) -> None:
        now = self._clock()
        if self._region and not self._paused and self._last is not None:
            elapsed = max(0.0, now - self._last)
            self.data["seconds"][self._category] += elapsed
            entry = self.data["regions"][self._region]
            entry[self._category] += elapsed
        self._last = now

    def pause(self) -> None:
        """Stop counting playtime (pause menu, main menu)."""
        self._tick()
        self._paused = True
        self._autosave()

    def resume(self) -> None:
        self._paused = False
        self._last = self._clock()

    def set_category(self, category: str) -> None:
        """Switch between counting time as main-story or side content."""
        if category not in CATEGORIES:
            raise ValueError(f"category must be one of {CATEGORIES}")
        self._tick()
        self._category = category

    # --------------------------------------------------------------- set-up

    def set_targets(
        self,
        main_hours: Optional[float] = None,
        side_hours: Optional[float] = None,
        total_hours: Optional[float] = None,
    ) -> None:
        """Set playtime targets. total_hours is the combined main-plus-side goal."""
        self.data["targets"] = {
            "main_hours": main_hours,
            "side_hours": side_hours,
            "total_hours": total_hours,
        }
        self._autosave()

    def set_expected(
        self,
        regions: Optional[Iterable[str]] = None,
        endings: Optional[Iterable[str]] = None,
    ) -> None:
        if regions is not None:
            self.data["expected"]["regions"] = list(regions)
        if endings is not None:
            self.data["expected"]["endings"] = list(endings)
        self._autosave()

    # --------------------------------------------------------------- events

    def enter_region(self, region: str) -> None:
        self._tick()
        previous = self._region
        entry = self.data["regions"].setdefault(
            region, {MAIN: 0.0, SIDE: 0.0, "visits": 0}
        )
        entry["visits"] += 1
        self.data["transitions"].append(
            {"from": previous, "to": region, "at": round(self._total_seconds(), 1)}
        )
        self._region = region
        self._paused = False
        self._last = self._clock()
        self._autosave()

    def guardian_start(self, name: str, region: Optional[str] = None) -> None:
        self._tick()
        entry = self._guardian(name, region)
        entry["attempts"] += 1
        self._fight_start[name] = self._clock()
        self._autosave()

    def guardian_phase(self, name: str, phase: int) -> None:
        entry = self._guardian(name)
        if phase not in entry["phases"]:
            entry["phases"].append(phase)
        self._autosave()

    def guardian_end(self, name: str, defeated: bool, died: Optional[bool] = None) -> None:
        """End a guardian fight. died defaults to "not defeated"; pass died=False
        for a fight that was abandoned (travel, loading) rather than lost."""
        if died is None:
            died = not defeated
        entry = self._guardian(name)
        started = self._fight_start.pop(name, None)
        if started is not None:
            entry["seconds"].append(round(self._clock() - started, 1))
        if defeated:
            entry["defeats"] += 1
        elif died:
            self.data["deaths"].append({"where": f"guardian:{name}", "region": self._region})
        self._autosave()

    def record_encounter(
        self,
        name: str,
        seconds: float,
        damage_taken: float = 0,
        healing_used: int = 0,
        died: bool = False,
        player_max_hp: Optional[float] = None,
    ) -> None:
        self.data["encounters"].append(
            {
                "name": name,
                "region": self._region,
                "seconds": round(float(seconds), 1),
                "damage_taken": damage_taken,
                "healing_used": healing_used,
                "died": died,
                "player_max_hp": player_max_hp,
            }
        )
        if died:
            self.data["deaths"].append({"where": f"encounter:{name}", "region": self._region})
        self._autosave()

    def record_death(self, where: str) -> None:
        self.data["deaths"].append({"where": where, "region": self._region})
        self._autosave()

    def record_save(self, ok: bool = True, note: str = "") -> None:
        self._save_event("save", ok, note)

    def record_load(self, ok: bool = True, note: str = "") -> None:
        self._save_event("load", ok, note)

    def record_ending(self, name: str) -> None:
        if name not in self.data["endings"]:
            self.data["endings"].append(name)
        self._autosave()

    def add_issue(self, severity: str, text: str) -> None:
        if severity not in SEVERITIES:
            raise ValueError(f"severity must be one of {SEVERITIES}")
        self.data["issues"].append(
            {"severity": severity, "region": self._region, "text": text}
        )
        self._autosave()

    # ----------------------------------------------------------- internals

    def _guardian(self, name: str, region: Optional[str] = None) -> dict:
        entry = self.data["guardians"].setdefault(
            name,
            {"region": region or self._region, "phases": [], "attempts": 0,
             "defeats": 0, "seconds": []},
        )
        if region and not entry.get("region"):
            entry["region"] = region
        return entry

    def _save_event(self, action: str, ok: bool, note: str) -> None:
        self.data["saves"].append(
            {"action": action, "ok": bool(ok), "region": self._region, "note": note}
        )
        self._autosave()

    def _total_seconds(self) -> float:
        return self.data["seconds"][MAIN] + self.data["seconds"][SIDE]

    # ---------------------------------------------------------- persistence

    def save(self, path: Optional[str] = None) -> None:
        self._tick()
        target = Path(path) if path else self.path
        if target is None:
            raise ValueError("no path given and the tracker has no default path")
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        os.replace(tmp, target)

    def _autosave(self) -> None:
        if self.path:
            try:
                self.save()
            except OSError:
                pass  # never let logging break the game

    @staticmethod
    def _load_into(data: dict, path: Path) -> None:
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(loaded, dict):
            for key in data:
                if key in loaded:
                    data[key] = loaded[key]

    # --------------------------------------------------------------- report

    def report(self) -> str:
        return build_report(self.data)


# ---------------------------------------------------------------------------
# Report building (works on a plain dict so it can run from the saved log)
# ---------------------------------------------------------------------------


def _hours(seconds: float) -> float:
    return seconds / 3600.0


def _fmt_hm(seconds: float) -> str:
    minutes = int(round(seconds / 60.0))
    return f"{minutes // 60}h {minutes % 60:02d}m"


def _verdict(actual_hours: float, target_hours: Optional[float]) -> str:
    if not target_hours:
        return "no target set"
    if actual_hours < target_hours * (1 - TARGET_TOLERANCE):
        return f"under target ({actual_hours:.1f}h vs {target_hours:g}h)"
    if actual_hours > target_hours * (1 + TARGET_TOLERANCE):
        return f"over target ({actual_hours:.1f}h vs {target_hours:g}h)"
    return f"on target ({actual_hours:.1f}h vs {target_hours:g}h)"


def build_report(data: dict) -> str:
    out: list[str] = ["# Onikage Playtest Report", ""]
    flags: list[str] = []

    # --- playtime
    main_s = data["seconds"][MAIN]
    side_s = data["seconds"][SIDE]
    targets = data.get("targets", {})
    out += ["## Playtime", "", "| Content | Time | Target verdict |", "|---|---|---|"]
    out.append(f"| Main | {_fmt_hm(main_s)} | {_verdict(_hours(main_s), targets.get('main_hours'))} |")
    out.append(f"| Side | {_fmt_hm(side_s)} | {_verdict(_hours(side_s), targets.get('side_hours'))} |")
    total_target = targets.get("total_hours")
    if total_target is None and targets.get("main_hours") is not None \
            and targets.get("side_hours") is not None:
        total_target = targets["main_hours"] + targets["side_hours"]
    out.append(
        f"| **Total** | {_fmt_hm(main_s + side_s)} | "
        f"{_verdict(_hours(main_s + side_s), total_target)} |"
    )
    out.append("")

    # --- regions
    visited = list(data["regions"].keys())
    expected = data["expected"]["regions"]
    out += ["## Regions", "", "| Region | Visits | Main | Side |", "|---|---|---|---|"]
    for name, entry in data["regions"].items():
        out.append(
            f"| {name} | {entry['visits']} | {_fmt_hm(entry[MAIN])} | {_fmt_hm(entry[SIDE])} |"
        )
    if not data["regions"]:
        out.append("| (none yet) | | | |")
    missing_regions = [r for r in expected if r not in visited]
    if missing_regions:
        flags.append("Regions never visited: " + ", ".join(missing_regions))
    out.append("")

    # --- transitions
    out += ["## Transitions", "", f"{len(data['transitions'])} recorded.", ""]
    seen_pairs: dict[tuple, int] = {}
    for t in data["transitions"]:
        pair = (t["from"], t["to"])
        seen_pairs[pair] = seen_pairs.get(pair, 0) + 1
    for (src, dst), count in seen_pairs.items():
        out.append(f"- {src or '(start)'} -> {dst}: {count}x")
    for (src, dst), count in seen_pairs.items():
        if src and dst and seen_pairs.get((dst, src)) and count > 2:
            flags.append(
                f"Moved {src} <-> {dst} several times; check that no step forces "
                "backtracking."
            )
            break
    out.append("")

    # --- guardians
    out += ["## Guardians", "", "| Guardian | Region | Phases seen | Attempts | Defeats | Avg fight |",
            "|---|---|---|---|---|---|"]
    for name, g in data["guardians"].items():
        avg = (sum(g["seconds"]) / len(g["seconds"])) if g["seconds"] else 0.0
        phases = ", ".join(str(p) for p in sorted(g["phases"])) or "-"
        out.append(
            f"| {name} | {g.get('region') or '-'} | {phases} | {g['attempts']} | "
            f"{g['defeats']} | {_fmt_hm(avg) if avg >= 60 else f'{avg:.0f}s'} |"
        )
        if g["attempts"] >= GUARDIAN_ATTEMPT_LIMIT:
            flags.append(
                f"{name}: {g['attempts']} attempts. Consider clearer attack telegraphs, "
                "lower damage or an extra healing source before the fight."
            )
        if g["attempts"] and not g["defeats"]:
            flags.append(f"{name}: never defeated in this log.")
    if not data["guardians"]:
        out.append("| (none yet) | | | | | |")
    out.append("")

    # --- encounters
    grouped: dict[str, list[dict]] = {}
    for enc in data["encounters"]:
        grouped.setdefault(enc["name"], []).append(enc)
    out += ["## Combat encounters", "",
            "| Enemy | Count | Avg time | Avg damage taken | Healing used | Deaths |",
            "|---|---|---|---|---|---|"]
    for name, items in grouped.items():
        avg_time = sum(i["seconds"] for i in items) / len(items)
        avg_dmg = sum(i["damage_taken"] for i in items) / len(items)
        healing = sum(i["healing_used"] for i in items)
        deaths = sum(1 for i in items if i["died"])
        out.append(
            f"| {name} | {len(items)} | {avg_time:.0f}s | {avg_dmg:.0f} | {healing} | {deaths} |"
        )
        if avg_time >= SLOW_ENCOUNTER_SECONDS:
            flags.append(
                f"{name}: fights average {avg_time:.0f}s. Try fewer enemies per group, "
                "faster attack timing or higher player damage (not more enemy health)."
            )
        elif avg_time <= QUICK_ENCOUNTER_SECONDS and len(items) >= 3:
            flags.append(
                f"{name}: fights average {avg_time:.0f}s. Fine as filler, but consider a "
                "better reward or a more interesting attack pattern."
            )
        heavy = [
            i for i in items
            if i.get("player_max_hp") and i["damage_taken"] / i["player_max_hp"] >= HEAVY_DAMAGE_FRACTION
        ]
        if heavy:
            flags.append(
                f"{name}: {len(heavy)} fight(s) cost over {int(HEAVY_DAMAGE_FRACTION * 100)}% "
                "of max HP. Consider lowering its damage or adding a healing drop."
            )
    if not grouped:
        out.append("| (none yet) | | | | | |")
    out.append("")

    # --- deaths
    out += ["## Deaths", "", f"{len(data['deaths'])} total."]
    by_place: dict[str, int] = {}
    for d in data["deaths"]:
        by_place[d["where"]] = by_place.get(d["where"], 0) + 1
    for place, count in sorted(by_place.items(), key=lambda kv: -kv[1]):
        out.append(f"- {place}: {count}")
    out.append("")

    # --- save / load
    saves = [s for s in data["saves"] if s["action"] == "save"]
    loads = [s for s in data["saves"] if s["action"] == "load"]
    failed = [s for s in data["saves"] if not s["ok"]]
    out += ["## Save / load", "",
            f"- Saves: {len(saves)} ({sum(1 for s in saves if s['ok'])} ok)",
            f"- Loads: {len(loads)} ({sum(1 for s in loads if s['ok'])} ok)"]
    regions_saved = sorted({s["region"] for s in saves if s["region"]})
    regions_loaded = sorted({s["region"] for s in loads if s["region"]})
    out.append(f"- Regions saved in: {', '.join(regions_saved) or 'none'}")
    out.append(f"- Regions loaded in: {', '.join(regions_loaded) or 'none'}")
    for s in failed:
        flags.append(
            f"{s['action'].title()} failed in {s['region'] or 'unknown region'}"
            + (f": {s['note']}" if s["note"] else "")
        )
    if expected:
        unsaved = [r for r in expected if r in visited and r not in regions_saved]
        if unsaved:
            flags.append("No save tested in: " + ", ".join(unsaved))
    out.append("")

    # --- endings
    out += ["## Endings", ""]
    expected_endings = data["expected"]["endings"]
    if expected_endings:
        for e in expected_endings:
            out.append(f"- [{'x' if e in data['endings'] else ' '}] {e}")
        missing = [e for e in expected_endings if e not in data["endings"]]
        if missing:
            flags.append("Endings not reached: " + ", ".join(missing))
    else:
        for e in data["endings"]:
            out.append(f"- [x] {e}")
        if not data["endings"]:
            out.append("- none reached yet")
    out.append("")

    # --- issues
    out += ["## Issues", ""]
    if data["issues"]:
        order = {s: i for i, s in enumerate(SEVERITIES)}
        for issue in sorted(data["issues"], key=lambda i: order.get(i["severity"], 9)):
            out.append(f"- **{issue['severity']}** ({issue['region'] or '-'}): {issue['text']}")
    else:
        out.append("None logged.")
    out.append("")

    # --- flags
    out += ["## Pacing and audit flags", ""]
    out += [f"- {f}" for f in flags] if flags else ["- Nothing flagged."]
    out.append("")
    return "\n".join(out)


def main(argv: Optional[list[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    out_path: Optional[str] = None
    if "--out" in args:
        i = args.index("--out")
        try:
            out_path = args[i + 1]
        except IndexError:
            print("--out needs a file name", file=sys.stderr)
            return 2
        del args[i:i + 2]
    log_path = Path(args[0] if args else "playtest_log.json")
    if not log_path.exists():
        print(f"No log found at {log_path}", file=sys.stderr)
        return 1
    data = _blank_log()
    PlaytestTracker._load_into(data, log_path)
    text = build_report(data)
    if out_path:
        Path(out_path).write_text(text, encoding="utf-8")
        print(f"Report written to {out_path}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())