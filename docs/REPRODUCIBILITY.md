# Historical reproduction from the study root

For the current release, use the [DATA v1.2 commands](../EXPERIMENT_REPRODUCIBILITY.md). These historical instructions describe the prerequisite study.

Use the [installation commands](../README.md) and the exact Python 3.12 lock. Start a new process for each command. Before importing numerical libraries set

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
```

A 16-thread diagnostic added six minimum-variance ledger rows despite return differences below 6 × 10⁻¹¹. One thread reproduced 27,666 rows in the pooled control replay. The full comparison has 37,521 trade records. The Python lock includes the previous environment for manifest compatibility. The CLI compares pip freeze with that record. System dependencies include Git, Poppler, Tesseract with Vietnamese and English trained data, and the TeX tools listed in the README.

## Transfer and independent verification

Use a private, non-shallow Git checkout of this revision. The source pins in config/sources.json include three commits outside integration ancestry. An integration-only clone or a ZIP alone can lack those objects. The custodian can transfer the pinned Git histories separately using a private bundle made from the verified contributor refs, main, the integration branch and the recovery tag. On receipt check each pin with git cat-file and run scripts/snapshot.py. Mutable remote names are unnecessary. Keep the bundle, recovery archive and any workspace ZIP private. Restore the private groups listed in the cleanup register and the [revision supplement](audit/REVISION_ARTIFACT_MANIFEST.csv) over the current source checkout. The original outputs/available and corrected outputs/available-v2 are separate. Never overwrite the audited sources with an old workspace archive.

For an exact copy of the retained archive run the following before any refit or cache creation. The first check covers 22 historical groups and one corrected group, including the single event CSV hashed as a group. The optional --detach flag separates old shared inodes after digest validation. The audit assumes trusted checkpoints because joblib can execute code.

```bash
python scripts/archive_integrity.py
python scripts/independent_audit.py
python scripts/dashboard_check.py
```

The archive check targets the accepted historical bytes. New runs have different metadata and belong in separate directories. The original full archive and 101cba6 history are required for historical comparisons. A fresh computational replay can omit the original archive. Use an isolated copy for commands that regenerate study tables. Neither the new archive check nor the fitted-model checks are needed for an offline publication build.

## Existing verified workspace

```bash
python scripts/check_freeze.py
python scripts/check_documents.py
python scripts/replay_check.py
python scripts/check_publication.py --extensions
python -m scripts.field_replay
python -m scripts.replay_scope
python -m pytest -p no:cacheprovider -q tests data/snapshots/Trung/tests
```

The first command rebuilds on temporary copies. The second checks both document stores. The replay comparator checks 24 decoded products per run, projecting Core onto common columns. It ignores elapsed time and the original separate-state validation-loss diagnostic mistakenly calculated with the global fallback. Stock scores and ledgers are compared exactly. The original interrupted archive had incomplete downstream manifest coverage. For an independent full refit use the README review command. Use only trusted local model files.

## Fresh private reproduction

Work in an isolated checkout. Restore the pinned Git objects in config/sources.json, all 104 authorized files in quant_research_data including _transition_fixes.csv, and 367 cached responses under data/raw_external/cafef. Restore data/recovery/v2 and data/recovery/field with the original objects, request indexes and OCR text. Preserve the initial checksums. Live downloads can change versions. The original outputs/full is optional except for historical replay comparison. Fit destinations must be new.

```bash
python scripts/snapshot.py
python scripts/check_freeze.py
python -m src.vnresearch audit-data
python -m src.vnresearch freeze-data
echo 'f93a93aa1639e28967606cef7292e670a39edc0ffd06c38fac898cfad4e9fa16  qc/DATA_v1.0.json' | sha256sum -c -
python -m src.vnresearch run-robustness --config smoke --output clean-smoke --refit
python -m src.vnresearch run-robustness --config core --output final-core --refit
python -m src.vnresearch run-robustness --config full --output replay-full --refit
python -m src.vnresearch generate-report --config full --output replay-full
python scripts/trace.py
```

## Extensions in dependency order

These commands write audit tables. Retain accepted versions separately before replay. The first group reconstructs the expanded feature set, assumed delays, filtered HMM stress and corresponding matrices.

```bash
python -m src.vnresearch.utilization extended-v11
python -m scripts.usage_check
python -m scripts.dataset_usage
python scripts/check_extended.py
python -m scripts.sensitivity
python scripts/recovery.py
python -m scripts.scope_check
python -m scripts.trace_scope
```

The roster fit requires that outputs/available-v2 does not yet exist. It uses decimal price comparisons at the 10% boundary. With historical caches restored, reconstruct the original version decisions, roster union and disclosure fits. The content digests and original response metadata are necessary for the same versions. Optical extraction can vary by system. Where text is absent, the archived extraction commands are `python -m scripts.ocr_reports 1 12`, `python -m scripts.field_ocr columns` and `python -m scripts.field_ocr vendor`. Recheck pages if OCR changes.

```bash
python scripts/check_documents.py
python -m scripts.vintages
python -m scripts.financial_panel
python -m scripts.bank_review
python -m scripts.trailing_audit
python -m scripts.restore_macro
python -m scripts.available
python -m scripts.recovered_models
python -m scripts.placebo
python -m scripts.check_recovery
python -m scripts.trace_recovery
python -m scripts.actual_inventory
python -m scripts.extra_catalog scan
python -m scripts.field_values
python -m scripts.extra_catalog closeout
python -m scripts.remaining_inputs
python -m scripts.adversarial
python -m scripts.pooled_controls
python -m scripts.field_checks
python -m scripts.field_coverage
python -m scripts.field_matrices
python scripts/publish.py --refresh
python scripts/check_publication.py --extensions
```

The initial discovery scripts supplement, disclosures, field_sources and extra_catalog also have network modes. They are unnecessary for a cache replay. Original inventory counts describe the acquisition workspace. Later file counts depend on the retained outputs.

## Publishing

Run `python scripts/publish.py` for an offline build from public exhibits. The refresh flag requires the verified replay-full, the extended and financial results and their audit matrices. It regenerates the tables and eleven PDF/PNG pairs. The full report command stages copies of the CSV and Parquet inputs in a temporary directory for the fill stress. The retained experiment files stay untouched. Each TeX root is built by latexmk with pdfLaTeX, BibTeX where applicable, a temporary output directory and fixed source epoch. Inspect both PDFs before accepting a changed build. The publication JSON covers the products and dashboard inputs. SUBMISSION_SHA256.csv records current public hashes. The original artifact CSV remains the historical inventory. Differences in TeX packages and fonts may change bytes on other hosts.
