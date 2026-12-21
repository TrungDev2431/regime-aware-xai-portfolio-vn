# Regime-aware stock selection in Vietnam

[Research article](report/report.pdf) · [Beamer presentation](slides/presentation.pdf) · [Verification map](docs/audit/MANUSCRIPT_VERIFICATION.md) · [Revision record](docs/audit/MANUSCRIPT_REVISION.md)

Does conditioning on market regimes improve stock rankings and portfolio outcomes? On historical VN30 membership from 2018–2024, four annual test folds give a mean rank IC gain of 0.0341 against stock-only trees. The paired 95% interval spans −0.0111 to 0.0783. Net Sharpe at 20 bp per side is 0.462 with probabilities, 0.397 without and 0.777 for momentum. The 47 labeled months leave substantial uncertainty. These are historical simulations.

## DATA v1.2 · 21 December 2026

[Final scientific audit](FINAL_SCIENTIFIC_AUDIT.md) · [Delivery inventory](data_audit/new_data_inventory.csv) · [Validation](DATA_V1_2_VALIDATION.md) · [Reproduction](EXPERIMENT_REPRODUCIBILITY.md) · [Defense notes](DEFENSE_NOTES.md)

Hien supplied all 16 requested files. Three Asian index histories provide six lagged returns. Nine files repeat existing data and four processed panels are excluded. The [disclosure comparison](results/data_comparison/data_comparison.md) still finds 86 usable issuer-quarters and 112 observed balances among 1,431 monthly scores. Full Research remains incomplete.

On matched dates the global model's mean IC moves from 0.0743 to 0.0597 and net Sharpe from 0.471 to 0.485. With domestic mixture probabilities the corresponding changes are 0.0445 to 0.0434 and 0.355 to 0.127. All four [paired intervals](results/v12/paired.csv) include zero. These exploratory comparisons leave the primary dated VN30 result unchanged. The financial-value Sharpe difference against availability flags is 0.0022 with a wide interval.

The distribution is VN30-research-v1.2.zip. SUBMISSION_SHA256.csv covers the new package. The older audit documents and registers describe their dated checkpoints. Authorship and affiliation await confirmation.

## Start here

Use Python 3.12 and run from the repository root. The lock includes research, OCR, dashboard and test dependencies. The publication build also needs latexmk, pdfLaTeX, BibTeX, Latin Modern, Beamer, microtype, placeins and natbib.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -m scripts.run_updated_experiments public
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

The offline build compiles [main.tex](report/main.tex) and [slides](slides/main.tex) from the shared exhibits. The dashboard's Extended comparisons, Recovery and Feature audit views use published aggregates. The remaining views require local experiments.

## Authorized research workspace

Access to the pinned Git objects, licensed Alpha data, contributor files, cached responses and historical document archive must be arranged with the data custodian. Keep data, quant_research_data, outputs and the event reconciliation outside Git. Follow the [reproduction sequence](docs/REPRODUCIBILITY.md) for initial preparation and all extensions. On an initialized workspace, use a new run name for each refit.

```bash
python scripts/check_freeze.py
python scripts/check_documents.py
python -m scripts.run_updated_experiments --replicate
python -m pytest -p no:cacheprovider -q tests data/snapshots/Trung/tests
```

## Repository guide

- [Methods](docs/METHODOLOGY.md), [dictionary](docs/DATA_DICTIONARY.md), [lineage](docs/DATA_LINEAGE.md) and [limitations](docs/LIMITATIONS.md) define the research scope.
- [Configuration](config), [research code](src/vnresearch), [checks and extensions](scripts), [tests](tests) and [viewer](dashboard) implement the study.
- [Final evidence](docs/audit/final) maps 91 scoring configurations and 274 portfolio scenarios to inputs and results. The two Vietnamese design documents at the root describe the original questions and division of work.
- [Cleanup record](docs/audit/REPOSITORY_CLEANUP_REPORT.md) and [artifact inventory](docs/audit/FINAL_ARTIFACT_MANIFEST.csv) identify retained evidence and recovery options.
