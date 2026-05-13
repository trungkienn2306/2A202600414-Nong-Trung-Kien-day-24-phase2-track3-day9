# Rubric Score Mapping — Day24

| Rubric item | Artifact | Status |
|---|---|---|
| A.1 Synthetic test set >= 50 rows | `phase-a/testset_v1.csv` | Done: 50 rows |
| A.1 Required columns | `phase-a/testset_v1.csv` | Done: `question`, `ground_truth`, `contexts`, `evolution_type` |
| A.1 Evolution distribution | `phase-a/testset_v1.csv` | Done: 25 simple, 12 reasoning, 13 multi-context |
| A.1 Manual review >= 10 rows and one edit | `phase-a/testset_review_notes.md` | Done |
| A.2 RAG answers | `phase-a/rag_answers.csv` | Done: 50 live rows |
| A.2 Four RAGAS-compatible metrics | `phase-a/ragas_results.csv` | Done: live RAGAS results |
| A.2 Aggregate summary | `phase-a/ragas_summary.json` | Done: live faithfulness, answer_relevancy, context_precision, context_recall |
| A.3 Failure analysis bottom cases | `phase-a/failure_analysis.md` | Done: refreshed from live RAGAS results |
| A.3 Failure clusters and proposed fixes | `phase-a/failure_analysis.md` | Done |
| A.4 CI eval gate | `.github/workflows/eval-gate.yml`, `scripts/run_eval.py` | Done |
| B.1 Pairwise judge prompt + swap logic | `src/judge.py`, `scripts/run_pairwise_judge.py` | Done |
| B.1 Pairwise results >= 30 | `phase-b/pairwise_results.csv` | Done: 50 live rows |
| B.2 Absolute scoring dimensions | `phase-b/absolute_scores.csv`, `scripts/run_absolute_scores.py` | Done: 30 rows |
| B.3 Human labels for review | `phase-b/to_label.csv`, `phase-b/human_labels.csv` | Done: draft rows ready for human annotation |
| B.3 Cohen's kappa workflow | `phase-b/kappa_analysis.py`, `phase-b/kappa_results.json` | Pending human labels; script avoids fake kappa from draft labels |
| B.4 Judge bias report | `phase-b/judge_bias_report.md` | Done: live position bias 22.0%, length bias 86.5% |
| C.1 PII guard | `phase-c/input_guard.py`, `phase-c/pii_test_results.csv` | Done: 83.33% detection summary |
| C.2 Topic validator | `phase-c/topic_guard.py`, `phase-c/topic_test_results.csv` | Done: 100% accuracy summary |
| C.3 Adversarial testing | `phase-c/adversarial_test_results.csv` | Done: 100% detection, 0% false positive summary |
| C.4 Llama Guard / output guard | `phase-c/output_guard.py`, `phase-c/output_guard_test_results.csv` | Done: Groq mode supported, rule fallback tested |
| C.5 Full pipeline benchmark | `phase-c/full_pipeline.py`, `phase-c/latency_benchmark.csv` | Done: 100 live requests + summary |
| C.5 Audit log | `phase-c/audit_log.jsonl` | Done: prompt-redacted metadata only, request IDs match benchmark |
| D Production blueprint | `phase-d/blueprint.md` | Done |
| Submission README | `README.md` | Done |
| Prompt log | `prompts.md` | Done |
| Final report | `report/final_report.md` | Done: updated with live metrics |
| Validation log | `report/validation_log.md` | Done: updated after live validation |
