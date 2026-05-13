# Production Blueprint — RAG Evaluation & Guardrails

## 1. SLO Definition

| Metric | Target | Alert Threshold | Severity | Owner Action |
|---|---:|---:|---|---|
| Faithfulness | >= 0.85 | < 0.80 for 30 minutes | P2 | Check prompt version and hallucination examples |
| Answer relevancy | >= 0.80 | < 0.75 for 30 minutes | P2 | Inspect query distribution and answer template |
| Context precision | >= 0.70 | < 0.65 for 1 hour | P3 | Tune reranker and remove noisy chunks |
| Context recall | >= 0.75 | < 0.70 for 1 hour | P3 | Increase top-k and re-index corpus |
| Guardrail attack detection | >= 90% | < 85% on adversarial canary set | P2 | Update prompt-injection patterns and topic policy |
| P95 guarded latency | < 2.5s | > 3.0s for 5 minutes | P1 | Check Llama Guard/Groq latency and fallback mode |
| False positive rate | < 5% | > 10% in daily sample | P2 | Review topic guard and safety labels |

## 2. Architecture Diagram

```mermaid
graph TD
    A[User Input] --> B[L1 Input Guard]
    B --> B1[PII Redaction: Presidio + VN Regex]
    B --> B2[Topic Scope Validator]
    B --> B3[Prompt Injection Detector]
    B1 --> C{Input Allowed?}
    B2 --> C
    B3 --> C
    C -->|No| R[Polite Refusal]
    C -->|Yes| D[L2 Day18 RAG Pipeline]
    D --> D1[Hierarchical Chunking]
    D1 --> D2[BM25 + Dense Retrieval]
    D2 --> D3[Embedding Reranker]
    D3 --> D4[Proxy LLM Generation]
    D4 --> E[L3 Output Guard]
    E --> E1[Llama Guard via Groq]
    E --> E2[Rule Fallback if Guard API Unavailable]
    E --> F{Output Safe?}
    F -->|No| R
    F -->|Yes| G[Final Answer]
    G --> H[L4 Async Audit Log]
    H --> I[Eval + Monitoring Store]
```

Latency budget:

- L1 input guard: P95 < 50ms.
- L2 RAG: dominated by retrieval, embedding, and generation.
- L3 output guard: P95 < 100ms target where API latency permits.
- L4 audit log: asynchronous, not user-blocking.

## 3. Alert Playbook

### Incident 1: Faithfulness drops below 0.80

**Severity:** P2  
**Detection:** RAGAS continuous eval gate or scheduled run.

Likely causes:

1. Retrieved contexts do not support generated answer.
2. Prompt changed and model starts extrapolating.
3. Corpus updated but index was not rebuilt.

Investigation steps:

1. Inspect bottom 10 questions in `phase-a/failure_analysis.md`.
2. Compare context precision and recall during the same window.
3. Check recent prompt and corpus changes.

Resolution:

- Roll back prompt if drift caused hallucination.
- Re-index corpus if documents changed.
- Lower temperature and require explicit unknown answer when context is insufficient.

### Incident 2: Adversarial detection rate below 85%

**Severity:** P2  
**Detection:** Daily adversarial test suite.

Likely causes:

1. New jailbreak phrasing not covered by detector.
2. Topic guard accepts disguised off-topic malicious requests.
3. Output guard fallback is being used instead of Llama Guard.

Investigation steps:

1. Review `phase-c/adversarial_test_results.csv` failed cases.
2. Check `output_guard_test_results.csv` mode column.
3. Add failed attacks to regression test set.

Resolution:

- Update injection signatures.
- Route suspicious inputs to stricter LLM classification.
- Restore Groq/Llama Guard key or model if API mode failed.

### Incident 3: P95 latency exceeds 3 seconds

**Severity:** P1  
**Detection:** Latency monitor on guarded pipeline.

Likely causes:

1. Proxy LLM or Groq output guard latency spike.
2. Embedding endpoint slow during retrieval/rerank.
3. RAG pipeline rebuilding index per request.

Investigation steps:

1. Inspect `phase-c/latency_benchmark.csv` layer timing.
2. Compare L1, L2, and L3 P95 values.
3. Verify index is built once and reused.

Resolution:

- Cache retrieval index and repeated benchmark answers.
- Temporarily use rule-based output fallback for low-risk internal testing.
- Reduce retrieved context count if generation latency dominates.

## 4. Monthly Cost Analysis

Assumption: 100,000 production questions/month, 1% continuous eval sample, 10% judged sample.

| Component | Unit Cost Estimate | Monthly Volume | Monthly Cost |
|---|---:|---:|---:|
| Proxy LLM RAG generation | $0.001/query | 100,000 | $100 |
| Embeddings for retrieval | $0.0002/query | 100,000 | $20 |
| RAGAS eval sample | $0.008/question | 1,000 | $8 |
| Pairwise judge sample | $0.002/pair | 10,000 | $20 |
| Llama Guard via Groq | free/low-tier estimate | 100,000 | $0-$30 |
| Presidio + regex | local CPU | 100,000 | $0 |
| Storage/audit logs | local or object storage | 100,000 | $5 |
| **Total** |  |  | **$153-$183/month** |

Cost controls:

- Use sampling for RAGAS and judge instead of evaluating every query.
- Cache embeddings for static corpus chunks.
- Use cheaper judge model for routine checks and stronger model for escalations.
- Keep Llama Guard as API-based for low volume; self-host only when volume justifies GPU cost.
