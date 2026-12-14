# Market regimes and stock selection in Vietnam

Does adding estimated market states improve cross-sectional rankings and net portfolio performance for historical VN30 members? The study uses 2018–2024 data and four annual tests over 2021–2024. It is historical research. The dashboard provides no live recommendations.

**Result.** Adding GMM probabilities to stock-only XGBoost increased mean monthly Rank IC by 0.0341 and net Sharpe by 0.0649 in this sample. Both paired 95% intervals include zero. Adding probabilities to raw market controls changed IC by just 0.0022. Momentum earned the highest net Sharpe among those five comparisons.

## Final feature audit · 15 December 2026

[Paper](reports/final/report.pdf) · [Editable paper](reports/final/report.md) · [Slides](slides/final/presentation.pdf) · [Final audit](docs/audit/FINAL_DATA_COMPLETION_REPORT.md) · [Matrices](docs/audit/final) · [Reproduction](docs/audit/REPRODUCIBILITY_REPORT.md)

**91 scoring configurations, 274 portfolio scenarios and 112 passing tests.** The [inventory](docs/audit/ACTUAL_ALPHA_INVENTORY.md) identifies an available historical VN30-roster-union experiment. The 49 names cannot establish broader-market performance. [Disclosure recovery](docs/audit/FUNDAMENTAL_RECOVERY_COVERAGE.md) reached 86 company-quarters for five issuers. Four issuers had usable test coverage.

The FPT-only regime model made zero splits on the two financial inputs. The four-issuer model made 54. Net Sharpe was 0.614 versus 0.612 with missingness flags alone. The [matched controls](docs/audit/FUNDAMENTAL_NEGATIVE_CONTROLS.md) leave the benefit of accounting values unresolved. Four indicative valuation snapshots remain outside daily training. Open **Feature audit** in Streamlit for the supporting results.

## Earlier recovery edition · 15 December 2026

[Paper](reports/recovered/report.pdf) · [Editable report](reports/recovered/report.md) · [Slides](slides/recovered/presentation.pdf) · [Figures](reports/recovered/figures) · [Recovery audit and replay](docs/audit/FUNDAMENTAL_RECOVERY_REPORT.md) · [Updated matrices](docs/audit/recovered)

**81 scoring configurations, 264 portfolio scenarios and 103 passing tests.** The historical VN30-roster-union sensitivity uses all 49 observed Alpha names without requiring dated membership. Platform capacity is irrelevant to acceptance. All 49 were historical VN30 names. Momentum led both liquidity screens. Verified and conservative balances cover 46 fiscal keys across two issuers. The regime-aware FPT result matches the two-constant control exactly. Daily valuation remains excluded.

Open **Recovery** in the Streamlit sidebar for eligibility, document status, external inputs and comparisons. The earlier publications below preserve the original research record. The [final requirements](docs/audit/final/REQUIREMENTS_TRACEABILITY.csv) supersede earlier archive requests.

## Earlier integrated edition · 15 December 2026

[Paper](reports/scope/report.pdf) · [Manuscript](reports/scope/report.md) · [Slides](slides/scope/presentation.pdf) · [Editable deck](slides/scope/presentation.md) · [Figures](reports/scope/figures) · [Paired results](docs/audit/scope/contrasts.csv) · [Acceptance audit](docs/audit/scope/FINAL_PROJECT_AUDIT.md)

The study now covers **53 scoring configurations, 103 portfolio paths and 94 passing tests**. With all 23 market controls, adding regime probabilities reduced mean Rank IC. The 2023 HMM initialization changed the ordering of net Sharpe. Only one of four assumed reporting delays favored regime-aware Sharpe over matched global. Revisions remain unresolved. See the [scientific assessment](docs/audit/scope/SCIENTIFIC_VALIDITY_REPORT.md) and [missing-file request](docs/audit/scope/MISSING_FILE_REQUEST.csv).

Select **Extended comparisons** in Streamlit for the combined results. The five original pages use the selected baseline run. Follow the [extension replay instructions](docs/audit/scope/REPRODUCIBILITY_REPORT.md) after the original run instructions below. The full configuration describes the original executable matrix. Full Research remains partially blocked.

## Original DATA v1.0 edition

[Paper](reports/full/report.pdf) · [Editable manuscript](reports/full/report.md) · [Slides](slides/full/presentation.pdf) · [Editable deck](slides/full/presentation.md) · [Figures](reports/full/figures) · [Tables](reports/full/tables) · [Project status](docs/PROJECT_STATUS.md) · [Final audit](docs/audit/FINAL_PROJECT_AUDIT.md)

## Contributor audit and exploratory extension

The [updated scope report](docs/audit/FULL_SCOPE_COMPLETION_REPORT.md) documents actual contributor usage, new DATA v1.1 controls, matched comparisons and exact replay commands. This earlier checkpoint predates the assumed-delay tests. The recovery edition supersedes those earlier exclusions. See [dataset usage](docs/audit/DATASET_UTILIZATION_MATRIX.csv), [model features](docs/audit/MODEL_FEATURE_USAGE_MATRIX.csv) and [portfolio usage](docs/audit/PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv).

## Layout

|Path|Purpose|
|---|---|
|config/|Pinned contributor commits, dated membership evidence, core, full and smoke JSON configurations|
|scripts/|Snapshot materialization, supplementary acquisition, isolated data rebuild, replay comparisons and traceability|
|src/vnresearch/|Production CLI, input checks, features, states, fits, evaluation, portfolio accounting, verification and publication|
|qc/|DATA v1.0 hash manifest, coverage, issues, inventories and acceptance gate|
|docs/audit/|Protocol, provenance, scientific review, execution logs and completion matrices|
|tests/ and dashboard/|Acceptance suite and read-only Streamlit viewer|
|data/ and quant_research_data/|Private inputs, snapshot trees, processed tables and research panel|
|outputs/|Local annual models, designs, predictions, SHAP values, trade ledgers, metrics and manifests|
|reports/full/ and slides/full/|Generated paper, presentation, tables, figures and publication hashes|

The root planning documents retain the original scope. The legacy files src/data_loader.py, src/features.py and config/config.yaml belong to the initial demonstration. The research CLI never imports their mock data.

## Environment

Run in the repository root on the integration branch. The verified environment used Ubuntu 24.04 and Python 3.12.3. An existing environment matching the lock can be reused. For a fresh installation use the following commands.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip check
```

Full publication requires Pandoc, XeLaTeX with Beamer, Latin Modern, Lato and DejaVu fonts. The Ubuntu packages include pandoc, texlive-xetex, texlive-latex-extra, texlive-fonts-recommended, fonts-lato and fonts-dejavu-core. Numerical experiments can run independently of PDF compilation. The CLI limits numerical thread pools for deterministic runs. Load model files only from a trusted local run.

## Authorized inputs and QC

Obtain access to the original Git remote and pinned trees through the project maintainers. Obtain permission for the Alpha export through its licensed provider and the team data custodian. The local copy requires the exact 104 files under quant_research_data/ including _transition_fixes.csv. The contributor snapshot alone lacks that fix file. Restore 367 cached responses under data/raw_external/cafef/ from the authorized study archive. No credentials, raw payloads or fitted models are distributed here. The 936 expected input paths and checksums are in [the manifest](qc/DATA_v1.0.json).

On a fresh checkout fetch the pinned objects if absent, then materialize the verified trees.

```bash
git fetch --all --tags
python scripts/snapshot.py
python scripts/check_freeze.py
```

The last command rebuilds on temporary copies and compares the complete manifest. With exact inputs **only in a fresh working copy** populate the missing local processed files and event audit. These commands write derived data and QC. The final digest must equal the pinned one.

```bash
python -m src.vnresearch audit-data
python -m src.vnresearch freeze-data
echo 'f93a93aa1639e28967606cef7292e670a39edc0ffd06c38fac898cfad4e9fa16  qc/DATA_v1.0.json' | sha256sum -c -
```

In the existing verified workspace use the read-only gate check below. No refreeze is needed.

```bash
python -c 'from src.vnresearch.data import check_gate; print(check_gate())'
```

DATA v1.0 is **PASS_WITH_LIMITATIONS**. See [dictionary](docs/DATA_DICTIONARY.md), [lineage](docs/DATA_LINEAGE.md) and [remaining risks](docs/audit/REMAINING_LIMITATIONS.md). Public re-downloads may change vintages and timestamps. For a future dataset use an isolated workspace and separate version before running `python scripts/supplement.py index probe repair market vn30`. Preserve the original archive. Different inputs cannot reproduce this freeze.

## Run the study

To rebuild in a fresh checkout, after the gate passes use these commands in order. Each refit bypasses model caches. The smoke subset is a short 2024 software check. Core compares M0 and M2. Full adds controls, momentum, secondary learners, alternative states and robustness experiments.

```bash
python -m src.vnresearch run-robustness --config smoke --refit
python -m src.vnresearch run-robustness --config core --refit
python -m src.vnresearch run-robustness --config full --refit
python -m src.vnresearch verify-results --config core
python -m src.vnresearch verify-results --config full
python -m src.vnresearch generate-report --config full
python scripts/check_publication.py
python scripts/trace.py
```

Complete the [extension replay](docs/audit/scope/REPRODUCIBILITY_REPORT.md) and [recovery replay](docs/audit/FUNDAMENTAL_RECOVERY_REPORT.md) before testing a regenerated edition.

The defaults populate outputs/clean-smoke, outputs/clean-core and outputs/replay-full. The dashboard and integration tests use these names. Publication runs numerical verification first and rebuilds the table inputs, exploratory fill stress, 320 dpi PNG and vector PDF figures, Markdown sources and both PDFs. Edit src/vnresearch/manuscript.py for persistent text changes. Publication paths are shared per configuration. Regenerating replaces derived publication products.

To preserve existing experiment directories on this workstation, use fresh names. The following example also checks the archived original runs when outputs/full is available.

```bash
python -m src.vnresearch run-robustness --config core --output review-core --refit
python -m src.vnresearch run-robustness --config full --output review-full --refit
python -m src.vnresearch verify-results --config full --output review-full
python scripts/replay_check.py --core outputs/review-core --full outputs/review-full
python scripts/check_publication.py outputs/review-full
```

For the combined snapshot check, fit, verification and publication command use `python -m src.vnresearch run-all --config full --output review-all --refit`. To create just EDA use `python -m src.vnresearch run-eda --config full --output review-eda`. Always give partial stages their own output directory, since each stage writes its own run.json. See `python -m src.vnresearch --help` for stage names. The original interrupted outputs/full is reserved. Comparison to that historical run is optional for a new checkout.

## Explore the results

```bash
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

Open the local URL printed by Streamlit. Choose a verified experiment and one of Regime Monitor, Stock Ranking, Explainability, Portfolio or Diagnostics. Date, strategy, state, model and cost filters depend on the page. Missing runs produce a warning.

## Interpretation and review

The adjusted return proxy cannot establish investor total returns. The universe, missing bars, historical actions and executable prices remain imperfect. The apparent Sharpe advantage over M0 changes sign if 2022 is omitted. Additional issuer histories, effective share intervals and strict macro vintages require further evidence. The available collection is selected.

[Reproduction evidence](docs/audit/REPRODUCIBILITY_REPORT.md) · [Validity review](docs/audit/SCIENTIFIC_VALIDITY_REPORT.md) · [Requirements](docs/audit/REQUIREMENTS_TRACEABILITY.csv) · [Experiment register](docs/audit/EXPERIMENT_COMPLETION_MATRIX.csv) · [Decisions](docs/audit/DECISION_LOG.md)
