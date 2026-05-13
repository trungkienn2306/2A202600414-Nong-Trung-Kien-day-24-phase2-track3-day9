# Validation Log

## Environment policy

- Run commands from repository root: `E:\LabAIThucChien\2A202600414-Nong-Trung-Kien-Day24`.
- Secrets are loaded from local `.env`; do not commit or paste secret values.
- `.env.example` documents required variable names only.
- Offline mode is deterministic and remains available for reproducible artifact generation.
- Final report artifacts were refreshed from live RAGAS, live judge, and live latency benchmark outputs.

## Artifact regeneration commands

```powershell
python scripts\generate_testset.py --size 50
python scripts\run_rag_answers.py --offline
python scripts\run_eval.py
python scripts\analyze_failures.py
python scripts\run_pairwise_judge.py
python scripts\run_absolute_scores.py --limit 30
python scripts\prepare_human_labels.py
python scripts\compute_kappa.py
python scripts\analyze_judge_bias.py
python scripts\run_pii_tests.py
python scripts\run_topic_tests.py
python scripts\run_adversarial_tests.py
python scripts\run_output_guard_tests.py
python scripts\run_latency_benchmark.py --n 100
python scripts\validate_submission.py
```

## Live-mode commands used for final artifacts

Run only when OpenAI-compatible credentials and optional Groq/Llama Guard credentials are ready:

```powershell
python scripts\run_rag_answers.py
python scripts\run_eval.py --live
python scripts\run_pairwise_judge.py --live
python scripts\run_absolute_scores.py --live
python scripts\analyze_judge_bias.py
python scripts\run_latency_benchmark.py --n 100 --live
python scripts\analyze_failures.py
```

Live artifact highlights:

- `phase-a/ragas_summary.json`: `mode=live_ragas`, 50 questions.
- `phase-b/pairwise_results.csv`: 50 rows, `mode=live_judge`.
- `phase-b/judge_bias_report.md`: position bias 22.0%, length bias 86.5%.
- `phase-c/latency_benchmark.csv`: 100 live requests + summary row.
- `phase-c/audit_log.jsonl`: 100 metadata-only audit records matching benchmark request IDs.

## Human-label workflow

`phase-b/human_labels.csv` is intentionally generated as a draft annotation file:

1. Open `phase-b/to_label.csv` to compare answer A/B.
2. Fill `human_winner` in `phase-b/human_labels.csv` with `A`, `B`, or `tie`.
3. Set `is_draft` to `false` for reviewed rows.
4. Run:

```powershell
python scripts\compute_kappa.py
```

Current `phase-b/kappa_results.json` status is `pending_human_labels`, so no misleading kappa score is reported before real human annotation.

## Final validation results

The final checks were run after refreshing live failure analysis and reports:

```text
python scripts\analyze_failures.py
Wrote failure_analysis.md

python -m pytest tests -q
.......                                                                  [100%]
7 passed in 2.53s

python -c "import yaml; yaml.safe_load(open('.github/workflows/eval-gate.yml', encoding='utf-8')); print('YAML OK')"
YAML OK

python scripts\validate_submission.py
Submission validation passed
```

## Submission validator coverage

`python scripts\validate_submission.py` verifies:

- Required files exist.
- Test set has at least 50 rows and required columns.
- RAG answers have at least 50 rows.
- Pairwise, absolute score, and draft human label artifacts meet row-count expectations.
- RAGAS summary contains all four required metrics.
- Phase C PII/output/topic/adversarial artifacts meet row/schema requirements.
- Latency benchmark uses redacted schema with `query_id`, not raw `query`.
- Latency benchmark and audit log do not contain the six benchmark raw prompts.
- Audit log has no forbidden prompt fields, including nested `input`, `sanitized_input`, `query`, `prompt`, or `input_digest`.
- Audit log request IDs exactly match latency benchmark request IDs with cardinality, excluding the summary row.

## Notes for final submission

- Do not submit `.env`.
- Submit `.env.example` only.
- Live artifacts are already generated for final reporting.
- If human labels are completed, rerun `compute_kappa.py` so `kappa_results.json` changes from pending to computed.
