# Reproducing the VN30 study

Use Python 3.12 from the project root. The build needs latexmk, pdfLaTeX, BibTeX, Latin Modern, microtype, placeins, natbib and Beamer. The archived environment uses the lock referenced by requirements.txt.

## Distribution without private inputs

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.run_updated_experiments public
```

The last command independently reconstructs statistics for 19 model paths and 14 paired intervals from [monthly IC](results/v12/monthly_ic.csv) and [daily wealth](results/v12/wealth.csv). It checks the results, generates the regional and coverage exhibits and compiles both PDFs from the shared public evidence. The output depends on installed TeX and font versions. The release was tested in an isolated extraction. To verify an unopened archive using this project's code, run `python -m scripts.package_v12 VN30-research-v1.2.zip` from the repository root.

## Authorized refit

Use the Git checkout, Hien's exact data.zip and the private inputs and experiments listed in the [historical manifest](docs/audit/FINAL_ARTIFACT_MANIFEST.csv) and [prior supplement](docs/audit/REVISION_ARTIFACT_MANIFEST.csv). See [original preparation instructions](docs/REPRODUCIBILITY.md) for source pins and OCR dependencies. The [baseline lock](data_audit/baseline.json) includes exact-run metadata, so an independently acquired vendor snapshot or newly generated historical checkpoint cannot substitute for this comparison. Only load trusted local fitted models. The new submission excludes licensed source bytes, filings, the contributor archive, row-level predictions and model binaries.

```bash
source .venv/bin/activate
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python scripts/check_freeze.py
python -m scripts.run_updated_experiments --replicate
python -m pytest -q -p no:cacheprovider tests data/snapshots/Trung/tests
python scripts/dashboard_check.py
```

For a clean refit use an isolated checkout with the historical groups only. The two new destinations, outputs/hien-v12-full and outputs/hien-v12, must initially be absent. Running again on completed directories checks and reuses their artifacts. If interrupted inside a fit, retain that directory separately and rerun in a fresh destination with the original inputs. The pipeline deliberately refuses inconsistent private inputs. The optional replication flag also trains a second regional and constant-control run in a temporary directory and requires exact frame equality.

The command accepts individual stages for diagnosis.

|Stage|Operation|
|---|---|
|data|Check the financial source stores, extract verified files into data/raw_hien/v12, audit, apply availability rules, reconstruct the design and compare coverage.|
|fit|Run full robustness with config/full.json, refit DATA v1.1 and the financial controls, then fit the regional models and two-constant controls. Validate the frozen outputs and cash ledgers.|
|analysis|Reconstruct IC, portfolio results and paired differences. Verify preprocessing, calculate TreeSHAP from held-out rows and check contribution sums.|
|publication|Refresh exhibits, compile, check against the full refit and run independent extension, original experiment and archive checks.|
|public|Replay aggregate statistics and compile from the distribution alone.|

The configurations and new comparisons are in [config/hien-v12.json](config/hien-v12.json). Annual folds, a fixed seed of 42, 20-session targets, five equal positions, month-end signals, next-close execution and 20 bp per traded side remain common. Archived variants retain their original exceptions. See [execution evidence](results/v12/execution.log). Figures and tables come from the same fitted sample or from verified frozen tables whose source rows matched the replay. The historical manifest in docs/audit describes the earlier release. The new ZIP includes its own SUBMISSION_SHA256.csv covering every other member.


## Repository checkout and local archive

The checked-in submission manifest covers the current working tree, excluding the manifest itself. The historical coverage, private archive and earlier submission manifests retain their original checkpoint meanings. Archived run logs retained only for comparison stay in the original workspace under docs/audit/evidence. The earlier commit history also preserves those logs. A fresh checkout includes the evidence referenced by the active verification documents and tables.

Existing ZIPs, defense rehearsal materials, source deliveries, contributor snapshots, processed data and fitted runs stay on the research machine. The normal public reproduction command uses the Git checkout. Keep the licensed inputs in their existing paths for the authorized refit.
