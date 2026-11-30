"""PlaytestHooks against the real CampaignProgress and stand-in combat objects.

The stand-ins expose only what onikage/combat.py's RealtimeCombat and
onikage/enemy.py's Enemy expose: combat.enemy / .player / .finished / .result /
.enemy_phase, enemy.name / .spawn_id / .archetype_id, player.health / .rations /
.max_health. No pygame is needed.
"""
import unittest
from types import SimpleNamespace

from onikage.campaign import (
    GUARDIAN_BY_REGION,
    REGION_ORDER,
    CampaignProgress,
)
from onikage.playtest_setup import ENDINGS, PlaytestHooks


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def make_combat(spawn_id="", name="Cursed Samurai", archetype_id="cursed_samurai",
                health=100, rations=3, max_health=100):
    return SimpleNamespace(
        enemy=SimpleNamespace(name=name, spawn_id=spawn_id, archetype_id=archetype_id),
        player=SimpleNamespace(health=health, rations=rations, max_health=max_health),
        finished=False,
        result=None,
        enemy_phase=1,
    )


class HooksTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.hooks = PlaytestHooks(path=None, clock=self.clock)
        self.tracker = self.hooks.tracker
        self.campaign = CampaignProgress()

    def run_frames(self, seconds, combat=None, exploring=True, step=0.5, **kw):
        elapsed = 0.0
        while elapsed < seconds:
            self.clock.advance(step)
            self.hooks.frame(step, exploring, self.campaign, combat, **kw)
            elapsed += step

    # ---------------------------------------------------------------- time

    def test_time_only_counts_in_exploration_like_play_seconds(self):
        self.run_frames(10)
        self.run_frames(100, exploring=False)  # menu, inventory, dialogue, journal
        self.run_frames(10)
        self.hooks.frame(0.0, False, self.campaign)
        main = self.tracker.data["seconds"]["main"]
        self.assertAlmostEqual(main, 20, delta=1.0)

    def test_region_is_followed_through_campaign_travel(self):
        self.run_frames(2)
        self.campaign.complete_prologue()
        self.campaign.travel_to("burning_village")
        self.run_frames(2)
        self.assertEqual(self.tracker.region, "burning_village")
        self.assertEqual(self.tracker.data["regions"]["kagehama_village"]["visits"], 1)

    def test_tracked_quest_sets_main_or_side(self):
        main_ids = {"main_1"}
        self.run_frames(10, tracked_quest_id="main_1", main_quest_ids=main_ids)
        self.run_frames(5, tracked_quest_id="side_9", main_quest_ids=main_ids)
        self.hooks.frame(0, False, self.campaign)
        seconds = self.tracker.data["seconds"]
        self.assertGreater(seconds["main"], 8)
        self.assertGreater(seconds["side"], 3)

    # -------------------------------------------------------------- combat

    def test_ordinary_encounter_records_time_damage_and_healing(self):
        combat = make_combat()
        self.run_frames(2, combat)
        combat.player.health = 40
        combat.player.rations = 2
        self.run_frames(3, combat)
        combat.finished, combat.result = True, "victory"
        combat.player.rations = 5  # victory reward arrives before the hook sees it
        self.run_frames(1, combat)
        self.hooks.frame(0.5, True, self.campaign, None)  # game cleared self.combat
        encounter = self.tracker.data["encounters"][0]
        self.assertEqual(encounter["name"], "cursed_samurai")
        self.assertAlmostEqual(encounter["seconds"], 5.0, delta=0.6)
        self.assertEqual(encounter["damage_taken"], 60)
        self.assertEqual(encounter["healing_used"], 1)
        self.assertFalse(encounter["died"])
        self.assertEqual(encounter["player_max_hp"], 100)

    def test_lost_ordinary_fight_counts_full_health_as_damage(self):
        combat = make_combat(health=80)
        self.run_frames(2, combat)
        combat.finished, combat.result = True, "defeat"
        combat.player.health = 80  # checkpoint restore
        self.hooks.frame(0.5, True, self.campaign, None)
        encounter = self.tracker.data["encounters"][0]
        self.assertTrue(encounter["died"])
        self.assertEqual(encounter["damage_taken"], 80)
        self.assertEqual(len(self.tracker.data["deaths"]), 1)

    def test_guardian_fight_with_phase_change_and_victory(self):
        combat = make_combat("guardian_ashen_oni", "Ashen Oni", "ashen_oni_guardian")
        self.run_frames(2, combat)
        combat.enemy_phase = 2
        self.run_frames(2, combat)
        combat.finished, combat.result = True, "victory"
        self.hooks.frame(0.5, True, self.campaign, None)
        guardian = self.tracker.data["guardians"]["ashen_oni"]
        self.assertEqual(guardian["attempts"], 1)
        self.assertEqual(guardian["defeats"], 1)
        self.assertEqual(guardian["phases"], [1, 2])
        self.assertEqual(guardian["region"], "burning_village")
        self.assertEqual(self.tracker.data["encounters"], [])
        self.assertEqual(self.tracker.data["deaths"], [])

    def test_guardian_retry_after_defeat(self):
        for result in ("defeat", "victory"):
            combat = make_combat("guardian_weeping_bride", "Weeping Bride")
            self.run_frames(2, combat)
            combat.finished, combat.result = True, result
            self.hooks.frame(0.5, True, self.campaign, None)
        guardian = self.tracker.data["guardians"]["weeping_bride"]
        self.assertEqual((guardian["attempts"], guardian["defeats"]), (2, 1))
        self.assertEqual(len(self.tracker.data["deaths"]), 1)

    def test_guardian_is_recognised_by_name_when_spawn_id_is_missing(self):
        combat = make_combat("", "Hollow Stalker", "hollow_stalker")
        self.run_frames(1, combat)
        self.assertIn("hollow_stalker", self.tracker.data["guardians"])

    def test_abandoned_fight_is_not_a_death_or_an_encounter(self):
        guardian = make_combat("guardian_fallen_shogun", "Fallen Shogun")
        self.run_frames(2, guardian)
        self.hooks.frame(0.5, True, self.campaign, None)  # travelled away; result None
        ordinary = make_combat()
        self.run_frames(2, ordinary)
        self.hooks.frame(0.5, True, self.campaign, None)
        self.assertEqual(self.tracker.data["deaths"], [])
        self.assertEqual(self.tracker.data["encounters"], [])
        self.assertEqual(self.tracker.data["guardians"]["fallen_shogun"]["defeats"], 0)

    def test_replacing_a_fight_closes_the_previous_one(self):
        first = make_combat("guardian_nameless_one", "Nameless One")
        self.run_frames(1, first)
        first.finished, first.result = True, "victory"
        second = make_combat(name="Bandit", archetype_id="bandit")
        self.run_frames(1, second)  # game started the next queued fight at once
        self.assertEqual(self.tracker.data["guardians"]["nameless_one"]["defeats"], 1)

    def test_combat_does_not_advance_while_not_exploring(self):
        combat = make_combat()
        self.run_frames(2, combat)
        self.run_frames(50, combat, exploring=False)
        combat.finished, combat.result = True, "victory"
        self.hooks.frame(0.5, True, self.campaign, None)
        self.assertLess(self.tracker.data["encounters"][0]["seconds"], 3.0)

    # ------------------------------------------------------ saves and endings

    def test_save_load_and_backup_recovery_are_logged(self):
        self.run_frames(1)
        self.hooks.saved(ok=True)
        self.hooks.loaded(ok=True, note="backup")
        self.hooks.saved(ok=False, note="Unable to save your journey.")
        entries = self.tracker.data["saves"]
        self.assertEqual([(e["action"], e["ok"]) for e in entries],
                         [("save", True), ("load", True), ("save", False)])
        self.assertEqual(entries[1]["note"], "backup")
        self.assertIn("Save failed in kagehama_village", self.tracker.report())

    def test_ending_is_recorded_once(self):
        self.hooks.ending("humanity")
        self.hooks.ending("humanity")
        self.assertEqual(self.tracker.data["endings"], ["humanity"])


class FullPlaythroughThroughHooksTests(unittest.TestCase):
    def test_complete_run_reports_a_clean_audit(self):
        clock = FakeClock()
        hooks = PlaytestHooks(path=None, clock=clock)
        campaign = CampaignProgress()
        campaign.complete_prologue()
        hooks.saved(ok=True)
        for region in REGION_ORDER:
            campaign.travel_to(region)
            for _ in range(10):
                clock.advance(240)
                hooks.frame(240, True, campaign)
            hooks.saved(ok=True)
            hooks.loaded(ok=True, note="primary")
            guardian = GUARDIAN_BY_REGION.get(region)
            if guardian:
                combat = make_combat(f"guardian_{guardian}", guardian.replace("_", " ").title())
                hooks.frame(1, True, campaign, combat)
                combat.enemy_phase = 2 if guardian == "ashen_oni" else 1
                clock.advance(45)
                hooks.frame(45, True, campaign, combat)
                combat.finished, combat.result = True, "victory"
                hooks.frame(1, True, campaign, None)
                campaign.record_guardian_victory(guardian)
        for ending in ENDINGS:
            hooks.ending(ending)
        hooks.frame(0, False, campaign)
        text = hooks.tracker.report()
        for bad in ("Regions never visited", "Endings not reached", "never defeated",
                    "No save tested", "failed"):
            self.assertNotIn(bad, text)
        self.assertEqual(len(hooks.tracker.data["transitions"]), len(REGION_ORDER))
        self.assertEqual(hooks.tracker.data["guardians"]["ashen_oni"]["phases"], [1, 2])


if __name__ == "__main__":
    unittest.main()