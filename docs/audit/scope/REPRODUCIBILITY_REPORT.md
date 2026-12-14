# Reproduction and independent checks

The parent checkpoint is 8ed1df4 on integration/full-research-pipeline. Both existing data manifests remain unchanged. The [fit record](manifest.json) pins the original gate, extension manifest, fiscal source, [analysis rules](../SENSITIVITY_PROTOCOL.md), source hashes, environment, model specifications and local artifact hashes. The Git revision in the training record predates the new scripts' commit. Use the recorded source digests to identify the executed code.

## Fresh authorized workspace

Use Python 3.12, requirements.lock, Pandoc, XeLaTeX and Lato. Follow the [README](../../../README.md) for authorized archives, snapshot setup, the original freeze, smoke, Core, full and original publications. Then run the following once with absent extension directories.

```bash
python -m src.vnresearch.utilization extended-v11
python -m scripts.usage_check
python -m scripts.dataset_usage
python scripts/check_extended.py
python -m scripts.sensitivity
```

## Existing verified runs

Run from the project root with assertions enabled. These commands refresh derived checks and the integrated publication. The replay uses an isolated temporary directory. To inspect the archived edition first, run the tests before regenerating.

```bash
python scripts/recovery.py
python -m scripts.scope_check
python -m scripts.replay_scope
python -m scripts.publish_scope
python -m pytest -v tests data/snapshots/Trung/tests
python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true
```

## Results

* [Scope checks](../evidence/scope-check.log) used sorted period lookups to reconstruct 178,344 joins including missing values. They checked four features at each delay, aligned control keys and fold boundaries, restored 40 model bundles and verified 235 target positions per new configuration.
* [Accounting verification](verification.json) rebuilt cash, costs and wealth from 29,096 ledger entries over 57 paths. Maximum absolute NAV error was below 2.5e−12. [Isolated refit](../evidence/scope-refit.log) matched 11 decoded CSVs and 14 Parquet tables exactly after excluding only fold runtime. All 47 overlapping paths matched the original NAV table. Ten paths are new.
* [94 passing tests](../evidence/scope-pytest.log) include delay and expiry boundaries, future mutation, filtering via last-prefix posteriors, the penalized training objective, all 19 paired block intervals and year omissions, feature rank persistence, publication hashes and dashboard interaction. The original [verification record](../REPRODUCIBILITY_REPORT.md) covers the baseline.
* [Publication hashes](../../../reports/scope/publication.json) link the editable sources, tables, code, graphics and PDFs. The [fit log](../evidence/sensitivity.log) retains the alternative initialization warning. Source text in scripts/scope_sections.md interprets this fixed run. Reassess narrative values for any new evidence.

Reproduction is conditional on access to private source snapshots. Binary model serialization, elapsed times, revisions, file paths and PDF metadata may vary. Full reproduction from public Git alone remains unavailable. No historical first-publication chain or new market-wide universe was reconstructed.
