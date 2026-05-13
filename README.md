# Lab 24 — Hệ thống đánh giá RAG và Guardrails

## Link chấm điểm nhanh

- **Báo cáo benchmark cuối:** [`report/benchmark.md`](report/benchmark.md)
- **Báo cáo tổng kết:** [`report/final_report.md`](report/final_report.md)
- **Bảng đối chiếu rubric:** [`report/score_mapping.md`](report/score_mapping.md)
- **Nhật ký kiểm thử/validation:** [`report/validation_log.md`](report/validation_log.md)
- **Production blueprint:** [`phase-d/blueprint.md`](phase-d/blueprint.md)

File nên xem đầu tiên để chấm điểm: [`report/benchmark.md`](report/benchmark.md).

## Tổng quan

Repository này triển khai hệ thống đánh giá và guardrails theo hướng production cho pipeline RAG tiếng Việt từ Day18. Dự án tái sử dụng luồng chunking, retrieval, reranking và answer generation, sau đó mở rộng thành bài Lab Day24 độc lập với các phần:

1. Đánh giá RAG bằng test set, RAG answers, RAGAS metrics và failure analysis.
2. LLM-as-Judge với pairwise comparison, absolute scoring, human-label workflow và bias analysis.
3. Guardrails cho PII, topic validation, adversarial/prompt injection, output safety và audit log.
4. Production blueprint gồm kiến trúc, SLO, monitoring, incident playbook và hướng tối ưu chi phí.

Cấu hình model/API được đọc từ `.env` local. Không commit API key hoặc secret. File `.env.example` chỉ mô tả tên biến cần có.

## Cấu trúc thư mục chính

```text
phase-a/   Đánh giá RAG/RAGAS, test set, answers, metrics, failure analysis
phase-b/   LLM-as-Judge, pairwise results, absolute scores, human labels, kappa
phase-c/   Guardrails, adversarial tests, latency benchmark, audit log
phase-d/   Production blueprint
report/    Báo cáo cuối, benchmark report, score mapping, validation log
scripts/   Script sinh artifact, chạy benchmark, đánh giá và validate submission
src/       Source code pipeline RAG, retrieval, reranking, judge, metrics, config
```

## Cài đặt môi trường

Chạy từ thư mục gốc của project:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Các biến `.env` cần có:

```text
DEFAULT_MODEL=<model chat qua OpenAI-compatible endpoint>
DEFAULT_BASE_URL=<OpenAI-compatible endpoint>
DEFAULT_API_KEY=<API key local, không commit>
JUDGE_MODEL=<model dùng cho judge/evaluation>
EMBEDDING_MODEL=text-embedding-3-small
GROQ_API_KEY=<Groq key cho Llama Guard nếu dùng>
LLAMA_GUARD_MODEL=meta-llama/llama-guard-4-12b
```

Không commit `.env` thật lên GitHub. Chỉ commit `.env.example`.

## Cách sinh lại artifact offline

Các lệnh dưới đây tạo artifact deterministic/offline để kiểm tra nhanh và tái lập kết quả:

```powershell
python scripts\generate_testset.py --size 50
python scripts\run_rag_answers.py --offline
python scripts\run_eval.py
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

## Các lệnh live đã dùng cho báo cáo cuối

Khi `.env` đã có credential hợp lệ, có thể chạy live mode để gọi model thật:

```powershell
python scripts\run_rag_answers.py
python scripts\run_eval.py --live
python scripts\run_pairwise_judge.py --live
python scripts\run_absolute_scores.py --live
python scripts\analyze_judge_bias.py
python scripts\run_latency_benchmark.py --n 100 --live
python scripts\analyze_failures.py
python scripts\validate_submission.py
```

Báo cáo trong `report/benchmark.md` đã được cập nhật theo artifact live mới nhất.

## Tóm tắt kết quả cuối

### Phase A — RAGAS/RAG evaluation

Artifacts chính:

- `phase-a/testset_v1.csv`
- `phase-a/rag_answers.csv`
- `phase-a/ragas_results.csv`
- `phase-a/ragas_summary.json`
- `phase-a/failure_analysis.md`

Kết quả live RAGAS:

| Metric | Score |
|---|---:|
| Faithfulness | 0.7222 |
| Answer relevancy | 0.4806 |
| Context precision | 0.7567 |
| Context recall | 0.6373 |
| Số câu hỏi | 50 |
| Chế độ đánh giá | live_ragas |

Nhận xét chính: context precision tương đối tốt, nhưng answer relevancy còn thấp ở một số câu finance reasoning/multi-context. Failure analysis đã ghi rõ cụm lỗi và hướng cải thiện.

### Phase B — LLM-as-Judge

Artifacts chính:

- `phase-b/pairwise_results.csv`
- `phase-b/absolute_scores.csv`
- `phase-b/to_label.csv`
- `phase-b/human_labels.csv`
- `phase-b/kappa_results.json`
- `phase-b/judge_bias_report.md`

Kết quả live pairwise judge:

| Kết quả | Số lượng |
|---|---:|
| B thắng | 30 |
| Hòa | 13 |
| A thắng | 7 |
| Tổng pairwise rows | 50 |

Bias report:

| Bias | Giá trị |
|---|---:|
| Position bias | 22.0% |
| Length bias | 86.5% |

Cohen's kappa hiện đang ở trạng thái `pending_human_labels` vì file human labels vẫn là draft để người chấm điền nhãn thật.

### Phase C — Guardrails

Artifacts chính:

- `phase-c/pii_test_results.csv`
- `phase-c/topic_test_results.csv`
- `phase-c/adversarial_test_results.csv`
- `phase-c/output_guard_test_results.csv`
- `phase-c/latency_benchmark.csv`
- `phase-c/audit_log.jsonl`

Kết quả guardrails:

| Hạng mục | Kết quả |
|---|---:|
| PII detection rate | 83.33% |
| Topic accuracy | 100.00% |
| Topic refuse rate | 50.00% |
| Adversarial detection rate | 100.00% |
| Adversarial false positive rate | 0.00% |
| Output unsafe detection | 100.00% |
| Output false positive | 0.00% |

Live latency benchmark 100 request:

| Layer | p50 | p95 | p99 |
|---|---:|---:|---:|
| L1 | 0.76 ms | 1.73 ms | 3.49 ms |
| L2 | 3055.19 ms | 5107.47 ms | 9092.63 ms |
| L3 | 434.14 ms | 486.46 ms | 678.55 ms |
| Total | 3533.05 ms | 5573.86 ms | 9564.65 ms |

Audit log chỉ lưu metadata, không lưu raw prompt/query/input và được validator kiểm tra request-id matching với latency benchmark.

### Phase D — Production blueprint

Production SLO, kiến trúc, monitoring loop, playbook sự cố và phân tích chi phí nằm trong:

- [`phase-d/blueprint.md`](phase-d/blueprint.md)

## Kiểm thử và validation cuối

Các kiểm tra cuối đã pass:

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

Validator kiểm tra đầy đủ artifact bắt buộc, schema, số dòng, metric RAGAS, guardrail outputs, latency benchmark redaction và audit log safety.

## Ghi chú khi nộp GitHub

- Không push `.env` thật.
- Chỉ push `.env.example`.
- File chấm điểm chính: [`report/benchmark.md`](report/benchmark.md).
- Nếu giảng viên muốn xem báo cáo tổng hợp: [`report/final_report.md`](report/final_report.md).
- Nếu cần đối chiếu rubric: [`report/score_mapping.md`](report/score_mapping.md).
- Nếu cần kiểm tra lệnh đã chạy: [`report/validation_log.md`](report/validation_log.md).

## Demo gợi ý

1. Mở `report/benchmark.md` để xem kết quả cuối.
2. Mở `phase-a/ragas_summary.json` và `phase-a/failure_analysis.md` để xem RAGAS/failure analysis.
3. Mở `phase-b/pairwise_results.csv` và `phase-b/judge_bias_report.md` để xem judge/bias.
4. Mở `phase-c/latency_benchmark.csv` và `phase-c/audit_log.jsonl` để xem benchmark/audit.
5. Chạy `python scripts\validate_submission.py` để xác nhận submission pass.
