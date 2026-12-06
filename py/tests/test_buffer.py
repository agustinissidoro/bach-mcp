"""The roll files between the MCP server and Max (bachjson-complete), and the score tools that use
them, which speak the same syntax to the model. Run: python -m unittest discover -s py/tests"""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp.bridge import buffer as buffer_module  # noqa: E402
from bach_mcp.bridge.buffer import RollBuffer, read_json  # noqa: E402
from bach_mcp.bridge.protocol import words as split  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.tools.score_tools import register_score_tools  # noqa: E402
from bach_mcp.tools.session import NoTarget, Target, new_conversation, serve_instances, serve_targets  # noqa: E402

# A roll's score as the patch writes it (bachmcp.translate @out json), with a header the model never sees.
ROLL = {
    "header": {"slotinfo": {"20": {"name": ["dynamics"], "type": ["dynamics"]},
                            "7": {"name": ["sample"], "type": ["text"]}},
               "clefs": ["G", "F"], "keys": ["CM", "CM"], "voicenames": [["Flute"], []],
               "markers": [{"onset": 0.0, "name": ["A"], "role": "none"}]},
    "voices": [
        {"chords": [{"onset": 0.0, "notes": [{"pitch": 7200.0, "dur": 500.0, "vel": 100,
                                               "slots": {"7": ["Fl-ord-C6-ff.wav"]}, "flag": 0}], "flag": 0},
                    {"onset": 1000.0, "notes": [{"pitch": 7400.0, "dur": 500.0, "vel": 100, "flag": 0}], "flag": 0}],
         "flag": 0},
        {"chords": [], "flag": 0},
    ],
}

NOTE_AT_0 = {"onset": 0, "notes": [{"pitch": 6000, "dur": 500, "vel": 80}]}


class FakeMax:
    """The patch around one instance's roll: on <name> score_done it takes scores/<name>.json, on
    <name> write_roll it writes its score there and answers <name> roll_written; on
    <name> write_buffer it writes the score to buffer.json and answers <name> buffer_done."""

    def __init__(self, rolls, score=ROLL):
        self.rolls = rolls
        self.score = json.loads(json.dumps(score))
        self.sent = []
        self.queue = []
        self.tonedivision = 2

    def send(self, message):
        self.sent.append(message)
        name, command, *args = split(message)
        if command == "write_buffer":
            with open(buffer_module.BUFFER_FILE, "w", encoding="utf-8") as f:
                json.dump(self.score, f)
            self.queue.append(f"{name} buffer_done")
        elif command == "score_done":
            self.score = read_json(os.path.join(self.rolls, f"{name}.json"))
        elif command == "write_roll":
            with open(os.path.join(self.rolls, args[0]), "w", encoding="utf-8") as f:
                json.dump(self.score, f)
            self.queue.append(f"{name} roll_written {args[0]}")
        elif command == "tonedivision":
            self.tonedivision = int(args[0])
        return True

    def flush(self):
        self.queue.clear()

    def receive(self, timeout_seconds=0.0):
        return self.queue.pop(0) if self.queue else None


class FakeMCP:
    def __init__(self):
        self.tools = {}

    def tool(self):
        def register(fn):
            self.tools[fn.__name__] = fn
            return fn
        return register


class ScoreToolTests(unittest.TestCase):
    def setUp(self):
        self.folder = prepare(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        self.target = Target("notes1", "score", self.folder)
        serve_targets(lambda: self.target)
        self.addCleanup(serve_targets, None)
        self.max = FakeMax(self.target.scores)
        saved = buffer_module.BUFFER_FILE
        buffer_module.BUFFER_FILE = os.path.join(self.folder, "buffer.json")
        self.addCleanup(setattr, buffer_module, "BUFFER_FILE", saved)
        mcp = FakeMCP()
        register_score_tools(mcp, self.max)
        self.tools = mcp.tools

    def test_read_answers_the_score_itself_without_what_says_nothing(self):
        reply = self.tools["read_score"]()
        self.assertEqual(self.max.sent[-1], "notes1 write_buffer")
        lines = reply.splitlines()
        self.assertEqual(lines[:4], ["voice 1 (Flute): 2 notes in 2 chords, 0-1500 ms, pitch 7200-7400, clef G",
                                     "voice 2: empty, clef F", "2 voice(s), 2 notes, 1500 ms long.", "markers: A@0"])
        self.assertEqual(json.loads(lines[4]), {
            "header": {"clefs": ["G", "F"], "keys": ["CM", "CM"], "voicenames": [["Flute"], []],
                       "markers": [{"onset": 0, "name": ["A"], "role": "none"}],
                       "slotinfo": {"7": {"name": ["sample"], "type": ["text"]}}},
            "voices": [{"chords": [{"onset": 0, "notes": [{"pitch": 7200, "dur": 500, "vel": 100,
                                                            "slots": {"7": ["Fl-ord-C6-ff.wav"]}}]},
                                   {"onset": 1000, "notes": [{"pitch": 7400, "dur": 500, "vel": 100}]}]},
                       {"chords": []}]})

    def test_read_from_a_receiver_asks_it_and_writes_stay_with_the_instance(self):
        class Map:
            asked = 0

            def instance_map(self):
                return {"notes1": "score", "pipo": "receiver"}, "notes1"

            def ask_instances(self):
                Map.asked += 1
                return False

        serve_instances(Map())
        self.addCleanup(serve_instances, None)
        reply = self.tools["read_score"](source="pipo")
        self.assertEqual(self.max.sent[-1], "pipo write_buffer")
        self.assertTrue(reply.startswith("voice 1 (Flute)"))
        self.assertTrue(self.tools["write_score"](score={"voices": [{"chords": [NOTE_AT_0]}]}).startswith("OK."))
        self.assertIn("notes1 score_done", self.max.sent)
        self.assertNotIn("pipo score_done", self.max.sent)
        sent = len(self.max.sent)
        self.assertEqual(self.tools["read_score"](source="notes1"),
                         "ERROR: notes1 is a score instance, not a receiver; the receivers are: pipo.")
        self.assertEqual(self.tools["read_score"](source="ghost"), "ERROR: no receiver ghost; the receivers are: pipo.")
        self.assertEqual(len(self.max.sent), sent, "nothing is asked of a name that is not a receiver")
        self.assertEqual(Map.asked, 2, "an unknown name makes the map be asked for again")

    def test_what_is_read_can_be_written_back(self):
        shown = json.loads(self.tools["read_score"]().splitlines()[4])
        self.assertTrue(self.tools["write_score"](score=shown).startswith("OK. Score written."))
        self.assertEqual(self.max.score["voices"], ROLL["voices"])
        self.assertEqual(self.max.score["header"], ROLL["header"], "a slot shown by name and type keeps its definition")

    def test_a_long_read_is_cut_at_one_time_for_all_voices(self):
        from bach_mcp.music.reader import read_view
        chord = lambda t, p: {"onset": t, "notes": [{"pitch": p, "dur": 100, "vel": 90}]}
        score = {"voices": [{"chords": [chord(t * 100, 6000) for t in range(400)]},
                            {"chords": [chord(t * 100, 4800) for t in range(400)]}]}
        reply = read_view(score, budget=2000).splitlines()
        shown = json.loads(reply[4])
        last = [v["chords"][-1]["onset"] for v in shown["voices"]]
        self.assertEqual(last[0], last[1], "both voices stop at the same time")
        self.assertLessEqual(len(reply[4]), 2000)
        self.assertEqual(reply[3], f"Shown: all voices, 0 ms to {last[0] + 100}. A voice with no chords here is only not shown.")
        self.assertIn(f"from_ms={last[0] + 100}", reply[5])
        later = read_view(score, voice=2, from_ms=last[0] + 100, budget=2000).splitlines()
        self.assertTrue(later[3].startswith(f"Shown: only voice 2, {last[0] + 100} ms to "), later[3])
        voices = json.loads(later[4])["voices"]
        self.assertEqual(voices[0], {"chords": []}, "every voice keeps its place")
        self.assertEqual(voices[1]["chords"][0]["onset"], last[0] + 100)

    def test_write_goes_onto_the_roll_and_keeps_its_header(self):
        written = {"header": {"voicenames": [["Oboe"]]}, "voices": [{"chords": [
            {"onset": 0, "notes": [{"pitch": 6950, "dur": 500, "vel": 80, "slots": {"20": ["p<"]}}]},
            {"onset": 500, "notes": [{"pitch": 7000, "dur": 500, "vel": 80}]}]}]}
        reply = self.tools["write_score"](score=written)
        self.assertTrue(reply.startswith("OK. Score written."), reply)
        self.assertIn("voice 1 (Oboe): 2 notes in 2 chords, 0-1000 ms, pitch 6950-7000", reply)
        self.assertEqual(self.max.sent[-2:], ["notes1 tonedivision 4", "notes1 score_done"])
        roll = self.max.score
        self.assertEqual(roll["header"]["slotinfo"], ROLL["header"]["slotinfo"], "what the model did not give is kept")
        self.assertEqual(roll["header"]["clefs"], ["G", "F"])
        self.assertEqual(roll["header"]["markers"], ROLL["header"]["markers"])
        self.assertEqual(roll["header"]["voicenames"], [["Oboe"]])
        note = roll["voices"][0]["chords"][0]["notes"][0]
        self.assertEqual((note["slots"], note["flag"], roll["voices"][0]["flag"]), ({"20": ["p<"]}, 0, 0), "stored whole")
        self.assertTrue(all(len(m) < 200 for m in self.max.sent), "no score travels as a message")

    def test_voices_without_names_keep_one_entry_each(self):
        self.tools["write_score"](score={"voices": [{"chords": [NOTE_AT_0]}]})
        self.assertEqual(self.max.score["header"]["voicenames"], [["Flute"]], "one voice written, one name kept")

    def test_markers_are_written_in_the_header(self):
        markers = [{"onset": 0, "name": "A", "role": "timesig", "content": [3, 4]}, {"onset": 1500, "role": "barline", "content": []}]
        reply = self.tools["write_score"](score={"header": {"markers": markers}, "voices": [{"chords": [NOTE_AT_0]}]})
        self.assertIn("markers: A@0 barline@1500", reply)
        self.assertEqual(self.max.score["header"]["markers"],
                         [{"onset": 0, "name": ["A"], "role": "timesig", "content": [3, 4]},
                          {"onset": 1500, "name": [], "role": "barline"}])

    def test_add_puts_chords_and_markers_in_time(self):
        added = {"header": {"markers": [{"onset": 500, "name": ["B"]}]},
                 "voices": [{"chords": [{"onset": 500, "notes": [{"pitch": 7300, "dur": 250, "vel": 90}]}]}]}
        reply = self.tools["write_score"](score=added, add=True)
        self.assertTrue(reply.startswith("OK. Added to the score."), reply)
        onsets = [c["onset"] for c in self.max.score["voices"][0]["chords"]]
        self.assertEqual(onsets, [0.0, 500, 1000.0])
        self.assertEqual(self.max.score["voices"][0]["chords"][0]["notes"][0]["slots"], {"7": ["Fl-ord-C6-ff.wav"]})
        self.assertEqual([m["name"] for m in self.max.score["header"]["markers"]], [["A"], ["B"]])
        self.assertEqual(self.max.score["header"]["voicenames"], ROLL["header"]["voicenames"])

    def test_mistakes_are_named_and_nothing_is_written(self):
        one = lambda note: {"voices": [{"chords": [{"onset": 0, "notes": [note]}]}]}
        cases = [({"voices": []}, 'the score needs "voices"'),
                 ({"voices": [{"chords": [{"onset": 0, "notes": []}]}]}, "voice 1, chord 1: a chord needs at least one note"),
                 ({"voices": [{"chords": [[0, [6000, 500, 80]]]}]}, 'voice 1, chord 1: a chord is an object with its "onset"'),
                 (one({"pitch": 6000, "dur": 500}), 'voice 1, chord 1, note 1: a note is an object with "pitch", "dur" and "vel"'),
                 (one({"pitch": 60, "dur": 500, "vel": 80}), "looks like a MIDI note number"),
                 (one({"pitch": 6000, "dur": 500, "vel": 80, "dynamics": "p"}), '"dynamics" is not a note field: marks go in "slots"'),
                 (one({"pitch": 6000, "dur": 500, "vel": 80, "slots": {"20": "p"}}), '"slots" is an object by slot number, each slot a list'),
                 ({"voices": [{"name": "Flute", "chords": []}]}, 'a voice\'s name goes in the header'),
                 ({"header": {"markers": [{"onset": 0, "role": "bar"}]}, "voices": [{"chords": []}]}, 'marker 1: role "bar" does not exist'),
                 ('{"voices": [{"chords": [{"onset": 0, "notes": [{"pitch": 6000, "dur": 500, "vel": 80}]} {"onset": 500}]}]}',
                  "a comma is missing")]
        for score, expected in cases:
            reply = self.tools["write_score"](score=score)
            self.assertTrue(reply.startswith("ERROR"), reply)
            self.assertIn(expected, reply)
        self.assertEqual(self.max.sent, [])

    def test_a_wrong_closing_sequence_is_repaired(self):
        reply = self.tools["write_score"](score='{"voices": [{"chords": [{"onset": 0, "notes": [{"pitch": 6000, "dur": 500, "vel": 80}}] }]}]')
        self.assertTrue(reply.startswith("OK. Score written."), reply)

    def test_only_a_score_instance_writes_notes(self):
        self.target = Target("scales1", "generator", self.folder)
        reply = self.tools["write_score"](score={"voices": [{"chords": [NOTE_AT_0]}]})
        self.assertIn("scales1 is a generator: it takes an algorithm (send_algorithm), not notes", reply)
        self.assertIn("Nothing was cleared", self.tools["clear_score"]())
        self.assertTrue(self.tools["read_score"]().startswith("voice 1 (Flute)"), "any instance's roll can be read")

    def test_without_an_instance_nothing_is_sent(self):
        def none():
            raise NoTarget("no instance is active: select one (set_active_instance <name>)")
        serve_targets(none)
        self.assertIn("no instance is active", self.tools["write_score"](score={"voices": [{"chords": [NOTE_AT_0]}]}))
        self.assertIn("no instance is active", self.tools["read_score"]())
        self.assertEqual(self.max.sent, [])

    def test_clear(self):
        self.assertEqual(self.tools["clear_score"](), "Score cleared.")
        self.assertEqual(self.max.sent, ["notes1 clear"])

    def test_a_second_read_is_unchanged_only_within_one_chat(self):
        self.assertTrue(self.tools["read_score"]().startswith("voice 1 (Flute)"))
        self.assertTrue(self.tools["read_score"]().startswith("Unchanged since your previous read_score"))
        new_conversation()
        self.assertTrue(self.tools["read_score"]().startswith("voice 1 (Flute)"))

    def test_when_max_does_not_answer(self):
        class Silent(FakeMax):
            def send(self, message):
                self.sent.append(message)
                return True
        mcp = FakeMCP()
        register_score_tools(mcp, Silent(self.target.scores))
        self.assertIn("Max did not answer", mcp.tools["read_score"]())
        self.assertIn("Nothing was added", mcp.tools["write_score"](score={"voices": [{"chords": [NOTE_AT_0]}]}, add=True))

    def test_only_the_instance_answer_counts(self):
        class Other(FakeMax):
            def send(self, message):
                self.sent.append(message)
                self.queue += ["other roll_written other.json", "notes1 algo_done 3 1"]
                return True
        self.assertIsNone(RollBuffer(Other(self.target.scores), "notes1", self.target.roll_file).fetch(timeout_seconds=0.2))


class UDPBridgeTests(unittest.TestCase):
    def test_plain_text_both_ways(self):
        from bach_mcp.bridge.udp import UDPReceiver, UDPSend
        received = []
        receiver = UDPReceiver(port=0)
        receiver.set_default_handler(received.append)
        receiver.start()
        self.addCleanup(receiver.stop)
        sender = UDPSend(port=receiver.port)
        self.addCleanup(sender.close)
        self.assertTrue(sender.send('bach_buffer_written q3'))
        self.assertTrue(sender.send('mcp_buffer_written q4 "/a path/buffer.txt"'))
        self.assertFalse(sender.send("x" * 70000), "a score never travels as a message")
        deadline = __import__("time").time() + 2
        while len(received) < 2 and __import__("time").time() < deadline:
            __import__("time").sleep(0.01)
        self.assertEqual(received, ["bach_buffer_written q3", 'mcp_buffer_written q4 "/a path/buffer.txt"'])

    def test_replies_in_udpsend_packet_form(self):
        from bach_mcp.bridge.udp import decode

        def pad(b):
            b += b"\x00"
            return b + b"\x00" * (-len(b) % 4)
        packet = pad(b"bach_buffer_loaded") + pad(b",sii") + pad(b"q3") + (2).to_bytes(4, "big") + (1).to_bytes(4, "big")
        self.assertEqual(decode(packet), "bach_buffer_loaded q3 2 1")
        self.assertEqual(decode(b"bach_buffer_written q3"), "bach_buffer_written q3")

    def test_messages_leave_as_packets_udpreceive_reads(self):
        from bach_mcp.bridge.udp import decode, encode
        packet = encode('mcp_buffer_written q3 "/a path/buffer.txt"')
        self.assertEqual(len(packet) % 4, 0)
        self.assertTrue(packet.startswith(b"mcp_buffer_written\x00\x00,ss\x00"))
        self.assertEqual(decode(packet), 'mcp_buffer_written q3 "/a path/buffer.txt"')
        self.assertEqual(decode(encode("tonedivision 4")), "tonedivision 4")
        self.assertEqual(decode(encode("clear")), "clear")
        self.assertEqual(decode(encode("algo strings times 32.5")), "algo strings times 32.5")
        said = 'scales1 prompt "a \\"tight\\" canon, don\'t stop"'
        self.assertEqual(decode(encode(said)), said, "quotes and apostrophes survive the trip")


if __name__ == "__main__":
    unittest.main()
