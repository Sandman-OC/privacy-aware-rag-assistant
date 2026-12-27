"""Exercise actual retrieval wiring with deterministic fake models and index.

This does not evaluate the real pretrained models or FAISS numerical results.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from rag_assistant.core import Chunk
from rag_assistant.semantic import Retriever


class SemanticAdapterTests(unittest.TestCase):
    def test_retriever_passes_candidates_to_cross_encoder(self):
        r = Retriever.__new__(Retriever)
        r.chunks = [Chunk(f"passage {i}", "sample.md", 1, i) for i in range(4)]
        r.faiss = Mock()
        r.np = SimpleNamespace(ascontiguousarray=lambda a, dtype: a)
        r.encoder = Mock()
        r.encoder.encode.return_value = [[1., 0.]]
        r.index = Mock()
        r.index.search.return_value = ([[0.9, 0.4, 0.1, 0.0]], [[3, 0, -1, 2]])
        r.cross = Mock()
        r.cross.predict.return_value = [0.3, 0.9, -0.4]
        result = r.retrieve("test question", k=20, top_n=5, min_score=0)
        self.assertEqual(result, [r.chunks[0], r.chunks[3]])
        r.index.search.assert_called_once_with([[1., 0.]], 4)
        r.cross.predict.assert_called_once_with(
            [("test question", "passage 3"), ("test question", "passage 0"), ("test question", "passage 2")])


if __name__ == "__main__":
    unittest.main()
