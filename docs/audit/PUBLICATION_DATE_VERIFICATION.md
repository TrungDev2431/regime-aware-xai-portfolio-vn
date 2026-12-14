# Publication evidence and availability

This record describes the earlier verification stage. See [final coverage](FUNDAMENTAL_RECOVERY_COVERAGE.md) and [feature use](FUNDAMENTAL_FEATURE_UTILIZATION.md) for the subsequent experiments.

[Evidence by document](../../qc/publication_date_evidence.csv) links issuer listings and files to independent content hashes. [Period-level disposition](../../qc/disclosure_recovery_status.csv) covers all 1,781 fiscal keys including the exact issuer, period, requested evidence and attempted sources. See [discovery](FUNDAMENTAL_RECOVERY_COVERAGE.md) for source constraints.

|Field|Interpretation|
|---|---|
|Trung period_end, fiscal_period and CafeF Quarter, Year, Time|Fiscal end or period label only|
|Trung available_date with regulatory_lag|Constructed reporting delay, generally 45 calendar days or 90 for Q4 with calendar handling. Neither a measured publication nor an independently confirmed deadline.|
|downloaded_at, retrieved_at, created_at|Acquisition or processing metadata|
|HTTP Last-Modified, PDF creation, filename dates|Unknown relation to public availability|
|Statement signature or auditor signature|Signing events only. Missing or unreviewed dates remain null.|
|FPT actualPublishedAt|Issuer disclosure day linked to the identified PDF. Tier A requires field and scope checks.|
|Hòa Phát archive time label|Confirmed issuer listing date. Tier B uses this day conservatively.|
|Vendor-only archive links|Document discovery only. No verified first-publication clock.|

All admitted dates are day precision in Asia/Ho_Chi_Minh. No invented midnight publication timestamp. The first qualifying trading session is strictly after the calendar day. Effective availability ends at the next accepted vintage for the same field and fiscal period. At signal time the panel additionally selects the latest fiscal period and expires after 185 days from period end. Events beyond the frozen calendar are retained in the registry with no in-sample availability. Historical first release across every dissemination channel is unknown.

The fiscal register retains all original rows at tier D. Separately, the recovered register assigns 19 fiscal keys to A, 27 to B, 18 to C and 1,717 to E. Tier E includes 58 with an undated copy, 1,488 with index metadata alone and 171 without an identified consolidated listing. These are key counts. The document-level counts include capital notices and duplicate listings. A/B applies only to the three accepted balance fields.
