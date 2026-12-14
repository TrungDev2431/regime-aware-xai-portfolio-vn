# Project status · 14 December 2026

**Ready for academic review with limitations.** The integration branch contains an executed historical study of VN30 stock selection. The research does not establish a reliable incremental benefit of regime encoding over raw market information.

|Milestone|Evidence|
|---|---|
|Protocol and integration|5501dda, [protocol](audit/PROTOCOL.md), [pinned sources](../config/sources.json)|
|Core data|33eac64, [DATA v1.0](../qc/DATA_v1.0.json), [QC](../qc/FINAL_QC_REPORT.json) PASS_WITH_LIMITATIONS|
|Recovery|398839e, [interruption record](audit/RECOVERY.md), original outputs/full preserved|
|Verified implementation|8205026, [fresh Full and Core comparisons](audit/evidence/delivery-equality.log), [81 passing tests](audit/evidence/pytest.log)|
|Results|[30 scores and 80 paths](audit/EXPERIMENT_COMPLETION_MATRIX.csv), [primary contrasts](../reports/full/tables/paired.csv), [three exploratory stress paths](../reports/full/tables/fill_stress.csv)|
|Delivery|[15-page paper](../reports/full/report.pdf), [12-slide talk](../slides/full/presentation.pdf), [15 figure pairs](../reports/full/figures), [32 tables](../reports/full/tables), [five dashboard pages](../dashboard/app.py)|

The [final audit](audit/FINAL_PROJECT_AUDIT.md) answers all 17 acceptance questions. The [437-row trace](audit/REQUIREMENTS_TRACEABILITY.csv) includes repeated source requirements and experiment entries. Of the 24 roadmap steps, 23 have execution evidence and step 15 is blocked. All eight research experiments ran. Original filing vintages, effective shares, a historical wider universe, official actions, complete weights and several external datasets remain unavailable. See [remaining limitations](audit/REMAINING_LIMITATIONS.md) before interpreting the results.

Use the [README](../README.md) for commands and access requirements. The default dashboard and paper input is outputs/replay-full. The final code reruns in outputs/delivery-core and outputs/delivery-full independently corroborate those outputs. The private archive and all contributor branches remain intact. No remote integration action was taken.
