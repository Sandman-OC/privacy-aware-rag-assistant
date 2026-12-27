# Evaluation and limitations

## Demonstrated checks

Run `python -m unittest discover -s tests -v` on a clean checkout. The 22 tests in the public reconstruction cover:

- Chunk overlap, token offset slicing, invalid inputs, local document metadata and empty input.
- Candidate filtering, 20-to-5 ranking, optional abstention threshold, context budgets and prompt roles.
- Sensitive-input screening before retrieval, redaction of synthetic identifiers, no-context referral, explicit cloud opt-in, fictional-corpus restrictions and provider error handling.
- A deterministic lexical demonstration and a mocked semantic adapter that verifies candidate ordering and reranking.

No external model, hosted service, real user information or cloud charge is involved in those checks. Run `python -m rag_assistant.demo "How do I request deferral?"` to inspect a fictional reference; `python -m rag_assistant.demo "galaxy telescope"` demonstrates the no-match path.

The actual model downloads, FAISS numeric behaviour, model-based retrieval quality, local LLM latency and hosted responses were not measured in the public reconstruction environment. Mocked checks do not establish retrieval or generation accuracy.

## Suggested next evaluation

Create a labelled, fictional set of 50–100 questions, with reference passages, expected answer facts and expected refusal or referral behaviour. Include paraphrases, ambiguous questions, conflicting references, incomplete information, irrelevant enquiries and synthetic PII-like inputs.

| Measure | Meaning |
| --- | --- |
| Recall@20 | Fraction of labelled relevant evidence retrieved during the first stage |
| Recall@5 | Fraction retained after reranking |
| MRR | Reciprocal rank of the first relevant result, averaged across questions |
| Answer correctness | Fraction of answer facts that agree with the reference |
| Groundedness | Fraction of substantive answer claims supported by approved passages |
| Abstention precision/recall | Whether unsupported questions are referred rather than guessed |
| PII-screen recall/false positives | Performance on labelled synthetic sensitive and benign inputs |
| p50 / p95 latency | Retrieval, reranking and generation time measured separately |
| Token use / cost | Compare generation modes using only approved evaluation data |

Compare first-pass search to reranking, legacy word chunks to token-aware chunks, and different k/threshold settings. Use a held-out test set for the final comparison. Reranker scores are model-specific; do not interpret them as calibrated probabilities.

Candidate retrieval generally returns the closest available passages even if they are irrelevant. The reconstruction supports an optional raw-score threshold; it is deliberately uncalibrated until a labelled corpus is available. Without a cutoff, local results are for inspection and the generated answer relies on the evidence/referral instruction. Do not claim a measured reduction in hallucination, accuracy improvement or time savings until tested.
