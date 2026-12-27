# Research and design decisions

## Historical scope

The private project began in December 2025 as a self-directed learning exercise. The initial objective was an enrolment-support assistant grounded in a limited collection of reference documents. Research preceded implementation: first language-model fundamentals and prompting, then retrieval architectures and choices, then a design plan, annotated Python prototype and workflow documentation.

This is a retrospective summary prepared for the public portfolio on 27 December 2026. It is written from the original private research and conversations, not a verbatim reproduction of working notes. The public repository contains a reconstructed implementation and newly invented reference documents. No private notes, source documents or screenshots are included.

## Topics studied

| Area | Topics | Application to design |
| --- | --- | --- |
| LLM fundamentals | Tokenisation, vector representations, transformers, attention and autoregressive generation | Understand why a fluent answer need not be correct |
| Prompt engineering | System instructions, role and tone, structured outputs, few-shot examples, sampling and fallback | Define a constrained student-support task |
| Semantic retrieval | Chunking, embedding, vector similarity and top-k | Retrieve relevant supporting text |
| Query translation | Multi-query, reciprocal rank fusion, decomposition, step-back questions and HyDE | Explore improved recall for ambiguous questions |
| Routing and construction | Logical and semantic routing; metadata filters; structured queries | Explore selecting an appropriate source and scoping retrieval |
| Multi-representation | Proposition indexing, multi-vector retrieval, RAPTOR, ColBERT | Consider alternatives to a single vector per chunk |
| Retrieval correction | CRAG, Self-RAG, adaptive retrieval and grading | Consider relevance checks, feedback loops, grounding verification and bounded retries |
| Infrastructure | Object storage, event-driven indexing, queues, key-value storage, managed model endpoints | Consider how offline work and online queries could scale |

The advanced retrieval schemes and cloud infrastructure were investigated, not implemented in the original prototype. This is applied AI engineering research, not novel model training or original algorithm research.

## Deliberate choices in the first prototype

1. **Use a bounded source collection, not unrestricted web search.** It is better to refer an unsupported question to a person than allow a general model to invent a policy.
2. **Separate document ingestion and querying.** Reuse a persisted vector index to avoid unnecessary embedding work.
3. **Use a compact bi-encoder for first-pass retrieval and a cross-encoder for reranking.** The first stage is fast and broad; the second evaluates the query with each candidate in greater detail. Moving from 20 candidate passages to 5 selected passages reduces context size. This was a design choice, not an empirically proven optimum.
4. **Normalise vectors before exact inner-product retrieval.** This gives cosine-based ranking without a separate similarity calculation for every query.
5. **Treat privacy as an application concern rather than a prompt alone.** Screen the input, redact data before sending it to the generation provider, omit source filenames from prompts, and keep raw logging off.
6. **Investigate local generation.** Local inference was explored as a privacy and cost alternative to cloud generation, with a potential speed/quality trade-off. It was not established as a production deployment.

For a larger corpus, an approximate nearest-neighbour index, incremental ingestion, document-level access controls or hybrid lexical/dense retrieval could be investigated. The original choice of exact FAISS search is reasonable for a small local corpus, not necessarily a scalability optimum.

## Reconstruction vs original

| Original prototype (2025) | Public reconstruction (2026) |
| --- | --- |
| PDF extraction | PDF, Markdown and text extraction; page metadata |
| Fixed 400-word chunks, 50-word overlap | Preserved through `--legacy-chunks`; default uses tokenizer offsets within embedding input limit |
| Saved FAISS index plus pickle metadata | FAISS plus JSON and a consistency manifest |
| Top-20 dense retrieval and top-5 rerank | Same defaults, with invalid-index filtering and optional raw-score cutoff |
| OpenAI generation with privacy redaction | Local retrieval by default; optional local generation and explicit fictional-only cloud test mode |
| Grounded prompt and referral instructions | Same intention; stronger untrusted-context instruction and no-context referral |
| Annotated scripts and workflow notes | Reconstructed source, unit/mocked tests, smoke demo and public project documentation |

The original design used word chunks larger than the embedding model's default sequence limit. Overlong inputs can be truncated. The new default uses offset-based chunks of at most 220 model tokens, leaving room for special tokens; this is a conservative initial choice, not a calibrated optimum.

## References for learning

The original research used public prompting guides, an illustrated introduction to language models, and tutorials covering RAG from foundational to advanced techniques. These links provide further context without copying their material:

- [Sentence Transformers](https://www.sbert.net/)
- [MiniLM embedding model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
- [Cross-encoder model card](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2)
- [FAISS documentation](https://faiss.ai/)
- [pypdf documentation](https://pypdf.readthedocs.io/)
- [Ollama](https://ollama.com/)
- [OpenAI API documentation](https://platform.openai.com/docs/)
