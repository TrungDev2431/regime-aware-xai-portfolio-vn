# claude.md — Master Plan: Fundamental / Shares / Valuation PIT Pipeline

> **Đọc file này TRƯỚC KHI viết bất kỳ dòng code nào.**
> File này là "hợp đồng làm việc" giữa người phát triển (Người 2) và AI Coding Assistant.
> Mọi thay đổi phạm vi phải được cập nhật vào đây trước khi code.

- **Project cha:** *Regime-Aware Explainable Machine Learning for Stock Selection and Portfolio Construction in the Vietnamese Stock Market*
- **Workstream:** Người 2 — Fundamental / Shares / Valuation Lead
- **Tài liệu gốc:** `KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md` (mục 9–12, 22, 27, 28)
- **OS / Shell:** Windows + PowerShell (đường dẫn có khoảng trắng → luôn đặt trong dấu nháy)

---

## 0. QUY TẮC VÀNG CHO AI (đọc mỗi phiên làm việc)

1. **Không bao giờ chuyển sang bước tiếp theo** khi bước hiện tại chưa pass toàn bộ Checklist kiểm tra và chưa **báo cáo kết quả chạy thật** (output lệnh, số dòng, số test pass) cho người dùng.
2. **Point-in-Time là bất khả xâm phạm.** Không merge fundamental theo `fiscal_period`/`period_end`. Mọi dữ liệu chỉ có hiệu lực từ `available_date`.
3. **Raw là bất biến.** Không sửa, không xóa, không ghi đè file trong `data/raw_external/`. Mọi chỉnh sửa nằm ở `data/interim/` hoặc `data/processed/`.
4. **NaN ≠ 0.** Thiếu dữ liệu → `NaN`. Không áp dụng (vd: gross_margin của ngân hàng) → `NaN`. Không bao giờ `fillna(0)` cho số tài chính.
5. **Không bịa dữ liệu / API.** Nếu không chắc tên hàm của thư viện (vd `vnstock`), phải chạy lệnh kiểm tra (`help()`, `dir()`, docs) trước khi dùng. Không giả định nguồn có field nào nếu chưa thấy trong response thật.
6. **Mỗi bước = 1 script nhỏ + 1 file test.** Không viết "mega-script".
7. **Không xóa comment/docstring** không liên quan đến thay đổi.
8. **Khi test fail:** dừng, báo lỗi, đề xuất cách sửa — không "lách" test (không sửa test cho pass nếu logic sai).
9. **Mẫu báo cáo sau mỗi bước** (bắt buộc):

```text
### ✅/❌ Báo cáo Bước X.Y — <tên bước>
- Lệnh đã chạy: ...
- Kết quả: <số test pass/fail, số dòng output, file đã tạo>
- Checklist: [x] ... [x] ... [ ] ...
- Vấn đề tồn đọng / limitation: ...
- Đề xuất bước tiếp theo: ...
```

---

## 1. TỔNG QUAN DỰ ÁN (Project Overview)

### 1.1 Mục tiêu cuối cùng

Xây dựng một **pipeline Python tái lập được** để thu thập, chuẩn hóa và biến đổi dữ liệu **báo cáo tài chính (BCTC), số cổ phiếu, vốn hóa và định giá** của universe cổ phiếu core (49 mã VN30 lịch sử, 2018–2024; dữ liệu fundamental lấy từ **2017** để có lag + YoY) thành các bộ dữ liệu **Point-in-Time (PIT)**, sẵn sàng cho Người 4 merge vào `research_panel_core.parquet`.

Output chính:

| File | Grain | Mô tả |
|---|---|---|
| `data/processed/fundamental_pit.parquet` | (ticker, fiscal_period) | BCTC chuẩn hóa + `available_date` |
| `data/processed/valuation_pit.parquet` | (date, ticker) | shares, market_cap, PE, PB, PS, EV/EBITDA, earnings_yield… |
| `data/processed/fundamental_features.parquet` | (date, ticker) | Quality / Growth / Leverage / CashFlow / Value / Size |
| `qc/fundamental_qc.csv` | ticker | Báo cáo chất lượng |
| `docs/fundamental_source_audit.md` | — | So sánh nguồn dữ liệu |
| `docs/fundamental_data_dictionary.md` | — | Từ điển cột + Limitations |

### 1.2 Định nghĩa "Thành công"

Dự án (workstream) thành công khi **TẤT CẢ** điều kiện sau đúng:

- [ ] **PIT 100%:** mọi dòng trong `fundamental_pit` có `available_date > period_end`; test tự động `test_no_lookahead` pass.
- [ ] **Coverage:** ≥ 90% số (ticker, quý) trong 2017Q1–2024Q4 của 49 mã có BCTC; các lỗ hổng được log trong QC.
- [ ] **Accounting integrity:** ≥ 98% dòng thỏa `|total_assets − (total_liabilities + equity)| / total_assets < 1%`.
- [ ] **Spot-check:** ≥ 10 cặp (ticker, quý) đối chiếu khớp BCTC gốc (sai lệch < 0.5%) cho revenue/net_income/total_assets/equity.
- [ ] **Market cap sanity:** market cap tính bằng giá **unadjusted**; kiểm tra 5 mã lớn nằm trong ±15% so với số công bố công khai tại cùng thời điểm.
- [ ] **Reproducible:** xóa `data/interim` + `data/processed` rồi chạy `python -m src.fundamental.run_all` → tái tạo đúng output (cùng số dòng, cùng hash nội dung với cùng raw).
- [ ] **Toàn bộ test pass:** `python -m pytest tests/fundamental -q` → 0 failed.
- [ ] **Docs hoàn chỉnh** + Limitations được ghi rõ; Người 4 review và chấp nhận.

> Nếu không đạt được `available_date` tin cậy (kể cả fallback) → Fundamental chuyển sang **Optional Extension** và điều này phải được ghi rõ — **đó vẫn là kết quả hợp lệ**, không phải thất bại.

---

## 2. CÔNG CỤ & KIẾN TRÚC (Tools & Architecture)

### 2.1 Tech stack

| Hạng mục | Công cụ | Ghi chú |
|---|---|---|
| Ngôn ngữ | Python 3.10+ | |
| Data | `pandas`, `numpy`, `pyarrow` | đã có trong `requirements.txt` |
| Query nhanh / kiểm tra | `duckdb` | đã có |
| Config | `pyyaml` | đã có |
| Nguồn dữ liệu | `vnstock` (VCI / TCBS) | **cần thêm**; API thay đổi theo version → pin version sau khi test |
| Crawl backup | `requests`, `beautifulsoup4`, `lxml` | cho CafeF / Vietstock / SSC nếu cần |
| Retry | `tenacity` | retry có backoff khi crawl |
| Validation schema | `pandera` | kiểm tra schema/ràng buộc DataFrame |
| Test | `pytest`, `pytest-cov` | |
| Lint / format | `ruff` | |
| Log | `logging` (stdlib) | ghi ra `logs/fundamental_*.log` |
| Ngày giao dịch | lịch giao dịch lấy từ file giá VNINDEX của Khoa | không tự sinh lịch |

Cài đặt:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install vnstock requests beautifulsoup4 lxml tenacity pandera pytest pytest-cov ruff
pip freeze | Select-String "vnstock|pandera|tenacity|pytest|ruff"   # ghi version vào requirements-fundamental.txt
```

### 2.2 Dữ liệu đầu vào cần từ nhóm

| Từ ai | Dữ liệu | Đặt tại |
|---|---|---|
| Khoa | Danh sách 49 mã + sector mapping (`06_universe/`) | `data/external_inputs/universe/` |
| Khoa | Giá **chưa điều chỉnh** (`01_stock_vn30_orig_unadjusted/`) | `data/external_inputs/prices_unadjusted/` |
| Khoa | VNINDEX daily (để lấy lịch giao dịch) | `data/external_inputs/calendar/` |
| Người 4 | Corporate actions (cổ tức tiền/cổ phiếu, phát hành) — nếu có | `data/external_inputs/corporate_actions/` |

> Nếu chưa có input từ Khoa → được phép dùng **fixture nhỏ** (3–5 mã) trong `tests/fixtures/` để phát triển; KHÔNG chạy full pipeline cho đến khi có input thật.

### 2.3 Kiến trúc luồng dữ liệu

```text
                ┌──────────────────────────────┐
                │  vnstock / CafeF / SSC / ... │
                └──────────────┬───────────────┘
                               ▼
[01] crawl_raw ──────► data/raw_external/fundamentals/{statement}/{ticker}.parquet + _MANIFEST.json
                               ▼
[02] standardize ────► data/interim/fundamentals_std.parquet        (schema chuẩn, VND, quý rời rạc, statement_type)
                               ▼
[03] announcement ───► data/interim/fundamentals_dated.parquet      (+ announcement_date, available_date, date_source)
                               ▼
[04] fundamental_pit ► data/processed/fundamental_pit.parquet       (+ TTM, shares_outstanding)
                               ▼
[05] valuation ──────► data/processed/valuation_pit.parquet         (daily as-of join × giá unadjusted)
                               ▼
[06] features ───────► data/processed/fundamental_features.parquet
                               ▼
[07] qc ─────────────► qc/fundamental_qc.csv + qc/fundamental_qc_summary.json
```

### 2.4 Cấu trúc thư mục dự kiến (chỉ phần của Người 2)

```text
PROJECT/
├── claude.md                              ← file này
├── requirements-fundamental.txt
├── config/
│   ├── config.yaml                        (có sẵn, không sửa phần của người khác)
│   ├── fundamental.yaml                   ← tham số: tickers path, date range, lag rules, source
│   └── fundamental_column_map.yaml        ← map tên cột nguồn → tên chuẩn (theo statement_type)
├── src/
│   └── fundamental/
│       ├── __init__.py
│       ├── config.py                      ← load yaml, path constants
│       ├── io_utils.py                    ← đọc/ghi parquet, manifest, hash
│       ├── schemas.py                     ← pandera schemas cho từng output
│       ├── pit_utils.py                   ← TTM, as-of join, available_date rules
│       ├── s01_crawl_raw.py
│       ├── s02_standardize.py
│       ├── s03_announcement_dates.py
│       ├── s04_fundamental_pit.py
│       ├── s05_valuation.py
│       ├── s06_features.py
│       ├── s07_qc.py
│       └── run_all.py                     ← chạy tuần tự 02→07 (01 chạy riêng vì cần mạng)
├── tests/
│   └── fundamental/
│       ├── fixtures/                      ← dữ liệu giả nhỏ, viết tay, biết trước đáp án
│       ├── test_pit_utils.py
│       ├── test_s02_standardize.py
│       ├── test_s03_announcement.py
│       ├── test_s04_fundamental_pit.py
│       ├── test_s05_valuation.py
│       ├── test_s06_features.py
│       └── test_end_to_end.py
├── notebooks/
│   └── fundamental_spotcheck.ipynb        ← chỉ để xem/đối chiếu, KHÔNG chứa logic production
├── data/                                  (gitignored)
│   ├── external_inputs/
│   ├── raw_external/fundamentals/
│   ├── interim/
│   └── processed/
├── qc/
├── logs/                                  (gitignored)
└── docs/
    ├── fundamental_source_audit.md
    └── fundamental_data_dictionary.md
```

> ⚠️ `.gitignore` hiện chặn `*.csv` và `*.parquet` toàn cục → `qc/fundamental_qc.csv` sẽ không được commit. Cần thống nhất với nhóm: thêm ngoại lệ `!qc/*.csv` hoặc xuất thêm bản `.json`/`.md`.

### 2.5 Data Contract (bắt buộc tuân thủ)

| Field | Quy ước |
|---|---|
| `ticker` | UPPERCASE, strip, canonical theo master của Khoa/Người 4 |
| `date`, `period_end`, `announcement_date`, `available_date` | `datetime64[ns]`, không timezone, xuất ra `YYYY-MM-DD` |
| `fiscal_period` | chuỗi `YYYYQn` (vd `2023Q4`) |
| Tiền tệ | **VND** (không phải tỷ đồng) |
| Missing | `NaN`; `0` chỉ khi giá trị thật là 0 |
| `statement_type` | `corporate` \| `bank` \| `securities` \| `insurance` |
| `date_source` | `actual` \| `regulatory_lag` |
| Metadata mỗi dataset | `source`, `downloaded_at`, `dataset_version`, `schema_version` |

---

## 3. DANH SÁCH CÔNG VIỆC (Task Breakdown)

### Phase 0 — Setup & Khung dự án (dễ)
- [x] 0.1 Tạo venv, cài thư viện, ghi `requirements-fundamental.txt`
- [x] 0.2 Tạo cấu trúc thư mục `src/fundamental`, `tests/fundamental`, `config/fundamental.yaml`
- [x] 0.3 Viết `config.py`, `io_utils.py` (đọc/ghi parquet, ghi manifest, tính sha256)
- [x] 0.4 Cấu hình pytest + ruff; 1 test "smoke" chạy được

### Phase 1 — Source Audit & Thử nghiệm nguồn (dễ–trung bình)
- [x] 1.1 Script khám phá `vnstock`: liệt kê method finance, gọi thử 3 mã (FPT – corporate, VCB – bank, SSI – securities)
- [x] 1.2 Ghi lại: cột trả về, đơn vị, lịch sử sớm nhất, có ngày công bố không, quý rời rạc hay lũy kế
- [x] 1.3 Thử nguồn backup cho announcement date (CafeF / Vietstock / SSC) với 2–3 mã
- [x] 1.4 Viết `docs/fundamental_source_audit.md` → **chốt nguồn chính + backup**
- [x] 1.5 Báo cho Khoa: có/không có announcement date thực tế

### Phase 2 — Thu thập Raw (trung bình)
- [x] 2.1 `s01_crawl_raw.py`: crawl income / balance / cashflow (+ ratio nếu có), period=quarter, có retry + sleep
- [x] 2.2 Ghi `_MANIFEST.json` (ticker, statement, status, rows, error, source, downloaded_at, sha256)
- [x] 2.3 Idempotent: chạy lại không ghi đè file raw đã có (trừ khi `--force` và tạo version mới)
- [x] 2.4 Crawl đủ 49 mã, re-run các mã failed

### Phase 3 — Chuẩn hóa (trung bình–khó)
- [x] 3.1 `fundamental_column_map.yaml` theo từng `statement_type`
- [x] 3.2 `s02_standardize.py`: rename, convert đơn vị → VND, parse `fiscal_period`, `period_end`
- [x] 3.3 Chuyển lũy kế → quý rời rạc (nếu nguồn trả lũy kế)
- [x] 3.4 Gán `statement_type` từ sector mapping; field không áp dụng → NaN
- [x] 3.5 Pandera schema cho `fundamentals_std`

### Phase 4 — Announcement Date / PIT (khó, quan trọng nhất)
- [x] 4.1 Hàm `regulatory_available_date(period_end, report_kind)` theo luật bảo thủ
- [ ] 4.2 Nếu có nguồn actual: crawl/parse ngày công bố → merge
- [ ] 4.3 `available_date = next_trading_day(max(announcement_date, …))` ; ghi `date_source`
- [ ] 4.4 Thống kê kiểm chứng lag thực tế vs lag pháp lý (nếu có actual)
- [ ] 4.5 Test `test_no_lookahead`

### Phase 5 — Fundamental PIT + Shares (khó)
- [x] 5.1 TTM cho các flow items (revenue, net_income, EBIT, EBITDA, OCF, capex) — chỉ khi đủ 4 quý liên tiếp
- [x] 5.2 Stock items (equity, total_assets, debt, cash) lấy quý gần nhất + trung bình 2 kỳ cho ROE/ROA
- [x] 5.3 `shares_outstanding = owner_contributed_capital / 10_000` (trừ cổ phiếu quỹ nếu có)
- [x] 5.4 Ghi `fundamental_pit.parquet` (hoặc fundamental_features.parquet)

### Phase 6 — Valuation daily (khó)
- [ ] 6.1 As-of join `fundamental_pit` vào lưới (date, ticker) theo `available_date` (`merge_asof`, backward, by ticker)
- [ ] 6.2 `market_cap = shares × close_unadjusted`
- [ ] 6.3 PE, PB, PS, EV, EV/EBITDA, earnings_yield, book_to_market, sales_to_price, FCF_yield
- [ ] 6.4 Mẫu số ≤ 0 → NaN; không inf
- [ ] 6.5 Ghi `valuation_pit.parquet`

### Phase 7 — Fundamental Features (trung bình)
- [ ] 7.1 Quality, Growth (YoY cùng quý), Leverage, Cash Flow, Value, Size
- [ ] 7.2 Không winsorize/standardize (thuộc Feature Engineering của nhóm)
- [ ] 7.3 Ghi `fundamental_features.parquet`

### Phase 8 — QC, Docs, Bàn giao (trung bình)
- [ ] 8.1 `s07_qc.py` → `qc/fundamental_qc.csv` + `qc/fundamental_qc_summary.json`
- [ ] 8.2 Spot-check ≥ 10 cặp với BCTC gốc (notebook, ghi kết quả vào docs)
- [ ] 8.3 `run_all.py` + test end-to-end + kiểm tra reproducibility
- [ ] 8.4 `docs/fundamental_data_dictionary.md` + Limitations
- [ ] 8.5 Bàn giao Người 4, xử lý feedback

---

## 4. WORKFLOW THỰC THI CHI TIẾT + 5. CHECKPOINT KIỂM TRA & AN TOÀN

> Mỗi bước bên dưới gồm: **Làm gì → File/Hàm → Logic → 🛡️ Checkpoint**.
> 🛑 = **Gate cứng**: AI phải dừng, chạy lệnh, gửi báo cáo theo mẫu ở mục 0, và **chờ người dùng xác nhận** trước khi qua phase tiếp.

---

### PHASE 0 — Setup

#### Bước 0.1 — Môi trường
- Tạo venv, cài thư viện (mục 2.1).

🛡️ **Checkpoint 0.1**
```powershell
python --version
python -c "import pandas, pyarrow, duckdb, yaml, pandera, tenacity, vnstock; print('imports OK')"
```
- [ ] Python ≥ 3.10
- [ ] In ra `imports OK`
- [ ] `requirements-fundamental.txt` có version cụ thể

#### Bước 0.2–0.3 — Khung code
- `src/fundamental/config.py`: hàm `load_config() -> dict`, hằng `ROOT`, `RAW_DIR`, `INTERIM_DIR`, `PROCESSED_DIR`, `QC_DIR` (dùng `pathlib`, tính từ vị trí file, không hard-code ổ đĩa).
- `src/fundamental/io_utils.py`:
  - `write_parquet(df, path, metadata: dict)` — tạo thư mục cha, ghi kèm metadata (source, dataset_version, schema_version).
  - `read_parquet(path) -> DataFrame`
  - `file_sha256(path) -> str`
  - `append_manifest(path, record: dict)`
  - `safe_write_raw(df, path)` — **raise** nếu file đã tồn tại (bảo vệ raw bất biến).

🛡️ **Checkpoint 0.3**
```powershell
python -m pytest tests/fundamental/test_io_utils.py -q
ruff check src/fundamental tests/fundamental
```
Test bắt buộc:
- [ ] `write_parquet` → `read_parquet` round-trip giữ nguyên dtype & giá trị
- [ ] `safe_write_raw` raise khi file tồn tại
- [ ] `file_sha256` ổn định giữa 2 lần gọi
- [ ] ruff: 0 lỗi

🛑 **Gate Phase 0:** báo cáo → chờ xác nhận.

---

### PHASE 1 — Source Audit

#### Bước 1.1 — Khám phá vnstock (script nháp `scripts/explore_vnstock.py`, không vào pipeline)
Logic:
1. In version `vnstock`, liệt kê method của object finance (`dir(...)`).
2. Với FPT, VCB, SSI: gọi income / balance / cashflow quarter → in `shape`, `columns`, 3 dòng đầu, kỳ sớm nhất & muộn nhất.
3. Lưu response thô vào `scratch/` (không phải `data/raw_external/`).

🛡️ **Checkpoint 1.1**
```powershell
python scripts/explore_vnstock.py *> logs/explore_vnstock.log
Get-Content logs/explore_vnstock.log -Tail 60
```
- [ ] 3 mã × 3 bảng đều trả về DataFrame không rỗng (hoặc lỗi được ghi rõ)
- [ ] Xác định được: **đơn vị**, **kỳ sớm nhất**, **quý rời rạc hay lũy kế**, **có cột ngày công bố hay không**
- [ ] Xác định được khác biệt cột giữa corporate / bank / securities

#### Bước 1.2–1.4 — Audit & nguồn announcement date
- Thử 1 nguồn backup có ngày công bố cho 2–3 mã; ghi URL, cách lấy, độ tin cậy.
- Viết `docs/fundamental_source_audit.md`: bảng 6 tiêu chí (coverage, history, reliability, announcement timestamp, downloadability, licensing).

🛡️ **Checkpoint 1.4**
- [ ] File audit tồn tại, có bảng so sánh ≥ 2 nguồn
- [ ] Kết luận rõ: nguồn chính, nguồn backup, chiến lược `available_date` (actual / regulatory_lag / kết hợp)
- [ ] Spot-check sơ bộ 1 mã: net_income 1 quý khớp BCTC gốc

🛑 **Gate Phase 1:** báo cáo + **người dùng chốt nguồn** → mới được viết `s01_crawl_raw.py`.

---

### PHASE 2 — Raw Crawl

#### Bước 2.1–2.3 — `s01_crawl_raw.py`
Hàm:
- `fetch_statement(ticker: str, statement: str) -> pd.DataFrame` — bọc `@retry` (tenacity, 3 lần, exponential backoff).
- `crawl_ticker(ticker, statements, force=False) -> list[dict]` — trả record manifest.
- `main(tickers: list[str] | None, limit: int | None, force: bool)` — CLI `argparse` với `--tickers`, `--limit`, `--force`.

Logic:
1. Đọc danh sách mã từ `config/fundamental.yaml` → file universe.
2. Với mỗi (ticker, statement): nếu file đã có và không `--force` → skip (ghi `status=skipped_exists`).
3. Gọi API → `safe_write_raw` → manifest (`rows`, `columns`, `sha256`, `downloaded_at`, `source`, `status`).
4. Lỗi → manifest `status=failed`, `error=str(e)`; **không dừng toàn bộ vòng lặp**.
5. `time.sleep(config.sleep_sec)` giữa các request.

🛡️ **Checkpoint 2.1 (chạy thử nhỏ)**
```powershell
python -m src.fundamental.s01_crawl_raw --tickers FPT VCB SSI
python -c "import json;m=json.load(open('data/raw_external/fundamentals/_MANIFEST.json'));print(len(m), {r['status'] for r in m})"
python -m src.fundamental.s01_crawl_raw --tickers FPT   # chạy lại → phải skip, không ghi đè
```
- [ ] 9 file raw được tạo (3 mã × 3 bảng)
- [ ] Manifest có đủ field, status `ok`
- [ ] Lần chạy 2: `skipped_exists`, sha256 file không đổi

🛡️ **Checkpoint 2.4 (full)**
```powershell
python -m src.fundamental.s01_crawl_raw
python -c "import json,collections;m=json.load(open('data/raw_external/fundamentals/_MANIFEST.json'));print(collections.Counter(r['status'] for r in m))"
```
- [ ] Số mã `ok` ≥ 47/49; mã failed được liệt kê lý do
- [ ] Không có file raw rỗng (rows > 0)

🛑 **Gate Phase 2.**

---

### PHASE 3 — Standardize

#### Bước 3.1–3.5 — `s02_standardize.py`
Hàm:
- `load_column_map(statement_type) -> dict`
- `standardize_one(raw_df, ticker, statement, statement_type) -> pd.DataFrame`
- `to_discrete_quarters(df, cols) -> pd.DataFrame` — nếu lũy kế: `Q_n = YTD_n − YTD_{n−1}` trong cùng năm tài chính, Q1 giữ nguyên.
- `parse_period(year, quarter) -> (fiscal_period, period_end)`
- `assign_statement_type(ticker, sector_map) -> str`

Logic:
1. Rename theo column map; cột không map → bỏ nhưng **log danh sách cột bị bỏ**.
2. Nhân hệ số đơn vị → VND (hệ số lấy từ audit, đặt trong yaml).
3. Merge 3 bảng theo (ticker, fiscal_period) → 1 bảng rộng.
4. Field không áp dụng cho `statement_type` → NaN.
5. Validate bằng pandera schema `FundamentalStdSchema`:
   - `ticker` uppercase, `fiscal_period` regex `^\d{4}Q[1-4]$`
   - unique (ticker, fiscal_period)
   - `total_assets > 0` khi không NaN

🛡️ **Checkpoint 3**
```powershell
python -m pytest tests/fundamental/test_s02_standardize.py -q
python -m src.fundamental.s02_standardize
python -c "import pandas as pd;d=pd.read_parquet('data/interim/fundamentals_std.parquet');print(d.shape);print(d.groupby('statement_type').ticker.nunique());print(d[['ticker','fiscal_period']].duplicated().sum())"
```
Test bắt buộc (dùng fixture viết tay):
- [ ] `to_discrete_quarters`: YTD [10, 25, 45, 70] → quý [10, 15, 20, 25]
- [ ] Đơn vị: 1.5 (tỷ) → 1_500_000_000 VND
- [ ] Bank fixture: `gross_profit`, `inventory` là NaN (không phải 0)
- [ ] Schema fail khi có ticker lowercase hoặc trùng key
- [ ] Output thật: 0 dòng trùng key; 49 mã (hoặc đúng số mã crawl ok)
- [ ] Spot-check bằng mắt 1 mã corporate + 1 bank: revenue/net_income quý gần nhất khớp nguồn

🛑 **Gate Phase 3.**

---

### PHASE 4 — Announcement Date / PIT  (🔴 quan trọng nhất)

#### Bước 4.1 — `pit_utils.py`
Hàm:
- `load_trading_calendar() -> pd.DatetimeIndex` (từ VNINDEX của Khoa)
- `next_trading_day(d, calendar) -> Timestamp` — ngày giao dịch **sau** `d` (strictly greater).
- `regulatory_available_date(period_end, report_kind, rules) -> Timestamp`
  - `report_kind='quarterly'` → `period_end + rules.quarterly_lag_days` (mặc định 45)
  - `report_kind='annual_audited'` → `period_end + rules.annual_lag_days` (mặc định 90)
  - Lag đặt trong `config/fundamental.yaml`, **không hard-code**; ghi nguồn pháp lý (Thông tư 96/2020/TT-BTC — cần người dùng xác minh) trong docs.

#### Bước 4.2–4.3 — `s03_announcement_dates.py`
Logic:
1. Nếu có bảng ngày công bố actual → left join theo (ticker, fiscal_period).
2. `announcement_date = actual` nếu có, ngược lại `regulatory_available_date(...)`; `date_source` tương ứng.
3. `available_date = next_trading_day(announcement_date)` (công bố sau giờ giao dịch → chỉ dùng được phiên sau).
4. Nếu actual < `period_end` (dữ liệu bẩn) → bỏ actual, dùng regulatory_lag, log cảnh báo.
5. Nếu actual > regulatory lag rất nhiều (> 180 ngày) → giữ actual nhưng flag `late_report=True`.

🛡️ **Checkpoint 4**
```powershell
python -m pytest tests/fundamental/test_pit_utils.py tests/fundamental/test_s03_announcement.py -q
python -m src.fundamental.s03_announcement_dates
python -c "import pandas as pd;d=pd.read_parquet('data/interim/fundamentals_dated.parquet');print(d.date_source.value_counts(normalize=True));print('violations:',(d.available_date<=d.period_end).sum());print(((d.available_date-d.period_end).dt.days).describe())"
```
Test bắt buộc:
- [ ] `test_no_lookahead`: mọi `available_date > period_end`
- [ ] `next_trading_day` của thứ Sáu → thứ Hai (hoặc ngày giao dịch kế tiếp nếu nghỉ lễ, theo lịch thật)
- [ ] `regulatory_available_date(2023-12-31, quarterly)` = 2024-02-14 (với lag 45)
- [ ] Actual < period_end → fallback regulatory + log warning
- [ ] Output thật: `violations: 0`
- [ ] Nếu có actual: báo cáo phân phối `actual − period_end`; % vượt 45 ngày (nếu > 5% → báo người dùng xem lại lag)

🛑 **Gate Phase 4:** báo cáo % `actual` vs `regulatory_lag` → người dùng quyết định Fundamental vào **Core** hay **Optional**.

---

### PHASE 5 — Fundamental PIT + Shares

#### Bước 5.1–5.4 — `s04_fundamental_pit.py` (+ hàm trong `pit_utils.py`)
Hàm:
- `compute_ttm(df, cols, by='ticker', order='period_end') -> df` — rolling sum 4 quý; **chỉ tính khi 4 quý liên tiếp** (kiểm tra khoảng cách period_end), ngược lại NaN.
- `compute_avg2(df, cols)` — trung bình kỳ hiện tại & 4 quý trước (cho ROE/ROA).
- `derive_shares(df) -> Series` — `owner_contributed_capital / 10_000` (− treasury nếu có).

Lưu ý PIT trong TTM: TTM của kỳ Q được gắn `available_date` của kỳ Q (kỳ mới nhất trong cửa sổ) — vì các kỳ cũ hơn đã công bố trước đó.

🛡️ **Checkpoint 5**
```powershell
python -m pytest tests/fundamental/test_s04_fundamental_pit.py -q
python -m src.fundamental.s04_fundamental_pit
python -c "import pandas as pd;d=pd.read_parquet('data/processed/fundamental_pit.parquet');print(d.shape);print(d[['revenue_ttm','net_income_ttm','shares_outstanding']].describe().T)"
```
Test bắt buộc:
- [ ] TTM [1,2,3,4,5] → [NaN,NaN,NaN,10,14]
- [ ] Thiếu 1 quý ở giữa → TTM của các cửa sổ chứa lỗ hổng = NaN
- [ ] Shares: vốn góp 10.000 tỷ → 1 tỷ cổ phiếu
- [ ] Không có shares âm / 0
- [ ] Đối chiếu shares quý gần nhất với số cổ phiếu hiện tại từ nguồn cho 5 mã (lệch < 5%, nếu lệch → giải thích)

🛑 **Gate Phase 5.**

---

### PHASE 6 — Valuation daily

#### Bước 6.1–6.5 — `s05_valuation.py`
Hàm:
- `build_daily_grid(prices_unadj) -> df[date, ticker, close_unadj]`
- `asof_join_fundamentals(grid, fpit) -> df` — `pd.merge_asof(grid.sort_values('date'), fpit.sort_values('available_date'), left_on='date', right_on='available_date', by='ticker', direction='backward')`
- `safe_div(a, b) -> Series` — trả NaN nếu `b <= 0` hoặc NaN; không bao giờ inf.
- `compute_valuation(df) -> df`

Công thức: `market_cap = shares × close_unadj`; `EV = market_cap + total_debt − cash`; `PE = market_cap / net_income_ttm` (NaN nếu ≤ 0); `earnings_yield = net_income_ttm / market_cap`; `PB`, `PS`, `EV_EBITDA` (bank → NaN), `book_to_market`, `sales_to_price`, `FCF_yield`.

🛡️ **Checkpoint 6**
```powershell
python -m pytest tests/fundamental/test_s05_valuation.py -q
python -m src.fundamental.s05_valuation
python -c "import pandas as pd,numpy as np;d=pd.read_parquet('data/processed/valuation_pit.parquet');print(d.shape);print('inf:',np.isinf(d.select_dtypes('number')).sum().sum());print('dup:',d[['date','ticker']].duplicated().sum());print(d[d.date=='2024-06-28'].nlargest(5,'market_cap')[['ticker','market_cap']])"
```
Test bắt buộc:
- [ ] **Look-ahead test:** fixture có báo cáo `available_date=2024-02-15` → ngày 2024-02-14 dùng số kỳ trước, ngày 2024-02-15 dùng số mới
- [ ] Trước báo cáo đầu tiên của một mã → valuation NaN (không backfill)
- [ ] `safe_div` với mẫu 0 / âm / NaN → NaN
- [ ] Bank → `EV_EBITDA` NaN
- [ ] Output thật: `inf: 0`, `dup: 0`
- [ ] Top-5 market cap hợp lý (±15% so với số công khai cùng thời điểm) — người dùng xác nhận
- [ ] Xác nhận đang dùng **giá unadjusted** (in đường dẫn file giá đã đọc trong log)

🛑 **Gate Phase 6.**

---

### PHASE 7 — Features

#### Bước 7.1–7.3 — `s06_features.py`
- Tính trên bảng quý (PIT) rồi as-of join sang daily (dùng lại `asof_join_fundamentals`), hoặc tính trực tiếp trên bảng daily đã join.
- Growth YoY so với **cùng quý năm trước** (`shift(4)` theo ticker, kèm kiểm tra đúng 4 quý trước).
- Không winsorize / z-score.

🛡️ **Checkpoint 7**
```powershell
python -m pytest tests/fundamental/test_s06_features.py -q
python -m src.fundamental.s06_features
python -c "import pandas as pd;d=pd.read_parquet('data/processed/fundamental_features.parquet');print(d.shape);print(d.isna().mean().sort_values(ascending=False).head(15))"
```
- [ ] YoY fixture: revenue Q1/2023=100, Q1/2024=120 → 0.20
- [ ] ROE dùng equity trung bình, mẫu ≤ 0 → NaN
- [ ] Không inf; key (date, ticker) unique
- [ ] Bảng % missing theo feature được đưa vào báo cáo (feature bank-only NaN là hợp lý)

🛑 **Gate Phase 7.**

---

### PHASE 8 — QC, Reproducibility, Docs

#### Bước 8.1 — `s07_qc.py`
Mỗi ticker: `statement_type, n_quarters, first_period, last_period, missing_quarters, pct_actual_date, pct_regulatory_lag, balance_check_fail, negative_equity_count, extreme_change_count (|QoQ|>300%), spot_check_status`.
Summary JSON: tổng coverage, % PIT violations (phải 0), % balance fail, danh sách mã cần chú ý.

#### Bước 8.2 — Spot-check
Notebook `fundamental_spotcheck.ipynb`: ≥ 10 cặp (ticker, quý), ghi bảng so sánh vào `docs/fundamental_data_dictionary.md` (mục Validation).

#### Bước 8.3 — `run_all.py` + E2E
```text
s02 → s03 → s04 → s05 → s06 → s07   (dừng ngay khi 1 bước raise)
```

🛡️ **Checkpoint 8 (nghiệm thu cuối)**
```powershell
python -m pytest tests/fundamental -q --cov=src/fundamental --cov-report=term-missing
Remove-Item -Recurse -Force "data/interim","data/processed/fundamental_*","data/processed/valuation_pit.parquet" -ErrorAction SilentlyContinue
python -m src.fundamental.run_all
python -c "import json;print(json.dumps(json.load(open('qc/fundamental_qc_summary.json')),indent=2,ensure_ascii=False))"
```
- [ ] Toàn bộ test pass, coverage `pit_utils.py` ≥ 90%, toàn module ≥ 70%
- [ ] `run_all` tái tạo output; số dòng & hash nội dung khớp lần chạy trước
- [ ] QC summary: PIT violations = 0; balance fail ≤ 2%
- [ ] Đạt tất cả tiêu chí "Thành công" ở mục 1.2
- [ ] Docs: source audit, data dictionary, Limitations (tỷ lệ regulatory_lag, shares tái dựng từ vốn điều lệ, thiếu free float, độ trễ cập nhật cổ phiếu sau cổ tức bằng cổ phiếu, mã thiếu dữ liệu)

🛑 **Gate cuối:** báo cáo tổng hợp → bàn giao Người 4 review.

---

## 6. CÁC LỖI THƯỜNG GẶP — AI PHẢI TỰ KIỂM TRA

| Lỗi | Dấu hiệu | Cách tránh |
|---|---|---|
| Look-ahead | Merge theo `period_end`; valuation đổi ngay ngày 31/12 | Chỉ join theo `available_date`, có test |
| Dùng giá adjusted cho market cap | Market cap quá khứ thấp bất thường | Chỉ đọc folder unadjusted; log đường dẫn |
| Dùng P/E có sẵn của nguồn | P/E không khớp công thức tự tính | Tự tính từ TTM PIT |
| `fillna(0)` | ROE/margin = 0 hàng loạt cho bank | NaN cho không áp dụng |
| Chia cho 0 / âm | inf, PE âm khổng lồ | `safe_div` |
| Lũy kế bị coi là quý | Q4 lớn gấp ~4 lần Q1 | Kiểm tra trong audit + `to_discrete_quarters` |
| Sai đơn vị | Market cap nghìn tỷ tỷ | Assert khoảng giá trị hợp lý trong QC |
| Ghi đè raw | sha256 raw thay đổi | `safe_write_raw` |
| `merge_asof` sai thứ tự | `ValueError: keys must be sorted` hoặc kết quả lệch | Sort theo key thời gian trước khi join |
| Ticker không khớp master | Mất mã sau join | Chuẩn hóa ticker + assert số mã trước/sau |

---

## 7. QUY TRÌNH MỖI PHIÊN LÀM VIỆC VỚI AI

1. AI đọc `claude.md` → xác định Phase/Bước hiện tại (dựa vào checklist mục 3).
2. AI nêu kế hoạch ngắn cho bước đó (file, hàm, test sẽ viết).
3. **Viết test trước** (hoặc song song) với fixture biết trước đáp án.
4. Viết code tối thiểu để pass test.
5. Chạy lệnh Checkpoint → gửi **Báo cáo** theo mẫu mục 0.
6. Cập nhật checkbox ở mục 3 của file này.
7. Gặp Gate 🛑 → dừng, chờ người dùng xác nhận.

---

## 8. NHẬT KÝ QUYẾT ĐỊNH (Decision Log)

| Ngày | Quyết định | Lý do | Người chốt |
|---|---|---|---|
| | Nguồn chính: _TBD (sau Phase 1)_ | | |
| | Lag quý / năm: 45 / 90 ngày _(chờ xác minh văn bản pháp lý)_ | Bảo thủ, đảm bảo PIT | |
| | Fundamental vào Core hay Optional: _TBD (sau Gate 4)_ | | |
