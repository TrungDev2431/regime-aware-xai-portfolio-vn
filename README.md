# Regime-aware stock selection in Vietnam

[Research article](report/report.pdf) · [Beamer presentation](slides/presentation.pdf) · [Verification map](docs/audit/MANUSCRIPT_VERIFICATION.md) · [Revision record](docs/audit/MANUSCRIPT_REVISION.md)

Does conditioning on market regimes improve stock rankings and portfolio outcomes? On historical VN30 membership from 2018–2024, four annual test folds give a mean rank IC gain of 0.0341 against stock-only trees. The paired 95% interval spans −0.0111 to 0.0783. Net Sharpe at 20 bp per side is 0.462 with probabilities, 0.397 without and 0.777 for momentum. The 47 labeled months leave substantial uncertainty. These are historical simulations.

## Independent review

[Scientific verdict](docs/audit/FINAL_SCIENTIFIC_VERDICT.md) · [Audit](docs/audit/INDEPENDENT_FINAL_AUDIT.md) · [Checklist](docs/audit/FINAL_SUBMISSION_CHECKLIST.md) · [Submission manifest](docs/audit/FINAL_SUBMISSION_MANIFEST.csv)

The defensible scope is a historical VN30 comparison. The 49-name panel uses retrospective selection. After correcting a threshold comparison, the regime strategy trails the stock-only strategy at both liquidity floors. The dated VN30 results are unchanged. Sparse financial values have no established incremental advantage over missingness indicators. The [16 original external deliveries](docs/audit/DEFERRED_INPUTS.csv) remain deferred. Authorship and affiliation await confirmation.

## Start here

Use Python 3.12 and run from the repository root. The lock includes research, OCR, dashboard and test dependencies. The publication build also needs latexmk, pdfLaTeX, BibTeX, Latin Modern, Beamer, microtype, placeins and natbib.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python scripts/publish.py
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

The offline build compiles [main.tex](report/main.tex) and [slides](slides/main.tex) from the shared exhibits. The dashboard's Extended comparisons, Recovery and Feature audit views use published aggregates. The remaining views require local experiments.

## Authorized research workspace

Access to the pinned Git objects, licensed Alpha data, contributor files, cached responses and historical document archive must be arranged with the data custodian. Keep data, quant_research_data, outputs and the event reconciliation outside Git. Follow the [reproduction sequence](docs/REPRODUCIBILITY.md) for initial preparation and all extensions. On an initialized workspace, use a new run name for each refit.

```bash
python scripts/check_freeze.py
python scripts/check_documents.py
python -m src.vnresearch run-robustness --config full --output review-full --refit
python scripts/check_publication.py outputs/review-full
python -m scripts.field_replay
python -m pytest -p no:cacheprovider -q tests data/snapshots/Trung/tests
```

## Repository guide

- [Methods](docs/METHODOLOGY.md), [dictionary](docs/DATA_DICTIONARY.md), [lineage](docs/DATA_LINEAGE.md) and [limitations](docs/LIMITATIONS.md) define the research scope.
- [Configuration](config), [research code](src/vnresearch), [checks and extensions](scripts), [tests](tests) and [viewer](dashboard) implement the study.
- [Final evidence](docs/audit/final) maps 91 scoring configurations and 274 portfolio scenarios to inputs and results. The two Vietnamese design documents at the root describe the original questions and division of work.
- [Cleanup record](docs/audit/REPOSITORY_CLEANUP_REPORT.md) and [artifact inventory](docs/audit/FINAL_ARTIFACT_MANIFEST.csv) identify retained evidence and recovery options.
