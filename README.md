# Regime-Aware Explainable ML for VN30 Stock Selection

Đồ án Data Mining nghiên cứu liệu trạng thái thị trường có giúp xếp hạng cổ phiếu VN30 và cải thiện danh mục sau phí. Mẫu dùng lịch sử thành viên **2018–2024**, với bốn fold kiểm tra theo năm **2021–2024**. Danh mục chọn năm mã, giao dịch tại giá đóng cửa phiên kế tiếp và tính **20 bp cho mỗi chiều**.

[Báo cáo PDF](report/report.pdf) · [Slide bảo vệ](slides/presentation.pdf) · [Ghi chú bảo vệ](DEFENSE_NOTES.md) · [Kiểm toán khoa học](FINAL_SCIENTIFIC_AUDIT.md)

## Kết quả chính

| Mô hình | Đầu vào | Mean Rank IC | Net Sharpe |
|---|---|---:|---:|
| M0 | Đặc trưng cổ phiếu | 0.0112 | 0.397 |
| M1 | Cổ phiếu và biến thị trường | 0.0561 | 0.349 |
| M2 | Cổ phiếu và xác suất trạng thái GMM | 0.0453 | 0.462 |
| M3 | Cổ phiếu, biến thị trường và xác suất GMM | 0.0583 | 0.261 |
| Momentum | Return 60 phiên | 0.0428 | 0.777 |

Trên 47 tháng có nhãn, M2 hơn M0 **0.0341 Rank IC**, với khoảng bootstrap ghép cặp 95% **[−0.0111, 0.0783]**. M3 hơn M1 khoảng **0.0022 Rank IC**. Momentum có Sharpe cao nhất trong bảng. Kết quả đầu tư lịch sử còn nhạy với năm 2022, phí và tập đặc trưng. [Bảng chính](report/tables/scores.tex) · [Khoảng bất định](report/tables/paired.csv) · [Ảnh hưởng từng năm](report/tables/influence.csv)

### DATA v1.2

Ba trong 16 tệp giao thêm cung cấp 5.150 phiên nguồn cho Hang Seng, KOSPI và Nikkei 225. Sáu biến lợi suất trễ được kiểm tra trên cùng mẫu với mô hình có tập thông tin mở rộng. IC giảm ở cả hai mô hình, còn bốn khoảng ghép cặp cho thay đổi IC và Sharpe đều chứa 0. Coverage tài chính là 86 quý-doanh nghiệp sử dụng được. Trong 1.431 điểm dự báo tháng, 112 có số liệu bảng cân đối trước imputation. So với đối chứng chỉ có cờ thiếu dữ liệu, chênh lệch Sharpe của mô hình có số liệu tài chính là **0.0022**, khoảng 95% **[−0.2395, 0.2051]**. [Kiểm tra dữ liệu](DATA_V1_2_VALIDATION.md) · [Kết quả đối chiếu](results/v12/paired.csv)

## Chạy từ GitHub

Dùng Python 3.12. Bản clone có dữ liệu tổng hợp để kiểm lại số liệu, chạy các trang dashboard công bố và biên dịch báo cáo. Lệnh biên dịch cần latexmk, pdfLaTeX, BibTeX, Beamer, Latin Modern, microtype, placeins và natbib.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.run_updated_experiments public
python -m pytest -q tests/test_hien.py
```

Mở dashboard tại http://127.0.0.1:8501. **Extended comparisons**, **Evidence recovery** và **Feature audit** dùng bảng công bố. Các trang ranking, SHAP theo mã và sổ danh mục từng phiên cần thư mục `outputs/` đã qua kiểm chứng.

```bash
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

## Tái lập đầy đủ với dữ liệu được cấp quyền

Giữ Alpha, dữ liệu gốc CafeF, hồ sơ tài chính, snapshot đóng góp, dữ liệu trung gian và kết quả fit ở workspace local theo đúng đường dẫn trong [hướng dẫn tái lập](EXPERIMENT_REPRODUCIBILITY.md). Hồ sơ backup và archive đối chiếu cũng giữ local. Các manifest mô tả dữ liệu cần có và mã băm tương ứng.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python scripts/check_freeze.py
python -m scripts.run_updated_experiments --replicate
python -m pytest -q -p no:cacheprovider tests data/snapshots/Trung/tests
```

Core Research đạt **PASS WITH LIMITATIONS**. Full Research còn thiếu lịch sử công bố tài chính đầy đủ, bản dữ liệu lịch sử theo thời điểm và bằng chứng khớp lệnh thực tế. [Giới hạn nghiên cứu](docs/LIMITATIONS.md) · [Log thực nghiệm DATA v1.2](results/v12/execution.log)

## Cấu trúc repository

| Đường dẫn | Vai trò |
|---|---|
| [src/vnresearch](src/vnresearch), [config](config), [scripts](scripts) | Pipeline, cấu hình và kiểm chứng |
| [dashboard](dashboard), [tests](tests) | Giao diện xem kết quả và kiểm thử |
| [report](report), [slides](slides) | LaTeX, PDF, bảng và hình |
| [results](results), [docs/audit/final](docs/audit/final) | Kết quả tổng hợp và registry |
| [qc](qc), [data_audit](data_audit), [docs](docs) | QC, provenance và hồ sơ nghiên cứu |

[Đề cương nghiên cứu](regime_aware_quant_research_full_report.md) · [Phân công dữ liệu](KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md) · [Bản đồ kiểm chứng](docs/audit/MANUSCRIPT_VERIFICATION.md) · [Mã băm bản công bố](SUBMISSION_SHA256.csv)
