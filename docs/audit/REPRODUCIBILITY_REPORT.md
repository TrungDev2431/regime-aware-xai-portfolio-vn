# Reproduction record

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
