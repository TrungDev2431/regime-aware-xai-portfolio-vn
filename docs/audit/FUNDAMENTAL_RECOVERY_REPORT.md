# Recovery acceptance · 15 December 2026

**Available-universe experiments ran. Fiscal recovery is partial. Strict valuation remains blocked.** The corrected scope replaces the former capacity-based requirement. DATA v1.0 and DATA v1.1 remain unchanged. Six RECOVERY v1 manifests in qc separate [available](../../qc/RECOVERY_available_v1.json), [stress](../../qc/RECOVERY_liquid20_v1.json), [accounting](../../qc/RECOVERY_accounting_v1.json), [capital](../../qc/RECOVERY_capital_v1.json), [external market](../../qc/RECOVERY_market_v1.json) and [combined](../../qc/RECOVERY_combined_v1.json) artifacts. The capital manifest documents exclusions.

## Decisions and evidence

[Data discovery](FUNDAMENTAL_SOURCE_DISCOVERY.md) · [Publication evidence](PUBLICATION_DATE_VERIFICATION.md) · [Vintage audit](HISTORICAL_VINTAGE_AUDIT.md) · [Shares](SHARES_HISTORY_VERIFICATION.md) · [Valuation](VALUATION_RECONSTRUCTION.md) · [Available securities](AVAILABLE_UNIVERSE_QC.md) · [Actions](AVAILABLE_ACTIONS.md)

All tests are exploratory extensions. The 53 earlier scores remain unchanged. The [81-specification matrix](recovered/MODEL_FEATURE_USAGE_MATRIX.csv) adds 11 available-set specifications, three higher-liquidity variants, 12 recovered-input specifications and two constant controls. The [264 portfolio scenarios](recovered/PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv) include fee and rule variants. The count describes configurations, including equal numerical results. Repeated baseline controls, duplicate index paths and the placebo eligible-universe benchmark are omitted from new counts. See [data usage](recovered/DATASET_UTILIZATION_MATRIX.csv), [traceability](recovered/REQUIREMENTS_TRACEABILITY.csv) and [27 paired comparisons](recovered/paired.csv).

At 20 bp, momentum leads the available set at 0.851 Sharpe. Global scores 0.678 and mixture scores 0.257. The higher liquidity floor reverses the order of the two learners. The test covers 47 labeled month ends and 978 daily portfolio returns. Paired 95% intervals use 2,000 circular resamples with three-month and 63-session blocks, fixed fits and no multiple-testing adjustment. The regime advantage remains uncertain.

Only 19 FPT and 27 Hòa Phát fiscal keys have usable balance vintages. Model A uses FPT only, B uses Hòa Phát only, both uses two separate pairs of inputs, mask uses A coverage alone and augmented adds A to the external extension. [Monthly coverage](../../qc/fundamental_coverage_by_year.csv) preserves all scored rows with training-median imputation. The number of covered names cannot support a five-name complete-case portfolio. Feature availability may identify the issuer. The merged full-coverage control has the same dates, names, labels, configuration and rules.

The A mixture IC rises from 0.0453 to 0.0579. [SHAP](../../qc/recovered_shap.csv) is zero for both added fields in every test state. With two constants in their place all 6,882 scores match exactly, including all ranks. The apparent gain is consistent with column sampling changing when input count changes. The global A model has IC 0.0130 and Sharpe 0.501. Against constants, IC changes by +0.0104 [−0.0019, 0.0226] and Sharpe by +0.103 [−0.074, 0.282]. There is no reliable incremental accounting result.

## Macro and flow

[Recovery map](../../qc/macro_recovery.csv) compares all 16 products. Nine cleaned Alpha series reproduce reported dimensions. Byte identity with missing contributor files is unknown. Yahoo returned 429 for HSI, KOSPI and Nikkei. The Alpha HSI range is inconsistent with the intended index and other calendars differ. No rate-limit bypass was attempted. Observed overnight rates, market-wide CafeF flow and the external design support three partial replacements. The 1,748-session flow panel has calendar gaps. Aggregate flow cannot substitute for issuer trades. Hien's generated yields, simulated flow and manually entered macro values remain excluded. CPI, PMI, GDP, credit and bond series require timestamped release histories.

The new external controls are prior-date changes in the Alpha Nasdaq futures proxy and Occidental, a single equity. An additional calendar day protects against session uncertainty. These are market proxies with roll and adjustment risks. Inputs are distinct from macro release vintages. The joint global model's IC falls from 0.0743 to 0.0495. No retrospectively favored variant replaces Core.

## Reproduction

Use the authorized original inputs, Python environment and original and extended runs in the [earlier instructions](scope/REPRODUCIBILITY_REPORT.md). Install Poppler and Tesseract 5 with English and Vietnamese trained data, Pandoc, XeLaTeX and Lato. Acquisition is resumable against data/recovery/v2 and stores SHA-256 objects plus a JSON-lines attempt log. Commands for a new private acquisition follow. Network responses can change. Retain the current objects and use a fresh workspace for a different vintage.

```bash
python -m scripts.disclosures pilot
python -m scripts.disclosures pdf
python -m scripts.disclosures all
python -c 'from scripts.disclosures import getfpt, annual_sample; getfpt(); annual_sample()'
python -m scripts.ocr_reports 1 12
python -m scripts.vintages
python -m scripts.financial_panel
python -m scripts.bank_review
python -m scripts.trailing_audit
python -m scripts.restore_macro
python -m scripts.available
python -m scripts.recovered_models
python -m scripts.placebo
```

Use absent experiment directories for training. The manual cross-checks require the original document hashes and the old share notices. New downloads may need fresh page review. On existing outputs run the following.

```bash
python -m scripts.check_recovery
python -m scripts.deliver_recovery
python -m pytest -v tests data/snapshots/Trung/tests
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

Select Recovery in the sidebar. [Independent checks](evidence/recovered-check.log) rebuilt eligibility and adjusted marks, selected balances by date, restored predictors and checked mean and monthly IC. [Portfolio verification](evidence/recovery-verification.json) rebuilt cash and daily NAV in all four new runs. [103 tests passed](evidence/recovery-tests.log). Exact refitting of every new configuration in a second environment remains untested. This evidence supports a bounded historical study. Full fiscal coverage, verified valuation, official total returns, stock-level foreign flows and release-vintage macro comparisons remain open. Use the [per-key handoff](../../qc/disclosure_recovery_status.csv) for missing documents and corroborating evidence.
