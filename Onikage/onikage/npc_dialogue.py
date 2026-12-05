"""Conversation selection that follows quest state instead of a fixed script."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from onikage.quests import Quest, QuestStatus


@dataclass(frozen=True)
class QuestBeats:
    """Lines a giver says while one specific quest is in play.

    An empty ``offer`` means the NPC's own introduction is still the request, so
    authored content never silently replaces written content.
    """

    offer: tuple[str, ...] = ()
    progress: tuple[str, ...] = ()
    turn_in: tuple[str, ...] = ()


@dataclass(frozen=True)
class GiverVoice:
    """Region-neutral fallback for givers whose quests are not authored line by line.

    ``offer`` is appended to the NPC's own introduction so a giver with a dozen
    quests does not greet the player with identical words for every one of them.
    """

    offer: str
    progress: str
    turn_in: str
    idle: tuple[str, ...]


HANA_QUEST_BEATS: dict[str, QuestBeats] = {
    "village_shrine_prayer": QuestBeats(
        progress=(
            "The shrine is past the well, where the old road bends. Ring once and wait for an answer.",
        ),
        turn_in=(
            "You went. I heard the bell from the well house. Nobody has rung it in a season.",
            "Whatever answered you, it answered because you asked. That is more than the village has tried.",
            "Take this. When you are ready for more, the warning bell has a darker story than the shrine does.",
        ),
    ),
    "names_on_stone": QuestBeats(
        offer=(
            "The memorial by the shrine is losing its names to moss and rain.",
            "Clear the leaves and read what is left. I keep a count, but I would rather trust the stone.",
            "Something is circling it. Do not let it take another name while you work.",
        ),
        progress=(
            "Start at the lower left. The newest carvings go first.",
            "The wraith is at the stone again. Drive it off before it finishes what the rain started.",
        ),
        turn_in=(
            "Which names survived? Tell me and I will write them down while you speak.",
            "Slow is better than forgotten. The village will hold them longer because you stopped to read.",
        ),
    ),
    "bell_without_a_ringer": QuestBeats(
        offer=(
            "The warning bell is silent because someone took its clapper. They took it before the attacks, not after.",
            "Look at the frame and find the clapper. Two sets of tool marks means two different fears.",
            "Bring it back. The village needs a sound the spirits cannot copy.",
        ),
        progress=(
            "The frame stands east of the shrine. Look underneath before you touch anything.",
            "Whatever is carrying your clapper will not hand it over. Three of them have come out since you started.",
        ),
        turn_in=(
            "That is the bellmaker's work in the bronze. Good. Then the bell can speak again.",
            "Whoever silenced it wanted the village deaf. We will not oblige them.",
        ),
    ),
    "unburied_warning": QuestBeats(
        offer=(
            "Someone wrote a warning in charcoal and buried it under the shrine path. Buried it, not burned it.",
            "Read it and bring up the tablet that sealed it. The village deserves to know what was kept from it.",
        ),
        progress=(
            "Dig where the path dips. The charcoal is under the tablet, not above it.",
            "They left guardians with it. A shade and an acolyte, and the acolyte was reciting it aloud.",
            "The prior who buried it is still finishing his prayer. End it and come back down.",
        ),
        turn_in=(
            "So that is the warning. Read it to me, and I will decide who else hears it.",
            "Better from your mouth than from the one that left it in the dirt.",
        ),
    ),
    "bellmakers_debt": QuestBeats(
        offer=(
            "The bell was cast by a craftsman who was never paid. There is a rope coil where his receipt should be.",
            "Compare the fresh cuts against his old marks and bring me the rope. Someone came back to collect.",
        ),
        progress=(
            "The marks are on the underside of the frame. Old cuts are clean, new ones are hurried.",
            "An acolyte and a stalker hold the account. The stalker carries the craftsman's name. Take it back.",
            "The warden by the ledger has waited longer than any of us. Finish it.",
        ),
        turn_in=(
            "This is what passes for a contract here. I am entering the debt in the village book, with his name.",
            "If a spirit wants payment, it can queue behind the dead.",
        ),
    ),
    "well_of_counted_names": QuestBeats(
        offer=(
            "The well is giving up copper counters instead of water. Each one is stamped with a name.",
            "The dead here were counted once already. I will not have them billed a second time.",
            "Clear the ground around the curb, then bring me the tally and the counter.",
        ),
        progress=(
            "There are more of them around the well than I have ever seen. Work the road in before you reach the curb.",
            "The stalkers are carrying orders from somewhere. Do not let them finish reading them to each other.",
            "Keep cutting them down until the curb is quiet. The counter is still at the bottom.",
            "The tally is in the well house. Take it with the counter and come straight back.",
        ),
        turn_in=(
            "Copper, and every name already in my book. They were paying for a service nobody ordered.",
            "The counter goes in the shrine box. Let the well ask someone else.",
        ),
    ),
    "bridge_of_borrowed_voices": QuestBeats(
        offer=(
            "People cross the south bridge and come back saying things they never learned. I have heard it three times.",
            "The bridgekeepers are collecting voices to replace the names they lost. Cut the borrowed speech out of them.",
            "Bring me the notches and the reed. I want to know whose words are being spent.",
        ),
        progress=(
            "Start at the near bank and work outward. They answer every time you pass a notch.",
            "The far side is where the borrowed voices are loudest. Keep moving and do not stop to listen.",
            "That is too many voices for one bridge. Do not let them talk you into staying.",
            "The reed is cut deepest where the notches are oldest. Take it and let the bridge go quiet.",
        ),
        turn_in=(
            "Play it once, and not for long. I have my own dead to keep straight.",
            "These phrases go back to whoever they were taken from. The bridge can keep its own silence.",
        ),
    ),
    "road_before_the_gate": QuestBeats(
        offer=(
            "There is a boundary stone older than this village. It names a road that left here before Kagehama had a gate.",
            "Take the gate salt from it. That road should stay closed. It is pulling the dead back toward home.",
            "The ground past the stone will not be empty. Expect it defended.",
        ),
        progress=(
            "The stone stands where the old road meets the new. Read it before you take anything.",
            "They hold the approach in pairs now. Work the road in one stretch at a time.",
            "The salt is still on the stone. What is left will not let you reach it politely.",
            "Cut through the last of them, take the salt, and come back before dark.",
        ),
        turn_in=(
            "You closed the older road. I did not think any of us would live long enough to see it.",
            "Rest now. When you are ready for the pass, I will tell you what the well never finished.",
        ),
    ),
}


QUEST_BEATS: dict[str, dict[str, QuestBeats]] = {
    "Hana, Village Keeper": HANA_QUEST_BEATS,
}


GIVER_VOICES: dict[str, GiverVoice] = {
    "Hana, Village Keeper": GiverVoice(
        offer="{title} is the other thing weighing on this village.",
        progress="{title} is still with you, and the village has not stopped needing it.",
        turn_in="{title} is done, then. Come, let me write it down properly.",
        idle=(
            "You have done more for Kagehama than its own sons will.",
            "Go when you are ready. I will keep the shrine lit until then.",
        ),
    ),
    "Jin, Traveling Merchant": GiverVoice(
        offer="{title} is the errand I am shortest of hands for.",
        progress="{title} is still open, and I would rather not carry it into the next province.",
        turn_in="{title}, done. Let me see it, and I will make it worth your while.",
        idle=(
            "Buy, sell, or just stand out of the mud. All three are free.",
            "Nothing left to ask of you. Watch the road. I have lost two carts and found no one to blame.",
        ),
    ),
    "Masanori, Village Elder": GiverVoice(
        offer="{title} is what I would ask, if I were less proud of it.",
        progress="{title} is unfinished, and I grow tired of carrying it in my head.",
        turn_in="So {title} is settled. I will tell them it was you, and not luck.",
        idle=(
            "No more errands from me. Take care of the road instead of my nerves.",
            "The young ones ask after you. Answer them when you can.",
        ),
    ),
    "Yurei, Name Keeper": GiverVoice(
        offer="{title} is missing from the register, and I cannot leave it blank.",
        progress="{title} is written down but not won. The ledger will not close itself.",
        turn_in="{title}. You brought it back to me. Names are heavier than they look.",
        idle=(
            "Nothing more for you here. Go while you still carry your own name.",
            "When the register fills, I will look for you again.",
        ),
    ),
    "Yurei, Forest Witness": GiverVoice(
        offer="{title} is what the forest did. It has not finished doing it.",
        progress="{title} is still unwitnessed. The trees are patient. I am not.",
        turn_in="You saw it too, then. {title} is accounted for.",
        idle=(
            "Nothing left to show you in these trees.",
            "Watch the light move through the branches. That is how you will know I am still here.",
        ),
    ),
    "Masanori, Castle Warden": GiverVoice(
        offer="{title} is the post I can no longer hold alone.",
        progress="{title} remains open, and these walls remember every delay.",
        turn_in="{title}, then. The garrison will hear your name said properly.",
        idle=(
            "Nothing further from me. Keep the gate honest.",
            "The bell tower is quiet tonight. Do not grow used to it.",
        ),
    ),
    "Hana's Echo": GiverVoice(
        offer="{title} is the one thing I could not finish the first time I lived it.",
        progress="{title} waits where you left it. I cannot finish it for you.",
        turn_in="{title}, finished. I would have written it up exactly as well.",
        idle=(
            "Everything I had to ask, you have done. Go through the gate.",
            "I will stay and count. Someone should.",
        ),
    ),
}


def _pick(quests: Iterable[Quest]) -> Quest | None:
    """Prefer the quest the player is tracking, otherwise the journal's first match."""
    candidates = tuple(quests)
    return next((quest for quest in candidates if quest.tracked), None) or (candidates[0] if candidates else None)


def _active_for(quest_log, giver: str, region: str | None = None) -> tuple[Quest, ...]:
    return tuple(
        quest
        for quest in quest_log.quests
        if quest.giver == giver and quest.status == QuestStatus.ACTIVE and quest.definition is not None
        and (region is None or quest.definition.region == region)
    )


def _beats(giver: str, quest_id: str) -> QuestBeats | None:
    return QUEST_BEATS.get(giver, {}).get(quest_id)


def _awaiting_talk(quest: Quest, giver: str) -> bool:
    """True when this conversation is the quest's remaining objective.

    Every generated quest ends by asking the player to come back and speak, so the
    hand-in lines belong to that final stage rather than to the panel afterwards.
    """
    stage = quest.definition.stages[min(quest.stage_index, len(quest.definition.stages) - 1)]
    return bool(stage.objectives) and all(
        objective.kind == "talk" and objective.target == giver for objective in stage.objectives
    )


def _fallback_lines(npc) -> tuple[str, ...]:
    lines = tuple(line for line in getattr(npc, "lines", ()) if line)
    return lines or ("Nothing to say right now. The road will still be there.",)


def conversation_for(npc, quest_log, region: str | None = None) -> tuple[str, ...]:
    """Return the conversation this giver should actually be having right now.

    Priority follows what the player can do next at this NPC: hand in a finished
    quest, hear where an open one stands, receive a new request, or idle chat.
    ``region`` limits the search to the chapter the player is standing in.
    """
    giver = getattr(npc, "name", "")
    if quest_log is None:
        return _fallback_lines(npc)
    voice = GIVER_VOICES.get(giver)
    fallback = _fallback_lines(npc)

    ready = _pick(quest_log.ready_for(giver, region))
    if ready is not None:
        beats = _beats(giver, ready.quest_id)
        if beats is not None and beats.turn_in:
            return beats.turn_in
        if voice is not None:
            return (voice.turn_in.format(title=ready.title),)
        return fallback

    active = _pick(_active_for(quest_log, giver, region))
    if active is not None:
        beats = _beats(giver, active.quest_id)
        if beats is not None and _awaiting_talk(active, giver) and beats.turn_in:
            return beats.turn_in
        if beats is not None and beats.progress:
            return (beats.progress[min(active.stage_index, len(beats.progress) - 1)],)
        if _awaiting_talk(active, giver) and voice is not None:
            return (voice.turn_in.format(title=active.title),)
        if voice is not None:
            return (voice.progress.format(title=active.title),)
        return fallback

    offerable = _pick(quest_log.available_for(giver, region))
    if offerable is not None:
        beats = _beats(giver, offerable.quest_id)
        if beats is not None:
            # An authored quest keeps its own request, and keeps the NPC's own
            # introduction when no replacement was written for it.
            return beats.offer or fallback
        if voice is not None:
            return (*fallback[:2], voice.offer.format(title=offerable.title))
        return fallback

    if voice is not None and voice.idle:
        return voice.idle
    return fallback
