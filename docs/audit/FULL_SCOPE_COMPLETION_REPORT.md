> **Historical checkpoint.** The [current recovery audit](FUNDAMENTAL_RECOVERY_REPORT.md) supersedes prior archive requests. The actual 49-name A–V inventory has been tested and partial issuer vintages recovered.

# Full-scope audit · 15 December 2026

**Core passes with limitations. Full research remains partially blocked.** The earlier full configuration was the executable part of the v1.0 design. It never trained a fundamental or valuation model. The four workstreams supplied different kinds of evidence. The [branch review](BRANCH_INTEGRATION_VERIFICATION.md) separates the operations performed on each, and the [unused input register](UNUSED_DATA_REPORT.md) explains the remaining exclusions.

## What actually ran

[Model usage](MODEL_FEATURE_USAGE_MATRIX.csv) covers 30 archived specifications and 13 new exploratory XGBoost specifications. The 30 include an unfitted 60-session momentum factor. The earlier count of 28 is unsupported by folds.csv. The snapshot field identifies the run. Some new paired controls intentionally use only v1.0 fields. Model groups are actual input columns or routing decisions. In particular, the archived momentum fold recorded the generic stock allowlist, while its score uses only the raw 60-session return and a training-median fallback. That calculation was reconstructed explicitly.

[Portfolio usage](PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv) covers 93 unique strategy/cost combinations. The original 80 comprise 30 base score portfolios, 12 alternative weighting, selection, exposure or frequency rules on M0 and M2, one eligible-universe benchmark and two indices. Seven of those 45 strategies ran five additional fee settings each. The original 80 therefore include 35 additional cost paths. The supplement generated 60 paths, of which 47 existing controls matched exactly and 13 are new. Three earlier exploratory single-price fill stresses remain separate.

## Supplement to the frozen protocol

[DATA v1.1](../../qc/DATA_v1.1.json) is an exploratory derivative of [DATA v1.0](../../qc/DATA_v1.0.json). It adds lagged DJI changes to the design, new VXX and weekday gold changes, standardized raw VN30F1M trading volume and aggregate foreign volume imbalance. The v1.0 panel already held DJI. All original fields were checked for exact equality. The original monthly decisions, daily training, annual purging, target, budgets, seeds and costs remain unchanged. No retrospective parameter search was performed. These experiments were designed after seeing the test outcomes.

The original states use ten domestic controls. The expanded GMM and filtered HMM use those ten plus six prior-date FX, rate and US controls, two lagged value-flow variables and the five added inputs. They fit annually using earlier data only. Each year uses three states ordered by training trend. The expanded classifiers assign materially different states, with adjusted Rand indices of 0.252 for GMM and 0.139 for HMM versus their original counterparts. The 2023 HMM fit recorded a likelihood change of −0.00335 although its stopping flag was true. Interpret this extension cautiously. The original state field is retained for common subgroup diagnostics. Expanded probabilities are separately named in the supervised design.

Here “all” means the 27 supported stock predictors and 23 domestic and external market controls. Excluded financial and wider-market inputs cannot support a full-design conclusion. No new external series is a stock-specific signal. Within a date, shared variables can influence relative ranking through tree interactions.

## Matched comparisons

All rows below use identical security/date keys, 47 labeled month ends, 1,401 realized 20-session observations and 978 portfolio sessions. The regime column adds the original three GMM probabilities to the indicated inputs. Returns use equal-weight monthly top five and 20 bp on traded notional. Sharpe uses zero risk-free return.

|Inputs|Global IC|Regime IC|Global Sharpe|Regime Sharpe|
|---|---:|---:|---:|---:|
|Price|0.0300|0.0731|0.472|0.549|
|Price and liquidity|−0.0301|0.0028|0.284|0.212|
|Price, liquidity and risk|0.0116|0.0322|0.417|0.464|
|All stock features including technicals|0.0112|0.0453|0.397|0.462|
|Stock plus domestic market|0.0561|0.0583|0.349|0.261|
|Stock, domestic market and value flow|0.0380|0.0629|0.261|0.657|
|Stock, domestic market and six external controls|0.0273|0.0624|0.163|0.537|
|Previous row plus value flow|0.0327|0.0708|0.077|0.606|
|All usable inputs|0.0743|0.0445|0.471|0.355|

Holding all usable inputs fixed, adding **expanded GMM** yielded IC 0.0279 and Sharpe 0.101. Relative to all_global, IC changed by −0.0464 [−0.0891, −0.0051] and Sharpe by −0.370 [−0.792, −0.010]. Adding **expanded HMM** yielded IC 0.0612 and Sharpe 0.516. Its changes were −0.0131 [−0.0559, +0.0288] and +0.046 [−0.367, +0.476]. With stock inputs alone, expanded GMM and HMM probabilities gave IC −0.0007 and 0.0223 respectively. The original momentum benchmark retained a higher realized Sharpe of 0.777.

The five new proxies together improved observed IC by 0.0415 and Sharpe by 0.393 over joint. Their nominal intervals exclude zero. Comparing all_global against raw instead gives +0.0182 [−0.0325, +0.0723] and +0.122 [−0.385, +0.699]. These comparisons cannot identify a single effective proxy. Multiple testing, conditional inference, coverage gaps and four test years limit interpretation. The expanded GMM losses and favorable proxy comparisons both require new data for validation. No positive regime effect has been established.

[All 23 paired contrasts](EXTENDED_CONTRASTS.csv) use 2,000 aligned circular draws, three months for IC and 63 sessions for Sharpe. The intervals are exploratory 95% percentile intervals without multiplicity correction or refitting. [Regime diagnostics](EXTENDED_REGIME_DIAGNOSTICS.csv) preserve model warnings.

## Verification and regeneration

[Training log](evidence/extended.log), [ledger verification](evidence/extended-verification.json), [model and portfolio checks](evidence/usage-check.log), [independent statistical checks](evidence/extended-check.log) and [85 passing tests](evidence/usage-pytest.log) record the acceptance evidence. The independent checks reconstruct all five new features, compare the design to source series, evaluate GMM densities and last-prefix HMM posteriors, reproduce scores from fitted bundles, verify ranking selections and rerun all interval calculations from NAV and ranks. The minimum-variance solver may give a selected name zero weight. Enumerating all combinations of zero, interior and capped weights confirmed an objective gap below 0.000001 squared percentage points on both portfolios.

Use Python 3.12 and the locked environment from the [README](../../README.md). The authorized snapshot and outputs/replay-full are prerequisites. On a fresh authorized checkout, after preparing DATA v1.0, generate the original fit with `python -m src.vnresearch run-robustness --config full --refit`. In this workspace it already exists. The next command requires an absent output directory to protect completed results. Use a fresh checkout for a full replay.

```bash
python -m src.vnresearch.utilization extended-v11
```

For the existing runs start here. These commands verify the recorded evidence and regenerate the CSV matrices.

```bash
python -m scripts.usage_check
python -m scripts.dataset_usage
python scripts/check_extended.py
python -m pytest -v tests data/snapshots/Trung/tests
```

The extended panel, design, fold diagnostics, predictions, model bundles, target weights, ledger and NAV reside under outputs/extended-v11. Expanded state artifacts live in its expanded/ subdirectory. The manifest records the starting Git revision, actual source hashes, package versions, parent digest and all 96 output hashes. The private inputs and fitted artifacts remain local.

The original report, slides and dashboard remain the earlier v1.0 products. This supplement supersedes their scope descriptions for contributor utilization. It does not change the primary hypothesis or retrospectively promote a new strategy.
