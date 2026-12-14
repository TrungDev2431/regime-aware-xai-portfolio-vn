# Version and extraction audit

This record describes the earlier verification stage. See [final coverage](FUNDAMENTAL_RECOVERY_COVERAGE.md) and [feature use](FUNDAMENTAL_FEATURE_UTILIZATION.md) for the subsequent experiments.

The pipeline parsed text layers with pdftotext and ran local Tesseract 5.3.4 Vietnamese and English OCR for pages with sparse numeric text. Pages 1–12 cover the initial statement tables of many files. Longer notes and rotated tables can remain unreadable. Raw lines, page numbers, field codes, units, evidence hashes and comparisons remain in the local vintage table. See [field checks](../../qc/field_level_verification.csv). The candidate parser recognizes balance, income and cash-flow row codes. Industrial definitions are excluded for financial institutions. Comparative and ambiguous values remain quarantined. No inferred EBIT, EBITDA, EPS, book value per share, TTM or quarterly transformation from these scans entered the models.

Admission requires a dated issuer listing, a consolidated balance page with corresponding year, evidence of VND, unambiguous rows 270, 300 and 400 and exact equality of both 270 and 440 with liabilities plus equity. The [August 2019 FPT file](https://fpt.com/api/media/CBTT_FPT_BCTC_rieng_soat_xet_6_thang_2019_TV_fd45274660.pdf) linked from a consolidated listing actually shows a standalone balance on page 8. The original extraction passed the identity but disagreed with the reference by VND 19.50 trillion. The rejected fit survives in the private pre-cleanup backup only. The page decision remains in the publication evidence table. The final fit requires scope on the balance page itself. Two earlier FPT annual titles also point to identical file content. Neither entered the models.

Of 189 accepted cells, 148 agree exactly with the contributor reference. Agreement measures reconciliation and cannot certify the historical release. A changed reported value between accepted versions is coded RESTATED_VALUE for the comparison, including review and audit changes without assuming a formal restatement. The sequence is the order observed in recovered documents. Other unexplained discrepancies remain flagged against the reference. No contributor value was used to repair a document.

## Independent page review

Read page images separately from the parser. The following six total-asset extractions matched the original table cells exactly. This purposive sample measures six checks only. It cannot establish general OCR accuracy or bank coverage.

|Issuer and period|Earlier VND assets|Later VND assets|PDF pages|
|---|---:|---:|---|
|HPG 2018Q2|62,077,583,284,800|62,078,341,932,140|3 and 8, hashes beginning 493396 and 978652|
|HPG 2023Q2|176,294,073,727,869|176,243,321,739,441|[Quarterly p. 3](https://file.hoaphat.com.vn/hoaphat-com-vn/2023/07/bao-cao-tai-chinh-hop-nhat-qii-2023-mai.pdf) and [reviewed p. 8](https://file.hoaphat.com.vn/hoaphat-com-vn/2023/08/hpg-30-june-2023-consol-fs.pdf)|
|FPT 2023Q4|60,325,276,051,932|60,282,827,532,899|[Quarterly p. 5](https://fpt.com/api/media/20240124_FPT_Consolidated_Financial_Statements_for_Quarter_4_2023_8f28da3193.pdf) and [audited p. 10](https://fpt.com/api/media/20240312_FPT_Audited_Consolidated_Financial_Statements_of_2023_51f7eaa217.pdf)|

FPT Q4 was disclosed on 25 January 2024 and the audit on 12 March 2024. The two versions enter separately. The HPG June 2023 versions use 28 July and 29 August. The [universe of filings](../../qc/financial_vintage_reconciliation.csv) links the remaining candidate pages to source files. The earlier [assumed delays](SENSITIVITY_PROTOCOL.md) remain separate.

[Independent bank checks](../../qc/bank_review.csv) read page 9 of VCB and TCB FY2023 alongside OCR. Both used millions of VND. Multiplication by one million reproduced the contributor TCB value. VCB differed by +389,859,000,000 VND. Both remain tier E for timing. Together with the six industrial and technology checks, the eight reviewed cells matched the source images. This small, selected sample says little about extraction failures elsewhere.
