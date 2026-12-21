# Scientific audit · 21 December 2026

**Core Research passes with limitations.** DATA v1.2 is accepted as an exploratory market-information extension. Full Research remains incomplete. The primary results still refer to dated VN30 membership. Neither investment performance nor the direction of the estimated effects determined data eligibility.

## New evidence

The [delivery audit](data_audit/new_data_audit.md) resolves the historical delivery gap. Of 16 files inspected, three provide usable regional histories, zero provide a partial repair, nine repeat existing series and four processed panels contribute no admissible additions. No new financial observation qualifies. All original model inputs, target endpoints, eligible names and evaluation dates are preserved. [Coverage tables](results/data_comparison/data_comparison.md) use actual pre-imputation rows.

|Paired comparison|Change in mean rank IC, 95% interval|Change in net Sharpe, 95% interval|
|---|---:|---:|
|M2 minus M0|0.0341 [−0.0111, 0.0783]|0.065 [−0.410, 0.507]|
|M2 minus momentum|0.0025 [−0.0882, 0.0972]|−0.314 [−0.964, 0.351]|
|Regional minus original, global|−0.0146 [−0.0510, 0.0212]|0.014 [−0.507, 0.531]|
|Regional minus original, domestic GMM|−0.0011 [−0.0624, 0.0569]|−0.228 [−0.630, 0.296]|
|Domestic GMM minus global, regional|−0.0163 [−0.0524, 0.0164]|−0.358 [−0.861, 0.173]|
|Balance values minus flags, conditioned|0.0185 [−0.0059, 0.0452]|0.0022 [−0.2395, 0.2051]|

The [matched comparison](results/v12/matched_versions.csv) holds the effective sample fixed. The [full metric table](results/v12/metrics.csv) includes gross traded value relative to wealth and summed fees in units of initial capital. The fee fraction column sums daily fees divided by pretrade wealth. [Conditional results](results/v12/conditional.csv) assign IC by signal state and returns by the prior session's state. State returns concatenate only the days assigned to that state. Their annualized summaries and drawdowns describe that subsample. They do not represent a continuously invested rule. [Attributions](results/v12/attribution.csv) use return units. Split counts appear only on the all-state rows. The new inputs receive 38 and 26 splits in the global and conditioned fits. The observed-value and flag-only conditioned controls have 54 and 11 respective splits.

## Validation and scope

* The primary refit matched 206,460 saved predictions, 37,521 trade rows and 81,567 SHAP rows. The extended refit matched 103,230 predictions. Four-issuer numeric, reassignment and missingness controls matched all 55,056 prediction rows including the reference models. The constant controls matched the earlier placebo. A second fit reproduced the combined regional and constant-control run, including 41,292 predictions and 26,995 trade rows with reference paths.
* Checks independently reconstructed the original 91 score configurations and 274 portfolio scenarios. These counts describe the previous register. The two newly fitted regional specifications each add one 20 bp portfolio. Repeated controls and shared benchmarks are not additional hypotheses. Unaffected roster and lag sensitivities were verified from saved outputs. The original HMM warnings remain in the 2019 and expanded 2023 fits.
* The [execution record](results/v12/execution.log) reports 129 passing tests. The financial source stores, frozen gate and 7,230 historical private files passed verification. All 225 former linked pairs matched with zero shared output paths. The earlier submission ZIP remains separate.
* The [article](report/report.pdf) has 21 A4 pages. The [presentation](slides/presentation.pdf) has 14 main slides and eight technical backups. All pages were rendered and inspected. The 23 bibliography entries are cited. Table 1 gives coverage, Table 6 gives the matched regional results and Figure 11 shows uncertainty against the financial controls. Original benchmarks and sensitivity evidence remain visible.
* The short test interval, selection of index members, sparse financial coverage, historical adjustment proxies, uncertain dissemination and vendor versions limit inference. The expanded HMM remains exploratory. The six regional returns are measured on the same dates used for earlier specifications. No independent future period has been observed. Four valuation snapshots cannot support a daily valuation strategy.

Byline details and individual assignments beyond documented contributions still require confirmation. No external submission or publication is implied.
