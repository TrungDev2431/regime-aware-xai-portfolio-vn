# Fiscal evidence and coverage

The search spans all **50 historical VN30 names × 33 quarters** from 2016Q4 to 2024Q4, including pre-sample history. It adds the DHG 2017Q4 gap to the contributor grid. This denominator includes periods before listing and after exit. It measures search coverage, not a regulatory obligation to file in every quarter.

|Stage|Companies|Company-quarters|
|---|---:|---:|
|Catalog search|50|1,650|
|At least one matched PDF|49|284|
|Candidate issuer archive date|6|179|
|Both a PDF and date candidate|6|174|
|Usable balance, including conservative dates|5|86|
|Included in the fixed four-issuer balance panel|4|83|

Of 1,650 keys, 1,471 have no linked issuer-day candidate, including 110 with a copy. Five candidate keys lack a recovered document. Another 88 keys have both kinds of evidence but fail the balance gate, including uncertain scope, date conflicts, unresolved corrections and incomplete extraction. The 1,564 unresolved keys remain excluded from the dated balance series. See [issuer totals](../../qc/issuer_totals.csv) and [every fiscal decision](../../qc/final_period_status.csv). Filter roster=true and read current alongside the earlier decision. The latter file retains four additional contributor names for continuity. Dates are candidates until checked. Additional KDC versions appear in followup_balances.

## Search and exclusions

The prior 200 PDFs remain intact. Content hashes identify 226 additional distinct PDFs, bringing the combined document store to 426. The new batch includes 80 PNJ and REE files, 86 KDC and NT2 files and 60 vendor copies. Some documents cover the same quarter. The archive includes announcements and non-roster evidence.

The CafeF FileBCTC index returned 2,246 consolidated links for 47 roster names on this grid. The inventory matches the historical listings and compares copies, including 2020 and 2024 Q3 where available. Archive membership, URL year, signing date, retrieval time and server modification time alone cannot date a historical value. Downloading every remaining undated copy would leave this limitation intact. The [vendor checks](../../qc/vendor_checks.csv) and [previous reconciliation](../../qc/financial_vintage_reconciliation.csv) identify the specific files.

The [secondary index](../../qc/secondary_catalog.csv) retains 88 pre-cutoff entries from the 50 public 24HMoney issuer pages. Vendor listing dates can predate upload paths. ROS 2020Q4 had a [dated listing](https://24hmoney.vn/report/16988/financialstatements) whose linked host did not resolve after three attempts. MWG's public report page yielded no historical links in the fetched markup. Earlier exchange, regulator, archive and company probes are in the [previous request history](../../qc/financial_source_inventory.csv). The [new request history](../../qc/field_requests.csv) includes hashes, failures and retries. These searches do not exhaust individual company sites or historical exchange mirrors. The remaining evidence needed per key is the consolidated filing, an issuer or exchange release tied to that exact version, and subsequent corrections or replacements.

|Issuer|Timing tier|Accepted balance documents|Distinct quarters|Use|
|---|---|---:|---:|---|
|FPT|A|26|19|Original control and pooled|
|REE|A|28|26|Pooled|
|HPG|B|37|27|Pooled|
|PNJ|B|12|11|Pooled|
|KDC|B|3|3|Separate availability series|
|NT2|C|0|0|Company accounts only|

A means an issuer posting day under the project rules. B uses a conservative archive day. Neither certifies intraday release time or historical immutability of a web link. C indicates insufficient evidence and E indicates a missing or unusable release link. The pooled panel inherits B timing. The [REE archive](https://www.reecorp.com/danh-muc-bao-cao/bao-cao-tai-chinh/) labels its posting column Ngày đăng. The [PNJ archive](https://www.pnj.com.vn/quan-he-co-dong/bao-cao-tai-chinh/) lists dates beside downloads. The 2023Q3 correction and same-day original are both quarantined. The [KDC archive](https://kdc.vn/vi/nha-dau-tu/bao-cao-tai-chinh/2024) supplied 36 PDFs from 44 links. Eight returned HTTP 500 after retries. One Q3 2022 entry shows January 2022 and fails date order. The [NT2 archive](https://www.pvpnt2.vn/quan-he-co-dong/bao-cao-tai-chinh?year=2024) supplied 50 reports without confirmed comparable consolidated scope. No standalone-to-group substitution was made.

## From a PDF to a feature

The [PNJ and REE ledger](../../qc/issuer_archives.csv) and [additional issuer ledger](../../qc/additional_archives.csv) identify posting source, title, original link and both hashes. Join the [first extraction](../../qc/issuer_fields.csv) or [follow-up extraction](../../qc/additional_fields.csv) on document_hash. Page is the one-based PDF page. Null pages flag missing or ambiguous extraction. The new parser evaluated eight rows per report including a second control total. It located 768 of 1,304 row candidates in 163 processed reports. The two late NT2 notices and the inconsistent KDC listing were excluded before extraction by the date screen. An extracted number alone does not qualify.

The balance check requires VND evidence, fiscal year, consolidation evidence, assets equal to total funding, and positive liabilities plus equity equal to assets. PNJ current-column OCR removes table rules and compares intact numeric tokens. For three stamped KDC totals, manual image review of row 440 was paired with exact checks on independently extracted rows 270, 300 and 400. The reference feed never fills absent values. Later differences can reflect revisions or extraction errors. Historical flows require period and row agreement. The new quarterly flow checks cover 6 REE net revenue, 13 REE and 13 KDC net income, 18 REE operating cash flow and 24 REE capital expenditure observations. Cash-flow amounts are year-to-date. These isolated fields lack a common cross-section. They are excluded from the fitted balance controls.

The [accepted field table](../../qc/all_verified_fields.csv) counts 392 document-field observations, comprising 318 balance fields in 106 statements plus 74 flows. This excludes control totals and the separate FPT valuation transcriptions. The [original field audit](../../qc/field_level_verification.csv) retains pre-existing provenance. Annual, interim review, quarterly and correction versions retain their own days. Comparative figures do not move back to the earlier period. Calendar availability starts on the next session and expires 185 days after quarter end. Beyond-calendar versions stay in the ledger with no in-sample availability. The as-of join prevents an amendment to an older period displacing a newer period.

The [fold audit](final/field_coverage.csv) counts candidate availability windows and actual model input coverage. [Model exposure](final/coverage.csv) counts the specific versions selected after overlaps. KDC 2017Q3, 2018Q3 and 2021Q2 yield 286 daily keys, including 23 training-design rows and zero test keys. This later recovery is kept separately to preserve the four-issuer comparison. Local reported figures, extracts, fitted models and raw documents remain excluded from distribution.
