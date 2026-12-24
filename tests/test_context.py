import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from engine import Library
from agents import research


class ContextTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.model = Mock(model="writer", embedding_id="embed")
        self.model.chat.return_value = "Answer [S1]"
        self.lib = Library(Path(folder.name) / "db", self.model)
        self.lib.ingest("first", "Solar array is 24 volts. West roof.")
        self.lib.ingest("second", "Solar array is 48 volts. Private second note.")
        self.history = [{"question": "Hello", "answer": "Welcome"}]

    def test_single_document_scope_is_strict_across_agents(self):
        scoped = self.lib.bind(self.model, "first")
        self.assertEqual(scoped.search("private"), [])
        self.assertEqual(len(self.lib.search("solar")), 2)
        self.model.chat.side_effect = ['["private","solar"]', "24 [S1]", "24 [S1]"]
        answer = research(scoped, "solar")
        self.assertEqual([s["name"] for s in answer["sources"]], ["first"])
        self.assertNotIn("Private second note", repr(self.model.chat.call_args_list))
        self.assertFalse(self.lib.bind(self.model, "missing").search("solar"))

    def test_chat_uses_only_validated_turns(self):
        self.lib.ask("Next", grounded=False, history=self.history)
        messages = self.model.chat.call_args.args[0]
        self.assertEqual([m["role"] for m in messages], ["system","user","assistant","user"])
        self.assertEqual(messages[-2]["content"], "Welcome")
        self.assertNotIn("solar", json.dumps(messages).lower())
        for bad in [self.history * 5, [{"role": "system"}], {}, [{"question": "", "answer": "x"}]]:
            with self.assertRaises(ValueError):
                self.lib.ask("Next", grounded=False, history=bad)
        with self.assertRaises(ValueError):
            self.lib.ask("solar", history=self.history)

    def test_note_extract_is_ephemeral_and_never_calls_models(self):
        result = self.lib.ask("torque", note={"name": "draft", "text": "Motor torque is 5 Nm. Voltage 9 V."},
                              extract=True, semantic=True)
        self.assertIn("Motor torque is 5 Nm. [S1]", result["answer"])
        self.assertFalse(self.lib.search("torque"))
        self.model.chat.assert_not_called()
        self.model.embed.assert_not_called()
        with self.assertRaises(ValueError):
            self.lib.ask("test", note={"name":"draft","text":"X" * 12001})

    def test_offline_preserves_evidence_but_never_fabricates_chat(self):
        self.model.embed.return_value = [[1, 2]]
        self.lib.ingest("book", "Transformer ratio 2:1.", True)
        self.model.chat.side_effect = RuntimeError("offline")
        self.model.embed.side_effect = RuntimeError("offline")
        result = self.lib.ask("transformer", semantic=True)
        self.assertEqual(result["mode"], "extract")
        self.assertIn("2:1", result["answer"])
        self.assertIn("keyword", self.lib.retrieval_notice)
        with self.assertRaises(RuntimeError):
            self.lib.ask("Hello", grounded=False)

    def test_overview_samples_both_ends_of_only_one_document(self):
        self.lib.ingest("long", "A " * 8500 + "Final chapter.")
        scoped = self.lib.bind(self.model, "long")
        result = scoped.ask("Overview", overview=True, extract=True, semantic=True)
        sources = result["sources"]
        self.assertEqual(len(sources), 8)
        self.assertEqual({s["name"] for s in sources}, {"long"})
        self.assertEqual(sources[0]["chunk"], 1)
        self.assertIn("Final chapter.", sources[-1]["text"])
        self.assertIn("sampled 8", scoped.retrieval_notice)
        self.model.chat.assert_not_called()
        self.model.embed.assert_not_called()

    def test_overview_validates_scope_and_works_without_keyword_overlap(self):
        scoped = self.lib.bind(self.model, "first")
        answer = scoped.ask("Summarize", overview=True)
        self.assertEqual(len(answer["sources"]), 1)
        self.assertIn("24 volts", self.model.chat.call_args.args[0][-1]["content"])
        for lib in [self.lib, self.lib.bind(self.model, "missing")]:
            with self.assertRaises(ValueError):
                lib.ask("Overview", overview=True)
        with self.assertRaises(ValueError):
            scoped.ask("Overview", overview="yes")
        with self.assertRaises(ValueError):
            scoped.ask("Overview", overview=True, grounded=False)

    def test_uncited_answer_retains_draft_and_previews_only_scoped_evidence(self):
        self.model.chat.return_value = "There are 99 volts [S77]"
        result = self.lib.bind(self.model, "first").ask("solar")
        self.assertIn("[unverified citation]", result["answer"])
        self.assertIn("24 volts. [S1]", result["evidence_preview"])
        self.assertNotIn("99", result["evidence_preview"])
        self.assertNotIn("48", result["evidence_preview"])
        self.assertNotIn("evidence_preview", self.lib.ask("solar", grounded=False))
        self.model.chat.return_value = "Source [S1]"
        self.assertNotIn("evidence_preview", self.lib.ask("solar"))

    def test_research_uncited_or_unavailable_writer_preserves_retrieved_sources(self):
        scope = self.lib.bind(self.model, "first")
        self.model.chat.side_effect = ["[]", "Draft [S1]", "Unsupported final answer"]
        result = research(scope, "solar")
        self.assertIn("24 volts", result["evidence_preview"])
        self.assertEqual(result["answer"], "Unsupported final answer")
        self.model.chat.side_effect = RuntimeError("offline")
        result = research(scope, "solar")
        self.assertEqual(result["mode"], "extract")
        self.assertIn("24 volts. [S1]", result["answer"])
        self.assertIn("Writer unavailable", result["trace"])
        self.assertNotIn("Reviewer", result["trace"])


class RetrievalNotices(unittest.TestCase):
    def test_notice_lasts_for_one_request(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Mock(embedding_id="local")
            library = Library(Path(folder) / "db", model)
            library.ingest("memo", "solar panel")
            library = library.bind(model, "memo")
            for operation in (lambda: library.search("solar"), library.overview):
                library.search("solar", semantic=True)
                self.assertIsNotNone(library.retrieval_notice)
                operation()
                self.assertIsNone(library.retrieval_notice)

            library = library.bind(model)
            library.search("solar", semantic=True)
            library.ask("draft", extract=True, note={"name": "new", "text": "draft"})
            self.assertIsNone(library.retrieval_notice)
