# Privacy and security boundaries

## Data flow

- The repository contains exclusively fictional reference content, generic configuration and reconstructed code.
- The index and chunk metadata are stored locally, in a git-ignored directory by default. Metadata is not encrypted; treat the local files as sensitive if indexing sensitive material.
- Input screening checks patterns for likely names, email addresses, identifiers, phone-like values and personal-information labels. A detected query is rejected before retrieval or generation.
- The default mode performs local retrieval and displays evidence. It makes no hosted LLM call. A first run may fetch pretrained models; this is not a document upload.
- Local generation uses an Ollama endpoint fixed to loopback. Ensure the model and server are actually running on your own device.
- OpenAI requires explicit opt-in. The original reference corpus must be the fictional sample material checked against local bundled files, and the user must ask synthetic questions. No source filenames are included in generation prompts. The code applies best-effort redaction before sending a query and context.
- No interaction log is written. Provider errors are summarised rather than echoed. API credentials are read from the environment and must never be committed.

## Limits

This is a learning prototype, not a security product. Regular expressions can miss identifying details, especially addresses, unusual names, institution-specific identifiers and sensitive context that contains no obvious pattern. They may also block harmless queries. Redaction is not a substitute for organisational authorisation or a robust data loss prevention system.

A language model can ignore prompting constraints, reveal text, or hallucinate. The context is treated as untrusted data, but the prompt is not a security boundary. Production needs independently enforced access control, a threat model, audit and evaluation practices, data retention requirements, reviewed provider terms, and human escalation for uncertain or high-impact decisions.

The index consistency manifest detects mismatched index/metadata files but is not an authenticity mechanism. Do not load FAISS indexes from untrusted sources. The prototype uses JSON rather than pickle for metadata to avoid executing arbitrary pickle deserialisation.

## Safe publishing

Never commit local source documents, indexes, credentials, logs, private terms or real user interactions. Use fictional test cases; inspect each staged change and history before making any public release. The private research journal is not part of this repository.
