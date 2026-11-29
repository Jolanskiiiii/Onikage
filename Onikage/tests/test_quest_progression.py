import unittest

from onikage.quests import (
    Quest,
    QuestDefinition,
    QuestLog,
    QuestObjective,
    QuestReward,
    QuestStage,
    QuestStatus,
)


def definition(quest_id, prerequisites=()):
    return QuestDefinition(
        quest_id=quest_id,
        title=quest_id.replace("_", " ").title(),
        giver="hana",
        region="kagehama_village",
        description=f"Complete {quest_id}.",
        stages=(
            QuestStage((QuestObjective("defeat", "cursed_samurai", 2),)),
            QuestStage((QuestObjective("inspect", "village_shrine"),)),
        ),
        turn_in="hana",
        rewards=QuestReward(experience=40, rations=1),
        prerequisites=prerequisites,
    )


class QuestProgressionTests(unittest.TestCase):
    def test_legacy_quest_completion_remains_supported(self):
        log = QuestLog()
        log.add(Quest("legacy", "Legacy", "hana", "Old quest", "Inspect site"))
        log.accept("legacy")
        log.complete("legacy")
        self.assertEqual(log.get("legacy").status, QuestStatus.COMPLETED)

    def test_prerequisites_gate_availability_and_acceptance(self):
        log = QuestLog()
        log.register(definition("first"))
        log.register(definition("second", ("first",)))
        self.assertEqual([quest.quest_id for quest in log.available_for("hana")], ["first"])
        with self.assertRaises(ValueError):
            log.accept("second")
        log.accept("first")
        log.record_event("defeat", "cursed_samurai", 2)
        log.record_event("inspect", "village_shrine")
        self.assertEqual(log.get("first").status, QuestStatus.READY_TO_TURN_IN)
        log.turn_in("first")
        self.assertEqual([quest.quest_id for quest in log.available_for("hana")], ["second"])

    def test_counters_advance_stages_and_require_turn_in(self):
        log = QuestLog()
        log.register(definition("hunt"))
        log.accept("hunt")
        log.record_event("defeat", "cursed_samurai")
        quest = log.get("hunt")
        self.assertEqual(quest.status, QuestStatus.ACTIVE)
        self.assertEqual(quest.stage_index, 0)
        self.assertEqual(quest.counters["defeat:cursed_samurai"], 1)
        log.record_event("defeat", "cursed_samurai", 5)
        self.assertEqual(quest.stage_index, 1)
        self.assertEqual(quest.counters, {})
        self.assertIn("village shrine", quest.current_objective)
        log.record_event("inspect", "village_shrine")
        self.assertEqual(quest.status, QuestStatus.READY_TO_TURN_IN)
        log.turn_in("hunt")
        self.assertEqual(quest.status, QuestStatus.COMPLETED)
        with self.assertRaises(ValueError):
            log.turn_in("hunt")

    def test_stage_requires_every_objective(self):
        multi = QuestDefinition(
            quest_id="multi",
            title="Multiple Objectives",
            giver="hana",
            region="kagehama_village",
            description="Clear the road.",
            stages=(QuestStage((
                QuestObjective("defeat", "bandit", 2),
                QuestObjective("inspect", "village_sign"),
            )),),
            turn_in="hana",
        )
        log = QuestLog()
        log.register(multi)
        log.accept("multi")
        log.record_event("defeat", "bandit", 2)
        self.assertEqual(log.get("multi").status, QuestStatus.ACTIVE)
        log.record_event("inspect", "village_sign")
        self.assertEqual(log.get("multi").status, QuestStatus.READY_TO_TURN_IN)

    def test_only_matching_giver_and_turn_in_targets_are_returned(self):
        log = QuestLog()
        log.register(definition("hana_task"))
        jin_task = definition("jin_task")
        log.register(QuestDefinition(
            jin_task.quest_id,
            jin_task.title,
            "jin",
            jin_task.region,
            jin_task.description,
            jin_task.stages,
            "jin",
            jin_task.rewards,
        ))
        self.assertEqual([quest.quest_id for quest in log.available_for("jin")], ["jin_task"])
        log.accept("hana_task")
        log.record_event("defeat", "cursed_samurai", 2)
        log.record_event("inspect", "village_shrine")
        self.assertEqual([quest.quest_id for quest in log.ready_for("hana")], ["hana_task"])
        self.assertEqual(log.ready_for("jin"), ())

    def test_tracking_is_exclusive_and_persistent(self):
        log = QuestLog()
        log.register(definition("one"))
        log.register(definition("two"))
        log.accept("one")
        log.accept("two")
        log.set_tracked("one", True)
        log.set_tracked("two", True)
        self.assertFalse(log.get("one").tracked)
        self.assertTrue(log.get("two").tracked)
        restored = QuestLog()
        restored.register(definition("one"))
        restored.register(definition("two"))
        restored.restore(log.to_dict())
        self.assertTrue(restored.get("two").tracked)
        self.assertEqual(restored.get("one").status, QuestStatus.ACTIVE)

    def test_discovery_is_persistent_and_old_active_quests_are_inferred(self):
        log = QuestLog()
        log.register(definition("one"))
        log.register(definition("two"))
        log.discover("one")
        log.accept("two")
        restored = QuestLog()
        restored.register(definition("one"))
        restored.register(definition("two"))
        restored.restore(log.to_dict())
        self.assertTrue(restored.get("one").discovered)
        self.assertTrue(restored.get("two").discovered)

        legacy = QuestLog()
        legacy.register(definition("one"))
        legacy.register(definition("two"))
        legacy.restore({}, active_ids=("one",), completed_ids=("two",))
        self.assertTrue(legacy.get("one").discovered)
        self.assertTrue(legacy.get("two").discovered)

    def test_turn_in_clears_tracking(self):
        log = QuestLog()
        log.register(definition("one"))
        log.accept("one")
        log.set_tracked("one", True)
        log.record_event("defeat", "cursed_samurai", 2)
        log.record_event("inspect", "village_shrine")
        log.turn_in("one")
        self.assertFalse(log.get("one").tracked)

    def test_legacy_active_and_completed_lists_are_migrated(self):
        log = QuestLog()
        log.register(definition("one"))
        log.register(definition("two"))
        log.restore({}, active_ids=("one",), completed_ids=("two",))
        self.assertEqual(log.get("one").status, QuestStatus.ACTIVE)
        self.assertEqual(log.get("two").status, QuestStatus.COMPLETED)


if __name__ == "__main__":
    unittest.main()
