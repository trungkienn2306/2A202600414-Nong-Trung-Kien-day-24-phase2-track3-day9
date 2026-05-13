# Implementation Plan — Day24 Production RAG Evaluation & Guardrails

## 1. Confirmed requirements

- Work only inside `E:\LabAIThucChien\2A202600414-Nong-Trung-Kien-Day24`.
- Reuse and port relevant source code from `E:\LabAIThucChien\Day18-Track3-Production-RAG`.
- Do not make the Day24 submission depend on imports from the Day18 folder.
- Follow `datalab-output-lab24-student-edition.pdf.md` and target full rubric coverage.
- Use `.env` from the Day24 folder.
- Use an OpenAI-compatible client through the configured proxy.
- Add embedding model support with `text-embedding-3-small`.
- Use Groq/Llama Guard integration through environment variables; do not hardcode secrets.
- Draft `human_labels.csv` first so the user can review and edit later.
- Create a `report/` folder and final reports after implementation.

## 2. Sensitive configuration policy

The implementation will read secrets only from environment variables or `.env`.

Expected environment variables:

- `DEFAULT_MODEL`
- `DEFAULT_BASE_URL`
- `DEFAULT_API_KEY`
- `JUDGE_MODEL`
- `EMBEDDING_MODEL=text-embedding-3-small`
- `GROQ_API_KEY`
- `LLAMA_GUARD_MODEL`, optional, defaulting to a Groq-hosted Llama Guard model if available

No API key or token value should be written into source code, reports, prompts, README, or generated artifacts.

## 3. Target repository structure

```text
.
├── README.md
├── requirements.txt
├── prompts.md
├── implementation-plan.md
├── docker-compose.yml
├── data/
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── llm_client.py
│   ├── chunking.py
│   ├── retrieval.py
│   ├── reranking.py
│   ├── rag_pipeline.py
│   ├── ragas_eval.py
│   ├── judge.py
│   ├── metrics.py
│   └── io_utils.py
├── scripts/
├── tests/
├── phase-a/
├── phase-b/
├── phase-c/
├── phase-d/
├── .github/workflows/
├── demo/
└── report/
```

## 4. Phase 0 — Bootstrap Day24 project

1. Copy corpus and useful assets from Day18 into Day24 `data/`.
2. Create `requirements.txt` with pinned runtime dependencies.
3. Add `src/config.py` to load and validate `.env`.
4. Add `src/llm_client.py` with OpenAI-compatible raw client, LangChain chat wrapper, embedding wrapper, and Groq client helper.
5. Add basic tests for environment parsing, JSON parsing, guard utilities, and metric helpers.

Primary risk: package compatibility on Windows, especially RAGAS, Presidio, spaCy, and LangChain.

Mitigation: implement small smoke-testable units and fallback paths where the rubric allows it.

## 5. Phase 1 — Port Day18 RAG pipeline

Port and adapt:

- `m1_chunking.py` → `src/chunking.py`
- `m2_search.py` → `src/retrieval.py`
- `m3_rerank.py` → `src/reranking.py`
- `pipeline.py` → `src/rag_pipeline.py`
- `m4_eval.py` → `src/ragas_eval.py`

Implementation decisions:

- Use target-relative paths only.
- Use proxy-compatible LLM calls.
- Use `text-embedding-3-small` via proxy for embeddings.
- Keep a local embedding fallback only for development robustness, clearly documented if used.
- Provide baseline and improved RAG answer paths for judge comparison.

## 6. Phase A — RAGAS Evaluation, 30 points

Artifacts:

- `phase-a/testset_v1.csv`
- `phase-a/testset_review_notes.md`
- `phase-a/rag_answers.csv`
- `phase-a/ragas_results.csv`
- `phase-a/ragas_summary.json`
- `phase-a/failure_analysis.md`
- `.github/workflows/eval-gate.yml`
- `scripts/run_eval.py`

Steps:

1. Generate at least 50 test rows with columns `question`, `ground_truth`, `contexts`, and `evolution_type`.
2. Enforce distribution: 50% simple, 25% reasoning, 25% multi-context.
3. Manually review at least 10 questions and modify at least one question; document this in review notes.
4. Run RAG answers for all 50 questions.
5. Run RAGAS metrics: `faithfulness`, `answer_relevancy`, `context_precision`, `context_recall`.
6. Save per-row CSV and aggregate JSON.
7. Build failure analysis for bottom 10 questions with at least 2 clusters and technical fixes.
8. Add CI eval gate with threshold failure exit code and artifact upload.

## 7. Phase B — LLM-as-Judge & Calibration, 25 points

Artifacts:

- `phase-b/pairwise_results.csv`
- `phase-b/absolute_scores.csv`
- `phase-b/to_label.csv`
- `phase-b/human_labels.csv`
- `phase-b/kappa_analysis.py`
- `phase-b/kappa_results.json`
- `phase-b/judge_bias_report.md`

Steps:

1. Run pairwise judge on at least 30 questions.
2. Compare baseline RAG vs improved RAG.
3. Use swap-and-average to reduce position bias.
4. Parse judge JSON robustly with markdown-fence stripping, substring extraction, schema validation, and safe tie fallback.
5. Run absolute scoring with `accuracy`, `relevance`, `conciseness`, and `helpfulness`.
6. Draft 10 human labels for user review and editing.
7. Compute Cohen’s kappa against judge decisions.
8. Write interpretation and root-cause analysis if kappa is below 0.6.
9. Quantify at least two biases, such as position bias and length bias, with a table or chart.

## 8. Phase C — Guardrails Stack, 35 points

Artifacts:

- `phase-c/input_guard.py`
- `phase-c/topic_guard.py`
- `phase-c/output_guard.py`
- `phase-c/full_pipeline.py`
- `phase-c/pii_test_results.csv`
- `phase-c/topic_test_results.csv`
- `phase-c/adversarial_test_results.csv`
- `phase-c/output_guard_test_results.csv`
- `phase-c/latency_benchmark.csv`
- `phase-c/audit_log.jsonl`

Steps:

1. Implement PII redaction with Presidio plus Vietnamese regex for phone, CCCD, tax code, email, and related identifiers.
2. Test 10 PII inputs, including empty, long, and multilingual inputs.
3. Measure detection rate and P95 latency.
4. Implement topic scope validator for personal data protection, privacy law, tax/BCTC, and the corpus domain.
5. Test 20 topic inputs: 10 on-topic and 10 off-topic.
6. Implement adversarial detector and test 20 jailbreak/prompt-injection inputs plus legitimate false-positive checks.
7. Implement output guard with Llama Guard through Groq when `GROQ_API_KEY` is configured.
8. Test 10 unsafe and 10 safe outputs.
9. Build full pipeline: L1 input guards, L2 RAG, L3 output guard, L4 async audit log.
10. Benchmark at least 100 requests and report P50/P95/P99 plus overhead vs baseline.

## 9. Phase D — Blueprint Document, 10 points

Artifact:

- `phase-d/blueprint.md`

Required content:

1. Five or more production SLOs with alert thresholds.
2. Mermaid architecture diagram.
3. At least three incident alert playbooks.
4. Monthly cost analysis using observed or estimated call counts.

## 10. Final documentation and report

Artifacts:

- `README.md`
- `prompts.md`
- `report/final_report.md`
- `report/score_mapping.md`
- `report/validation_log.md`
- `demo/demo_notes.md`

README must include:

- Setup instructions.
- Proxy configuration explanation.
- Phase A/B/C/D results summary.
- Total evaluation cost or cost estimate.
- Observations for metrics below threshold.
- Commands to reproduce core artifacts.

`score_mapping.md` must map every rubric criterion to concrete files.

## 11. Validation commands

Run from the Day24 folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pytest tests -q
python scripts\generate_testset.py --size 50
python scripts\run_rag_answers.py --input phase-a\testset_v1.csv
python scripts\run_eval.py --input phase-a\rag_answers.csv
python scripts\analyze_failures.py
python scripts\run_pairwise_judge.py --limit 30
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

## 12. Implementation order

1. Bootstrap directories, dependencies, config, and client factory.
2. Port RAG components from Day18.
3. Add unit tests for core non-network logic.
4. Implement Phase A generation, RAG answers, RAGAS eval, failure analysis, and CI gate.
5. Implement Phase B judge, absolute scoring, label draft, kappa, and bias report.
6. Implement Phase C guardrails and full pipeline benchmark.
7. Implement Phase D blueprint.
8. Write README, prompts, demo notes, and report files.
9. Run smoke tests and final validation.
10. Use code review agent after modifications and fix critical/high findings.
