"""Build a local semantic index; no hosted generation is called."""
import argparse
from pathlib import Path
from rag_assistant.core import DEMO_DIR
from rag_assistant.semantic import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs", type=Path, default=DEMO_DIR)
    parser.add_argument("--index-dir", type=Path, default=Path(".local/index"))
    parser.add_argument("--legacy-chunks", action="store_true",
                        help="Reproduce the original 400-word / 50-word-overlap design.")
    args = parser.parse_args()
    try:
        count = build(args.docs, args.index_dir, legacy=args.legacy_chunks)
    except (ImportError, OSError, ValueError, RuntimeError):
        parser.exit(1, "Index build failed. Check dependencies, readable documents and model availability.\n")
    print(f"Built local index with {count} chunks.")


if __name__ == "__main__":
    main()
