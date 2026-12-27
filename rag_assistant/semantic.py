"""SentenceTransformer + exact FAISS search + CrossEncoder reranking."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from .core import (Chunk, make_chunks, read_documents, split_token_offsets,
                   split_words, valid_candidates, rank_candidates)

BI_ENCODER = "sentence-transformers/all-MiniLM-L6-v2"
CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def _dependencies():
    import faiss
    import numpy as np
    from sentence_transformers import SentenceTransformer, CrossEncoder
    return faiss, np, SentenceTransformer, CrossEncoder


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _splitter(model, legacy: bool):
    if legacy:
        return lambda text: split_words(text, 400, 50)
    # Leave space for model special tokens and respect its configured sequence length.
    limit = min(220, int(model.max_seq_length) - 2)
    if limit < 2:
        raise ValueError("Unsupported embedding model sequence length.")
    def split(text):
        offsets = model.tokenizer(text, add_special_tokens=False,
                                  truncation=False, return_offsets_mapping=True)["offset_mapping"]
        return split_token_offsets(text, offsets, limit, min(30, limit - 1))
    return split


def build(doc_dir: Path, index_dir: Path, *, legacy: bool = False) -> int:
    faiss, np, SentenceTransformer, _ = _dependencies()
    encoder = SentenceTransformer(BI_ENCODER, device="cpu")
    chunks = make_chunks(read_documents(doc_dir), _splitter(encoder, legacy))
    vectors = np.ascontiguousarray(encoder.encode([c.text for c in chunks],
                                                  convert_to_numpy=True), dtype="float32")
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    index_dir.mkdir(parents=True, exist_ok=True)
    index_file, chunks_file = index_dir / "index.faiss", index_dir / "chunks.json"
    faiss.write_index(index, str(index_file))
    chunks_file.write_text(json.dumps([asdict(c) for c in chunks], ensure_ascii=False,
                                      indent=2), encoding="utf-8")
    manifest = {"model": BI_ENCODER, "count": len(chunks),
                "dimension": int(vectors.shape[1]), "legacy": legacy,
                "index_sha256": _digest(index_file), "chunks_sha256": _digest(chunks_file)}
    (index_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return len(chunks)


class Retriever:
    def __init__(self, index_dir: Path):
        faiss, np, SentenceTransformer, CrossEncoder = _dependencies()
        manifest = json.loads((index_dir / "manifest.json").read_text(encoding="utf-8"))
        index_file, chunks_file = index_dir / "index.faiss", index_dir / "chunks.json"
        if (manifest["model"] != BI_ENCODER or manifest["index_sha256"] != _digest(index_file)
                or manifest["chunks_sha256"] != _digest(chunks_file)):
            raise ValueError("Index artifacts are inconsistent. Rebuild the local index.")
        # Use only indexes built locally from trusted reference files. Hashes detect
        # inconsistent artifacts; they do not authenticate an untrusted index.
        self.chunks = [Chunk(**item) for item in json.loads(chunks_file.read_text(encoding="utf-8"))]
        self.index = faiss.read_index(str(index_file))
        if self.index.ntotal != len(self.chunks) or len(self.chunks) != manifest["count"] or self.index.d != manifest["dimension"]:
            raise ValueError("Index and chunk metadata counts or dimensions differ.")
        self.encoder = SentenceTransformer(BI_ENCODER, device="cpu")
        self.cross = CrossEncoder(CROSS_ENCODER, device="cpu")
        self.faiss, self.np = faiss, np

    def retrieve(self, question: str, k: int = 20, top_n: int = 5,
                 min_score: float | None = None) -> list[Chunk]:
        if k < 1:
            raise ValueError("k must be positive")
        if not self.chunks:
            return []
        vector = self.np.ascontiguousarray(
            self.encoder.encode([question], convert_to_numpy=True), dtype="float32")
        self.faiss.normalize_L2(vector)
        _, ids = self.index.search(vector, min(k, len(self.chunks)))
        candidates = valid_candidates(ids[0], len(self.chunks))
        if not candidates:
            return []
        scores = self.cross.predict([(question, self.chunks[i].text) for i in candidates])
        indices = rank_candidates(candidates, scores, top_n, min_score)
        return [self.chunks[i] for i in indices]
