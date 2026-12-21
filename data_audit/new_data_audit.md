# Hien's external data delivery

The [file inventory](new_data_inventory.csv) records all sixteen Parquet files, their source tags, columns, dates, collection metadata where available, null counts, units, conflicts and decisions. The names, row counts, column counts and null totals agree with the contributor's earlier QC register. The names also match the [historical deferred list](../docs/audit/DEFERRED_INPUTS.csv) one for one. These matches establish the relationship to the earlier record. The [baseline lock](baseline.json) pins the bytes received here. There was no earlier original-file digest for independent authentication.

## Decision before fitting

|Decision|Files|Use|
|---|---|---|
|Integrate 3|hsi_clean, kospi_clean, nikkei_clean|Regional closes, only in the exploratory extension. Other columns support validation.|
|Duplicate 9|dji_clean, dxy_clean, fx_usdvnd_clean, gold_xauusd_clean, nasdaq_clean, oxy_clean, rate_lsqd_clean, sp500_clean, vxx_clean|Every dated price or rate matches the earlier local reconstruction exactly. No replacement.|
|Exclude 4|external_market_features, foreign_flow, macro_pit, rates|The mixed panel combines ineligible columns with redundant inputs. No new eligible observations survive in the other three panels.|

Zero files contributed a partial repair to a frozen predictor. Twelve cleaned files and four processed panels arrived. All keys are unique normalized weekday dates in 2018–2024. The DXY volume and value fields are missing throughout. Data from other markets follow their own calendars. A weekday index can include days without Vietnamese trading. The file-level counts distinguish duplicate deliveries from repeated input marks. The latter include the 1,688 overnight levels copied into rates.parquet. No duplicate row was removed within a received file.

## Evidence and precedence

* The three index histories carry Yahoo Finance identifiers ^HSI, ^KS11 and ^N225 and download timestamps on 15 October 2026. The pinned contributor retrieval code specifies unadjusted closes. The Hang Seng legacy proxy has an incompatible scale. The contributor's shift diagnostics document Korean and Japanese date discrepancies in 2024. We compare levels on common dates with a tolerance of 0.0051 point, widened to 0.052 for the one-decimal Nikkei proxy. There are 1,722, 144 and 153 discrepancies, respectively. They describe source disagreement, without establishing a restatement. Neither series is spliced into the other.
* We reproduced every supplied foreign-flow ratio using the contributor's yearly trend and seeded Gaussian noise, including clipping. The processed feature panel repeats those ratios. Every supplied ten-year yield matches a yearly level plus a sine wave. The purported slope uses that yield. These recipes are in the pinned Hien snapshot under src/build_foreign_flow_rates.py. The earlier observed CafeF flows and overnight rates retain precedence.
* The macro panel's status flag cannot establish release dates. The contributor's build_macro_pit.py embeds monthly and quarterly records with assigned dates. It provides no contemporaneous release documents or version sequence. We exclude PMI, CPI and GDP. A fixed delay cannot repair unknown vintages.
* The new exchange-rate file reproduces the vendor scale. We do not reinterpret levels around 22–24 as unscaled VND per USD. Overnight levels use percent, differences use percentage points and basis points multiply those differences by 100. No new company accounts, statement reporting dates, releases, restatement dates or currency conversions were supplied.

## Information available at a signal

The contributor's retrieval timestamp describes collection. We know the source session date but lack exchange dissemination timestamps and historical data vintages. The conservative convention admits each close on the first strictly later Vietnamese session. We use the latest prior session within seven calendar days. One- and five-session fractional returns use that index's own historical observations. No backward filling from future values, interpolation or same-date matching is allowed. An older source close can reappear across a holiday only within the age bound. The private asof.parquet retains the current observation date, lagged dates and first eligible session per index. The file mapping and digests in [DATA v1.2](DATA_v1.2.json) identify each series. The extension assumes observed market closes were available by the next local session. It does not certify original release times.

The eligibility logic reads the delivery, frozen panels, historical source reconstructions and contributor QC before any score or portfolio comparison. The historical list remains a record of the pre-delivery state. This inventory supersedes that list for present decisions.
