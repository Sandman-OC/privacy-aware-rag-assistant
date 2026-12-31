# Privacy-aware RAG assistant

A Python retrieval-augmented generation (RAG) prototype for answering enrolment-related questions using a controlled document collection. It combines semantic retrieval with cross-encoder reranking and evidence-grounded generation instead of relying on a language model's general knowledge alone.

**Project history:** initial private research and prototype development began in December 2025. This repository is a sanitised portfolio reconstruction published on 27 December 2026. It preserves the original architecture and documents the changes made during reconstruction. The public commit history records publication, not the original private development.

All example references are fictional. No real learner records, employer or institutional documents, original working notes, personal identifiers or API credentials are included. This is an independent learning project, not a production or institution-approved system.

## The problem

Enrolment questions often require specific policies and procedures. A generic language model may provide plausible but unsupported answers. The goal was to explore how a targeted knowledge assistant could retrieve relevant documentation, communicate clearly, recognise insufficient evidence and avoid unnecessary disclosure of sensitive information.

## Architecture

```mermaid
flowchart TD
    A[Approved local PDF / Markdown / text documents] --> B[Extract text and chunk]
    B --> C[MiniLM sentence embeddings]
    C --> D[Persist local FAISS index + chunk metadata]
    Q[Question] --> P{Privacy screening}
    P -->|Sensitive pattern| X[Ask user to remove personal details]
    P -->|Pass| QE[Encode and normalise query]
    QE --> R[FAISS: up to 20 candidates]
    D --> R
    R --> CE[Cross-encoder reranks candidates]
    CE --> T[Keep up to 5 passages]
    T --> G{Evidence available?}
    G -->|No| F[Refer to support]
    G -->|Yes| M{Selected mode}
    M -->|Default| L[Inspect retrieved passages locally]
    M -->|Ollama| O[Local LLM: grounded prompt]
    M -->|Opt-in cloud; fictional corpus only| S[Redact question and context]
    S --> API[OpenAI API]
    O --> AR[Response]
    API --> AR
```

### Original design choices

| Component | Decision |
| --- | --- |
| Ingestion | Extract text from PDFs with pypdf; retain source information |
| Chunking | 400-word windows with 50-word overlap |
| Embeddings | Sentence Transformers: `all-MiniLM-L6-v2` |
| Vector search | L2-normalise embeddings; use exact inner-product search with FAISS IndexFlatIP |
| Reranking | Retrieve up to 20 candidates, score query/passage pairs with `ms-marco-MiniLM-L-6-v2`, select up to 5 |
| Generation | GPT-4.1 mini through the OpenAI API, with low-temperature grounded instructions; local inference explored separately |
| Privacy | Screen sensitive inputs before retrieval; redact question and context before external generation; no filename disclosure to model |
| Persistence | Store the vector index and corresponding text metadata so indexing is not repeated per request |

Bi-encoder retrieval searches an existing vector index cheaply. The cross-encoder evaluates query and passage together on the much smaller candidate set. This avoids exhaustively cross-encoding an entire corpus. Normalisation makes the inner product of vectors equivalent to cosine similarity.

The public reconstruction retains those choices, with token-aware chunking by default, JSON metadata instead of pickle, explicit cloud opt-in, local evidence inspection, a configurable relevance cutoff, and automated tests. The original 400/50-word configuration can still be selected for comparison.

## Run the project

### 1. Try the offline smoke demo (Python 3.10+)

No dependencies, credentials, downloads or external APIs are needed.

```bash
python -m rag_assistant.demo "How do I request deferral?"
python -m rag_assistant.demo "galaxy telescope"
python -m unittest discover -s tests -v
```

The smoke demo deliberately uses lexical search and prints fictional excerpts. It is **not** a semantic-retrieval benchmark or a generated answer. It exists so that a reviewer can exercise the corpus, privacy gate and no-match path with the standard library alone.

### 2. Build the real semantic index

From the repository root, use Python 3.10+ (3.12 recommended):

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python build_index.py
python chatbot.py --question "How do I request deferral?"
```

The first semantic run downloads pretrained model weights if they are not cached. Documents are processed locally; the default chatbot mode only displays retrieved evidence. Use models cached on your own machine if an offline environment is required.

PDFs, Markdown and plain text are supported by `python build_index.py --docs <directory>`. Use only material you have permission to process. Image-only PDFs need OCR first. Local index artifacts and private data must stay outside version control.

Optional settings:

```bash
python build_index.py --legacy-chunks --index-dir .local/legacy
python chatbot.py --index-dir .local/legacy
python chatbot.py --min-score 0 --question "What is the study load?"
```

The cutoff is a raw reranker score, not a calibrated probability. Zero is an illustrative starting value only; select a threshold against labelled examples.

### 3. Optional generation

**Local:** with Ollama installed and a compatible local model already available:

```bash
python chatbot.py --provider ollama --model phi3:mini
```

The client uses a fixed loopback endpoint. Actual performance depends on the local hardware and chosen model.

**Cloud demonstration:** set `OPENAI_API_KEY` in your own environment (do not put it in a source file), then explicitly opt in:

```bash
python chatbot.py --provider openai --allow-cloud --model gpt-4.1-mini
```

Cloud mode is restricted to passages from the bundled fictional sample corpus and intended only for fictional questions. The question and passages are redacted before submission. Regex screening is best-effort; it cannot guarantee anonymisation. Do not enter real personal, confidential or proprietary information. Hosted generation may incur cost.

## Evidence of engineering

- Independent research into embeddings, transformers, retrieval strategies, routing, query construction and grounding.
- Explicit separation of offline indexing from query-time retrieval and generation.
- Trade-off between a fast bi-encoder candidate search and a more expensive cross-encoder relevance stage.
- Local index artifacts, source metadata, input screening, redaction and output constraints.
- Dependency-free unit tests, mocked provider and semantic-adapter tests, and a local smoke demo.

The reconstruction's 23 tests passed without credentials or external services; the PDF test is skipped when pypdf is not installed. The pretrained-model/FAISS stack has since been run end to end with one local model on a [ten-question test](evals/README.md). It answered **9 of 10** made-up questions correctly, with the same result in ten repeats. The tenth fails every time because the privacy check mistakes "Learner Portal" for a person's name.

That is a quick check, not an accuracy figure: ten questions, one community-modified Gemma model, and three documents too short to test the search. Hosted generation has **not** been run.

## Repository layout

```text
build_index.py                 # semantic ingestion and index CLI
chatbot.py                     # retrieval and optional generation CLI
rag_assistant/
  core.py                      # chunking, privacy and evidence policy
  semantic.py                  # FAISS and pretrained encoder integration
  demo.py                      # dependency-free lexical smoke demo
sample_data/                   # entirely fictional Markdown references
tests/                         # standard-library tests and test doubles
evals/                         # ten-question answer test, run with Promptfoo
docs/
  research-and-decisions.md    # research topics and architecture trade-offs
  privacy.md                   # data boundaries and limitations
  evaluation.md                # checks, measured result and proposed evaluation
requirements.txt
.gitignore
```

## Further reading

- [Research and design decisions](docs/research-and-decisions.md)
- [Privacy and security boundaries](docs/privacy.md)
- [Evaluation and next steps](docs/evaluation.md)

This is an experimental learning prototype. It has not been deployed to students, security-audited, or demonstrated to deliver operational savings.
