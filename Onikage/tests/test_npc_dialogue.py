import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from onikage.art.fonts.ui import create_ui_fonts
from onikage.campaign import REGION_ORDER
from onikage.dialogue import DialogueSystem
from onikage.game import Game
from onikage.game_state import GameManager, GameState
from onikage.npc import NPC
from onikage.npc_dialogue import GIVER_VOICES, HANA_QUEST_BEATS, QUEST_BEATS, conversation_for
from onikage.burning_village import BurningVillageWorld
from onikage.quest_content import QUEST_BY_ID, QUEST_DEFINITIONS
from onikage.quests import QuestLog, QuestStatus
from onikage.village import VillageWorld

HANA = "Hana, Village Keeper"
HANA_INTRO = (
    "You are the exile from the northern pass, aren't you? The shrine bells rang when you arrived.",
    "The old cedar forest has grown restless. Lights wander between the trees after sundown.",
    "Before you leave, would you offer a prayer at our village shrine? The people could use a little hope.",
)


def fresh_log() -> QuestLog:
    log = QuestLog()
    log.register_all(QUEST_DEFINITIONS)
    return log


class NpcDialogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((640, 360))
        cls.hana = NPC(970, 590, HANA, HANA_INTRO)

    def test_finished_request_is_never_repeated(self):
        """The reported bug: Hana kept asking for the prayer after it was done."""
        log = fresh_log()
        self.assertEqual(conversation_for(self.hana, log), HANA_INTRO)

        quest = log.get("village_shrine_prayer")
        log.accept(quest.quest_id)
        mid_quest = conversation_for(self.hana, log)
        self.assertNotEqual(mid_quest, HANA_INTRO)
        self.assertNotIn(HANA_INTRO[-1], mid_quest)

        log.record_event("inspect", "village_shrine")
        handed_in = conversation_for(self.hana, log)
        self.assertTrue(all(line not in HANA_INTRO for line in handed_in))
        self.assertIn("You went.", handed_in[0])

    def test_turn_in_stage_opens_with_the_hand_in_lines(self):
        log = fresh_log()
        quest = log.get("village_shrine_prayer")
        log.accept(quest.quest_id)
        log.record_event("inspect", "village_shrine")
        talking = conversation_for(self.hana, log)
        log.record_event("talk", HANA)
        self.assertEqual(quest.status, QuestStatus.READY_TO_TURN_IN)
        self.assertEqual(conversation_for(self.hana, log), talking)

    def test_beat_priority_follows_the_panel(self):
        log = fresh_log()
        prayer = log.get("village_shrine_prayer")
        stone = log.get("names_on_stone")
        log.accept(prayer.quest_id)
        # An open quest outranks a fresh offer, a finished objective outranks both.
        self.assertEqual(len(conversation_for(self.hana, log)), 1)
        log.record_event("inspect", "village_shrine")
        self.assertIn("You went.", conversation_for(self.hana, log)[0])
        log.record_event("talk", HANA)
        self.assertEqual(conversation_for(self.hana, log)[0], "You went. I heard the bell from the well house. Nobody has rung it in a season.")
        log.turn_in(prayer.quest_id)
        # With nothing pending, the next request is offered, and it is not the old one.
        lines = conversation_for(self.hana, log)
        self.assertEqual(lines, HANA_QUEST_BEATS["names_on_stone"].offer)
        self.assertTrue(stone.status is QuestStatus.AVAILABLE)

    def test_tracked_quest_drives_the_conversation(self):
        log = fresh_log()
        for quest_id in ("village_shrine_prayer", "names_on_stone"):
            log.accept(quest_id)
        log.get("village_shrine_prayer").tracked = True
        self.assertIn("shrine is past the well", conversation_for(self.hana, log)[0])
        log.get("village_shrine_prayer").tracked = False
        log.get("names_on_stone").tracked = True
        self.assertIn("lower left", conversation_for(self.hana, log)[0])

    def test_every_hana_quest_is_authored_end_to_end(self):
        expected = {
            definition.quest_id
            for definition in QUEST_DEFINITIONS
            if definition.giver == HANA
        }
        self.assertEqual(set(HANA_QUEST_BEATS), expected)
        for quest_id, beats in HANA_QUEST_BEATS.items():
            with self.subTest(quest=quest_id):
                self.assertTrue(beats.turn_in, "a hand-in conversation is required")
                self.assertTrue(beats.progress, "every stage needs a reminder")
                for line in (*beats.offer, *beats.progress, *beats.turn_in):
                    self.assertTrue(line.strip())
                    self.assertEqual(line, line.encode("ascii").decode("ascii"))

    def test_every_giver_has_a_voice(self):
        givers = {definition.giver for definition in QUEST_DEFINITIONS}
        givers |= {definition.turn_in for definition in QUEST_DEFINITIONS}
        self.assertEqual(givers - set(GIVER_VOICES), set())
        for giver, voice in GIVER_VOICES.items():
            with self.subTest(giver=giver):
                self.assertTrue(voice.idle)
                for template in (voice.offer, voice.progress, voice.turn_in):
                    self.assertIn("{title}", template)
                    self.assertTrue(template.format(title="A Test Name").strip())

    def test_no_giver_is_ever_left_without_lines(self):
        """DialogueSystem.start() raises on an empty conversation."""
        states = (
            QuestStatus.AVAILABLE,
            QuestStatus.ACTIVE,
            QuestStatus.READY_TO_TURN_IN,
            QuestStatus.COMPLETED,
        )
        for definition in QUEST_DEFINITIONS:
            for giver in {definition.giver, definition.turn_in}:
                npc = NPC(0, 0, giver, ("Legacy introduction.",))
                for status in states:
                    log = fresh_log()
                    log.get(definition.quest_id).status = status
                    lines = conversation_for(npc, log)
                    with self.subTest(quest=definition.quest_id, status=status.name):
                        self.assertTrue(lines)
                        self.assertTrue(all(line.strip() for line in lines))
                        self.assertLessEqual(len(lines), 3, "the page dots overflow the panel")

    def test_lines_fit_the_three_rows_the_panel_draws(self):
        body_font = create_ui_fonts()[1]
        max_width = 1152 - (24 + 72 + 20) - 34
        authored = [
            line
            for beats in QUEST_BEATS.values()
            for beat in beats.values()
            for line in (*beat.offer, *beat.progress, *beat.turn_in)
        ]
        sample = "The Bridge of Borrowed Voices"
        for voice in GIVER_VOICES.values():
            authored += [
                voice.offer.format(title=sample),
                voice.progress.format(title=sample),
                voice.turn_in.format(title=sample),
                *voice.idle,
            ]
        self.assertGreater(len(authored), 60)
        for line in authored:
            with self.subTest(line=line[:32]):
                self.assertLessEqual(len(DialogueSystem._wrap(line, body_font, max_width)), 3)


    def test_a_busy_giver_names_the_request_being_offered(self):
        """Jin carries seventeen jobs; reading his intro alone must not be ambiguous."""
        giver = "Jin, Traveling Merchant"
        npc = NPC(0, 0, giver, ("Introduction one.", "Introduction two."))
        wanted = [d for d in QUEST_DEFINITIONS if d.giver == giver]
        self.assertGreater(len(wanted), 10)
        openings = set()
        for definition in wanted:
            log = fresh_log()
            for other in log.quests:
                if other.giver == giver and other.quest_id != definition.quest_id:
                    other.status = QuestStatus.COMPLETED
            for required in definition.prerequisites:
                log.get(required).status = QuestStatus.COMPLETED
            with self.subTest(quest=definition.quest_id):
                lines = conversation_for(npc, log)
                self.assertEqual(len(lines), 3, "the introduction is kept and the job is named")
                self.assertIn(definition.title, lines[-1])
                openings.add(lines[-1])
        self.assertEqual(len(openings), len(wanted))

    def test_the_village_elder_has_something_to_ask_on_a_fresh_save(self):
        """All fourteen of his requests used to wait on another quest being finished."""
        elder = next(npc for npc in VillageWorld().npcs if npc.name == "Masanori, Village Elder")
        log = fresh_log()
        self.assertEqual(
            [quest.quest_id for quest in log.available_for(elder.name, "kagehama_village")],
            ["orchard_covenant"],
        )
        lines = conversation_for(elder, log, "kagehama_village")
        self.assertEqual(lines[:2], tuple(elder.lines[:2]))
        self.assertIn("The Orchard Covenant", lines[-1])
        log.accept("orchard_covenant")
        self.assertIs(log.get("orchard_covenant").status, QuestStatus.ACTIVE)

    def test_a_giver_standing_elsewhere_cannot_offer_or_collect(self):
        """Jin and Masanori keep the same face in three chapters each."""
        giver = "Jin, Traveling Merchant"
        npc = NPC(0, 0, giver, ("Introduction one.", "Introduction two."))
        ledger = next(item for item in QUEST_DEFINITIONS if item.quest_id == "merchants_lost_ledger")
        ashes = next(item for item in QUEST_DEFINITIONS if item.quest_id == "ashes_of_home")
        self.assertEqual(ledger.turn_in, ashes.turn_in)
        self.assertEqual((ledger.region, ashes.region), ("kagehama_village", "burning_village"))

        log = fresh_log()
        log.get("ashes_of_home").status = QuestStatus.READY_TO_TURN_IN
        self.assertEqual([quest.quest_id for quest in log.ready_for(giver, "kagehama_village")], [])
        self.assertEqual([quest.quest_id for quest in log.ready_for(giver, "burning_village")], ["ashes_of_home"])
        self.assertEqual([quest.quest_id for quest in log.ready_for(giver)], ["ashes_of_home"])

        offers = fresh_log()
        for required in QUEST_BY_ID["ashes_of_home"].prerequisites:
            offers.get(required).status = QuestStatus.COMPLETED
        offered = offers.available_for(giver, "burning_village")
        self.assertIn("ashes_of_home", [quest.quest_id for quest in offered])
        self.assertEqual({quest.definition.region for quest in offered}, {"burning_village"})
        self.assertNotIn("merchants_lost_ledger", [quest.quest_id for quest in offered])
        self.assertIn(
            "merchants_lost_ledger",
            [quest.quest_id for quest in offers.available_for(giver, "kagehama_village")],
        )
        for region in ("kagehama_village", "burning_village"):
            with self.subTest(region=region):
                self.assertTrue(conversation_for(npc, log, region))
                self.assertTrue(conversation_for(npc, offers, region))

    def test_scoped_turn_ins_only_ever_reach_their_own_chapter(self):
        for definition in QUEST_DEFINITIONS:
            for region in REGION_ORDER:
                if region == definition.region:
                    continue
                log = fresh_log()
                log.get(definition.quest_id).status = QuestStatus.READY_TO_TURN_IN
                with self.subTest(quest=definition.quest_id, standing_in=region):
                    self.assertNotIn(
                        definition.quest_id,
                        [quest.quest_id for quest in log.ready_for(definition.turn_in, region)],
                    )


class ConversationClosingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((640, 360))

    def make_game(self, state: GameState):
        game = Game.__new__(Game)
        game.running = True
        game.player = None
        game.world = VillageWorld()
        game.state_manager = GameManager()
        game.state_manager.transition_to(state)
        game.dialogue = DialogueSystem()
        game.quest_log = fresh_log()
        game.pending_quest_id = None
        game.notice = ""
        game.notice_time = 0.0
        game._save_progress = lambda: True
        return game

    def keydown(self, key: int) -> list[pygame.event.Event]:
        return [pygame.event.Event(pygame.KEYDOWN, key=key)]

    def test_skipping_a_conversation_still_credits_the_talk(self):
        """ESC used to abandon the final conversation and strand the quest."""
        game = self.make_game(GameState.EXPLORATION)
        quest = game.quest_log.get("village_shrine_prayer")
        game.quest_log.accept(quest.quest_id)
        game.quest_log.record_event("inspect", "village_shrine")

        game.dialogue.start(HANA, conversation_for(game.world.villager, game.quest_log))
        game.state_manager.transition_to(GameState.DIALOGUE)
        with _patched_events(self.keydown(pygame.K_ESCAPE)):
            game._handle_events()

        self.assertEqual(quest.status, QuestStatus.READY_TO_TURN_IN)
        self.assertEqual(game.state_manager.current_state, GameState.QUEST_OFFER)
        self.assertEqual(game.pending_quest_id, quest.quest_id)

    def test_closing_after_the_last_line_offers_the_turn_in(self):
        game = self.make_game(GameState.EXPLORATION)
        quest = game.quest_log.get("village_shrine_prayer")
        game.quest_log.accept(quest.quest_id)
        game.quest_log.record_event("inspect", "village_shrine")
        game.dialogue.start(HANA, conversation_for(game.world.villager, game.quest_log))
        game.state_manager.transition_to(GameState.DIALOGUE)
        pages = len(game.dialogue.lines)
        for _ in range(pages - 1):
            with _patched_events(self.keydown(pygame.K_RETURN)):
                game._handle_events()
            self.assertEqual(game.state_manager.current_state, GameState.DIALOGUE)
        with _patched_events(self.keydown(pygame.K_e)):
            game._handle_events()
        self.assertEqual(game.state_manager.current_state, GameState.QUEST_OFFER)
        self.assertEqual(game.pending_quest_id, quest.quest_id)

    def test_a_finished_kagehama_request_waits_until_the_player_goes_home(self):
        """Standing in Burning Village, Hana's face must not collect Kagehama's jobs."""
        game = self.make_game(GameState.EXPLORATION)
        game.world = BurningVillageWorld()
        quest = game.quest_log.get("village_shrine_prayer")
        game.quest_log.accept(quest.quest_id)
        quest.status = QuestStatus.READY_TO_TURN_IN

        game.dialogue.start(HANA, ("A familiar face, but not the right one.",))
        game.state_manager.transition_to(GameState.DIALOGUE)
        game._finish_conversation()

        self.assertEqual(game.state_manager.current_state, GameState.EXPLORATION)
        self.assertIsNone(game.pending_quest_id)
        self.assertEqual(quest.status, QuestStatus.READY_TO_TURN_IN)


class _patched_events:
    def __init__(self, events):
        self.events = events
        self.original = pygame.event.get

    def __enter__(self):
        pygame.event.get = lambda *args, **kwargs: self.events
        return self

    def __exit__(self, *exc_info):
        pygame.event.get = self.original
        return False


if __name__ == "__main__":
    unittest.main()
