# Judge Bias Report

## Quantified Bias Table

| Bias | Metric | Value | Interpretation |
|---|---|---:|---|
| Position bias | A wins when shown first | 22.0% | Expected around 50%; swap-and-average mitigates this. |
| Length bias | Longer answer wins | 86.5% | High values suggest verbosity preference. |

## Conclusion

The judge pipeline uses swapped ordering and final tie fallback when runs disagree. Length bias is monitored by comparing answer lengths against final winners.

## Mitigation Strategy

- Keep swap-and-average for every pairwise comparison.
- Normalize answer formatting before judging.
- Prefer rubric dimensions over generic preference prompts.
- Calibrate with human labels and inspect low-agreement cases.
