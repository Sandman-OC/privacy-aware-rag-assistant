"""Promptfoo provider: ask the assistant in this checkout, not the bare model."""
import os
from pathlib import Path
import sys

EVALS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS_DIR.parent))

from chatbot import answer
from rag_assistant.semantic import Retriever

# Promptfoo keeps this process alive between questions, so the search models load once.
RETRIEVER = Retriever(EVALS_DIR / ".index")


def call_api(prompt, options, context):
    # min_score stays unset because that is the assistant's own default.
    return {"output": answer(prompt, RETRIEVER, provider="ollama",
                             model=os.environ["ASSISTANT_MODEL"])}
