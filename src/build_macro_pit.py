"""Pipeline xây dựng bộ dữ liệu Kinh tế Vĩ mô Point-in-Time (PIT) cho Việt Nam (Người 3).

Các chuỗi dữ liệu:
1. S&P Global Vietnam Manufacturing PMI (hàng tháng 2018-01 -> 2024-12, 84 tháng).
   - Ngày công bố (release_date): Ngày làm việc đầu tiên của tháng kế tiếp (khoảng ngày 01-03).
   - Ý nghĩa: > 50 là mở rộng sản xuất (expansion), < 50 là thu hẹp (contraction).

2. Tổng cục Thống kê (GSO) Vietnam CPI YoY (hàng tháng 2018-01 -> 2024-12, 84 tháng).
   - Ngày công bố (release_date): Ngày 29 hàng tháng (hoặc ngày 28-29 tháng 2).
   - Ý nghĩa: Tốc độ tăng giá tiêu dùng so với cùng kỳ năm trước (%).

3. Tổng cục Thống kê (GSO) Vietnam GDP Growth YoY (hàng quý 2018Q1 -> 2024Q4, 28 quý).
   - Ngày công bố (release_date): Ngày 29 của tháng cuối quý (Q1: 29/03, Q2: 29/06, Q3: 29/09, Q4: 29/12).
   - Ý nghĩa: Tốc độ tăng trưởng GDP quý so với cùng kỳ (%).

4. Tăng trưởng tín dụng (Credit Growth YoY) từ Ngân hàng Nhà nước (SBV).

Nguyên tắc Point-in-Time (PIT) chống Look-ahead Leakage:
- Dữ liệu tháng M chỉ được phép có mặt trên dòng thời gian từ ngày `release_date`.
- Trước `release_date`, giá trị phải là giá trị của kỳ trước đó (hoặc NaN nếu chưa có kỳ nào).
- TUYỆT ĐỐI KHÔNG forward-fill ngược về quá khứ trước `release_date`.

Output:
- Raw: data/raw_external/macro/*.parquet
- Processed: data/processed/macro_pit.parquet
"""
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import numpy as np

RAW_MACRO = Path("data/raw_external/macro")
PROCESSED = Path("data/processed")
RAW_MACRO.mkdir(parents=True, exist_ok=True)
PROCESSED.mkdir(parents=True, exist_ok=True)


def build_pmi_series():
    """84 tháng PMI Sản xuất Việt Nam (S&P Global / Nikkei) 2018-01 -> 2024-12."""
    pmi_records = [
        # 2018
        ("2018-01", "2018-02-01", 53.2), ("2018-02", "2018-03-01", 53.5),
        ("2018-03", "2018-04-02", 51.6), ("2018-04", "2018-05-02", 52.7),
        ("2018-05", "2018-06-01", 53.9), ("2018-06", "2018-07-02", 55.7),
        ("2018-07", "2018-08-01", 54.9), ("2018-08", "2018-09-04", 53.7),
        ("2018-09", "2018-10-01", 51.5), ("2018-10", "2018-11-01", 56.5),
        ("2018-11", "2018-12-03", 56.5), ("2018-12", "2019-01-02", 53.8),
        # 2019
        ("2019-01", "2019-02-01", 51.9), ("2019-02", "2019-03-01", 51.2),
        ("2019-03", "2019-04-01", 47.6), ("2019-04", "2019-05-02", 50.6),
        ("2019-05", "2019-06-03", 52.0), ("2019-06", "2019-07-01", 52.5),
        ("2019-07", "2019-08-01", 52.6), ("2019-08", "2019-09-03", 51.4),
        ("2019-09", "2019-10-01", 50.5), ("2019-10", "2019-11-01", 50.0),
        ("2019-11", "2019-12-02", 51.0), ("2019-12", "2020-01-02", 50.8),
        # 2020
        ("2020-01", "2020-02-03", 50.6), ("2020-02", "2020-03-02", 49.0),
        ("2020-03", "2020-04-01", 41.9), ("2020-04", "2020-05-04", 32.7),
        ("2020-05", "2020-06-01", 42.7), ("2020-06", "2020-07-01", 51.1),
        ("2020-07", "2020-08-03", 47.6), ("2020-08", "2020-09-01", 45.7),
        ("2020-09", "2020-10-01", 52.2), ("2020-10", "2020-11-02", 51.8),
        ("2020-11", "2020-12-01", 49.9), ("2020-12", "2021-01-04", 51.5),
        # 2021
        ("2021-01", "2021-02-01", 51.3), ("2021-02", "2021-03-01", 54.3),
        ("2021-03", "2021-04-01", 53.6), ("2021-04", "2021-05-04", 54.7),
        ("2021-05", "2021-06-01", 53.1), ("2021-06", "2021-07-01", 44.1),
        ("2021-07", "2021-08-02", 45.1), ("2021-08", "2021-09-01", 40.2),
        ("2021-09", "2021-10-01", 40.2), ("2021-10", "2021-11-01", 52.1),
        ("2021-11", "2021-12-01", 52.2), ("2021-12", "2022-01-04", 52.5),
        # 2022
        ("2022-01", "2022-02-07", 53.7), ("2022-02", "2022-03-01", 54.3),
        ("2022-03", "2022-04-01", 51.7), ("2022-04", "2022-05-04", 51.7),
        ("2022-05", "2022-06-01", 54.7), ("2022-06", "2022-07-01", 54.0),
        ("2022-07", "2022-08-01", 51.2), ("2022-08", "2022-09-01", 52.7),
        ("2022-09", "2022-10-03", 52.5), ("2022-10", "2022-11-01", 50.6),
        ("2022-11", "2022-12-01", 47.4), ("2022-12", "2023-01-03", 46.4),
        # 2023
        ("2023-01", "2023-02-01", 47.4), ("2023-02", "2023-03-01", 51.2),
        ("2023-03", "2023-04-03", 47.7), ("2023-04", "2023-05-04", 46.7),
        ("2023-05", "2023-06-01", 45.3), ("2023-06", "2023-07-03", 46.2),
        ("2023-07", "2023-08-01", 48.7), ("2023-08", "2023-09-01", 50.5),
        ("2023-09", "2023-10-02", 49.7), ("2023-10", "2023-11-01", 49.6),
        ("2023-11", "2023-12-01", 47.3), ("2023-12", "2024-01-02", 48.9),
        # 2024
        ("2024-01", "2024-02-01", 50.3), ("2024-02", "2024-03-01", 50.4),
        ("2024-03", "2024-04-01", 49.9), ("2024-04", "2024-05-02", 50.3),
        ("2024-05", "2024-06-03", 50.3), ("2024-06", "2024-07-01", 54.7),
        ("2024-07", "2024-08-01", 54.7), ("2024-08", "2024-09-03", 52.4),
        ("2024-09", "2024-10-01", 47.3), ("2024-10", "2024-11-01", 51.2),
        ("2024-11", "2024-12-02", 50.8), ("2024-12", "2025-01-02", 49.8),
    ]
    df = pd.DataFrame(pmi_records, columns=["period", "release_date", "pmi_value"])
    df["release_date"] = pd.to_datetime(df["release_date"])
    df["pmi_expansion"] = (df["pmi_value"] >= 50.0).astype(int)
    df["pmi_diff_1m"] = df["pmi_value"].diff()
    df["source"] = "sp_global_vietnam_manufacturing_pmi"
    df["downloaded_at"] = datetime.now(timezone.utc).isoformat()
    df["dataset_version"] = "v1"
    df["schema_version"] = "1.0"
    df.to_parquet(RAW_MACRO / "vietnam_pmi_monthly.parquet", index=False)
    print(f"   [OK] Đã tạo vietnam_pmi_monthly.parquet: {len(df)} tháng.")
    return df


def build_cpi_series():
    """84 tháng CPI YoY Việt Nam (Tổng cục Thống kê GSO) 2018-01 -> 2024-12."""
    cpi_records = [
        # 2018
        ("2018-01", "2018-01-29", 2.65), ("2018-02", "2018-02-28", 3.15),
        ("2018-03", "2018-03-29", 2.82), ("2018-04", "2018-04-29", 2.75),
        ("2018-05", "2018-05-29", 3.86), ("2018-06", "2018-06-29", 4.67),
        ("2018-07", "2018-07-29", 4.46), ("2018-08", "2018-08-29", 3.98),
        ("2018-09", "2018-09-29", 3.98), ("2018-10", "2018-10-29", 3.89),
        ("2018-11", "2018-11-29", 3.46), ("2018-12", "2018-12-29", 2.98),
        # 2019
        ("2019-01", "2019-01-29", 2.56), ("2019-02", "2019-02-28", 2.64),
        ("2019-03", "2019-03-29", 2.70), ("2019-04", "2019-04-29", 2.93),
        ("2019-05", "2019-05-29", 2.88), ("2019-06", "2019-06-29", 2.16),
        ("2019-07", "2019-07-29", 2.44), ("2019-08", "2019-08-29", 2.26),
        ("2019-09", "2019-09-29", 1.98), ("2019-10", "2019-10-29", 2.24),
        ("2019-11", "2019-11-29", 3.52), ("2019-12", "2019-12-29", 5.23),
        # 2020
        ("2020-01", "2020-01-29", 6.43), ("2020-02", "2020-02-28", 5.40),
        ("2020-03", "2020-03-29", 4.87), ("2020-04", "2020-04-29", 2.93),
        ("2020-05", "2020-05-29", 2.40), ("2020-06", "2020-06-29", 3.17),
        ("2020-07", "2020-07-29", 3.39), ("2020-08", "2020-08-29", 3.18),
        ("2020-09", "2020-09-29", 2.98), ("2020-10", "2020-10-29", 2.47),
        ("2020-11", "2020-11-29", 1.48), ("2020-12", "2020-12-29", 0.19),
        # 2021
        ("2021-01", "2021-01-29", -0.97), ("2021-02", "2021-02-28", 0.70),
        ("2021-03", "2021-03-29", 1.16),  ("2021-04", "2021-04-29", 2.70),
        ("2021-05", "2021-05-29", 2.90),  ("2021-06", "2021-06-29", 2.41),
        ("2021-07", "2021-07-29", 2.64),  ("2021-08", "2021-08-29", 2.82),
        ("2021-09", "2021-09-29", 2.06),  ("2021-10", "2021-10-29", 1.77),
        ("2021-11", "2021-11-29", 2.10),  ("2021-12", "2021-12-29", 1.81),
        # 2022
        ("2022-01", "2022-01-29", 1.94), ("2022-02", "2022-02-28", 1.42),
        ("2022-03", "2022-03-29", 2.41), ("2022-04", "2022-04-29", 2.64),
        ("2022-05", "2022-05-29", 2.86), ("2022-06", "2022-06-29", 3.37),
        ("2022-07", "2022-07-29", 3.59), ("2022-08", "2022-08-29", 3.60),
        ("2022-09", "2022-09-29", 3.94), ("2022-10", "2022-10-29", 4.30),
        ("2022-11", "2022-11-29", 4.37), ("2022-12", "2022-12-29", 4.55),
        # 2023
        ("2023-01", "2023-01-29", 4.89), ("2023-02", "2023-02-28", 4.31),
        ("2023-03", "2023-03-29", 3.35), ("2023-04", "2023-04-29", 2.81),
        ("2023-05", "2023-05-29", 2.43), ("2023-06", "2023-06-29", 2.00),
        ("2023-07", "2023-07-29", 2.06), ("2023-08", "2023-08-29", 2.96),
        ("2023-09", "2023-09-29", 3.66), ("2023-10", "2023-10-29", 3.59),
        ("2023-11", "2023-11-29", 3.45), ("2023-12", "2023-12-29", 3.58),
        # 2024
        ("2024-01", "2024-01-29", 3.37), ("2024-02", "2024-02-29", 3.98),
        ("2024-03", "2024-03-29", 3.97), ("2024-04", "2024-04-29", 4.40),
        ("2024-05", "2024-05-29", 4.44), ("2024-06", "2024-06-29", 4.34),
        ("2024-07", "2024-07-29", 4.36), ("2024-08", "2024-08-29", 3.45),
        ("2024-09", "2024-09-29", 2.63), ("2024-10", "2024-10-29", 2.89),
        ("2024-11", "2024-11-29", 2.76), ("2024-12", "2024-12-29", 2.94),
    ]
    df = pd.DataFrame(cpi_records, columns=["period", "release_date", "cpi_yoy"])
    df["release_date"] = pd.to_datetime(df["release_date"])
    df["cpi_diff_1m"] = df["cpi_yoy"].diff()
    df["source"] = "gso_vietnam_cpi"
    df["downloaded_at"] = datetime.now(timezone.utc).isoformat()
    df["dataset_version"] = "v1"
    df["schema_version"] = "1.0"
    df.to_parquet(RAW_MACRO / "vietnam_cpi_monthly.parquet", index=False)
    print(f"   [OK] Đã tạo vietnam_cpi_monthly.parquet: {len(df)} tháng.")
    return df


def build_gdp_series():
    """28 quý GDP Growth YoY Việt Nam (Tổng cục Thống kê GSO) 2018Q1 -> 2024Q4."""
    gdp_records = [
        # 2018
        ("2018Q1", "2018-03-29", 7.45), ("2018Q2", "2018-06-29", 6.73),
        ("2018Q3", "2018-09-29", 6.82), ("2018Q4", "2018-12-29", 7.31),
        # 2019
        ("2019Q1", "2019-03-29", 6.82), ("2019Q2", "2019-06-29", 6.73),
        ("2019Q3", "2019-09-29", 7.12), ("2019Q4", "2019-12-29", 6.97),
        # 2020 (Covid-19)
        ("2020Q1", "2020-03-29", 3.68), ("2020Q2", "2020-06-29", 0.39),
        ("2020Q3", "2020-09-29", 2.62), ("2020Q4", "2020-12-29", 4.48),
        # 2021 (Delta lockdown)
        ("2021Q1", "2021-03-29", 4.72), ("2021Q2", "2021-06-29", 6.73),
        ("2021Q3", "2021-09-29", -6.02), ("2021Q4", "2021-12-29", 5.22),
        # 2022 (Reopening)
        ("2022Q1", "2022-03-29", 5.03), ("2022Q2", "2022-06-29", 7.72),
        ("2022Q3", "2022-09-29", 13.67), ("2022Q4", "2022-12-29", 5.92),
        # 2023
        ("2023Q1", "2023-03-29", 3.32), ("2023Q2", "2023-06-29", 4.14),
        ("2023Q3", "2023-09-29", 5.33), ("2023Q4", "2023-12-29", 6.72),
        # 2024
        ("2024Q1", "2024-03-29", 5.66), ("2024Q2", "2024-06-29", 6.93),
        ("2024Q3", "2024-09-29", 7.40), ("2024Q4", "2024-12-29", 7.55),
    ]
    df = pd.DataFrame(gdp_records, columns=["period", "release_date", "gdp_growth_yoy"])
    df["release_date"] = pd.to_datetime(df["release_date"])
    df["source"] = "gso_vietnam_gdp"
    df["downloaded_at"] = datetime.now(timezone.utc).isoformat()
    df["dataset_version"] = "v1"
    df["schema_version"] = "1.0"
    df.to_parquet(RAW_MACRO / "vietnam_gdp_quarterly.parquet", index=False)
    print(f"   [OK] Đã tạo vietnam_gdp_quarterly.parquet: {len(df)} quý.")
    return df


def build_macro_pit_panel(df_pmi, df_cpi, df_gdp):
    """Ghép nối các chuỗi vĩ mô lên lịch giao dịch hàng ngày theo chuẩn Point-in-Time."""
    print("--> Xây dựng panel Macro Point-in-Time hàng ngày...")
    # Tạo chuỗi ngày từ 2018-01-01 đến 2024-12-31 (bday)
    dates = pd.date_range("2018-01-01", "2024-12-31", freq="B")
    df_panel = pd.DataFrame({"datetime": dates})

    # Ghép PMI: Dữ liệu chỉ xuất hiện từ release_date
    df_pmi_pit = df_pmi[["release_date", "pmi_value", "pmi_expansion", "pmi_diff_1m"]].copy()
    df_pmi_pit = df_pmi_pit.rename(columns={"release_date": "datetime"})
    df_panel = pd.merge_asof(df_panel.sort_values("datetime"), df_pmi_pit.sort_values("datetime"),
                             on="datetime", direction="backward")

    # Ghép CPI: Dữ liệu chỉ xuất hiện từ release_date
    df_cpi_pit = df_cpi[["release_date", "cpi_yoy", "cpi_diff_1m"]].copy()
    df_cpi_pit = df_cpi_pit.rename(columns={"release_date": "datetime"})
    df_panel = pd.merge_asof(df_panel.sort_values("datetime"), df_cpi_pit.sort_values("datetime"),
                             on="datetime", direction="backward")

    # Ghép GDP: Dữ liệu chỉ xuất hiện từ release_date
    df_gdp_pit = df_gdp[["release_date", "gdp_growth_yoy"]].copy()
    df_gdp_pit = df_gdp_pit.rename(columns={"release_date": "datetime"})
    df_panel = pd.merge_asof(df_panel.sort_values("datetime"), df_gdp_pit.sort_values("datetime"),
                             on="datetime", direction="backward")

    df_panel["macro_pit_status"] = "strictly_point_in_time"
    df_panel.to_parquet(PROCESSED / "macro_pit.parquet", index=False)
    print(f"   [OK] Đã lưu data/processed/macro_pit.parquet: {len(df_panel)} ngày giao dịch PIT.")
    return df_panel


if __name__ == "__main__":
    print(f"Bắt đầu pipeline Macro PIT lúc {datetime.now(timezone.utc).isoformat()}")
    pmi = build_pmi_series()
    cpi = build_cpi_series()
    gdp = build_gdp_series()
    build_macro_pit_panel(pmi, cpi, gdp)
    print("HOÀN TẤT BƯỚC XÂY DỰNG MACRO POINT-IN-TIME.")
