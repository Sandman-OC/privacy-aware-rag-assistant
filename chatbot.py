"""Run the assistant; retrieval inspection is local by default."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

from rag_assistant.core import (DEMO_DIR, Chunk, PRIVACY_REPLY, REFERRAL,
    build_context, has_sensitive_input, prompt_messages, redact, read_documents)
from rag_assistant.semantic import Retriever


def fictional_only(chunks: list[Chunk]) -> bool:
    """Cloud sample mode must use only passages present in bundled fictional files.

    This does not certify any user query or protect a modified checkout.
    """
    texts = {(name, page): text for name, page, text in read_documents(DEMO_DIR)}
    return bool(chunks) and all(
        chunk.text and " ".join(chunk.text.split()) in " ".join(
            texts.get((chunk.source, chunk.page), "").split()) for chunk in chunks)


def generate(messages, provider, model=None):
    if provider == "ollama":
        # Fixed loopback endpoint; no remote inference URL accepted.
        payload = json.dumps({"model": model or "phi3:mini", "messages": messages,
                              "stream": False, "options": {"temperature": 0.2}}).encode()
        request = Request("http://127.0.0.1:11434/api/chat", data=payload,
                          headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=120) as response:
            return json.load(response)["message"]["content"]
    if provider == "openai":
        from openai import OpenAI
        result = OpenAI().chat.completions.create(
            model=model or "gpt-4.1-mini", messages=messages, temperature=0.2)
        return result.choices[0].message.content or REFERRAL
    raise ValueError("Unknown provider")


def answer(question, retriever, provider="retrieve", model=None,
           min_score=None, cloud_enabled=False):
    if not question.strip():
        return "Please enter an enrolment question."
    if has_sensitive_input(question):
        return PRIVACY_REPLY
    if provider == "openai" and (not cloud_enabled or not fictional_only(retriever.chunks)):
        return "Cloud mode requires explicit opt-in and the bundled fictional corpus only."
    chunks = retriever.retrieve(question, min_score=min_score)
    if not chunks:
        return REFERRAL
    if provider == "retrieve":
        # Local evidence view is not a generated answer or proof of relevance.
        return "Retrieved passages (local inspection, not advice):\n\n" + "\n\n".join(
            f"[{c.source}, page {c.page}]\n{c.text}" for c in chunks)
    cloud = provider == "openai"
    context = build_context(chunks, redact_for_cloud=cloud)
    if not context:
        return REFERRAL
    try:
        return generate(prompt_messages(redact(question) if cloud else question, context),
                        provider, model)
    except Exception:
        # Avoid echoing provider error payloads: they may contain prompt data.
        return "Generation failed. Check your local model or provider configuration."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-dir", type=Path, default=Path(".local/index"))
    parser.add_argument("--provider", choices=["retrieve", "ollama", "openai"], default="retrieve")
    parser.add_argument("--model")
    parser.add_argument("--min-score", type=float, help="Optional raw cross-encoder cutoff; calibrate against your own evaluation set.")
    parser.add_argument("--allow-cloud", action="store_true", help="Only for synthetic test questions and bundled fictional corpus.")
    parser.add_argument("--question", help="One question instead of an interactive session.")
    args = parser.parse_args()
    if args.provider == "openai" and not args.allow_cloud:
        parser.error("Cloud generation must be explicitly enabled with --allow-cloud.")
    if args.provider == "openai":
        print("Cloud mode: only use fictional questions; regex screening cannot guarantee privacy.", file=sys.stderr)
    try:
        retriever = Retriever(args.index_dir)
    except (ImportError, OSError, ValueError, RuntimeError, KeyError):
        parser.exit(1, "Cannot load index. Build it locally first and check model availability.\n")
    def respond(q):
        print(answer(q, retriever, args.provider, args.model, args.min_score, args.allow_cloud))
    if args.question is not None:
        respond(args.question)
        return
    print("Enrolment support prototype. Do not enter personal information. Type exit to quit.")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in {"exit", "quit"}:
            break
        if question:
            respond(question)


if __name__ == "__main__":
    main()
