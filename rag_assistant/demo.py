"""Dependency-free local smoke demo using lexical search, NOT FAISS or an LLM."""
from __future__ import annotations
import argparse
import re

from .core import (DEMO_DIR, REFERRAL, PRIVACY_REPLY, build_context,
                   has_sensitive_input, make_chunks, read_documents, split_words)


def words(text: str) -> set[str]:
    stop = {"a", "an", "the", "i", "my", "how", "do", "to", "can", "what", "is", "and", "in"}
    return set(re.findall(r"[a-z]+", text.lower())) - stop


def demo(question: str) -> str:
    if has_sensitive_input(question):
        return PRIVACY_REPLY
    chunks = make_chunks(read_documents(DEMO_DIR), lambda text: split_words(text, 100, 15))
    query_terms = words(question)
    ranked = sorted(((len(query_terms & words(chunk.text)), chunk) for chunk in chunks),
                    key=lambda x: x[0], reverse=True)
    evidence = [chunk for score, chunk in ranked[:2] if score >= 1]
    if not evidence:
        return REFERRAL
    return "Fictional reference passages (lexical demo; no generated answer):\n\n" + build_context(evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="How do I request deferral?")
    args = parser.parse_args()
    print(demo(args.question))


if __name__ == "__main__":
    main()
