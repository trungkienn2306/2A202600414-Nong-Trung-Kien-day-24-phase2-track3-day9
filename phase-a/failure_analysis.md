# Failure Cluster Analysis

## Bottom 10 Questions

| # | Question | F | AR | CP | CR | Avg |
|---|---|---:|---:|---:|---:|---:|
| 1 | Why is the financial point in this context important for business review? | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 2 | Why is the financial point in this context important for business review? | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 3 | How do these financial-report sections complement each other? | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 4 | How do these financial-report sections complement each other? | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 5 | Combine these financial contexts to explain the business implication. | 0.56 | 0.34 | 0.00 | 0.00 | 0.22 |
| 6 | What reporting risk can be inferred from this financial context? | 0.00 | 0.00 | 0.33 | 0.57 | 0.23 |
| 7 | What reporting risk can be inferred from this financial context? | 0.00 | 0.00 | 0.33 | 0.71 | 0.26 |
| 8 | Combine these financial contexts to explain the business implication. | 0.56 | 0.33 | 0.33 | 0.00 | 0.31 |
| 9 | Compare the financial-reporting points across these DHA Surfaces contexts. | 0.00 | 0.00 | 1.00 | 0.71 | 0.43 |
| 10 | What should an analyst notice when applying this financial-reporting context? | 1.00 | 0.00 | 1.00 | 0.00 | 0.50 |

## Clusters Identified

### Answer grounding/relevance

**Pattern:** 8 bottom questions share this failure mode.

**Examples:**
- Why is the financial point in this context important for business review?
- Why is the financial point in this context important for business review?
- How do these financial-report sections complement each other?

**Proposed technical fix:** Tighten grounded-answer prompt, lower temperature, and cite retrieved sections in the answer.

### Context precision/noise

**Pattern:** 1 bottom questions share this failure mode.

**Examples:**
- Combine these financial contexts to explain the business implication.

**Proposed technical fix:** Reduce noisy table chunks, preserve section metadata, and filter irrelevant contexts before generation.

### Retrieval coverage gap

**Pattern:** 1 bottom questions share this failure mode.

**Examples:**
- Combine these financial contexts to explain the business implication.

**Proposed technical fix:** Increase top_k, use structure-aware chunks, and rerank with embedding similarity.
