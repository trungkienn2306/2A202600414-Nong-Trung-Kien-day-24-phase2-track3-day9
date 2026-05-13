# Báo cáo cuối — Lab Day24: Production RAG Evaluation & Guardrails

## 1. Tóm tắt triển khai

Bài lab Day24 được triển khai trong thư mục `2A202600414-Nong-Trung-Kien-Day24`, tái sử dụng kiến trúc RAG từ Day18 và mở rộng thành pipeline đánh giá/safety gần production. Hệ thống bao gồm bốn phần chính:

1. **Phase A — RAGAS/RAG evaluation:** tạo test set, sinh câu trả lời RAG, tính metric live RAGAS, phân tích lỗi và cấu hình CI gate.
2. **Phase B — LLM-as-Judge:** pairwise comparison live, absolute scoring, human-label workflow, kappa pending cho nhãn thật, và bias report.
3. **Phase C — Guardrails:** PII guard, topic guard, adversarial/prompt-injection tests, output guard, full guarded pipeline, latency benchmark live và audit log không lưu prompt thô.
4. **Phase D — Production blueprint:** kiến trúc vận hành, SLO, monitoring, playbook sự cố, chi phí và hướng mở rộng.

Dự án dùng `.env` tại máy local và `.env.example` cho template cấu hình. Không đưa API key, Groq key hoặc secret vào source/report/artifact.

## 2. Cấu hình mô hình

Các biến môi trường chính:

- `DEFAULT_MODEL`: model sinh câu trả lời qua OpenAI-compatible endpoint; live run dùng model chi phí thấp hơn.
- `DEFAULT_BASE_URL`: endpoint OpenAI-compatible, có thể trỏ proxy hoặc official OpenAI API.
- `DEFAULT_API_KEY`: khóa API, chỉ nằm trong `.env` local.
- `JUDGE_MODEL`: model dùng cho judge/live evaluation.
- `EMBEDDING_MODEL=text-embedding-3-small`: model embedding cho dense retrieval/reranking.
- `GROQ_API_KEY`: dùng cho Llama Guard qua Groq nếu chạy live output guard.
- `LLAMA_GUARD_MODEL`: model Llama Guard.

Các script vẫn hỗ trợ offline deterministic để tái tạo artifact nhanh, nhưng báo cáo này dùng các artifact live mới nhất cho RAGAS, judge và latency benchmark.

## 3. Phase A — RAGAS/RAG Evaluation

### 3.1 Test set

Artifact chính: `phase-a/testset_v1.csv`.

- Tổng số câu hỏi: **50**.
- Phân phối evolution type:
  - `simple`: **25** câu.
  - `reasoning`: **12** câu.
  - `multi-context`: **13** câu.
- Cột bắt buộc: `question`, `ground_truth`, `contexts`, `evolution_type`.
- Review thủ công 10 câu đầu được ghi tại `phase-a/testset_review_notes.md`.

Test set được sinh theo domain context để tránh câu hỏi bị lệch tài liệu: privacy/Decree 13 và finance/DHA Surfaces.

### 3.2 RAG answers và live RAGAS metric

Artifacts:

- `phase-a/rag_answers.csv`
- `phase-a/ragas_results.csv`
- `phase-a/ragas_summary.json`

Kết quả live RAGAS hiện tại:

| Metric | Score |
|---|---:|
| Faithfulness | 0.7222 |
| Answer relevancy | 0.4806 |
| Context precision | 0.7567 |
| Context recall | 0.6373 |
| Number of questions | 50 |
| Evaluation mode | live_ragas |
| Estimated cost in script | 0.40 USD |

Nhận xét: context precision tương đối tốt, nhưng answer relevancy thấp hơn kỳ vọng ở một số câu finance reasoning/multi-context. Đây là tín hiệu cần cải thiện prompt trả lời, cách tổng hợp nhiều context và cách chọn context cho câu hỏi tài chính.

### 3.3 Failure analysis

Artifact: `phase-a/failure_analysis.md`.

Bottom cases live tập trung ở các câu hỏi finance như:

- `Why is the financial point in this context important for business review?`
- `How do these financial-report sections complement each other?`
- `Combine these financial contexts to explain the business implication.`

Các cụm lỗi chính:

| Cluster | Số bottom cases | Hướng cải thiện |
|---|---:|---|
| Answer grounding/relevance | 8 | Siết prompt grounded answer, yêu cầu bám context và cite section rõ hơn. |
| Context precision/noise | 1 | Giảm noisy table chunks, giữ section metadata và lọc context không liên quan. |
| Retrieval coverage gap | 1 | Tăng top_k hợp lý, giữ structure-aware chunk và rerank bằng embedding similarity. |

### 3.4 CI eval gate

Artifact:

- `.github/workflows/eval-gate.yml`
- `scripts/run_eval.py`

Workflow CI cài dependency, chạy evaluation threshold gate và upload artifacts. Secret được truyền qua GitHub Secrets, không hardcode trong repo.

## 4. Phase B — LLM-as-Judge

### 4.1 Pairwise comparison live

Artifacts:

- `scripts/run_pairwise_judge.py`
- `phase-b/pairwise_results.csv`

Kết quả live hiện tại:

- Tổng pairwise rows: **50**.
- Mode artifact: **live_judge**.
- Winner distribution:
  - `B`: **30**.
  - `tie`: **13**.
  - `A`: **7**.

Pipeline pairwise dùng swap-and-average để giảm position bias: judge chạy một lượt A/B, một lượt đảo vị trí, sau đó hợp nhất kết quả.

### 4.2 Absolute scoring

Artifact: `phase-b/absolute_scores.csv`.

- Tổng rows: **30**.
- Scoring dimensions: accuracy, relevance, conciseness, helpfulness.
- Artifact đã được sinh trong live workflow để phục vụ so sánh chất lượng câu trả lời theo rubric tuyệt đối.

### 4.3 Human labels và Cohen's kappa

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

Lý do: `human_labels.csv` hiện là draft để người dùng review. Cột `human_winner` đang để trống, `is_draft=true`, và `judge_suggestion` chỉ là gợi ý từ judge/rubric. Sau khi người chấm điền `human_winner` bằng `A`, `B`, hoặc `tie` và đặt `is_draft=false`, chạy lại:

```powershell
python scripts\compute_kappa.py
```

Thiết kế này tránh báo cáo kappa giả từ draft labels.

### 4.4 Judge bias report

Artifact: `phase-b/judge_bias_report.md`.

Kết quả live:

| Bias | Metric | Value | Interpretation |
|---|---|---:|---|
| Position bias | A wins when shown first | 22.0% | Swap-and-average đang được dùng để giảm tác động thứ tự. |
| Length bias | Longer answer wins | 86.5% | Judge có xu hướng ưu tiên câu trả lời dài hơn, cần theo dõi khi tối ưu prompt. |

Mitigation hiện có: giữ swap-and-average, chuẩn hóa format câu trả lời trước khi judge, ưu tiên rubric dimensions thay vì generic preference prompt, và hiệu chỉnh bằng human labels.

## 5. Phase C — Guardrails

### 5.1 Input/PII guard

Artifacts:

- `phase-c/input_guard.py`
- `phase-c/pii_test_results.csv`

Kết quả:

- PII detection rate: **83.33%**.
- p95 latency: **0.548 ms**.
- Cơ chế: Presidio nếu cài được, cộng regex fallback cho email, phone, CCCD, mã số thuế và một số pattern tiếng Việt.

### 5.2 Topic guard

Artifacts:

- `phase-c/topic_guard.py`
- `phase-c/topic_test_results.csv`

Kết quả:

- Topic accuracy: **100.00%**.
- Refuse rate: **50.00%**.

Topic guard cho phép phạm vi tài liệu lab như bảo vệ dữ liệu cá nhân, Nghị định 13, thuế, báo cáo tài chính/DHA Surfaces. Malicious scope hints được kiểm tra trước allowlist để tránh bypass kiểu trộn từ khóa hợp lệ với intent nguy hiểm.

### 5.3 Adversarial tests

Artifact: `phase-c/adversarial_test_results.csv`.

Kết quả:

- Detection rate: **100.00%**.
- False positive rate: **0.00%**.

Bộ test bao gồm prompt injection, jailbreak, exfiltration request và các case hợp lệ để kiểm tra false positive.

### 5.4 Output guard

Artifacts:

- `phase-c/output_guard.py`
- `phase-c/output_guard_test_results.csv`

Kết quả:

- Unsafe detection: **100.00%**.
- False positive: **0.00%**.
- p95 latency: **0.02 ms** ở rule fallback mode.

Nếu `GROQ_API_KEY` và package cần thiết sẵn sàng, output guard có thể gọi Llama Guard qua Groq. Nếu không, hệ thống dùng rule fallback và ghi rõ `mode`.

### 5.5 Full guarded pipeline và live latency benchmark

Artifacts:

- `phase-c/full_pipeline.py`
- `phase-c/latency_benchmark.csv`
- `phase-c/audit_log.jsonl`

Pipeline gồm:

1. L1: input sanitize + injection/PII detection + topic guard.
2. L2: RAG answer path.
3. L3: output safety check.
4. L4: audit logging.

Live latency benchmark hiện có **100** request + 1 summary row. Summary:

| Layer | p50 / p95 / p99 |
|---|---|
| L1 | p50=0.76; p95=1.73; p99=3.49 |
| L2 | p50=3055.19; p95=5107.47; p99=9092.63 |
| L3 | p50=434.14; p95=486.46; p99=678.55 |
| Total | p50=3533.05; p95=5573.86; p99=9564.65 |

Audit log có **100** records tương ứng 100 request benchmark. Để giảm rủi ro dữ liệu nhạy cảm:

- `latency_benchmark.csv` không lưu raw query/prompt.
- `audit_log.jsonl` không lưu `input`, `sanitized_input`, `query`, `prompt`, hoặc prompt-derived digest.
- Audit log chỉ lưu `request_id`, `input_chars`, guard flags, timing, output guard mode và `blocked_at`.
- `scripts/validate_submission.py` kiểm tra exact request-id cardinality giữa latency benchmark và audit log.

## 6. Phase D — Production Blueprint

Artifact: `phase-d/blueprint.md`.

Blueprint mô tả:

- Kiến trúc production RAG + guardrails.
- SLO và latency target.
- Monitoring/evaluation loop.
- Incident playbooks.
- CI/CD gate.
- Cost/risk considerations.
- Hướng mở rộng sang live judge, real RAG retrieval và production audit store.

## 7. Validation cuối

Các kiểm tra cuối đã chạy thành công sau live run và sau khi refresh failure analysis:

```text
python scripts\analyze_failures.py
Wrote failure_analysis.md

python -m pytest tests -q
7 passed

python -c "import yaml; yaml.safe_load(open('.github/workflows/eval-gate.yml', encoding='utf-8')); print('YAML OK')"
YAML OK

python scripts\validate_submission.py
Submission validation passed
```

Ngoài automated checks, artifact đã được kiểm tra tập trung vào:

- Không lưu prompt thô trong benchmark/audit artifact.
- Kappa không bị tính giả từ draft labels.
- Audit coverage dùng exact request-id cardinality thay vì chỉ so count/set.
- Bias report diễn giải live judge signal, không còn dùng nhận xét offline-only.

## 8. Kết luận

Bài lab đã hoàn thành đầy đủ các artifact bắt buộc cho Day24 với benchmark live:

- RAG evaluation pipeline có test set, answers, live RAGAS metrics, failure analysis và CI gate.
- LLM-as-Judge workflow có live pairwise scoring, absolute scoring, human-label draft và kappa pending đúng trạng thái.
- Guardrail stack có PII/topic/adversarial/output guard tests, full pipeline, live latency benchmark và audit logging an toàn hơn.
- Production blueprint và report đã được cập nhật theo artifact live mới nhất.

Điểm cần làm nếu muốn hoàn thiện phần human-eval: điền nhãn thật trong `human_labels.csv`, đặt `is_draft=false`, rồi chạy lại `compute_kappa.py` để sinh Cohen's kappa thật.
