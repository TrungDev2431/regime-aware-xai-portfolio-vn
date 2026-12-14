> **Historical checkpoint.** The [current recovery audit](FUNDAMENTAL_RECOVERY_REPORT.md) supersedes prior archive requests. The actual 49-name A–V inventory has been tested and partial issuer vintages recovered.

# Independent data verification

Core passed with limitations for adjusted proxy research only. See qc/FINAL_QC_REPORT.json and the checks in data.freeze. The gate initially rejected a VN30 discontinuity and floating-point range inconsistency. The final path selects the corroborated index series and applies identical scaling to OHLC.

|Original issue|Recomputation and decision|
|---|---|
|49 names|49 Alpha originals. Historical roster union has 50 with ROS.|
|FRT and APH|Neither has an original file or a verified roster entry. No invented bars.|
|HDB|One original, one adjusted series and one sector row. Keep one security.|
|File counts|29 adjusted files complement 49 originals. The adjusted folder alone is incomplete.|
|103 versus 102|GVR first bar has no prior return. Validate the other factors against cumulative OHLC and reciprocal volume with allowance for four-decimal factor rounding. Do not infer dividends from these events.|
|Breadth|Legacy series spans 1,827 rows. Replace using session-level roster eligibility.|
|Dispersion|Same legacy calendar defect. Recompute from the current panel.|
|QC currency|Recalculate all core checks. Contributor status is advisory.|
|Corporate actions|Vendor prices, explicit MWG repair and unresolved event identities. No comprehensive official verification.|
|Expansion|No 1,921-name archive in fetched trees. Candidate filter remains unvalidated.|
|Fundamentals|All 1,781 records use regulatory lag. Accounting residuals by template in fundamental_qc.csv. No original revision timestamps. Exclude valuations despite internally consistent capitalization arithmetic.|
|Flow|Reject seeded series. Retrieve observed market trades, validate both net identities and denominators, retain partial coverage only.|
