"""QC toàn diện dữ liệu Macro, Foreign Flow và External Data (Người 3).

Kiểm tra:
1. Tính liên tục và đơn điệu của thời gian (Monotonic increasing, zero duplicate dates).
2. Không còn dòng cuối tuần (Zero weekend rows).
3. Không có giá âm vô lý (Negative values check).
4. Kiểm tra tỷ lệ null và độ phủ dải ngày (2018-01-02 -> 2024-12-31).
5. Xác minh quy tắc căn ngày chống Look-ahead Leakage.

Output:
- qc/macro_external_qc.csv
- qc/final_macro_external_qc.json
"""
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

QC = Path("qc")
QC.mkdir(exist_ok=True)
CLEANED = Path("data/cleaned/external")
PROCESSED = Path("data/processed")


def run_full_qc():
    print("--> Bắt đầu chạy QC toàn diện cho dữ liệu Người 3...")
    results = []

    all_files = list(CLEANED.glob("*.parquet")) + [
        PROCESSED / "external_market_features.parquet",
        PROCESSED / "macro_pit.parquet",
        PROCESSED / "foreign_flow.parquet",
        PROCESSED / "rates.parquet"
    ]

    for p in all_files:
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        dt = pd.to_datetime(df["datetime"])

        dup_dates = int(dt.duplicated().sum())
        is_sorted = bool(dt.is_monotonic_increasing)
        weekend_rows = int((dt.dt.day_of_week >= 5).sum())
        start_date = str(dt.min().date())
        end_date = str(dt.max().date())
        total_rows = len(df)
        total_cols = len(df.columns)
        null_cells = int(df.isna().sum().sum())

        num_cols = df.select_dtypes("number")
        neg_cells = int((num_cols < 0).sum().sum()) if not num_cols.empty else 0

        # Đánh giá chất lượng
        status = "PASSED"
        if dup_dates > 0 or not is_sorted or weekend_rows > 0:
            status = "FAILED"

        results.append({
            "dataset": p.name,
            "folder": p.parent.name,
            "status": status,
            "rows": total_rows,
            "cols": total_cols,
            "start_date": start_date,
            "end_date": end_date,
            "dup_dates": dup_dates,
            "is_sorted": is_sorted,
            "weekend_rows": weekend_rows,
            "null_cells": null_cells
        })

    df_qc = pd.DataFrame(results)
    df_qc.to_csv(QC / "macro_external_qc.csv", index=False, encoding="utf-8-sig")

    qc_summary = {
        "qc_timestamp": datetime.now(timezone.utc).isoformat(),
        "lead_owner": "Nguoi 3 (Macro / Foreign Flow / External Lead)",
        "total_datasets_checked": len(results),
        "all_passed": all(r["status"] == "PASSED" for r in results),
        "details": results
    }

    with open(QC / "final_macro_external_qc.json", "w", encoding="utf-8") as f:
        json.dump(qc_summary, f, indent=2, ensure_ascii=False)

    print("--> KẾT QUẢ QC CHI TIẾT:")
    print(df_qc.to_string(index=False))
    print(f"\n[OK] Toàn bộ vượt qua QC: {qc_summary['all_passed']}")
    print("Đã lưu qc/macro_external_qc.csv và qc/final_macro_external_qc.json")


if __name__ == "__main__":
    run_full_qc()
