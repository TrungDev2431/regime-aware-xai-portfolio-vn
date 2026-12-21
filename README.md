# Regime-Aware Explainable ML for VN30 Stock Selection

This data mining project investigates whether market regimes improve VN30 stock rankings and portfolio performance after trading costs. It uses historical index membership from **2018–2024**, with four annual test folds from **2021–2024**. The portfolio selects five stocks, trades at the next session's close, and pays **20 basis points per purchase or sale**.

[Research report](report/report.pdf) · [Presentation slides](slides/presentation.pdf) · [Defense notes](DEFENSE_NOTES.md) · [Scientific audit](FINAL_SCIENTIFIC_AUDIT.md)

## Main results

| Model | Inputs | Mean Rank IC | Net Sharpe |
|---|---|---:|---:|
| M0 | Stock features | 0.0112 | 0.397 |
| M1 | Stock features and market indicators | 0.0561 | 0.349 |
| M2 | Stock features and GMM regime probabilities | 0.0453 | 0.462 |
| M3 | Stock features, market indicators, and GMM regime probabilities | 0.0583 | 0.261 |
| Momentum | Trailing 60-session return | 0.0428 | 0.777 |

Across 47 labeled months, M2 improves mean Rank IC over M0 by **0.0341**, with a paired 95% bootstrap interval of **[−0.0111, 0.0783]**. The estimated gain over a model that already has market indicators is **0.0022** for M3 versus M1. Momentum has the highest net Sharpe in the table. Portfolio results are sensitive to the inclusion of 2022, transaction costs, and the feature set. [Main results table](report/tables/scores.tex) · [Paired intervals](report/tables/paired.csv) · [Year-by-year influence](report/tables/influence.csv)

### DATA v1.2

Three of the 16 additional files provide 5,150 source sessions across the Hang Seng, KOSPI, and Nikkei 225 indexes. The matched comparison adds six lagged returns to the expanded feature set. Mean Rank IC falls for both the global and regime-aware models, and all four paired intervals for changes in Rank IC and Sharpe include zero.

Financial coverage totals 86 usable issuer-quarters. Balance-sheet values are available before imputation for 112 of 1,431 monthly stock scores. In the regime-aware financial experiment, using those values yields a net Sharpe difference of **0.0022** over a missingness-only control, with a 95% interval of **[−0.2395, 0.2051]**. [Data validation](DATA_V1_2_VALIDATION.md) · [Matched results](results/v12/paired.csv)

## Run from a GitHub clone

Use Python 3.12 and run the commands from the repository root. The clone includes aggregate data for verifying the reported results, running public dashboard views, and building the report and slides. The document build requires latexmk, pdfLaTeX, BibTeX, Beamer, Latin Modern, microtype, placeins, and natbib.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.run_updated_experiments public
python -m pytest -q tests/test_hien.py
```

Launch the dashboard and open http://127.0.0.1:8501. **Extended comparisons**, **Evidence recovery**, and **Feature audit** use the published tables. Stock rankings, per-stock SHAP explanations, and daily portfolio views require verified artifacts in `outputs/`.

```bash
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

## Full reproduction with authorized data

The full run requires local Alpha data, raw CafeF files, financial disclosures, contributor snapshots, processed data, and fitted artifacts. The reproduction guide gives the expected paths and hashes. Backup archives and historical comparison files also stay in the local workspace. [Reproduction guide](EXPERIMENT_REPRODUCIBILITY.md)

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python scripts/check_freeze.py
python -m scripts.run_updated_experiments --replicate
python -m pytest -q -p no:cacheprovider tests data/snapshots/Trung/tests
```

The audit rates Core Research **PASS WITH LIMITATIONS**. Full Research still requires more complete financial disclosure histories, historical point-in-time data vintages, and evidence on actual trade execution. [Research limitations](docs/LIMITATIONS.md) · [DATA v1.2 execution log](results/v12/execution.log)

## Repository layout

| Path | Purpose |
|---|---|
| [src/vnresearch](src/vnresearch), [config](config), [scripts](scripts) | Research pipeline, experiment configuration, and verification |
| [dashboard](dashboard), [tests](tests) | Results dashboard and automated tests |
| [report](report), [slides](slides) | LaTeX sources, PDFs, tables, and figures |
| [results](results), [docs/audit/final](docs/audit/final) | Aggregate results and experiment registries |
| [qc](qc), [data_audit](data_audit), [docs](docs) | Data quality checks, provenance, and research documentation |

[Research proposal](regime_aware_quant_research_full_report.md) · [Data workstream plan](KE_HOACH_CHUAN_BI_DU_LIEU_PHAN_CONG_NHOM_KHOA.md) · [Manuscript verification map](docs/audit/MANUSCRIPT_VERIFICATION.md) · [Publication checksums](SUBMISSION_SHA256.csv)
