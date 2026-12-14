# Source inventory

All contributor branches start at main 549322023a3f9d3ef3bada0bf2807c22c2994f84. Local main and origin/main matched. origin/HEAD was an alias. Full paths, statuses, sizes, IDs and merge bases are in qc/branch_file_inventory.csv. Row and date coverage are keyed by snapshot path in qc/dataset_inventory.csv.

|Source | Head | Divergence and disposition |
|---|---|---|
|main | 549322023a3f9d3ef3bada0bf2807c22c2994f84 | Research design, mock generator and starter indicators. Keep design, isolate demo. |
|origin/Trung | 1f430d1a72f0ac1e26b3bc6bcf1260ce39a895c5 | 10 commits, 502 changed files. Detailed CafeF ingestion, accounting, tests and reports. Keep raw prices and compare snapshots. Estimated lag prevents disclosure use. |
|origin/hien | 63315c7ba66b90032ef26162a19b3fddf1ac1860 | Two commits, 21 files. External diagnostics and data plan retained. No underlying replacement time series committed. Rebuild from Alpha with lags. |
|origin/qc | 374b590c2d4e29d2730cff2964623f9eaf6b0fe3 | Two commits, 16 files. Detailed adjustment logs and gate depend on Khoa files. Validate findings separately, avoid in-place sync. |
|Workspace Khoa | uncommitted | Alpha v0 and data plan. Plan matches hien. All shared Alpha files identical to Trung, extra fixes CSV only here. |
