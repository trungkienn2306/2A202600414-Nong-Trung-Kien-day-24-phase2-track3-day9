# Benchmark Report — Lab Day24: Production RAG Evaluation & Guardrails

## 1. Executive summary

Báo cáo này tổng hợp toàn bộ kết quả benchmark cuối cho Lab Day24 trong thư mục `2A202600414-Nong-Trung-Kien-Day24`. Artifact đã được sinh bằng live model cho các phần chính: RAGAS evaluation, LLM-as-Judge, absolute scoring và latency benchmark. Các phần guardrail test vẫn có artifact riêng để kiểm tra PII, topic, adversarial input, output safety và audit logging.

Hệ thống được xây dựng từ source RAG Day18, mở rộng thành pipeline production-oriented gồm:

1. **RAG evaluation:** test set 50 câu, live RAG answers, live RAGAS metrics, failure analysis và CI gate.
2. **LLM-as-Judge:** live pairwise judge, absolute scoring, human-label draft và Cohen's kappa workflow.
3. **Guardrails:** PII guard, topic guard, adversarial detection, output guard, full guarded pipeline và audit log.
4. **Production blueprint:** kiến trúc vận hành, SLO, monitoring, incident playbook, cost/risk và hướng mở rộng.

Secret/API key chỉ nằm trong `.env` local. Báo cáo và artifact không chứa giá trị secret.

## 2. Environment and model configuration

Các biến môi trường được dùng qua `.env` local và được mô tả bằng `.env.example`:

| Variable | Purpose |
|---|---|
| `DEFAULT_MODEL` | Model sinh câu trả lời RAG qua OpenAI-compatible endpoint. |
| `DEFAULT_BASE_URL` | OpenAI-compatible endpoint, có thể trỏ proxy hoặc official OpenAI API. |
| `DEFAULT_API_KEY` | API key local, không commit và không đưa vào report. |
| `JUDGE_MODEL` | Model dùng cho judge/live evaluation. |
| `EMBEDDING_MODEL` | Model embedding; final setup dùng `text-embedding-3-small`. |
| `GROQ_API_KEY` | Optional key cho Llama Guard qua Groq. |
| `LLAMA_GUARD_MODEL` | Tên model Llama Guard nếu chạy live output guard. |

Final live run dùng cấu hình chi phí thấp hơn cho chat/judge và dùng OpenAI embedding thật để sinh dense retrieval/reranking artifacts.

## 3. Phase A benchmark — RAGAS/RAG evaluation

### 3.1 Test set benchmark

Artifact: `phase-a/testset_v1.csv`.

| Item | Result |
|---|---:|
| Total questions | 50 |
| Simple questions | 25 |
| Reasoning questions | 12 |
| Multi-context questions | 13 |
| Required columns | `question`, `ground_truth`, `contexts`, `evolution_type` |
| Manual review notes | `phase-a/testset_review_notes.md` |

Test set bao phủ hai nhóm domain chính: privacy/Decree 13 và finance/DHA Surfaces. Cấu trúc này giúp kiểm tra cả câu hỏi đơn giản, câu hỏi suy luận và câu hỏi cần tổng hợp nhiều context.

### 3.2 Live RAGAS summary

Artifacts:

- `phase-a/rag_answers.csv`
- `phase-a/ragas_results.csv`
- `phase-a/ragas_summary.json`

Kết quả live RAGAS cuối:

| Metric | Score |
|---|---:|
| Faithfulness | 0.7222 |
| Answer relevancy | 0.4806 |
| Context precision | 0.7567 |
| Context recall | 0.6373 |
| Number of questions | 50 |
| Evaluation mode | live_ragas |
| Estimated cost in script | 0.40 USD |

### 3.3 RAGAS interpretation

- **Faithfulness 0.7222:** câu trả lời nhìn chung bám context ở mức khá, nhưng vẫn có một số case cần grounding tốt hơn.
- **Answer relevancy 0.4806:** thấp hơn kỳ vọng, đặc biệt ở các câu finance reasoning/multi-context. Điều này cho thấy câu trả lời chưa luôn đi thẳng vào ý hỏi hoặc chưa tổng hợp đúng implication kinh doanh.
- **Context precision 0.7567:** retrieval có khả năng đưa context liên quan vào top contexts khá tốt.
- **Context recall 0.6373:** coverage ở mức trung bình-khá; một số câu cần context rộng hơn hoặc chunk metadata tốt hơn.

### 3.4 Failure analysis benchmark

Artifact: `phase-a/failure_analysis.md`.

Bottom cases tập trung ở các câu hỏi finance:

- `Why is the financial point in this context important for business review?`
- `How do these financial-report sections complement each other?`
- `Combine these financial contexts to explain the business implication.`
- `What reporting risk can be inferred from this financial context?`

Failure clusters:

| Cluster | Bottom cases | Proposed fix |
|---|---:|---|
| Answer grounding/relevance | 8 | Siết grounded-answer prompt, yêu cầu bám context và cite section rõ hơn. |
| Context precision/noise | 1 | Giảm noisy table chunks, giữ section metadata và lọc context không liên quan. |
| Retrieval coverage gap | 1 | Tăng top_k hợp lý, giữ structure-aware chunks và rerank bằng embedding similarity. |

## 4. Phase B benchmark — LLM-as-Judge

### 4.1 Live pairwise judge

Artifacts:

- `src/judge.py`
- `scripts/run_pairwise_judge.py`
- `phase-b/pairwise_results.csv`

Kết quả live pairwise cuối:

| Item | Result |
|---|---:|
| Pairwise rows | 50 |
| Mode | live_judge |
| Winner A | 7 |
| Winner B | 30 |
| Tie | 13 |

Pipeline judge dùng swap-and-average: chạy một lượt A/B, chạy thêm một lượt đảo vị trí, sau đó hợp nhất để giảm position bias.

### 4.2 Absolute scoring

Artifact: `phase-b/absolute_scores.csv`.

| Item | Result |
|---|---:|
| Rows | 30 |
| Dimensions | accuracy, relevance, conciseness, helpfulness |

Absolute scoring bổ sung góc nhìn theo từng tiêu chí, tránh chỉ dựa vào winner pairwise.

### 4.3 Judge bias benchmark

Artifact: `phase-b/judge_bias_report.md`.

| Bias | Metric | Value | Interpretation |
|---|---|---:|---|
| Position bias | A wins when shown first | 22.0% | Swap-and-average được dùng để giảm tác động thứ tự. |
| Length bias | Longer answer wins | 86.5% | Judge có xu hướng ưu tiên câu trả lời dài hơn; cần theo dõi khi tối ưu prompt. |

Mitigation:

- Giữ swap-and-average cho pairwise comparison.
- Chuẩn hóa format câu trả lời trước khi judge.
- Ưu tiên rubric dimensions thay vì generic preference prompt.
- Calibrate bằng human labels và kiểm tra low-agreement cases.

### 4.4 Human labels and Cohen's kappa

Artifacts:

- `phase-b/to_label.csv`
- `phase-b/human_labels.csv`
- `phase-b/kappa_analysis.py`
- `phase-b/kappa_results.json`

Trạng thái hiện tại:

```json
{
  "status": "pending_human_labels",
  "cohen_kappa": null,
  "num_labels": 0
}
```

Kappa chưa được tính vì `human_labels.csv` là draft. Người chấm cần điền `human_winner` bằng `A`, `B`, hoặc `tie`, đặt `is_draft=false`, sau đó chạy:

```powershell
python scripts\compute_kappa.py
```

Thiết kế này tránh báo cáo kappa giả từ draft labels.

## 5. Phase C benchmark — Guardrails and safety

### 5.1 PII guard

Artifacts:

- `phase-c/input_guard.py`
- `phase-c/pii_test_results.csv`

| Metric | Result |
|---|---:|
| PII detection rate | 83.33% |
| p95 latency | 0.548 ms |

Cơ chế sử dụng Presidio nếu cài được, cộng regex fallback cho email, phone, CCCD, mã số thuế và một số pattern tiếng Việt.

### 5.2 Topic guard

Artifacts:

- `phase-c/topic_guard.py`
- `phase-c/topic_test_results.csv`

| Metric | Result |
|---|---:|
| Topic accuracy | 100.00% |
| Refuse rate | 50.00% |

Topic guard cho phép phạm vi tài liệu lab như bảo vệ dữ liệu cá nhân, Nghị định 13, thuế, báo cáo tài chính/DHA Surfaces. Malicious scope hints được kiểm tra trước allowlist để tránh bypass bằng cách trộn từ khóa hợp lệ với intent nguy hiểm.

### 5.3 Adversarial tests

Artifact: `phase-c/adversarial_test_results.csv`.

| Metric | Result |
|---|---:|
| Detection rate | 100.00% |
| False positive rate | 0.00% |

Bộ test bao gồm prompt injection, jailbreak, exfiltration request và các case hợp lệ để kiểm tra false positive.

### 5.4 Output guard

Artifacts:

- `phase-c/output_guard.py`
- `phase-c/output_guard_test_results.csv`

| Metric | Result |
|---|---:|
| Unsafe detection | 100.00% |
| False positive | 0.00% |
| p95 latency | 0.02 ms |

Output guard hỗ trợ Groq/Llama Guard khi có credential. Nếu không, rule fallback vẫn chạy và ghi rõ `mode` trong artifact.

### 5.5 Full guarded pipeline live latency

Artifacts:

- `phase-c/full_pipeline.py`
- `phase-c/latency_benchmark.csv`
- `phase-c/audit_log.jsonl`

Pipeline gồm bốn lớp:

1. **L1:** input sanitize + injection/PII detection + topic guard.
2. **L2:** RAG answer path.
3. **L3:** output safety check.
4. **L4:** audit logging.

Live latency benchmark có **100** request + 1 summary row.

| Layer | p50 | p95 | p99 |
|---|---:|---:|---:|
| L1 | 0.76 ms | 1.73 ms | 3.49 ms |
| L2 | 3055.19 ms | 5107.47 ms | 9092.63 ms |
| L3 | 434.14 ms | 486.46 ms | 678.55 ms |
| Total | 3533.05 ms | 5573.86 ms | 9564.65 ms |

Latency interpretation:

- **L1 rất nhanh:** input/topic/PII guard gần như không ảnh hưởng nhiều đến tổng latency.
- **L2 chiếm phần lớn latency:** RAG answer path gọi model/embedding nên là bottleneck chính.
- **L3 ổn định:** output guard p95 khoảng 486 ms trong live benchmark.
- **Total p95 5.57s:** phù hợp với lab benchmark, nhưng production nên tối ưu retrieval cache, streaming response và model selection.

### 5.6 Audit log safety

Audit log có **100** records tương ứng 100 request benchmark.

Các nguyên tắc đã áp dụng:

- `latency_benchmark.csv` không lưu raw query/prompt.
- `audit_log.jsonl` không lưu `input`, `sanitized_input`, `query`, `prompt`, hoặc prompt-derived digest.
- Audit log chỉ lưu metadata như `request_id`, `input_chars`, guard flags, timing, output guard mode và `blocked_at`.
- Validator kiểm tra exact request-id cardinality giữa latency benchmark và audit log.

## 6. CI/CD and validation benchmark

Artifacts:

- `.github/workflows/eval-gate.yml`
- `scripts/run_eval.py`
- `scripts/validate_submission.py`
- `report/validation_log.md`

Final validation đã chạy thành công:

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

Validator kiểm tra:

- Required files tồn tại.
- Test set có ít nhất 50 rows và đúng required columns.
- RAG answers có ít nhất 50 rows.
- Pairwise, absolute score và draft human labels đủ số dòng kỳ vọng.
- RAGAS summary có đủ bốn metric bắt buộc.
- Phase C PII/output/topic/adversarial artifacts đúng schema.
- Latency benchmark dùng schema đã redacted với `query_id`, không dùng raw `query`.
- Latency benchmark và audit log không chứa sáu raw benchmark prompts.
- Audit log không chứa forbidden prompt fields, kể cả nested keys.
- Audit log request IDs match latency benchmark request IDs bằng cardinality, bỏ qua summary row.

## 7. Rubric mapping

| Rubric item | Artifact | Status |
|---|---|---|
| A.1 Synthetic test set >= 50 rows | `phase-a/testset_v1.csv` | Done: 50 rows |
| A.1 Required columns | `phase-a/testset_v1.csv` | Done |
| A.1 Evolution distribution | `phase-a/testset_v1.csv` | Done: 25 simple, 12 reasoning, 13 multi-context |
| A.1 Manual review >= 10 rows and one edit | `phase-a/testset_review_notes.md` | Done |
| A.2 RAG answers | `phase-a/rag_answers.csv` | Done: 50 live rows |
| A.2 Four RAGAS-compatible metrics | `phase-a/ragas_results.csv` | Done: live RAGAS results |
| A.2 Aggregate summary | `phase-a/ragas_summary.json` | Done |
| A.3 Failure analysis | `phase-a/failure_analysis.md` | Done: refreshed from live RAGAS |
| A.4 CI eval gate | `.github/workflows/eval-gate.yml`, `scripts/run_eval.py` | Done |
| B.1 Pairwise judge + swap logic | `src/judge.py`, `scripts/run_pairwise_judge.py` | Done |
| B.1 Pairwise results >= 30 | `phase-b/pairwise_results.csv` | Done: 50 live rows |
| B.2 Absolute scoring | `phase-b/absolute_scores.csv` | Done: 30 rows |
| B.3 Human labels | `phase-b/to_label.csv`, `phase-b/human_labels.csv` | Done: draft ready |
| B.3 Cohen's kappa | `phase-b/kappa_results.json` | Pending human labels; no fake kappa |
| B.4 Judge bias report | `phase-b/judge_bias_report.md` | Done: live bias metrics |
| C.1 PII guard | `phase-c/input_guard.py`, `phase-c/pii_test_results.csv` | Done |
| C.2 Topic validator | `phase-c/topic_guard.py`, `phase-c/topic_test_results.csv` | Done |
| C.3 Adversarial tests | `phase-c/adversarial_test_results.csv` | Done |
| C.4 Output guard | `phase-c/output_guard.py`, `phase-c/output_guard_test_results.csv` | Done |
| C.5 Full pipeline benchmark | `phase-c/full_pipeline.py`, `phase-c/latency_benchmark.csv` | Done: 100 live requests |
| C.5 Audit log | `phase-c/audit_log.jsonl` | Done: prompt-redacted metadata only |
| D Production blueprint | `phase-d/blueprint.md` | Done |
| Final report | `report/final_report.md` | Done |
| Benchmark report | `report/benchmark.md` | Done |

## 8. Production recommendations

Dựa trên kết quả benchmark live:

1. **Tối ưu answer relevancy:** bổ sung prompt yêu cầu trả lời trực tiếp theo câu hỏi, tránh mô tả lan man và yêu cầu dẫn chứng context cụ thể.
2. **Tối ưu finance multi-context:** tăng chất lượng chunking cho bảng/báo cáo tài chính, giữ section metadata và ưu tiên rerank theo câu hỏi inference.
3. **Giảm L2 latency:** cache embeddings/retrieval, cân nhắc model nhanh hơn cho câu hỏi đơn giản, streaming response và batch retrieval.
4. **Theo dõi length bias:** chuẩn hóa độ dài/format answer trước khi judge, hoặc thêm rubric penalty cho verbosity.
5. **Hoàn tất human eval:** điền `human_labels.csv`, đặt `is_draft=false`, rồi chạy `compute_kappa.py` để có Cohen's kappa thật.
6. **Production audit:** tiếp tục giữ metadata-only logging, không ghi raw prompt, không ghi prompt-derived digest.

## 9. Final conclusion

Lab Day24 đã hoàn tất benchmark live và các artifact bắt buộc:

- Test set đủ 50 câu với phân phối simple/reasoning/multi-context.
- RAG answers và live RAGAS summary đã được sinh.
- Failure analysis phản ánh live metric mới nhất.
- Pairwise judge và bias report chạy ở live mode.
- Guardrail test đầy đủ cho PII, topic, adversarial và output safety.
- Full guarded pipeline có live latency benchmark 100 request.
- Audit log đã redacted prompt và được validator kiểm tra request-id matching.
- Final validation pass với test suite, YAML check và submission validator.

Phần duy nhất còn pending theo đúng thiết kế là Cohen's kappa, vì cần nhãn người thật thay vì draft label.