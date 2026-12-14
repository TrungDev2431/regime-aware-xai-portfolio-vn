# Research design

The [article](../report/main.tex) gives the mathematical definitions. The [original protocol](audit/PROTOCOL.md) fixes the primary comparison. The team recorded this internally. The protocols for [lag and HMM sensitivity](audit/SENSITIVITY_PROTOCOL.md), [universe and disclosure recovery](audit/RECOVERY_PROTOCOL.md) and [financial controls](audit/final/PROTOCOL.md) concern later exploration on the same test years.

|Stage|Decision|Implementation|
|---|---|---|
|Information|Use the effective VN30 roster and positive trading history. Preserve missing observations and screen large price discontinuities.|[Data](../src/vnresearch/data.py)|
|Features|Clip stock inputs by date, standardize within eligible stocks, fit missing-value and scaling transforms on training rows.|[Features](../src/vnresearch/features.py)|
|State|Cross-fit annually after 2018. Order mixture components by training trend and filter HMM states forward.|[Regimes](../src/vnresearch/regime.py)|
|Forecast|Purge by label end, diagnose the preceding quarter and refit all permitted rows. Use 20 sessions from the next close.|[Models](../src/vnresearch/models.py)|
|Decision|Choose the top five and charge both sides of actual trades. Carry locked holdings and cash.|[Portfolio](../src/vnresearch/portfolio.py)|
|Inference|Compare M2 with M0 and M3 with M1 on identical dates. Use paired circular blocks and disclose year sensitivity.|[Comparisons](../src/vnresearch/comparison.py)|
|Interpretation|Check additive TreeSHAP, within-date centering, tree splits, input perturbations and matched controls.|[Attribution](../src/vnresearch/evaluation.py) and [financial audit](audit/FUNDAMENTAL_FEATURE_UTILIZATION.md)|

The [decision history](audit/DECISION_LOG.md) records the checkpoint collision and the earlier separate-model diagnostic error. The exposure, minimum-variance, weekly and alternative-horizon paths are sensitivity calculations. The [model](audit/final/MODEL_FEATURE_USAGE_MATRIX.csv) and [portfolio](audit/final/PORTFOLIO_EXPERIMENT_USAGE_MATRIX.csv) registers distinguish configurations from cost and weighting scenarios.
