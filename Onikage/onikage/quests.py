from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Iterable


class QuestStatus(Enum):
    AVAILABLE = auto()
    ACTIVE = auto()
    READY_TO_TURN_IN = auto()
    COMPLETED = auto()


@dataclass(frozen=True)
class QuestObjective:
    kind: str
    target: str
    count: int = 1
    description: str = ""

    def __post_init__(self) -> None:
        if self.kind not in {"inspect", "defeat", "talk", "collect"}:
            raise ValueError(f"Unknown quest objective kind: {self.kind}")
        if not self.target or self.count < 1:
            raise ValueError("Quest objectives need a target and positive count.")

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.target}"


@dataclass(frozen=True)
class QuestStage:
    objectives: tuple[QuestObjective, ...]

    def __post_init__(self) -> None:
        if not self.objectives:
            raise ValueError("A quest stage needs at least one objective.")
        if len({objective.key for objective in self.objectives}) != len(self.objectives):
            raise ValueError("A quest stage cannot contain duplicate objectives.")


@dataclass(frozen=True)
class QuestReward:
    experience: int = 0
    rations: int = 0
    upgrade_tokens: int = 0
    weapon: str | None = None
    lore: str | None = None

    def __post_init__(self) -> None:
        if min(self.experience, self.rations, self.upgrade_tokens) < 0:
            raise ValueError("Quest rewards cannot be negative.")


@dataclass(frozen=True)
class QuestDefinition:
    quest_id: str
    title: str
    giver: str
    region: str
    description: str
    stages: tuple[QuestStage, ...]
    turn_in: str
    rewards: QuestReward = field(default_factory=QuestReward)
    prerequisites: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.quest_id or not self.giver or not self.turn_in:
            raise ValueError("Quest definitions need IDs, a giver, and a turn-in target.")
        if not self.stages:
            raise ValueError("Quest definitions need at least one stage.")


@dataclass
class Quest:
    quest_id: str
    title: str
    giver: str
    description: str
    objective: str
    status: QuestStatus = QuestStatus.AVAILABLE
    definition: QuestDefinition | None = None
    stage_index: int = 0
    counters: dict[str, int] = field(default_factory=dict)
    tracked: bool = False
    discovered: bool = False

    @property
    def current_objective(self) -> str:
        if self.definition is None or self.status == QuestStatus.COMPLETED:
            return self.objective
        if self.status == QuestStatus.READY_TO_TURN_IN:
            return f"Return to {self.definition.turn_in}"
        stage = self.definition.stages[min(self.stage_index, len(self.definition.stages) - 1)]
        return "; ".join(self._progress_text(objective) for objective in stage.objectives)

    def _progress_text(self, objective: QuestObjective) -> str:
        text = self._objective_text(objective)
        if self.status == QuestStatus.ACTIVE:
            if not objective.description:
                text = text.removesuffix(f" ({objective.count})")
            text += f"  {self.counters.get(objective.key, 0)}/{objective.count}"
        return text

    @property
    def ready_to_turn_in(self) -> bool:
        return self.status == QuestStatus.READY_TO_TURN_IN

    def _objective_text(self, objective: QuestObjective) -> str:
        if objective.description:
            return objective.description
        verb = {
            "inspect": "Inspect",
            "defeat": "Defeat",
            "talk": "Speak with",
            "collect": "Collect",
        }[objective.kind]
        return f"{verb} {objective.target.replace('_', ' ')} ({objective.count})"

    def to_dict(self) -> dict:
        return {
            "status": self.status.name.lower(),
            "stage_index": self.stage_index,
            "counters": dict(self.counters),
            "tracked": self.tracked,
            "discovered": self.discovered,
        }

    def restore(self, data: object) -> None:
        if not isinstance(data, dict):
            raise ValueError(f"Quest state for '{self.quest_id}' must be an object.")
        raw_status = data.get("status", "available")
        try:
            self.status = QuestStatus[raw_status.upper()]
        except (AttributeError, KeyError):
            raise ValueError(f"Quest status for '{self.quest_id}' is invalid.") from None
        self.stage_index = max(0, int(data.get("stage_index", 0)))
        if self.definition is not None:
            self.stage_index = min(self.stage_index, len(self.definition.stages) - 1)
        counters = data.get("counters", {})
        if not isinstance(counters, dict):
            raise ValueError(f"Quest counters for '{self.quest_id}' must be an object.")
        self.counters = {
            key: max(0, int(value))
            for key, value in counters.items()
            if isinstance(key, str) and isinstance(value, int) and not isinstance(value, bool)
        }
        self.tracked = bool(data.get("tracked", False))
        self.discovered = bool(data.get("discovered", self.status != QuestStatus.AVAILABLE))


class QuestLog:
    """Owns quest definitions, runtime progress, and turn-in state."""

    def __init__(self) -> None:
        self._quests: dict[str, Quest] = {}
        self._definitions: dict[str, QuestDefinition] = {}

    def add(self, quest: Quest) -> None:
        if quest.quest_id in self._quests:
            raise ValueError(f"Quest '{quest.quest_id}' is already in the journal.")
        self._quests[quest.quest_id] = quest
        if quest.definition is not None:
            self._definitions[quest.quest_id] = quest.definition

    def register(self, definition: QuestDefinition) -> None:
        if definition.quest_id in self._quests:
            raise ValueError(f"Quest '{definition.quest_id}' is already registered.")
        self._definitions[definition.quest_id] = definition
        self._quests[definition.quest_id] = Quest(
            definition.quest_id,
            definition.title,
            definition.giver,
            definition.description,
            definition.stages[0].objectives[0].description or definition.description,
            definition=definition,
        )

    def register_all(self, definitions: Iterable[QuestDefinition]) -> None:
        for definition in definitions:
            self.register(definition)

    def get(self, quest_id: str) -> Quest:
        try:
            return self._quests[quest_id]
        except KeyError:
            raise KeyError(f"Unknown quest '{quest_id}'.") from None

    def first_available(self) -> Quest | None:
        return next(
            (quest for quest in self._quests.values() if quest.status == QuestStatus.AVAILABLE),
            None,
        )

    def available_for(self, giver: str, region: str | None = None) -> tuple[Quest, ...]:
        return tuple(
            quest for quest in self._quests.values()
            if quest.giver == giver
            and quest.status == QuestStatus.AVAILABLE
            and self._in_region(quest, region)
            and all(self.get(required).status == QuestStatus.COMPLETED for required in self._prerequisites(quest))
        )

    def ready_for(self, turn_in: str, region: str | None = None) -> tuple[Quest, ...]:
        return tuple(
            quest for quest in self._quests.values()
            if quest.status == QuestStatus.READY_TO_TURN_IN
            and quest.definition is not None
            and quest.definition.turn_in == turn_in
            and self._in_region(quest, region)
        )

    @staticmethod
    def _in_region(quest: Quest, region: str | None) -> bool:
        """Keep an NPC from speaking for a chapter they are not standing in.

        Several givers reuse one display name across regions, so a name match alone
        lets a later chapter offer or collect quests the player has not reached.
        """
        if region is None:
            return True
        definition = quest.definition
        return definition is None or definition.region == region

    def discover(self, quest_id: str) -> Quest:
        quest = self.get(quest_id)
        quest.discovered = True
        return quest

    def accept(self, quest_id: str) -> None:
        quest = self.get(quest_id)
        if quest.status != QuestStatus.AVAILABLE:
            raise ValueError(f"Quest '{quest.title}' is not available to accept.")
        if any(self.get(required).status != QuestStatus.COMPLETED for required in self._prerequisites(quest)):
            raise ValueError(f"Quest '{quest.title}' has unfinished prerequisites.")
        quest.status = QuestStatus.ACTIVE
        quest.discovered = True
        quest.stage_index = 0
        quest.counters.clear()

    def record_event(self, kind: str, target: str, count: int = 1) -> tuple[Quest, ...]:
        if count <= 0:
            return ()
        changed: list[Quest] = []
        for quest in self._quests.values():
            if quest.status != QuestStatus.ACTIVE or quest.definition is None:
                continue
            stage = quest.definition.stages[quest.stage_index]
            for objective in stage.objectives:
                if objective.kind != kind or objective.target != target:
                    continue
                previous = quest.counters.get(objective.key, 0)
                quest.counters[objective.key] = min(objective.count, previous + count)
                if previous != quest.counters[objective.key]:
                    changed.append(quest)
            if changed and quest in changed and self._stage_complete(quest):
                self._advance_stage(quest)
        return tuple({quest.quest_id: quest for quest in changed}.values())

    def complete(self, quest_id: str) -> None:
        quest = self.get(quest_id)
        if quest.definition is None:
            if quest.status != QuestStatus.ACTIVE:
                raise ValueError(f"Quest '{quest.title}' is not active.")
            quest.status = QuestStatus.COMPLETED
            return
        if quest.status != QuestStatus.READY_TO_TURN_IN:
            raise ValueError(f"Quest '{quest.title}' is not ready to turn in.")
        quest.status = QuestStatus.COMPLETED

    def turn_in(self, quest_id: str) -> Quest:
        quest = self.get(quest_id)
        self.complete(quest_id)
        quest.tracked = False
        return quest

    def set_tracked(self, quest_id: str, tracked: bool) -> None:
        quest = self.get(quest_id)
        if quest.status not in (QuestStatus.ACTIVE, QuestStatus.READY_TO_TURN_IN):
            return
        if tracked:
            for entry in self._quests.values():
                entry.tracked = entry.quest_id == quest_id
        else:
            quest.tracked = False

    def to_dict(self) -> dict[str, dict]:
        return {quest.quest_id: quest.to_dict() for quest in self._quests.values()}

    def restore(self, data: object, active_ids: Iterable[str] = (), completed_ids: Iterable[str] = ()) -> None:
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise ValueError("Quest journal save data must be an object.")
        active = set(active_ids)
        completed = set(completed_ids)
        for quest_id, snapshot in data.items():
            if quest_id not in self._quests or not isinstance(snapshot, dict):
                continue
            self.get(quest_id).restore(snapshot)
        for quest_id in active:
            if quest_id in self._quests and self.get(quest_id).status == QuestStatus.AVAILABLE:
                self.get(quest_id).status = QuestStatus.ACTIVE
        for quest_id in completed:
            if quest_id in self._quests:
                self.get(quest_id).status = QuestStatus.COMPLETED
        for quest in self._quests.values():
            if quest.status != QuestStatus.AVAILABLE:
                quest.discovered = True

    @property
    def quests(self) -> tuple[Quest, ...]:
        return tuple(self._quests.values())

    def current_defeat_targets(self) -> set[str]:
        targets: set[str] = set()
        for quest in self._quests.values():
            if quest.status != QuestStatus.ACTIVE or quest.definition is None:
                continue
            stage = quest.definition.stages[quest.stage_index]
            targets.update(
                objective.target for objective in stage.objectives
                if objective.kind == "defeat"
            )
        return targets

    def _prerequisites(self, quest: Quest) -> tuple[str, ...]:
        return () if quest.definition is None else quest.definition.prerequisites

    def _stage_complete(self, quest: Quest) -> bool:
        stage = quest.definition.stages[quest.stage_index]
        return all(quest.counters.get(objective.key, 0) >= objective.count for objective in stage.objectives)

    def _advance_stage(self, quest: Quest) -> None:
        if quest.stage_index + 1 < len(quest.definition.stages):
            quest.stage_index += 1
            quest.counters.clear()
        else:
            quest.status = QuestStatus.READY_TO_TURN_IN
