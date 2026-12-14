# Reproduction record

## Final audit replay · 15 December 2026

Start with the accepted recovery workspace at 18affcc, or reconstruct it via the [recovery instructions](FUNDAMENTAL_RECOVERY_REPORT.md). Preserve the two data freezes, original PDF and request caches and scripts' working paths. Run from the project root with the pinned virtual environment active. New training directories must be absent. Use an isolated checkout to replay without replacing existing audit files.

The content store is data/recovery/field. Its requests.jsonl maps URLs to objects named by SHA-256. Keep this store and data/recovery/v2 private. The [request manifest](../../qc/field_requests.csv) records the actual immutable source hashes and failed requests. Restoring those cached responses is preferable because live archives, timestamps and document revisions change. The initial discovery occurred before the new runs. Generated outputs affect the total file count on subsequent scans.

When rebuilding the public-source cache, use the following commands. Each acquisition skips successful cached links after checking their bytes. The recovery uses public read requests only. Failures remain visible and the scripts do not replace unavailable documents with the current financial feed.

```bash
python -m scripts.field_sources probe
python -m scripts.field_sources batch
python -m scripts.field_sources flows
python -m scripts.extra_catalog load
python -m scripts.extra_catalog follow
python -m scripts.extra_catalog kido
python -m scripts.extra_catalog pages
python -m scripts.extra_catalog gap
```

The exact replay uses the original OCR cache or Poppler and Tesseract with Vietnamese and English trained data. PNJ column checks use the English digit recognizer. Manual checks apply only to the specified source hashes. Changes in bytes or OCR require renewed page verification. Financial amounts are local, apart from the few publicly disclosed facts transcribed for verification in code.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -m scripts.actual_inventory
python scripts/check_freeze.py
python -m src.vnresearch run-robustness --config core --output final-core --refit
python scripts/replay_check.py --core outputs/final-core --full outputs/replay-full
python -m scripts.field_ocr columns
python -m scripts.extra_catalog scan
python -m scripts.field_values
python -m scripts.extra_catalog closeout
python -m scripts.remaining_inputs
python -m scripts.adversarial
python -m scripts.pooled_controls
python -m scripts.field_checks
python -m scripts.field_coverage
python -m scripts.field_replay
python -m scripts.field_matrices
python -m scripts.field_publish
python -m pytest -v tests data/snapshots/Trung/tests
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

[Freeze checks](evidence/final-freeze.log) and [Core comparison](evidence/final-replay.log) matched the historical record. The full historical run was reused. The [FPT replay](evidence/adversarial.log) asserts equality with the original scores. [Control checks](evidence/field-checks.log) compare feature arrays, score keys, permutations, ranks and allocation outcomes. The [clean pooled replay](evidence/field-replay.log) refits in a temporary directory and requires exact equality for all score rows, rankings, ledgers, holdings, returns, performance and IC. [All 112 tests](evidence/final-tests.log) include contributor tests and Streamlit. The report generator requires Pandoc, XeLaTeX and Lato. Earlier PDFs and research snapshots remain intact.

One diagnostic replay with 16 numerical threads produced six additional target-ledger rows in two inherited SLSQP minimum-variance paths. The maximum observed absolute daily return difference was below 6 × 10⁻¹¹. The equal-weight experiments and predictions were unaffected. Setting the thread policy before importing numerical libraries reproduced all 27,666 rows, including those two paths. Use a new Python process for each module. Do not infer byte-level reproducibility on arbitrary numerical library builds.

## Scope and inputs

The frozen manifest is [qc/DATA_v1.0.json](../../qc/DATA_v1.0.json), SHA-256 `f93a93aa1639e28967606cef7292e670a39edc0ffd06c38fac898cfad4e9fa16`. On copies, scripts/check_freeze.py reproduced 936 input hashes, six processing hashes, 14 product hashes and the manifest bytes exactly. See [isolated rebuild](evidence/freeze-replay.log). No change to v1.0 was necessary.

Use the [README](../../README.md) for input access, environment and a fresh checkout. Original source access, the workspace fix file and cached CafeF responses are required. The archived outputs/full is needed only for the old-versus-new comparison. Python 3.12.3, the pip freeze record in requirements.lock, Git objects in config/sources.json and JSON configuration files are the environment anchors. Numerical threads are limited to one per pool by the CLI. The operating system, fonts and TeX environment are outside the Python lock.

## Executions

|Run under outputs/|Evidence|Disposition|
|---|---|---|
|full|[Original training](evidence/original-training.log)|Preserved interrupted run. Its manifest covered the fit, downstream artifacts were verified separately.|
|replay-core, replay-smoke|[Core error](evidence/core-replay.log) and [smoke error](evidence/smoke-replay.log)|FAIL during evaluation of an unavailable comparison. Retained only as diagnostics.|
|clean-smoke|[Run](evidence/smoke-run.json) and [check](evidence/smoke-verification.json)|Fresh 2024 software test after the fix.|
|clean-core|[Run](evidence/core-run.json) and [check](evidence/core-verification.json)|Fresh M0/M2 with 47 benchmark and strategy paths.|
|replay-full|[Run](evidence/full-run.json), [log](evidence/full-replay.log) and [check](evidence/full-verification.json)|Fresh 30 scores, 80 paths. This is the dashboard and paper source.|
|acceptance-smoke|[Run](evidence/acceptance-run.json)|Combined run-all executed and verified, 23 paths.|
|delivery-core|[Run](evidence/delivery-core-run.json) and [check](evidence/delivery-core-verification.json)|Combined run-all, 25.97 seconds recorded inside the pipeline, 53 top-level artifacts.|
|delivery-full|[Run](evidence/delivery-full-run.json), [log](evidence/delivery-full.log) and [check](evidence/delivery-full-verification.json)|All model and portfolio calculations from committed implementation, 152.87 seconds, 209 top-level artifacts.|

Early replays started from 398839e. Their manifests capture actual Python file hashes at launch. During that work the Core comparator guard changed and CLI directory defaults were finalized. The guard only affects absent controls. To remove ambiguity, fresh delivery runs used **8205026e5de4f2c7f8cc3343676361a6ea3b4fa2**. Their module hashes agree with that checkpoint. The later documentation and evidence checkpoint does not change the research engine.

From an authorized environment with the freeze and original archive, the final rerun used the commands below. Select unused output names when preserving existing records.

```bash
python scripts/check_freeze.py
python -m src.vnresearch run-robustness --config full --output delivery-full --refit
python -m src.vnresearch run-all --config core --output delivery-core --refit
python scripts/replay_check.py --core outputs/delivery-core --full outputs/delivery-full
python -m src.vnresearch generate-report --config full
python scripts/check_publication.py outputs/delivery-full
python -m pytest -v tests data/snapshots/Trung/tests
python scripts/trace.py
```

## Comparison rules and discrepancies

[First replay](evidence/equality.log) and [delivery replay](evidence/delivery-equality.log) each have 24 exact comparisons per run. The script checks package, configuration, manifest and recorded artifact hashes, rejects cached executions and compares decoded tables. Core projects to shared columns, model families and portfolios. Missing classification-only columns must be empty. The Core score is promoted to float64 for matching. Portfolio keys are sorted. Runtime and the original separate-state validation-loss diagnostic are excluded from the old fold comparison. That diagnostic originally measured the global fallback on all states. Both fresh versions agree on all fold diagnostics after excluding elapsed time alone. The final four separate fits needed no fallback. Unsupervised files now have distinct names to avoid collisions. Joblib serialization, execution logs and PDF metadata were never expected to be byte-identical.

The comparison includes normalized features, 5- and 20-session targets, cross-fitted states, predictions, rankings, trades, holdings, target and executed weights, benchmarks, fees, daily returns, NAV, attribution values, folds, aggregate, annual and conditional performance, predictive results, monthly IC and three importance tables. The original interrupted downstream tables were available locally without a full signed pre-interruption inventory. Exact replay supports computational consistency, without independently authenticating the original market observations.

[Independent verification](evidence/delivery-full-verification.json) uses direct price indexing and Spearman correlation plus a synthetic-units and cash ledger. For 37,521 order lines and 80 paths, maximum errors were zero for both forward horizons, below 1e-16 for primary rank correlations, 2.50e-12 for NAV and 2.25e-12 for Sharpe. The checks allow 1e-8 absolute and relative tolerance because cumulative cash and synthetic-unit arithmetic reorder floating-point operations. Fee, turnover, return, CAGR and drawdown checks all passed. The three additional fill stress paths have separate cash and missed-order checks. They are outside this count.

## Acceptance and rendering

The [final suite](evidence/pytest.log) recorded 81 passes, 0 failures and 0 skips, including 42 contributor tests. It covers key integrity, prices, historical membership, timing, adversarial future changes, purging, scaling, filtered HMM, fold score reconstruction, manually checkable financial fixtures, SHAP additivity, reproducible fits, tamper rejection and all five dashboard pages. [Local HTTP startup](evidence/dashboard-startup.log) returned 200 for the root and health endpoints. The server was stopped after testing.

[Publication hashes](../../reports/full/publication.json) cover 66 products. Fifteen figure pairs use vector PDF and 320 dpi PNG. The editable paper and Beamer deck compile via Pandoc and XeLaTeX. The [render record](evidence/final-render.log) shows 15 A4 pages and 12 widescreen slides. All pages were inspected as rendered images. The tests verify publication hashes, matching figure formats and the five comparison rows against actual returns and date-level IC. Byte-identical PDFs across hosts are outside the acceptance criterion.

The [publication cross-check](evidence/publication-check.log) reconstructs all five primary IC series by average ranks, computes returns from NAV and uses circular sliding windows to reproduce all 25 paired contrasts and both interval endpoints to absolute tolerance 1e-10. It independently checks the delivery run against the publication source, including all corrected fold diagnostics.
