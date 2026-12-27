from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from chatbot import answer, fictional_only
from rag_assistant.core import (
    DEMO_DIR, Chunk, PRIVACY_REPLY, REFERRAL, build_context, has_sensitive_input,
    make_chunks, prompt_messages, rank_candidates, read_documents, redact,
    split_token_offsets, split_words, valid_candidates,
)
from rag_assistant.demo import demo


class ChunkingTests(unittest.TestCase):
    def test_historical_word_overlap(self):
        self.assertEqual(split_words("one two three four five six", 4, 2),
                         ["one two three four", "three four five six"])

    def test_reject_invalid_overlap(self):
        with self.assertRaises(ValueError):
            split_words("one", 5, 5)

    def test_token_offsets_preserve_source(self):
        self.assertEqual(split_token_offsets("One two Three", [(0, 3), (4, 7), (8, 13)], 2, 1),
                         ["One two", "two Three"])

    def test_document_metadata_is_basename_and_page(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            (p / "policy.txt").write_text("sample reference material", encoding="utf-8")
            (p / "ignore.bin").write_bytes(b"not a document")
            chunks = make_chunks(read_documents(p), split_words)
            self.assertEqual(chunks, [Chunk("sample reference material", "policy.txt", 1, 1)])

    def test_empty_document_rejected(self):
        with TemporaryDirectory() as d:
            (Path(d) / "empty.txt").write_text(" ", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_documents(Path(d))


class RetrievalTests(unittest.TestCase):
    def test_invalid_indices_filtered(self):
        self.assertEqual(valid_candidates([2, -1, 0, 2, 99], 3), [2, 0])

    def test_rerank_twenty_to_five(self):
        indices = list(range(20))
        self.assertEqual(rank_candidates(indices, [float(i) for i in indices]), [19,18,17,16,15])

    def test_threshold_can_abstain(self):
        self.assertEqual(rank_candidates([0, 1], [-3.0, -2.0], min_score=0), [])

    def test_context_budget_and_no_filenames(self):
        chunks = [Chunk("short", "hidden.txt", 1, 1), Chunk("very long text", "other.txt", 1, 2)]
        self.assertEqual(build_context(chunks, budget=5), "short")

    def test_prompt_separates_roles(self):
        messages = prompt_messages("question", "reference")
        self.assertEqual([m["role"] for m in messages], ["system", "user"])
        self.assertIn("untrusted data", messages[0]["content"])
        self.assertIn("reference", messages[1]["content"])


class PrivacyTests(unittest.TestCase):
    def test_detection_and_redaction_of_synthetic_identifiers(self):
        synthetic = "fixture" + "@" + "example" + ".invalid"
        self.assertTrue(has_sensitive_input(synthetic))
        self.assertEqual(redact(synthetic), "[EMAIL]")
        self.assertEqual(redact("X" + "1234567"), "[ID]")
        self.assertEqual(redact("INC-" + "12345"), "[CASE]")

    def test_configurable_terms(self):
        self.assertEqual(redact("sample organisation", ["sample organisation"]), "[ORGANISATION]")

    def test_query_gate_runs_before_retrieval(self):
        retriever = Mock()
        self.assertEqual(answer("my name is supplied here", retriever), PRIVACY_REPLY)
        retriever.retrieve.assert_not_called()

    def test_no_context_no_generation(self):
        retriever = Mock()
        retriever.retrieve.return_value = []
        with patch("chatbot.generate") as generate:
            self.assertEqual(answer("deferral?", retriever, "ollama"), REFERRAL)
            generate.assert_not_called()

    def test_cloud_disabled_by_default(self):
        retriever = Mock()
        with patch("chatbot.generate") as generate:
            self.assertIn("explicit opt-in", answer("deferral?", retriever, "openai"))
            retriever.retrieve.assert_not_called()
            generate.assert_not_called()

    def test_cloud_rejects_unapproved_corpus(self):
        retriever = Mock(chunks=[Chunk("external reference", "not-sample.md", 1, 1)])
        with patch("chatbot.generate") as generate:
            self.assertIn("fictional corpus only",
                          answer("deferral?", retriever, "openai", cloud_enabled=True))
            generate.assert_not_called()

    def test_fictional_corpus_allowed_and_mock_cloud_request(self):
        chunks = make_chunks(read_documents(DEMO_DIR), split_words)
        retriever = Mock(chunks=chunks)
        retriever.retrieve.return_value = chunks[:1]
        self.assertTrue(fictional_only(chunks))
        with patch("chatbot.generate", return_value="mock response") as generate:
            self.assertEqual(answer("study load?", retriever, "openai", cloud_enabled=True),
                             "mock response")
            messages = generate.call_args.args[0]
            self.assertNotIn(chunks[0].source, messages[1]["content"])

    def test_provider_failure_not_exposed(self):
        retriever = Mock()
        retriever.retrieve.return_value = [Chunk("reference", "source.md", 1, 1)]
        with patch("chatbot.generate", side_effect=RuntimeError("sensitive error payload")):
            self.assertNotIn("payload", answer("study load?", retriever, "ollama"))


class DemoTests(unittest.TestCase):
    def test_deferral_demo(self):
        self.assertIn("following demo intake", demo("How do I request deferral?"))

    def test_out_of_domain(self):
        self.assertEqual(demo("galaxy telescope"), REFERRAL)

    def test_sensitive_query(self):
        self.assertEqual(demo("my name is supplied here"), PRIVACY_REPLY)


if __name__ == "__main__":
    unittest.main()
